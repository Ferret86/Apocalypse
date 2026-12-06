"""Offline preview of the in-game rendering stack.

Re-implements (with numpy) what Godot does every frame:
    iso_gbuffer.gdshader  -> height / reflectivity buffer
    iso_lit.gdshader      -> per-sprite lighting incl. screen-space shadows, ripples
    iso_shadow.gdshader   -> baked ground shadows
    fog_lights.gd         -> light halos and cones
    post_reflect.gdshader -> puddle reflections
    rain.gd               -> rain streaks and splashes
    post_final.gdshader   -> bloom, grade, vignette, grain
so lighting can be judged and tuned without starting Godot. Keep both in sync.

    python tools/preview/compose.py                          # all presets, M1 block
    python tools/preview/compose.py night_rain --layout m0_layout
    python tools/preview/compose.py night --power 0.4        # mid power cut
    python tools/preview/compose.py --powercut-gif           # the "lights out" moment
"""
import argparse
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = os.path.join(ROOT, "game", "assets")

C45 = math.cos(math.radians(45))
R = np.array([C45, C45, 0.0])
U = np.array([-0.5 * C45, 0.5 * C45, math.sin(math.radians(60))])
F = np.array([math.sin(math.radians(60)) * C45, -math.sin(math.radians(60)) * C45, 0.5])
PPM_FULL = 256.0 / (2.0 * 2.0 * C45)
RISE = math.sqrt(3.0)
SS_STEPS = 10


def sun_dir():
    az, el = math.radians(215.0), math.radians(40.0)
    return np.array([math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)])


def srgb_to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def aces(x):
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hash11(x):
    return np.mod(np.sin(x * 12.9898 + 4.1414) * 43758.5453, 1.0)


def hash21(x, y):
    return np.mod(np.sin(x * 127.1 + y * 311.7) * 43758.5453, 1.0)


class Asset:
    _cache = {}

    @classmethod
    def get(cls, rel, scale):
        key = (rel, scale)
        if key not in cls._cache:
            cls._cache[key] = cls(rel, scale)
        return cls._cache[key]

    def __init__(self, rel, scale):
        d = os.path.join(ASSETS, rel)
        self.meta = json.load(open(os.path.join(d, "meta.json")))
        w, h = self.meta["size_px"]
        sw, sh = max(1, round(w * scale)), max(1, round(h * scale))

        def ld(n, resample=Image.BOX):
            im = Image.open(os.path.join(d, n)).convert("RGBA")
            if scale != 1:
                im = im.resize((sw, sh), resample)
            return np.asarray(im, np.float32) / 255.0

        self.albedo = ld("albedo.png")
        n = ld("normal.png")[..., :3] * 2 - 1
        self.normal = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-5)
        hraw = np.asarray(Image.open(os.path.join(d, "height.png")).convert("RGB"), np.float32)
        hm = (hraw[..., 0] * 256 + hraw[..., 1]) / 65535.0 * self.meta["height_range_m"]
        if scale != 1:
            hm = np.asarray(Image.fromarray(hm.astype(np.float32), "F").resize((sw, sh), Image.NEAREST))
        self.height = hm
        self.material = ld("material.png", Image.NEAREST)
        self.emissive = ld("emissive.png")[..., :3]
        self.anchor = (self.meta["anchor_px"][0] * scale, self.meta["anchor_px"][1] * scale)
        sp = os.path.join(d, "shadow.png")
        self.shadow = None
        if os.path.exists(sp):
            s = self.meta["shadow"]
            self.shadow = ld("shadow.png")[..., 3] if scale == 1 else np.asarray(
                Image.open(sp).getchannel("A").resize(
                    (max(1, round(s["size_px"][0] * scale)), max(1, round(s["size_px"][1] * scale))),
                    Image.BOX), np.float32) / 255.0
            self.shadow_anchor = (s["anchor_px"][0] * scale, s["anchor_px"][1] * scale)


