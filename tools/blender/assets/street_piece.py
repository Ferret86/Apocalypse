"""Generator: tileable ground pieces for the street grid (M2 stress test, later the map).

Every piece covers one MODULE x MODULE square (15 m) centred on the origin. Pieces
are placed on a 15 m grid. A street is 15 m wide: 3.5 m sidewalk + 0.2 m curb on
both sides of a 7.6 m road. A city block is a multiple of 15 m.

kind:
  "ew"      street running east-west (sidewalks north and south)
  "ns"      street running north-south (sidewalks west and east)
  "cross"   intersection, crosswalks on all four arms, sidewalk corners
  "yard"    backyard: cracked concrete, dirt and weeds
  "gravel"  gravel lot
  "parking" asphalt parking lot with stall lines

Slabs extend OVERLAP beyond the square so neighbouring pieces overlap slightly and
no gap can open between them. Procedural textures use world coordinates; the
sidewalk slab pattern repeats every 1.5 m, so 15 m pieces line up seamlessly.
"""
import random

from iso import materials as M
from iso.mesh import box, cylinder, cone, bevel

MODULE = 15.0
HALF = MODULE / 2
ROAD_HALF = 3.8          # road surface |y| < 3.8 (7.6 m between curbs)
CURB = 0.2
ROAD_Z = -0.15
OVERLAP = 0.15

DEFAULTS = {"kind": "ew", "seed": 1, "hydrant": False, "tree_pit": False, "manhole": True,
            "drains": 1}


def build(params):
    p = dict(DEFAULTS, **params)
    rnd = random.Random(p["seed"])
    kind = p["kind"]
    if kind in ("ew", "ns"):
        _street(kind, p, rnd)
    elif kind == "cross":
        _cross(p, rnd)
    else:
        _lot(kind, p, rnd)
    return {
        "type": "ground",
        "generator": "street_piece",
        "params": p,
        "footprint_m": [MODULE, MODULE],
        "lights": [],
    }


# ----------------------------------------------------------------------------- helpers

def _xy(kind, a, b):
    """Map (along, across) to world (x, y). 'along' runs with the street."""
    return (a, b) if kind == "ew" else (b, -a)


def _rect(kind, a0, b0, a1, b1):
    x0, y0 = _xy(kind, a0, b0)
    x1, y1 = _xy(kind, a1, b1)
    return (min(x0, x1), min(y0, y1)), (max(x0, x1), max(y0, y1))


def _bx(name, kind, a0, b0, a1, b1, z0, z1, mat):
    mn, mx = _rect(kind, a0, b0, a1, b1)
    return box(name, (mn[0], mn[1], z0), (mx[0], mx[1], z1), mat)


def _drain(kind, a, side, grate):
    """Storm drain in the gutter. side = -1 (south/west curb) or +1."""
    b_out = side * ROAD_HALF
    b_in = b_out - side * 0.45
    _bx("drain_frame", kind, a - 0.5, b_in, a + 0.5, b_out, ROAD_Z - 0.02, ROAD_Z + 0.006, grate)
    bar = M.painted_metal(color=(40, 36, 34), rust=0.7)
    for i in range(7):
        aa = a - 0.42 + i * 0.13
        _bx("drain_bar", kind, aa, b_in + side * 0.03, aa + 0.05, b_out - side * 0.03,
            ROAD_Z + 0.006, ROAD_Z + 0.012, bar)


def _hydrant(x, y):
    red = M.paint(color=(176, 34, 28), rough=0.4, dirt=0.6)
    cylinder("hyd_base", (x, y, 0.05), 0.14, 0.1, red, 16)
    cylinder("hyd_body", (x, y, 0.35), 0.1, 0.5, red, 16)
    cone("hyd_top", (x, y, 0.66), 0.12, 0.05, 0.14, red, 16)
    cylinder("hyd_nozzle", (x + 0.13, y, 0.42), 0.04, 0.1, red, 12, rotation=(0, 1.5708, 0))


def _litter(rnd, count, zone):
    leaf = M.paint(color=(140, 96, 46), rough=0.8, dirt=0.4)
    paper = M.paint(color=(210, 206, 196), rough=0.8, dirt=0.6)
    for _ in range(count):
        x = rnd.uniform(-HALF + 0.3, HALF - 0.3)
        y = rnd.uniform(-HALF + 0.3, HALF - 0.3)
        z = zone(x, y)
        s = rnd.uniform(0.05, 0.1)
        box("litter", (x, y, z), (x + s, y + s * rnd.uniform(0.6, 1.0), z + 0.006),
            paper if rnd.random() < 0.2 else leaf)


