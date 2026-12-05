"""Generator: American brick walk-up with fire escape (Old Town / Warehouse District).

Footprint is centred on the origin. Visible facades: south (-Y, street side,
fire escape, entrance) and east (+X).
"""
import math
import random

from iso import materials as M
from iso.mesh import box, box_between, cylinder, cone, boolean_cut, bevel, tube_along

DEFAULTS = {
    "width": 12.0,          # along X (south facade)
    "depth": 10.0,          # along Y (east facade)
    "floors": 5,
    "floor_height": 3.2,
    "bays_south": 4,
    "bays_east": 3,
    "brick": "red",
    "trim": "limestone",
    "frame_color": (226, 222, 210),
    "door_color": (44, 62, 52),
    "fire_escape": True,
    "water_tank": True,
    "seed": 1,
}


def build(params):
    p = dict(DEFAULTS, **params)
    rnd = random.Random(p["seed"])
    W, D, N, FH = p["width"], p["depth"], p["floors"], p["floor_height"]
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    H = N * FH
    brick = M.brick(p["brick"])
    trim = M.stone(p["trim"])
    base_stone = M.stone("dark")
    frame_mat = M.paint(color=tuple(p["frame_color"]), rough=0.45)
    iron = M.painted_metal(color=(26, 27, 29), rust=0.45)
    lights = []

    # ---------------------------------------------------------------- body
    body = box("body", (x0, y0, 0), (x1, y1, H), brick)
    cutters = []
    windows = []           # (face, centre along face, z_bottom, w, h)
    win_w, win_h, sill_h = 1.05, 1.75, 0.85
    recess = 0.16

    def face_positions(face, bays, length):
        step = length / bays
        start = (x0 if face == "S" else y0) + step / 2
        return [start + i * step for i in range(bays)]

    door_bay = rnd.randrange(p["bays_south"])
    for floor in range(N):
        zb = floor * FH + sill_h + (0.25 if floor == 0 else 0.0)
        for face, bays, length in (("S", p["bays_south"], W), ("E", p["bays_east"], D)):
            for i, c in enumerate(face_positions(face, bays, length)):
                if floor == 0 and face == "S" and i == door_bay:
                    continue
                h = win_h - (0.35 if floor == 0 else 0.0)
                windows.append((face, c, zb, win_w, h))

    def cutter(face, c, zb, w, h, depth):
        if face == "S":
            return box("cut", (c - w / 2, y0 - 0.5, zb), (c + w / 2, y0 + depth, zb + h))
        return box("cut", (x1 - depth, c - w / 2, zb), (x1 + 0.5, c + w / 2, zb + h))

    for (face, c, zb, w, h) in windows:
        cutters.append(cutter(face, c, zb, w, h, recess))
    # entrance
    dc = face_positions("S", p["bays_south"], W)[door_bay]
    door_w, door_h = 1.3, 2.6
    cutters.append(box("cut", (dc - door_w / 2, y0 - 0.5, 0.45), (dc + door_w / 2, y0 + 0.45,
                                                                  0.45 + door_h)))
    boolean_cut(body, cutters)
    bevel(body, 0.01, 1, 60)

    # ---------------------------------------------------------------- windows
    win_id = 0
    frame_t = 0.07
    for (face, c, zb, w, h) in windows:
        win_id += 1
        glass = M.window_glass(win_id, p["seed"])

        def fbox(name, a0, a1, z0, z1, d0, d1, mat):
            # a = along facade, d = outward offset from facade plane (negative = inside)
            if face == "S":
                return box(name, (a0, y0 - d1, z0), (a1, y0 - d0, z1), mat)
            return box(name, (x1 + d0, a0, z0), (x1 + d1, a1, z1), mat)

        inner = -recess + 0.04
        g = fbox("glass", c - w / 2, c + w / 2, zb, zb + h, inner - 0.01, inner, glass)
        g.pass_index = win_id
        # frame + double hung sashes
        fbox("frame", c - w / 2, c - w / 2 + frame_t, zb, zb + h, inner, inner + 0.05, frame_mat)
        fbox("frame", c + w / 2 - frame_t, c + w / 2, zb, zb + h, inner, inner + 0.05, frame_mat)
        fbox("frame", c - w / 2, c + w / 2, zb, zb + frame_t, inner, inner + 0.05, frame_mat)
        fbox("frame", c - w / 2, c + w / 2, zb + h - frame_t, zb + h, inner, inner + 0.05,
             frame_mat)
        fbox("rail", c - w / 2, c + w / 2, zb + h / 2 - 0.035, zb + h / 2 + 0.035, inner,
             inner + 0.07, frame_mat)
        fbox("mullion", c - 0.02, c + 0.02, zb, zb + h, inner, inner + 0.03, frame_mat)
        # stone sill and lintel
        s = fbox("sill", c - w / 2 - 0.1, c + w / 2 + 0.1, zb - 0.09, zb, -0.02, 0.07, trim)
        bevel(s, 0.01)
        li = fbox("lintel", c - w / 2 - 0.12, c + w / 2 + 0.12, zb + h, zb + h + 0.24, -0.01,
                  0.025, trim)
        bevel(li, 0.008)
        # occasional AC unit in a lower sash
        if face == "S" and zb > FH and rnd.random() < 0.22:
            ac = fbox("ac", c - 0.33, c + 0.33, zb + 0.02, zb + 0.45, -0.25, 0.32,
                      M.paint(color=(196, 194, 186), rough=0.5, dirt=0.8))
            bevel(ac, 0.02)
            fbox("ac_grille", c - 0.28, c + 0.28, zb + 0.06, zb + 0.4, 0.32, 0.33, iron)

    # ---------------------------------------------------------------- base, bands, cornice
    plinth = 0.55
    box("plinth_s", (x0 - 0.05, y0 - 0.05, 0), (x1 + 0.05, y0 + 0.2, plinth), base_stone, 0.01)
    box("plinth_e", (x1 - 0.2, y0 - 0.05, 0), (x1 + 0.05, y1, plinth), base_stone, 0.01)
    box("band_s", (x0 - 0.04, y0 - 0.06, FH - 0.12), (x1 + 0.04, y0 + 0.1, FH + 0.06), trim, 0.01)
    box("band_e", (x1 - 0.1, y0 - 0.06, FH - 0.12), (x1 + 0.06, y1, FH + 0.06), trim, 0.01)

    def ring(name, z0, z1, out, mat, bw=0.01):
        box(name + "_s", (x0 - out, y0 - out, z0), (x1 + out, y0 + 0.3, z1), mat, bw)
        box(name + "_e", (x1 - 0.3, y0 - out, z0), (x1 + out, y1 + out, z1), mat, bw)
        box(name + "_n", (x0 - out, y1 - 0.3, z0), (x1 + out, y1 + out, z1), mat, bw)
        box(name + "_w", (x0 - out, y0 - out, z0), (x0 + 0.3, y1 + out, z1), mat, bw)

    ring("frieze", H - 0.5, H - 0.25, 0.06, trim)
    ring("cornice1", H - 0.25, H - 0.1, 0.16, trim)
    ring("cornice2", H - 0.1, H + 0.05, 0.3, trim)
    # dentils under the cornice on visible faces
    for i in range(int(W / 0.3)):
        x = x0 + 0.15 + i * 0.3
        box("dentil", (x - 0.06, y0 - 0.12, H - 0.25 - 0.12), (x + 0.06, y0, H - 0.25), trim)
    for i in range(int(D / 0.3)):
        y = y0 + 0.15 + i * 0.3
        box("dentil", (x1, y - 0.06, H - 0.37), (x1 + 0.12, y + 0.06, H - 0.25), trim)
    # parapet
    ph = 0.85
    ring("parapet", H + 0.05, H + ph, 0.0, brick, 0.0)
    ring("coping", H + ph, H + ph + 0.08, 0.05, trim)
    box("roof", (x0 + 0.3, y0 + 0.3, H - 0.2), (x1 - 0.3, y1 - 0.3, H + 0.12), M.roof_tar())

    # ---------------------------------------------------------------- entrance
    door_mat = M.paint(color=tuple(p["door_color"]), rough=0.4, dirt=0.5)
    box("door", (dc - door_w / 2, y0 + 0.3, 0.45), (dc + door_w / 2, y0 + 0.36, 0.45 + door_h - 0.6),
        door_mat, 0.01)
    tg = box("transom", (dc - door_w / 2, y0 + 0.33, 0.45 + door_h - 0.55),
             (dc + door_w / 2, y0 + 0.34, 0.45 + door_h - 0.05), M.window_glass(250, p["seed"]))
    tg.pass_index = 250
    for i in range(3):        # stoop
        s = box(f"step{i}", (dc - 1.1 + i * 0.0, y0 - 0.95 + i * 0.32, 0),
                (dc + 1.1, y0 + 0.3, 0.15 * (i + 1)), M.stone("concrete"))
        bevel(s, 0.01)
    box("door_frame_l", (dc - door_w / 2 - 0.18, y0 - 0.05, 0.45), (dc - door_w / 2, y0 + 0.05,
                                                                    0.45 + door_h + 0.1), trim)
    box("door_frame_r", (dc + door_w / 2, y0 - 0.05, 0.45), (dc + door_w / 2 + 0.18, y0 + 0.05,
                                                            0.45 + door_h + 0.1), trim)
    box("door_head", (dc - door_w / 2 - 0.3, y0 - 0.12, 0.45 + door_h + 0.1),
        (dc + door_w / 2 + 0.3, y0 + 0.05, 0.45 + door_h + 0.35), trim, 0.01)
    # door lamp
    lamp_z = 0.45 + door_h + 0.05
    lx = dc + door_w / 2 + 0.45
    box("door_lamp_plate", (lx - 0.08, y0 - 0.03, lamp_z), (lx + 0.08, y0, lamp_z + 0.25), iron)
    box("door_lamp", (lx - 0.09, y0 - 0.25, lamp_z - 0.05), (lx + 0.09, y0 - 0.07, lamp_z + 0.18),
        M.emissive(color=(255, 190, 110), base=(240, 220, 180)), 0.02)
    lights.append({"name": "door_lamp", "pos": [lx, y0 - 0.16, lamp_z + 0.05],
                   "color": [1.0, 0.72, 0.42], "energy": 1.2, "radius": 6.0})

    # ---------------------------------------------------------------- drain pipe
    pipe = M.painted_metal(color=(60, 62, 60), rust=0.5)
    px, py = x1 + 0.1, y0 + 0.35
    cylinder("downpipe", (px, py, H / 2), 0.055, H, pipe, 12)
    box("gutter_hook", (px - 0.1, py - 0.03, H - 0.05), (px + 0.03, py + 0.03, H + 0.05), pipe)
    for k in range(1, N):
        box("pipe_clamp", (px - 0.1, py - 0.02, k * FH), (px, py + 0.02, k * FH + 0.04), pipe)

    # ---------------------------------------------------------------- fire escape
    if p["fire_escape"] and p["bays_south"] >= 3:
        cands = face_positions("S", p["bays_south"], W)
        fe_i = 1 if door_bay != 1 else 2
        fa, fb = cands[fe_i] - 1.35, cands[min(fe_i + 1, len(cands) - 1)] + 1.35
        if fb - fa > 5.4:
            fb = fa + 5.4
        depth = 1.15
        for floor in range(1, N):
            z = floor * FH + 0.1
            _platform(fa, fb, y0 - depth, y0, z, iron, rnd)
            if floor < N - 1:
                # stairs from this platform up to the next, alternating direction
                if floor % 2:
                    a, b = (fa + 0.45, z), (fb - 0.6, z + FH)
                else:
                    a, b = (fb - 0.45, z), (fa + 0.6, z + FH)
                _stairs(a, b, y0 - depth + 0.08, y0 - depth + 0.68, iron)
        # drop ladder from the first platform
        lxa = fb - 0.6
        zt = FH + 0.1
        for side in (0.0, 0.42):
            box("ladder_rail", (lxa + side, y0 - depth + 0.05, 1.2), (lxa + side + 0.035,
                y0 - depth + 0.085, zt + 1.0), iron)
        z = 1.35
        while z < zt + 0.9:
            box("ladder_rung", (lxa, y0 - depth + 0.055, z), (lxa + 0.455, y0 - depth + 0.08,
                z + 0.025), iron)
            z += 0.3
        # wall brackets (diagonal struts)
        for floor in range(1, N):
            z = floor * FH + 0.1
            for xa in (fa + 0.2, fb - 0.2):
                box_between("strut", (xa, y0, z - 0.9), (xa, y0 - depth + 0.1, z - 0.02),
                            (0.04, 0.04), iron)

    # ---------------------------------------------------------------- roof clutter
    if p["water_tank"]:
        _water_tank(x0 + 2.6, y1 - 2.6, H + 0.12, iron, rnd)
    hatch = box("roof_hatch", (x1 - 3.0, y0 + 1.2, H + 0.12), (x1 - 2.0, y0 + 2.2, H + 0.7),
                M.painted_metal(color=(90, 92, 90), rust=0.6), 0.02)
    for i in range(3):
        cx, cy = x0 + 1.5 + rnd.uniform(0, W - 3), y0 + 1.5 + rnd.uniform(0, D - 4)
        cylinder("vent", (cx, cy, H + 0.12 + 0.35), 0.09, 0.7, M.galvanized(), 10)
        cone("vent_cap", (cx, cy, H + 0.12 + 0.76), 0.16, 0.02, 0.12, M.galvanized(), 10)
    box("chimney", (x0 + 0.6, y0 + 0.6, H), (x0 + 1.4, y0 + 1.6, H + 2.2), brick, 0.01)
    box("chimney_cap", (x0 + 0.5, y0 + 0.5, H + 2.2), (x0 + 1.5, y0 + 1.7, H + 2.32), trim, 0.01)

    return {
        "type": "building",
        "generator": "brick_building",
        "params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in p.items()},
        "footprint_m": [W, D],
        "lights": lights,
        "power_group": "grid",
    }


