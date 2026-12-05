"""Small geometry helpers. Everything is built from code: no downloaded models."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def _link(obj, collection=None):
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def _new_obj(name, bm, material=None, collection=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    if material is not None:
        me.materials.append(material)
    return _link(obj, collection)


def bevel(obj, width=0.012, segments=2, angle_deg=40):
    """Small bevels catch light on edges, the cheapest way to make shapes read as real."""
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_deg)
    mod.harden_normals = False
    return obj


def box(name, mn, mx, material=None, bevel_width=0.0, collection=None):
    """Axis aligned box from min corner to max corner (world space)."""
    mn, mx = Vector(mn), Vector(mx)
    size = mx - mn
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.translate(bm, vec=(mn + mx) / 2, verts=bm.verts)
    obj = _new_obj(name, bm, material, collection)
    if bevel_width > 0:
        bevel(obj, bevel_width)
    return obj


def box_between(name, a, b, thickness, material=None, up=(0, 0, 1)):
    """A square bar from point a to point b (for stringers, rails, diagonal braces)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    length = d.length
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(thickness[0], thickness[1], length), verts=bm.verts)
    obj = _new_obj(name, bm, material)
    rot = d.normalized().to_track_quat("Z", "Y")
    obj.matrix_world = Matrix.Translation((a + b) / 2) @ rot.to_matrix().to_4x4()
    return obj


def cylinder(name, center, radius, depth, material=None, segments=24, cap_fill="NGON",
             rotation=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)
    obj = _new_obj(name, bm, material)
    obj.location = center
    obj.rotation_euler = rotation
    return obj


def cone(name, center, r1, r2, depth, material=None, segments=24):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=r1, radius2=r2, depth=depth)
    obj = _new_obj(name, bm, material)
    obj.location = center
    return obj


def plane(name, mn, mx, z, material=None):
    bm = bmesh.new()
    v = [bm.verts.new((mn[0], mn[1], z)), bm.verts.new((mx[0], mn[1], z)),
         bm.verts.new((mx[0], mx[1], z)), bm.verts.new((mn[0], mx[1], z))]
    bm.faces.new(v)
    return _new_obj(name, bm, material)


def tube_along(name, points, radius, material=None, resolution=6):
    """Round pipe following a poly line / smooth curve (lamp arms, drain pipes)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = resolution
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (co[0], co[1], co[2], 1.0)
    sp.use_endpoint_u = True
    sp.order_u = min(3, len(points))
    obj = bpy.data.objects.new(name, cu)
    if material is not None:
        cu.materials.append(material)
    return _link(obj)


def boolean_cut(target, cutters, name="cut"):
    """Subtract all cutter objects from target (exact solver) and delete the cutters."""
    if not cutters:
        return target
    bpy.ops.object.select_all(action="DESELECT")
    for c in cutters:
        c.select_set(True)
    bpy.context.view_layer.objects.active = cutters[0]
    if len(cutters) > 1:
        bpy.ops.object.join()
    cutter = bpy.context.view_layer.objects.active
    mod = target.modifiers.new(name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return target


def join(objects, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    return obj