# ----------------------------------------------------------------------------- street

def _street(kind, p, rnd):
    e = HALF + OVERLAP
    walk, curb, asph = M.sidewalk(), M.stone("granite"), M.asphalt()
    yellow = M.road_paint(color=(226, 176, 40))
    gut = M.paint(color=(38, 36, 34), rough=0.7, dirt=0.3)

    _bx("road", kind, -e, -ROAD_HALF - 0.1, e, ROAD_HALF + 0.1, ROAD_Z - 0.3, ROAD_Z, asph)
    for side in (-1, 1):
        b_curb = side * ROAD_HALF
        b_walk = side * (ROAD_HALF + CURB)
        b_edge = side * e
        _bx("walk", kind, -e, b_walk, e, b_edge, -0.3, 0.0, walk)
        c = _bx("curb", kind, -e, b_curb, e, b_walk, -0.3, 0.0, curb)
        bevel(c, 0.02, 2)
        _bx("gutter", kind, -e, b_curb - side * 0.35, e, b_curb, ROAD_Z, ROAD_Z + 0.003, gut)

    mz = ROAD_Z + 0.004
    for off in (-0.08, 0.08):
        _bx("center", kind, -e, off - 0.05, e, off + 0.05, ROAD_Z, mz, yellow)
    # sealed joint where this piece meets the next: reads as road repair, hides seams
    seal = M.paint(color=(26, 26, 28), rough=0.5, dirt=0.2)
    _bx("seal", kind, -HALF - 0.04, -ROAD_HALF, -HALF + 0.04, ROAD_HALF, ROAD_Z, ROAD_Z + 0.002,
        seal)

    grate = M.iron_grate()
    for i in range(p["drains"]):
        _drain(kind, rnd.uniform(-5.5, 5.5), rnd.choice((-1, 1)), grate)
    if p["manhole"]:
        mx, my = _xy(kind, rnd.uniform(-5.0, 5.0), rnd.choice((-1.9, 1.9)))
        cylinder("manhole", (mx, my, ROAD_Z + 0.003), 0.38, 0.012,
                 M.painted_metal(color=(46, 44, 42), rust=0.5), 28)
    if p["hydrant"]:
        hx, hy = _xy(kind, rnd.uniform(-5.0, 5.0), -(ROAD_HALF + CURB + 0.45))
        _hydrant(hx, hy)
    if p["tree_pit"]:
        a = rnd.uniform(-4.0, 4.0)
        b = ROAD_HALF + CURB + 1.0
        for side in (-1, 1):
            tx, ty = _xy(kind, a + side * 3.0, side * b)
            box("tree_pit", (tx - 0.75, ty - 0.75, -0.02), (tx + 0.75, ty + 0.75, 0.004),
                M.painted_metal(color=(30, 28, 26), rust=0.6))
            box("soil", (tx - 0.6, ty - 0.6, -0.02), (tx + 0.6, ty + 0.6, 0.006),
                M.paint(color=(52, 40, 30), rough=0.95, dirt=0.4))

    def zone(x, y):
        across = y if kind == "ew" else x
        return ROAD_Z if abs(across) < ROAD_HALF else 0.0
    _litter(rnd, 40, zone)


# ----------------------------------------------------------------------------- crossing

