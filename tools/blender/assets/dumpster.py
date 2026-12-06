"""Generator: alley dumpster with trash bags and loose junk.

Origin = centre of the dumpster footprint on the ground. The long side runs along X.
"""
import random

import bmesh
import bpy
from mathutils import Vector, noise

from iso import materials as M
from iso.mesh import box, cylinder

DEFAULTS = {"color": (46, 84, 58), "bags": 5, "lid_open": 0.0, "seed": 4}


def build(params):
    p = dict(DEFAULTS, **params)
    rnd = random.Random(p["seed"])
    body_mat = M.painted_metal(color=tuple(p["color"]), rust=0.55, rough=0.6)
    dark = M.painted_metal(color=(24, 24, 24), rust=0.3, rough=0.5)
    L, W, H = 1.85, 1.15, 1.2

    # body: slightly tapered front via a rotated front plate
    box("dumpster_body", (-L / 2, -W / 2 + 0.12, 0.15), (L / 2, W / 2, H), body_mat, 0.02)
    f = box("dumpster_slope", (-L / 2, -W / 2, 0.15), (L / 2, -W / 2 + 0.14, H - 0.05), body_mat, 0.02)
    f.rotation_euler = (0.12, 0, 0)
    # reinforcement ribs and fork pockets
    for x in (-L / 2 + 0.25, 0.0, L / 2 - 0.25):
        box("rib", (x - 0.04, -W / 2 - 0.02, 0.2), (x + 0.04, -W / 2 + 0.1, H - 0.08), body_mat, 0.01)
    for y in (-0.25, 0.25):
        box("fork_pocket", (-L / 2 - 0.08, y - 0.12, 0.45), (-L / 2, y + 0.12, 0.62), dark, 0.01)
        box("fork_pocket", (L / 2, y - 0.12, 0.45), (L / 2 + 0.08, y + 0.12, 0.62), dark, 0.01)
    box("top_rim", (-L / 2 - 0.03, -W / 2 - 0.03, H - 0.06), (L / 2 + 0.03, W / 2 + 0.03, H),
        body_mat, 0.01)
    # plastic lids (one slightly open)
    lid = M.paint(color=(22, 24, 24), rough=0.35, dirt=0.4)
    l1 = box("lid_l", (-L / 2, -W / 2 - 0.02, H), (0, W / 2 + 0.02, H + 0.05), lid, 0.02)
    l2 = box("lid_r", (0.01, -W / 2 - 0.02, H), (L / 2, W / 2 + 0.02, H + 0.05), lid, 0.02)
    l2.rotation_euler = (-0.25 - p["lid_open"], 0, 0)
    l2.location = (0, 0.0, 0.08)
    # casters
    for x in (-L / 2 + 0.15, L / 2 - 0.15):
        for y in (-W / 2 + 0.25, W / 2 - 0.15):
            cylinder("caster", (x, y, 0.07), 0.07, 0.05, dark, 12, rotation=(0, 1.5708, 0))
    # stencil-like painted band
    box("label", (-0.45, -W / 2 - 0.004, 0.62), (0.45, -W / 2 + 0.01, 0.8),
        M.paint(color=(208, 204, 190), rough=0.6, dirt=0.9))

    # trash bags around the dumpster
    bag_mat = M.NodeBuilder("trash_bag")
    n = bag_mat.noise(bag_mat.position(), 14.0, 4)
    bag = bag_mat.finish(M.srgb(14, 14, 16), 0.28, bag_mat.bump(n, 0.5, 0.01))
    spots = [(L / 2 + 0.45, -0.2), (L / 2 + 0.6, 0.45), (-L / 2 - 0.5, -0.1), (L / 2 + 0.35, -0.75),
             (-L / 2 - 0.35, 0.55), (0.3, -W / 2 - 0.55)]
    for i in range(min(p["bags"], len(spots))):
        x, y = spots[i]
        _bag(f"bag{i}", Vector((x, y, 0)), rnd.uniform(0.28, 0.4), bag, rnd)
    # flattened cardboard box leaning against the bin
    card = M.paint(color=(150, 112, 70), rough=0.85, dirt=0.7)
    c = box("cardboard", (-0.6, W / 2 + 0.02, 0.0), (0.3, W / 2 + 0.06, 0.8), card, 0.005)
    c.rotation_euler = (-0.25, 0, 0)
    c.location = (0, 0.12, 0.02)

    return {"type": "prop", "generator": "dumpster", "params": p, "footprint_m": [L, W],
            "lights": []}


def _bag(name, base, r, mat, rnd):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    seed = rnd.random() * 100
    for v in bm.verts:
        d = noise.noise(v.co * 4.0 + Vector((seed, 0, 0)))
        v.co *= 1.0 + 0.18 * d
        v.co.z *= 0.75
        if v.co.z < -r * 0.45:
            v.co.z = -r * 0.45
    # knot on top
    top = max(bm.verts, key=lambda v: v.co.z)
    top.co.z += r * 0.35
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    me.materials.append(mat)
    obj.location = base + Vector((0, 0, r * 0.45))
    obj.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
    bpy.context.scene.collection.objects.link(obj)
    return obj