def _platform(fa, fb, ya, yb, z, mat, rnd):
    # grating: slats along X
    box("pf_frame", (fa, ya, z - 0.07), (fb, ya + 0.05, z), mat)
    box("pf_frame", (fa, yb - 0.05, z - 0.07), (fb, yb, z), mat)
    box("pf_frame", (fa, ya, z - 0.07), (fa + 0.05, yb, z), mat)
    box("pf_frame", (fb - 0.05, ya, z - 0.07), (fb, yb, z), mat)
    y = ya + 0.08
    while y < yb - 0.06:
        box("pf_slat", (fa + 0.05, y, z - 0.035), (fb - 0.05, y + 0.03, z), mat)
        y += 0.075
    # railing on the open sides
    top = z + 1.0
    box("rail_top", (fa, ya, top - 0.04), (fb, ya + 0.045, top), mat)
    box("rail_top", (fa, ya, top - 0.04), (fa + 0.045, yb, top), mat)
    box("rail_top", (fb - 0.045, ya, top - 0.04), (fb, yb, top), mat)
    box("rail_mid", (fa, ya, z + 0.12), (fb, ya + 0.035, z + 0.16), mat)
    x = fa
    while x <= fb + 1e-6:
        box("baluster", (x, ya + 0.005, z), (x + 0.02, ya + 0.025, top), mat)
        x += 0.13
    y = ya
    while y <= yb:
        box("baluster", (fa + 0.005, y, z), (fa + 0.025, y + 0.02, top), mat)
        box("baluster", (fb - 0.025, y, z), (fb - 0.005, y + 0.02, top), mat)
        y += 0.13