def _cross(p, rnd):
    e = HALF + OVERLAP
    walk, curb, asph = M.sidewalk(), M.stone("granite"), M.asphalt()
    white = M.road_paint()
    gut = M.paint(color=(38, 36, 34), rough=0.7, dirt=0.3)
    r, w = ROAD_HALF, ROAD_HALF + CURB

    box("road", (-e, -e, ROAD_Z - 0.3), (e, e, ROAD_Z), asph)
    for sx in (-1, 1):
        for sy in (-1, 1):
            # sidewalk corner square with its two curbs and gutters
            x0, x1 = sorted((sx * w, sx * e))
            y0, y1 = sorted((sy * w, sy * e))
            box("walk", (x0, y0, -0.3), (x1, y1, 0.0), walk)
            cx0, cx1 = sorted((sx * r, sx * e))
            cy0, cy1 = sorted((sy * r, sy * e))
            # two curb strips that meet at the corner without overlapping
            c = box("curb_a", (min(sx * r, sx * w), cy0, -0.3), (max(sx * r, sx * w), cy1, 0.0), curb)
            bevel(c, 0.02, 2)
            c = box("curb_b", (x0, min(sy * r, sy * w), -0.3), (x1, max(sy * r, sy * w), 0.0), curb)
            bevel(c, 0.02, 2)
            gx0, gx1 = sorted((sx * (r - 0.35), sx * r))
            box("gutter", (gx0, cy0, ROAD_Z), (gx1, cy1, ROAD_Z + 0.003), gut)
            gy0, gy1 = sorted((sy * (r - 0.35), sy * r))
            box("gutter", (cx0 if sx > 0 else cx0, gy0, ROAD_Z), (cx1, gy1, ROAD_Z + 0.003), gut)

    # continental crosswalks on the four arms; bars run with the traffic
    mz = ROAD_Z + 0.004
    band = (r + 0.4, HALF - 0.4)
    for side in (-1, 1):
        b0, b1 = sorted((side * band[0], side * band[1]))
        x = -r + 0.4
        while x + 0.45 < r - 0.3:
            box("zebra_ns", (x, b0, ROAD_Z), (x + 0.45, b1, mz), white)     # north/south arm
            box("zebra_ew", (b0, x, ROAD_Z), (b1, x + 0.45, mz), white)     # east/west arm
            x += 0.9

    grate = M.iron_grate()
    for sx in (-1, 1):
        gx = sx * (r - 0.25)
        box("drain_frame", (gx - 0.22, -r + 0.6, ROAD_Z - 0.02), (gx + 0.22, -r + 1.6, ROAD_Z + 0.006),
            grate)
    if p["hydrant"]:
        _hydrant(w + 0.5, -w - 0.5)

    def zone(x, y):
        return 0.0 if abs(x) > w and abs(y) > w else ROAD_Z
    _litter(rnd, 30, zone)


# ----------------------------------------------------------------------------- lots

def _lot(kind, p, rnd):
    e = HALF + OVERLAP
    if kind == "parking":
        box("lot", (-e, -e, -0.3), (e, e, 0.0), M.asphalt())
        line = M.road_paint()
        x = -HALF + 1.0
        while x < HALF - 0.5:
            box("stall", (x, -HALF + 1.0, 0.0), (x + 0.12, -HALF + 6.0, 0.004), line)
            box("stall", (x, HALF - 6.0, 0.0), (x + 0.12, HALF - 1.0, 0.004), line)
            x += 2.6
        for i in range(3):
            # wheel stops
            sx = -HALF + 2.3 + rnd.randrange(5) * 2.6
            box("stop", (sx - 0.6, -HALF + 1.3, 0.0), (sx + 0.6, -HALF + 1.5, 0.12),
                M.stone("concrete"))
        return
    if kind == "gravel":
        box("lot", (-e, -e, -0.3), (e, e, 0.0), M.stone("dark"))
        stones = M.stone("granite")
        for _ in range(260):
            x, y = rnd.uniform(-HALF, HALF), rnd.uniform(-HALF, HALF)
            s = rnd.uniform(0.04, 0.09)
            box("pebble", (x, y, 0.0), (x + s, y + s, s * 0.5), stones)
    else:
        box("lot", (-e, -e, -0.3), (e, e, 0.0), M.stone("concrete"))
        # expansion joints every 3 m
        joint = M.paint(color=(70, 68, 64), rough=0.8, dirt=0.3)
        for i in range(-2, 3):
            box("joint", (i * 3.0 - 0.02, -HALF, 0.0), (i * 3.0 + 0.02, HALF, 0.002), joint)
            box("joint", (-HALF, i * 3.0 - 0.02, 0.0), (HALF, i * 3.0 + 0.02, 0.002), joint)
    # weeds and dirt patches
    dirt = M.paint(color=(74, 60, 44), rough=0.95, dirt=0.5)
    weed = M.paint(color=(72, 92, 44), rough=0.9, dirt=0.5)
    for _ in range(12):
        x, y = rnd.uniform(-HALF + 1, HALF - 1), rnd.uniform(-HALF + 1, HALF - 1)
        s = rnd.uniform(0.6, 1.8)
        box("dirt", (x, y, 0.0), (x + s, y + s * rnd.uniform(0.5, 1.0), 0.004), dirt)
        for _ in range(6):
            wx, wy = x + rnd.uniform(0, s), y + rnd.uniform(0, s * 0.7)
            ws = rnd.uniform(0.08, 0.2)
            cone("weed", (wx, wy, ws * 0.5), ws * 0.6, 0.0, ws, weed, 5)
    _litter(rnd, 25, lambda x, y: 0.0)
