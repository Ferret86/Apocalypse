"""Offline preview of the in-game lighting.

Re-implements game/shaders/iso_lit.gdshader with numpy so lighting can be judged
and tuned without starting Godot (and so both stay comparable). Keep the maths in
sync with the shader when changing either one.

    python tools/preview/compose.py                    # all presets
    python tools/preview/compose.py night night_rain   # selected presets
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "game", "assets")

C45 = math.cos(math.radians(45))
R = np.array([C45, C45, 0.0])
U = np.array([-0.5 * C45, 0.5 * C45, math.sin(math.radians(60))])
F = np.array([math.sin(math.radians(60)) * C45, -math.sin(math.radians(60)) * C45, 0.5])
PPM = 256.0 / (2.0 * 2.0 * C45)


def sun_dir():
    az, el = math.radians(215.0), math.radians(40.0)
    return np.array([math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)])


def world_to_canvas(p):
    p = np.asarray(p, float)
    return np.array([PPM * (p @ R), -PPM * (p @ U)])


def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hash11(x):
    return np.mod(np.sin(x * 12.9898 + 4.1414) * 43758.5453, 1.0)


class Asset:
    def __init__(self, rel):
        d = os.path.join(ASSETS, rel)
        self.meta = json.load(open(os.path.join(d, "meta.json")))
        ld = lambda n: np.asarray(Image.open(os.path.join(d, n)).convert("RGBA"), np.float32) / 255.0
        self.albedo = ld("albedo.png")
        self.normal = ld("normal.png")[..., :3] * 2 - 1
        h = np.asarray(Image.open(os.path.join(d, "height.png")).convert("RGB"), np.float32)
        self.height = (h[..., 0] * 256 + h[..., 1]) / 65535.0 * self.meta["height_range_m"]
        self.material = ld("material.png")
        self.emissive = ld("emissive.png")[..., :3]
        sp = os.path.join(d, "shadow.png")
        self.shadow = ld("shadow.png")[..., 3] if os.path.exists(sp) else None


def shade(asset, origin_canvas, inst, env, lights):
    """Per-pixel lighting of one sprite. Returns linear RGB (pre-tonemap) and alpha."""
    m = asset.meta
    h_px, w_px = asset.albedo.shape[:2]
    ax, ay = m["anchor_px"]
    ys, xs = np.mgrid[0:h_px, 0:w_px].astype(np.float32)
    px = origin_canvas[0] - ax + xs + 0.5
    py = origin_canvas[1] - ay + ys + 0.5
    h = asset.height
    # reconstruct the world position of every pixel
    s = px / (PPM * C45)
    t = (-py / PPM - U[2] * h) / (0.5 * C45)
    P = np.stack([(s - t) / 2, (s + t) / 2, h], axis=-1)

    n = asset.normal
    N = n[..., 0:1] * R + n[..., 1:2] * U + n[..., 2:3] * F
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-5)
    V = F

    albedo = srgb_to_lin(asset.albedo[..., :3])
    rough = asset.material[..., 0]
    wetmask = asset.material[..., 1]
    winid = np.round(asset.material[..., 2] * 255)
    sunvis = asset.material[..., 3]

    # --- wetness ---------------------------------------------------------------
    up = smoothstep(0.6, 0.9, N[..., 2])
    wet = env["wetness"] * (0.25 + 0.75 * up * (0.45 + 0.55 * wetmask))
    puddle = env["wetness"] * up * smoothstep(0.45, 0.7, wetmask)
    albedo = albedo * (1 - 0.45 * wet[..., None])
    rough = rough * (1 - 0.8 * wet) * (1 - puddle) + 0.04 * puddle
    shin = np.exp2(11.0 * (1.0 - rough) + 1.0)

    def spec(L, NdotL):
        H = L + V
        H = H / np.maximum(np.linalg.norm(H, axis=-1, keepdims=True), 1e-5)
        NdotH = np.clip(np.sum(N * H, -1), 0, 1)
        VdotH = np.clip(np.sum(H * V, -1), 0, 1)
        fres = 0.04 + 0.96 * (1 - VdotH) ** 5
        return (shin + 8) / (8 * math.pi) * NdotH ** shin * fres * NdotL

    # --- ambient (hemisphere) -------------------------------------------------
    sky = np.array(env["amb_sky"]) * env["amb_intensity"]
    gnd = np.array(env["amb_ground"]) * env["amb_intensity"]
    hemi = gnd + (sky - gnd) * (N[..., 2:3] * 0.5 + 0.5)
    diffuse = hemi.copy()
    specular = np.zeros_like(hemi)

    # --- sun / moon ------------------------------------------------------------
    Ls = sun_dir()
    sunc = np.array(env["sun_color"]) * env["sun_intensity"]
    nl = np.clip(N @ Ls, 0, 1) * sunvis
    diffuse += sunc * nl[..., None]
    specular += sunc * spec(Ls, nl)[..., None]

    # --- point lights ----------------------------------------------------------
    for L in lights:
        if L["energy"] <= 0:
            continue
        d = np.asarray(L["pos"]) - P
        dist = np.linalg.norm(d, axis=-1)
        Ld = d / np.maximum(dist[..., None], 1e-4)
        win = np.clip(1 - (dist / L["radius"]) ** 4, 0, 1) ** 2
        att = L["energy"] * 10.0 * win / (dist * dist + 1.0)
        if L.get("cone"):
            att *= smoothstep(-0.1, 0.55, Ld[..., 2])
        lnl = np.clip(np.sum(N * Ld, -1), 0, 1)
        col = np.asarray(L["color"])
        diffuse += col * (att * lnl)[..., None]
        specular += col * (att * spec(Ld, lnl))[..., None]

    color = albedo * diffuse + np.minimum(specular, 8.0)
    # sky reflection on glossy / wet surfaces
    NdotV = np.clip(N @ V, 0, 1)
    fres_v = 0.04 + 0.96 * (1 - NdotV) ** 5
    gloss = (1 - rough) ** 2
    color += sky * (fres_v * gloss + 0.12 * puddle)[..., None]

    # --- emissive --------------------------------------------------------------
    seed = inst.get("window_seed", 0)
    lit = (hash11(winid + seed * 131.0) < env["window_lit_fraction"]).astype(np.float32)
    on = np.where(winid > 0, lit, env["lamps_on"])
    color += asset.emissive ** 2.2 * (on * env["emissive_gain"] * 2.2)[..., None]

    # --- height fog ------------------------------------------------------------
    fog = 1 - np.exp(-env["fog_density"] * np.exp(-h / env["fog_height"]))
    color = color * (1 - fog[..., None]) + np.array(env["fog_color"]) * fog[..., None]
    return color, asset.albedo[..., 3], (px[0, 0] - 0.5, py[0, 0] - 0.5)


def compose(layout, env, scale=0.5):
    insts = []
    for inst in layout["instances"]:
        a = Asset(inst["asset"])
        insts.append((inst, a, world_to_canvas(inst["pos"])))
    lights = []
    for inst, a, _ in insts:
        for L in a.meta.get("lights", []):
            on = env["lamps_on"]
            lights.append({**L, "pos": np.asarray(inst["pos"]) + np.asarray(L["pos"]),
                           "energy": L["energy"] * on})
    # canvas bounds
    x0 = y0 = 1e9
    x1 = y1 = -1e9
    for inst, a, o in insts:
        ax, ay = a.meta["anchor_px"]
        w, h = a.meta["size_px"]
        x0, y0 = min(x0, o[0] - ax), min(y0, o[1] - ay)
        x1, y1 = max(x1, o[0] - ax + w), max(y1, o[1] - ay + h)
    W, H = int(x1 - x0) + 1, int(y1 - y0) + 1
    canvas = np.zeros((H, W, 3), np.float32)
    canvas[:] = np.array(env["fog_color"]) * 0.5

    def paste(rgb, alpha, at, mode="over"):
        cx, cy = int(round(at[0] - x0)), int(round(at[1] - y0))
        hh, ww = alpha.shape
        sx0, sy0 = max(0, -cx), max(0, -cy)
        dx0, dy0 = max(0, cx), max(0, cy)
        w = min(ww - sx0, W - dx0)
        h = min(hh - sy0, H - dy0)
        if w <= 0 or h <= 0:
            return
        sl = canvas[dy0:dy0 + h, dx0:dx0 + w]
        a = alpha[sy0:sy0 + h, sx0:sx0 + w, None]
        src = rgb[sy0:sy0 + h, sx0:sx0 + w] if rgb.shape[0] > 1 else rgb
        if mode == "over":
            sl[:] = sl * (1 - a) + src * a
        else:
            sl[:] = sl * (1 - a * src)

    # 1) ground, 2) shadows (multiply, scaled by sun strength), 3) objects sorted by depth
    ordered = sorted(insts, key=lambda x: (x[1].meta["type"] != "ground", x[2][1]))
    sun_strength = min(env["sun_intensity"] / 2.6, 1.0)
    for inst, a, o in ordered:
        if a.meta["type"] == "ground":
            rgb, al, at = shade(a, o, inst, env, lights)
            paste(rgb, al, at)
    for inst, a, o in ordered:
        if a.shadow is not None:
            sh = a.meta["shadow"]
            at = (o[0] - sh["anchor_px"][0], o[1] - sh["anchor_px"][1])
            paste(np.full((1, 1, 1), 0.85 * sun_strength, np.float32), a.shadow, at, "mul")
    for inst, a, o in ordered:
        if a.meta["type"] != "ground":
            rgb, al, at = shade(a, o, inst, env, lights)
            paste(rgb, al, at)

    out = lin_to_srgb(aces(canvas * env["exposure"]))
    img = Image.fromarray((out * 255 + 0.5).astype(np.uint8))
    if scale != 1:
        img = img.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
    return img


def main(argv):
    presets = json.load(open(os.path.join(ROOT, "game", "data", "lighting_presets.json")))
    layout = json.load(open(os.path.join(ROOT, "game", "data", "m0_layout.json")))
    names = argv or [k for k in presets if not k.startswith("_")]
    out_dir = os.path.join(ROOT, "docs", "renders")
    os.makedirs(out_dir, exist_ok=True)
    for n in names:
        img = compose(layout, presets[n])
        path = os.path.join(out_dir, f"m0_{n}.jpg")
        img.convert("RGB").save(path, quality=90)
        print("wrote", os.path.relpath(path, ROOT))


if __name__ == "__main__":
    main(sys.argv[1:])
