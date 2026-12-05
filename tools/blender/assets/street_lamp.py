"""Generator: US 'cobra head' street light on a tapered galvanised pole.

Origin = centre of the pole base. 'facing' is the direction the arm reaches out
over the road: S (-Y) or E (+X).
"""
from mathutils import Vector

from iso import materials as M
from iso.mesh import box, cone, cylinder, tube_along, bevel

DEFAULTS = {"height": 8.0, "arm": 2.4, "facing": "S", "seed": 1}

DIRS = {"S": Vector((0, -1, 0)), "E": Vector((1, 0, 0)), "N": Vector((0, 1, 0)),
        "W": Vector((-1, 0, 0))}


def build(params):
    p = dict(DEFAULTS, **params)
    d = DIRS[p["facing"]]
    H, A = p["height"], p["arm"]
    steel = M.galvanized()
    concrete = M.stone("concrete")

    # base: concrete footing + cast base
    b = cylinder("footing", (0, 0, 0.05), 0.28, 0.1, concrete, 20)
    bevel(b, 0.01)
    cone("base", (0, 0, 0.35), 0.17, 0.12, 0.5, steel, 20)
    cone("pole", (0, 0, 0.6 + (H - 0.6) / 2), 0.11, 0.07, H - 0.6, steel, 20)
    # hand hole / access panel and an old sticker for detail
    box("hand_hole", (-0.05 + d.x * 0.0, -0.13, 0.75), (0.05, -0.11, 0.95),
        M.galvanized(), 0.005)
    # curved arm
    pts = [Vector((0, 0, H - 0.6)), Vector((0, 0, H)) + d * 0.25,
           Vector((0, 0, H + 0.25)) + d * 0.9, Vector((0, 0, H + 0.3)) + d * A]
    tube_along("arm", pts, 0.05, steel)
    # cobra head
    head_c = Vector((0, 0, H + 0.22)) + d * (A + 0.25)
    side = Vector((-d.y, d.x, 0))
    hw, hl = 0.26, 0.75

    def hbox(name, along0, along1, w, z0, z1, mat, bw=0.03):
        c0 = head_c + d * along0
        c1 = head_c + d * along1
        mn = Vector((min(c0.x, c1.x), min(c0.y, c1.y), head_c.z + z0))
        mx = Vector((max(c0.x, c1.x), max(c0.y, c1.y), head_c.z + z1))
        mn -= Vector((abs(side.x), abs(side.y), 0)) * w
        mx += Vector((abs(side.x), abs(side.y), 0)) * w
        return box(name, mn, mx, mat, bw)

    housing = M.paint(color=(150, 150, 146), rough=0.45, dirt=0.6)
    hbox("head_body", -hl / 2, hl / 2, hw, -0.08, 0.1, housing, 0.05)
    hbox("head_top", -hl / 2 + 0.08, hl / 2 - 0.12, hw - 0.05, 0.1, 0.17, housing, 0.04)
    lens = M.emissive(color=(255, 178, 92), strength=1.0, base=(235, 225, 205))
    hbox("lens", -hl / 2 + 0.06, hl / 2 - 0.06, hw - 0.04, -0.14, -0.08, lens, 0.03)
    light_pos = head_c + Vector((0, 0, -0.3))

    return {
        "type": "prop",
        "generator": "street_lamp",
        "params": p,
        "footprint_m": [0.6, 0.6],
        "lights": [{"name": "street_light", "pos": list(light_pos),
                    "color": [1.0, 0.62, 0.3], "energy": 8.0, "radius": 22.0,
                    "kind": "sodium", "cone": True}],
        "power_group": "grid",
    }