def _stairs(a, b, ya, yb, mat):
    (xa, za), (xb, zb) = a, b
    for y in (ya, yb - 0.04):
        box_between("stringer", (xa, y + 0.02, za), (xb, y + 0.02, zb), (0.04, 0.16), mat)
    steps = int(abs(zb - za) / 0.22)
    for i in range(1, steps):
        t = i / steps
        x = xa + (xb - xa) * t
        z = za + (zb - za) * t
        box("step", (x - 0.13, ya + 0.04, z - 0.03), (x + 0.13, yb - 0.04, z), mat)
    # hand rail
    box_between("handrail", (xa, ya, za + 0.9), (xb, ya, zb + 0.9), (0.035, 0.035), mat)


def _water_tank(cx, cy, z0, iron, rnd):
    legs_h = 2.4
    r = 1.55
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        box("tank_leg", (cx + dx * r * 0.62 - 0.07, cy + dy * r * 0.62 - 0.07, z0),
            (cx + dx * r * 0.62 + 0.07, cy + dy * r * 0.62 + 0.07, z0 + legs_h), iron)
    box_between("tank_brace", (cx - r * 0.62, cy - r * 0.62, z0 + 0.2),
                (cx + r * 0.62, cy - r * 0.62, z0 + legs_h - 0.2), (0.04, 0.04), iron)
    box_between("tank_brace", (cx + r * 0.62, cy - r * 0.62, z0 + 0.2),
                (cx + r * 0.62, cy + r * 0.62, z0 + legs_h - 0.2), (0.04, 0.04), iron)
    box("tank_deck", (cx - r - 0.1, cy - r - 0.1, z0 + legs_h), (cx + r + 0.1, cy + r + 0.1,
                                                                z0 + legs_h + 0.12), iron)
    th = 3.0
    wood = M.wood(color=(110, 82, 58), weathered=0.6, axis="Z")
    cylinder("tank", (cx, cy, z0 + legs_h + 0.12 + th / 2), r, th, wood, 40)
    for k in range(5):     # steel hoops
        zz = z0 + legs_h + 0.35 + k * (th - 0.4) / 4
        cylinder("hoop", (cx, cy, zz), r + 0.025, 0.05, iron, 40)
    cone("tank_roof", (cx, cy, z0 + legs_h + 0.12 + th + 0.45), r + 0.12, 0.05, 0.9,
         M.wood(color=(84, 66, 50), weathered=0.7, axis="Z"), 40)