class Scene:
    def __init__(self, layout, env, scale=0.5, power=1.0, time=0.37, seed=0):
        self.env, self.scale, self.power, self.time = env, scale, power, time
        self.ppm = PPM_FULL * scale
        self.rng = np.random.default_rng(seed)
        self.insts = []
        for inst in layout["instances"]:
            a = Asset.get(inst["asset"], scale)
            self.insts.append((inst, a, self.world_to_canvas(inst["pos"])))
        self.lights = []
        for inst, a, _ in self.insts:
            for L in a.meta.get("lights", []):
                e = L["energy"] * env["lamps_on"] * power
                if e > 0.001:
                    self.lights.append({**L, "pos": np.asarray(inst["pos"], float) + np.asarray(L["pos"]),
                                        "energy": e})
        x0 = y0 = 1e9
        x1 = y1 = -1e9
        for inst, a, o in self.insts:
            h, w = a.albedo.shape[:2]
            x0, y0 = min(x0, o[0] - a.anchor[0]), min(y0, o[1] - a.anchor[1])
            x1, y1 = max(x1, o[0] - a.anchor[0] + w), max(y1, o[1] - a.anchor[1] + h)
        self.origin = np.array([math.floor(x0), math.floor(y0)])
        self.W, self.H = int(x1 - self.origin[0]) + 2, int(y1 - self.origin[1]) + 2
        # draw order: ground first, then y-sorted objects (like Godot's y-sort + z_index)
        self.order = sorted(self.insts, key=lambda x: (x[1].meta["type"] != "ground", x[2][1]))

    def world_to_canvas(self, p):
        p = np.asarray(p, float)
        return np.array([self.ppm * (p @ R), -self.ppm * (p @ U)])

    def _place(self, a, o):
        cx = int(round(o[0] - a.anchor[0] - self.origin[0]))
        cy = int(round(o[1] - a.anchor[1] - self.origin[1]))
        return cx, cy

    def _region(self, cx, cy, h, w):
        sx0, sy0 = max(0, -cx), max(0, -cy)
        dx0, dy0 = max(0, cx), max(0, cy)
        ww, hh = min(w - sx0, self.W - dx0), min(h - sy0, self.H - dy0)
        return (slice(sy0, sy0 + hh), slice(sx0, sx0 + ww)), (slice(dy0, dy0 + hh), slice(dx0, dx0 + ww))

    # ------------------------------------------------------------------ G-buffer
    def build_gbuffer(self):
        env = self.env
        self.g_h = np.zeros((self.H, self.W), np.float32)
        self.g_refl = np.zeros((self.H, self.W), np.float32)
        self.g_a = np.zeros((self.H, self.W), bool)
        for inst, a, o in self.order:
            cx, cy = self._place(a, o)
            src, dst = self._region(cx, cy, *a.albedo.shape[:2])
            m = a.albedo[src][..., 3] >= 0.5
            nz = a.normal[src][..., 1] * 0.8660254 + a.normal[src][..., 2] * 0.5
            up = smoothstep(0.6, 0.9, nz)
            refl = env["wetness"] * up * (0.18 + 0.82 * smoothstep(0.45, 0.7, a.material[src][..., 1]))
            self.g_h[dst][m] = a.height[src][m]
            self.g_refl[dst][m] = refl[m]
            self.g_a[dst][m] = True

    def ss_visibility(self, P, d, max_dist, steps, thickness, jitter):
        vis = np.ones(P.shape[0], np.float32)
        dt = max_dist / steps
        t = 0.2 + dt * jitter
        for _ in range(steps):
            S = P + d * t[:, None]
            cx = self.ppm * (S @ R) - self.origin[0]
            cy = -self.ppm * (S @ U) - self.origin[1]
            ix, iy = cx.astype(np.int32), cy.astype(np.int32)
            ok = (ix >= 0) & (iy >= 0) & (ix < self.W) & (iy < self.H)
            ixc, iyc = np.clip(ix, 0, self.W - 1), np.clip(iy, 0, self.H - 1)
            valid = ok & self.g_a[iyc, ixc]
            dd = self.g_h[iyc, ixc] - S[:, 2]
            occ = smoothstep(0.2, 0.5, dd) * (1 - smoothstep(thickness * 0.7, thickness, dd))
            vis = np.where(valid, np.minimum(vis, 1 - occ), vis)
            t = t + dt
        return vis

    # ------------------------------------------------------------------ lighting
    def shade(self, inst, a, o):
        env = self.env
        cx, cy = self._place(a, o)
        src, dst = self._region(cx, cy, *a.albedo.shape[:2])
        alpha = a.albedo[src][..., 3]
        mask = alpha > 0.002
        hh, ww = alpha.shape
        ys, xs = np.nonzero(mask)
        px = xs + src[1].start + cx + self.origin[0] + 0.5
        py = ys + src[0].start + cy + self.origin[1] + 0.5
        sel = lambda arr: arr[src][ys, xs]
        h = sel(a.height)
        s = px / (self.ppm * C45)
        t = (-py / self.ppm - U[2] * h) / (0.5 * C45)
        P = np.stack([(s - t) / 2, (s + t) / 2, h], -1)
        n = sel(a.normal)
        N = n[:, 0:1] * R + n[:, 1:2] * U + n[:, 2:3] * F
        N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-5)
        V = F
        bx = px.astype(np.int32) & 3; by = py.astype(np.int32) & 3
        jitter = ((((bx ^ by) << 1) | (by & 1)) + 0.5) / 8.0
        jitter = np.mod(jitter + (bx & 1) * 0.5, 1.0) * 0.5 + 0.25

        albedo = srgb_to_lin(sel(a.albedo)[:, :3])
        tint = inst.get("tint")
        if tint is not None:
            sat = albedo.max(-1) - albedo.min(-1)
            k = smoothstep(0.02, 0.12, sat)[:, None]
            albedo = albedo * (1 + (np.asarray(tint, np.float32) - 1) * k)
        mat = sel(a.material)
        rough, wetmask, winid, sunvis = mat[:, 0], mat[:, 1], np.round(mat[:, 2] * 255), mat[:, 3]

        up = smoothstep(0.6, 0.9, N[:, 2])
        wet = env["wetness"] * (0.25 + 0.75 * up * (0.45 + 0.55 * wetmask))
        puddle = env["wetness"] * up * smoothstep(0.45, 0.7, wetmask)
        albedo = albedo * (1 - 0.45 * wet)[:, None]
        rough = rough * (1 - 0.8 * wet) * (1 - puddle) + 0.04 * puddle
        if env["rain"] > 0:
            rp = self.ripples(P[:, :2]) * (0.35 * env["rain"] * puddle)[:, None]
            N = N + np.concatenate([rp, np.zeros((len(rp), 1))], 1)
            N /= np.linalg.norm(N, axis=-1, keepdims=True)
        shin = np.exp2(11.0 * (1.0 - rough) + 1.0)

        def spec(L, NdotL):
            H = L + V
            H = H / np.maximum(np.linalg.norm(H, axis=-1, keepdims=True), 1e-5)
            NdotH = np.clip(np.sum(N * H, -1), 0, 1)
            VdotH = np.clip(np.sum(H * V, -1), 0, 1)
            fres = 0.04 + 0.96 * (1 - VdotH) ** 5
            return (shin + 8) / (8 * math.pi) * NdotH ** shin * fres * NdotL

        sky = np.array(env["amb_sky"]) * env["amb_intensity"]
        gnd = np.array(env["amb_ground"]) * env["amb_intensity"]
        diffuse = gnd + (sky - gnd) * (N[:, 2:3] * 0.5 + 0.5)
        specular = np.zeros_like(diffuse)
        Pn = P + N * 0.08

        Ls = sun_dir()
        sunc = np.array(env["sun_color"]) * env["sun_intensity"]
        nl = np.clip(N @ Ls, 0, 1) * sunvis
        if a.meta["type"] != "ground":
            m = nl > 0
            if m.any():
                reach = np.clip((40.0 - P[m, 2]) / Ls[2], 4, 60)
                nl[m] *= self.ss_visibility(Pn[m], Ls, reach, SS_STEPS * 2, 9.0, jitter[m])
        diffuse += sunc * nl[:, None]
        specular += sunc * spec(Ls, nl)[:, None]

        pmin, pmax = P.min(0), P.max(0)
        for L in self.lights:
            # skip lights that cannot reach this sprite (the game culls per screen tile)
            if np.any(L["pos"] < pmin - L["radius"]) or np.any(L["pos"] > pmax + L["radius"]):
                continue
            d = L["pos"] - P
            dist = np.linalg.norm(d, axis=-1)
            Ld = d / np.maximum(dist[:, None], 1e-4)
            win = np.clip(1 - (dist / L["radius"]) ** 4, 0, 1) ** 2
            att = 10.0 * win / (dist * dist + 1.0)
            if L.get("cone"):
                att *= smoothstep(-0.1, 0.55, Ld[:, 2])
            lnl = np.clip(np.sum(N * Ld, -1), 0, 1)
            m = (lnl * att >= 0.004) & (dist <= L["radius"])
            lnl = np.where(m, lnl, 0.0)
            if m.any():
                lnl[m] *= self.ss_visibility(Pn[m], Ld[m], np.maximum(dist[m] - 1.0, 0.1),
                                             SS_STEPS, 1.6, jitter[m])
            col = np.asarray(L["color"]) * L["energy"]
            diffuse += col * (att * lnl)[:, None]
            specular += col * (att * spec(Ld, lnl))[:, None]

        color = albedo * diffuse + np.minimum(specular, 8.0)
        NdotV = np.clip(N @ V, 0, 1)
        fres_v = 0.04 + 0.96 * (1 - NdotV) ** 5
        gloss = (1 - rough) ** 2
        color += sky * (fres_v * gloss + 0.12 * puddle)[:, None]

        seed = inst.get("window_seed", 0)
        lit = (hash11(winid + seed * 131.0) < env["window_lit_fraction"]).astype(np.float32)
        powered = (hash11(winid * 7.31 + seed * 17.0 + 0.5) < self.power).astype(np.float32)
        on = np.where(winid > 0.5, lit * powered, env["lamps_on"] * self.power)
        color += sel(a.emissive) ** 2.2 * (on * env["emissive_gain"] * 2.2)[:, None]

        fog = 1 - np.exp(-env["fog_density"] * np.exp(-h / env["fog_height"]))
        color = color * (1 - fog[:, None]) + np.array(env["fog_color"]) * fog[:, None]
        out = lin_to_srgb(aces(color * env["exposure"]))

        rgb = np.zeros((hh, ww, 3), np.float32)
        rgb[ys, xs] = out
        return rgb, alpha, dst

    def ripples(self, p):
        acc = np.zeros_like(p)
        for layer, sc in enumerate((2.7, 4.3)):
            q = p * sc + layer * 17.3
            cell = np.floor(q)
            f = q - cell
            ph = hash21(cell[:, 0], cell[:, 1])
            c = np.stack([hash21(cell[:, 0] + 3.1, cell[:, 1] + 3.1),
                          hash21(cell[:, 0] + 7.7, cell[:, 1] + 7.7)], -1) * 0.6 + 0.2
            tt = np.mod(self.time * 1.1 + ph, 1.0)
            d = f - c
            r = np.linalg.norm(d, axis=-1)
            ring = np.sin(np.clip((r - tt * 0.5) * 55.0, -math.pi, math.pi)) * (1 - tt) ** 2
            acc += d / np.maximum(r, 1e-3)[:, None] * ring[:, None]
        return acc

    # ------------------------------------------------------------------ passes
    def render(self, effects=True):
        env = self.env
        self.build_gbuffer()
        img = np.zeros((self.H, self.W, 3), np.float32)
        img[:] = 0.05

        def over(rgb, alpha, dst, src_slice=None):
            region = img[dst]
            a = alpha[src_slice] if src_slice is not None else alpha
            region[:] = region * (1 - a[..., None]) + rgb[src_slice if src_slice is not None else ...] * a[..., None]

        def draw(inst, a, o):
            rgb, alpha, dst = self.shade(inst, a, o)
            cx, cy = self._place(a, o)
            src, _ = self._region(cx, cy, *a.albedo.shape[:2])
            region = img[dst]
            al = alpha[src][..., None]
            region[:] = region * (1 - al) + rgb[src] * al

        for inst, a, o in self.order:
            if a.meta["type"] == "ground":
                draw(inst, a, o)
        strength = min(env["sun_intensity"] / 2.6, 1.0)
        for inst, a, o in self.order:
            if a.shadow is not None:
                sx = int(round(o[0] - a.shadow_anchor[0] - self.origin[0]))
                sy = int(round(o[1] - a.shadow_anchor[1] - self.origin[1]))
                src, dst = self._region(sx, sy, *a.shadow.shape)
                img[dst] *= (1 - a.shadow[src] * 0.85 * strength)[..., None]
        for inst, a, o in self.order:
            if a.meta["type"] != "ground":
                draw(inst, a, o)
        if not effects:
            return img
        img = self.halos(img)
        img = self.reflections(img)
        img = self.rain(img)
        return self.final(img)

    def halos(self, img):
        env = self.env
        if env.get("halo", 0) <= 0.001:
            return img
        fog = min(env["fog_density"] * 2.5 + env.get("rain", 0) * 0.4, 1.5)
        k = env["halo"] * (0.35 + fog)
        add = np.zeros_like(img)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        for L in self.lights:
            e = L["energy"] / 8.0
            tint = np.asarray(L["color"]) * min(e * k, 2.0)
            cp = self.world_to_canvas(L["pos"]) - self.origin
            r = 2.2 * self.ppm * (0.8 + 0.4 * e)
            x0, x1 = int(max(cp[0] - r * 3.2, 0)), int(min(cp[0] + r * 3.2, self.W))
            y0 = int(max(cp[1] - r, 0))
            gp = self.world_to_canvas([L["pos"][0], L["pos"][1], 0.0]) - self.origin
            y1 = int(min(gp[1] + r, self.H))
            X, Y = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]
            # radial glow (two layers, as in fog_lights.gd)
            d1 = np.sqrt(((X - cp[0]) / r) ** 2 + ((Y - cp[1]) / (0.8 * r)) ** 2)
            d2 = np.sqrt(((X - cp[0]) / (0.3 * r)) ** 2 + ((Y - cp[1]) / (0.3 * r)) ** 2)
            prof = lambda d: np.interp(d, [0, 0.25, 1], [1, 0.45, 0])
            glow = prof(d1) * 0.55 + prof(d2) * 0.9
            if L.get("cone"):
                v = np.clip((Y - cp[1]) / max(gp[1] - cp[1], 1), 0, 1)
                half = (0.25 + (3.2 - 0.25) * v) * self.ppm
                inside = (np.abs(X - cp[0]) <= half) & (Y >= cp[1]) & (Y <= gp[1])
                core = np.abs(X - cp[0]) <= half * 0.45 + (1 - v) * 0.05 * self.ppm
                glow = glow + inside * (1 - v) * 0.22 + core * inside * (1 - v) * 0.18
            add[y0:y1, x0:x1] += glow[..., None] * tint
        return np.clip(img + add, 0, 1.5)

    def reflections(self, img, steps=40, max_h=24.0, strength=0.75):
        env = self.env
        m = self.g_a & (self.g_refl > 0.01)
        if not m.any():
            return img
        ys, xs = np.nonzero(m)
        h0 = self.g_h[ys, xs]
        wob_x = np.sin(ys / self.H * 900.0 + self.time * 7.0) * (0.0006 + 0.0015 * env["rain"]) * self.W
        bx = np.clip(np.round(xs + wob_x).astype(np.int32), 0, self.W - 1)
        max_px = max_h * RISE * self.ppm
        hit = np.zeros(len(ys), bool)
        hit_row = np.zeros(len(ys), np.int32)
        hit_k = np.zeros(len(ys), np.float32)
        for i in range(1, steps + 1):
            k = i / steps
            dpx = max_px * k * k
            row = np.round(ys - dpx).astype(np.int32)
            ok = (row >= 0) & ~hit
            rc = np.clip(row, 0, self.H - 1)
            zr = h0 + dpx / (RISE * self.ppm)
            h_ok = ok & self.g_a[rc, bx] & (self.g_h[rc, bx] >= zr - 0.05)
            hit_row[h_ok] = rc[h_ok]
            hit_k[h_ok] = k
            hit |= h_ok
        sky = np.clip(np.array(env["amb_sky"]) * env["amb_intensity"] * env["exposure"] * 0.9 +
                      np.array(env["fog_color"]) * 0.3, 0, 1)
        fade = (1 - smoothstep(0.6, 1.0, hit_k)) * hit
        col = sky * (1 - fade[:, None]) + img[hit_row, bx] * fade[:, None]
        a = (self.g_refl[ys, xs] * strength)[:, None]
        out = img.copy()
        out[ys, xs] = img[ys, xs] * (1 - a) + col * 0.85 * a
        return out

    def rain(self, img):
        r = self.env.get("rain", 0.0)
        if r <= 0.01:
            return img
        pil = Image.new("L", (self.W, self.H), 0)
        dr = ImageDraw.Draw(pil)
        n = int(self.W * self.H / 2600 * r)
        xs = self.rng.uniform(0, self.W, n)
        ys = self.rng.uniform(0, self.H, n)
        ln = self.rng.uniform(20, 46, n) * self.scale * 2
        for x, y, l in zip(xs, ys, ln):
            dr.line([(x, y), (x + l * 0.1, y + l)], fill=int(self.rng.uniform(40, 95)), width=1)
        ns = int(n * 0.3)
        for x, y in zip(self.rng.uniform(0, self.W, ns), self.rng.uniform(0, self.H, ns)):
            w = self.rng.uniform(4, 11) * self.scale * 2
            dr.ellipse([x - w, y - w * 0.4, x + w, y + w * 0.4], outline=int(self.rng.uniform(30, 70)))
        streaks = np.asarray(pil.filter(ImageFilter.GaussianBlur(0.6)), np.float32)[..., None] / 255.0
        return np.clip(img + streaks * np.array([0.75, 0.8, 0.9]) * 1.4, 0, 1.5)

    def final(self, img):
        env = self.env
        img = np.clip(img, 0, 1)
        thr = env["bloom_threshold"]
        bright = np.clip(img - thr, 0, None) / max(1 - thr, 0.05)
        base = Image.fromarray((np.clip(bright, 0, 1) * 255).astype(np.uint8))
        bloom = np.zeros_like(img)
        wsum = 0.0
        for lvl in range(1, 7):
            rad = (2 ** lvl) * 0.6 * self.scale * 2
            w = 1.0 / lvl
            bloom += np.asarray(base.filter(ImageFilter.GaussianBlur(rad)), np.float32) / 255.0 * w
            wsum += w
        col = img + bloom / wsum * env["bloom"]
        lum = col @ np.array([0.2126, 0.7152, 0.0722])
        col = lum[..., None] + (col - lum[..., None]) * env["saturation"]
        col = (col - 0.5) * env["contrast"] + 0.5
        col = col * np.array(env["tint"]) + np.array(env["lift"]) * (1 - col)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        dist = np.sqrt(((xx / self.W) - 0.5) ** 2 + ((yy / self.H) - 0.5) ** 2) * 1.41421
        col *= (1 - env["vignette"] * smoothstep(0.35, 1.15, dist))[..., None]
        g = self.rng.uniform(-0.5, 0.5, (self.H, self.W)).astype(np.float32)
        col += (g * env["grain"] * (1.2 - lum))[..., None]
        return np.clip(col, 0, 1)


