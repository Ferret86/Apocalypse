"""Generator: street corner ground piece (sidewalks, curbs, road, markings).

Origin = the building lot centre used by brick_building (lot ground at z = 0,
road surface at z = -0.15). This is a test piece for M0; the real map will be
assembled from tiles by the map tools.
"""
import random

from iso import materials as M
from iso.mesh import box, cylinder, cone, bevel

DEFAULTS = {
    "x_min": -10.0, "x_max": 16.0, "y_min": -16.0, "y_max": 8.0,
    "curb_s": -8.5,          # south curb line (y)
    "curb_e": 9.5,           # east curb line (x)
    "tree_pits": [-11.0, -21.5],
    "drains": [2.5, -16.0, -29.0],
    "seed": 3,
}


def build(params):
    p = dict(DEFAULTS, **params)
    rnd = random.Random(p["seed"])
    xa, xb, ya, yb = p["x_min"], p["x_max"], p["y_min"], p["y_max"]
    cs, ce = p["curb_s"], p["curb_e"]
    road_z = -0.15
    walk = M.sidewalk()
    curb = M.stone("granite")
    asph = M.asphalt()
    white = M.road_paint()
    yellow = M.road_paint(color=(226, 176, 40))

    # road (one big slab under everything)
    box("road", (xa, ya, road_z - 0.3), (xb, yb, road_z), asph)
    # lot and sidewalks
    box("lot", (xa, cs + 3.5, -0.3), (ce - 3.5, yb, 0.0), M.stone("concrete"))
    box("walk_s", (xa, cs + 0.2, -0.3), (ce - 0.0, cs + 3.5, 0.0), walk)
    box("walk_e", (ce - 3.5, cs + 3.5, -0.3), (ce - 0.2, yb, 0.0), walk)
    c = box("curb_s", (xa, cs, -0.3), (ce, cs + 0.2, 0.0), curb)
    bevel(c, 0.02, 2)
    c = box("curb_e", (ce - 0.2, cs + 0.2, -0.3), (ce, yb, 0.0), curb)
    bevel(c, 0.02, 2)
    # gutter grime
    gut = M.paint(color=(38, 36, 34), rough=0.7, dirt=0.3)
    box("gutter_s", (xa, cs - 0.35, road_z), (ce, cs, road_z + 0.003), gut)
    box("gutter_e", (ce, cs - 0.35, road_z), (ce + 0.35, yb, road_z + 0.003), gut)

    # markings (US right-hand traffic, continental crosswalks: bars run WITH the traffic)
    mz = road_z + 0.004
    mid_s = (ya + cs) / 2
    mid_e = (ce + xb) / 2
    cw_s = (ce - 3.2, ce - 0.4)          # crosswalk band across the south road (x range)
    cw_e = (cs + 0.4, cs + 3.2)          # crosswalk band across the east road (y range)
    for off in (-0.08, 0.08):
        box("center_s", (xa, mid_s + off - 0.05, road_z), (cw_s[0] - 1.6, mid_s + off + 0.05, mz),
            yellow)
        box("center_e", (mid_e + off - 0.05, cw_e[1] + 1.6, road_z), (mid_e + off + 0.05, yb, mz),
            yellow)
    y = cs - 0.6
    while y - 0.45 > ya + 0.4:
        box("zebra", (cw_s[0], y - 0.45, road_z), (cw_s[1], y, mz), white)
        y -= 0.9
    x = ce + 0.6
    while x + 0.45 < xb - 0.4:
        box("zebra", (x, cw_e[0], road_z), (x + 0.45, cw_e[1], mz), white)
        x += 0.9
    # one stop line per approach lane
    box("stop_line_s", (cw_s[0] - 1.3, ya + 0.3, road_z), (cw_s[0] - 0.9, mid_s - 0.2, mz), white)
    box("stop_line_e", (ce + 0.3, cw_e[1] + 0.9, road_z), (mid_e - 0.2, cw_e[1] + 1.3, mz), white)

    # storm drain + manhole
    grate = M.iron_grate()
    for gx in p["drains"]:
        _drain(gx, cs, road_z, grate)
    cylinder("manhole", (-4.0, mid_s - 1.6, road_z + 0.003), 0.38, 0.012,
                  M.painted_metal(color=(46, 44, 42), rust=0.5), 28)

    # fire hydrant
    hx, hy = 5.2, cs + 0.55
    red = M.paint(color=(176, 34, 28), rough=0.4, dirt=0.6)
    cylinder("hyd_base", (hx, hy, 0.05), 0.14, 0.1, red, 16)
    cylinder("hyd_body", (hx, hy, 0.35), 0.1, 0.5, red, 16)
    cone("hyd_top", (hx, hy, 0.66), 0.12, 0.05, 0.14, red, 16)
    cylinder("hyd_nozzle", (hx, hy - 0.13, 0.45), 0.05, 0.12,
             M.paint(color=(214, 180, 50), rough=0.4, dirt=0.6), 12, rotation=(1.5708, 0, 0))
    cylinder("hyd_nozzle2", (hx + 0.13, hy, 0.42), 0.04, 0.1, red, 12, rotation=(0, 1.5708, 0))

    # tree pit with grate on the south sidewalk (tree itself is a separate asset)
    for tx in p["tree_pits"]:
        ty = cs + 1.1
        box("tree_pit", (tx - 0.75, ty - 0.75, -0.02), (tx + 0.75, ty + 0.75, 0.004),
            M.painted_metal(color=(30, 28, 26), rust=0.6))
        box("soil", (tx - 0.6, ty - 0.6, -0.02), (tx + 0.6, ty + 0.6, 0.006),
            M.paint(color=(52, 40, 30), rough=0.95, dirt=0.4))

    # litter: a few leaves/papers on road and sidewalk
    leaf = M.paint(color=(140, 96, 46), rough=0.8, dirt=0.4)
    paper = M.paint(color=(210, 206, 196), rough=0.8, dirt=0.6)
    for i in range(int(3 * (xb - xa))):
        x = rnd.uniform(xa + 0.5, xb - 0.5)
        y = rnd.uniform(ya + 0.5, cs + 3.4)
        z = road_z if y < cs or x > ce else 0.0
        s = rnd.uniform(0.05, 0.1)
        box("litter", (x, y, z), (x + s, y + s * rnd.uniform(0.6, 1.0), z + 0.006),
            paper if rnd.random() < 0.2 else leaf)

    return {
        "type": "ground",
        "generator": "street_corner",
        "params": p,
        "footprint_m": [xb - xa, yb - ya],
        "lights": [],
    }


def _drain(gx, cs, road_z, grate):
    box("drain_frame", (gx - 0.5, cs - 0.45, road_z - 0.02), (gx + 0.5, cs, road_z + 0.006), grate)
    for i in range(7):
        xx = gx - 0.42 + i * 0.13
        box("drain_bar", (xx, cs - 0.42, road_z + 0.006), (xx + 0.05, cs - 0.03, road_z + 0.012),
            M.painted_metal(color=(40, 36, 34), rust=0.7))