def load_presets():
    presets = json.load(open(os.path.join(ROOT, "game", "data", "lighting_presets.json")))
    presets.pop("_comment", None)
    return presets


def to_image(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("presets", nargs="*")
    ap.add_argument("--layout", default="m1_block")
    ap.add_argument("--scale", type=float, default=0.5)
    ap.add_argument("--power", type=float, default=1.0)
    ap.add_argument("--no-effects", action="store_true")
    ap.add_argument("--powercut-gif", action="store_true")
    ap.add_argument("--crop", type=str, default="", help="x0,y0,x1,y1 in output pixels")
    args = ap.parse_args()
    presets = load_presets()
    layout = json.load(open(os.path.join(ROOT, "game", "data", args.layout + ".json")))
    out_dir = os.path.join(ROOT, "docs", "renders")
    os.makedirs(out_dir, exist_ok=True)
    crop = tuple(int(v) for v in args.crop.split(",")) if args.crop else None

    if args.powercut_gif:
        env = presets["night_rain"]
        seq = [1, 1, 1, 0.25, 1, 1, 0.1, 0.8, 0.95, 0.05, 0.6, 0.4, 0.15, 0.3, 0.0, 0.0, 0.0, 0.0]
        frames = []
        for i, p in enumerate(seq):
            sc = Scene(layout, env, args.scale, power=p, time=i * 0.09, seed=i)
            im = to_image(sc.render())
            if crop:
                im = im.crop(crop)
            frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=255))
            print("frame", i, flush=True)
        path = os.path.join(out_dir, f"{args.layout}_powercut.gif")
        frames[0].save(path, save_all=True, append_images=frames[1:],
                       duration=[700] + [110] * (len(frames) - 2) + [1400], loop=0)
        print("wrote", os.path.relpath(path, ROOT))
        return

    names = args.presets or list(presets)
    for n in names:
        sc = Scene(layout, presets[n], args.scale, power=args.power)
        im = to_image(sc.render(effects=not args.no_effects))
        if crop:
            im = im.crop(crop)
        suffix = "" if args.power == 1.0 else f"_power{args.power:g}"
        suffix += "_raw" if args.no_effects else ""
        path = os.path.join(out_dir, f"{args.layout}_{n}{suffix}.jpg")
        im.convert("RGB").save(path, quality=90)
        print("wrote", os.path.relpath(path, ROOT), flush=True)


if __name__ == "__main__":
    main()
