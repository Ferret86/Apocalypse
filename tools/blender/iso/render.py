"""Scene setup, isometric framing and multi-channel rendering of one asset.

Output per asset (folder <out>/<asset_name>/):
    albedo.png    RGBA  base colour with baked ambient occlusion, no direct light
    normal.png    RGB   camera-space normal (x right, y up, z towards camera)
    height.png    RG    height above ground, 16 bit split: R = high byte, G = low byte
    material.png  RGBA  R roughness, G wetness/puddle mask, B window id, A sun visibility
    emissive.png  RGB   interior light of windows, lamp lenses, signs
    shadow.png    RGBA  ground shadow cast by the asset (black, alpha = shadow)
    meta.json           anchor pixels, sizes, light points, footprint
"""
import glob
import json
import math
import os
import shutil
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import config as C
from . import materials


# -----------------------------------------------------------------------------
# Scene
# -----------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials.reset_cache()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    return scene


def camera_matrix():
    return (Matrix.Rotation(C.CAM_ROT_Z, 4, "Z") @ Matrix.Rotation(C.CAM_ROT_X, 4, "X"))


def camera_axes():
    m = camera_matrix().to_3x3()
    return m.col[0].normalized(), m.col[1].normalized(), m.col[2].normalized()


def asset_points():
    """World space bounding box corners of all renderable objects."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for obj in bpy.context.scene.objects:
        if obj.type not in {"MESH", "CURVE"} or obj.hide_render:
            continue
        ev = obj.evaluated_get(dg)
        for c in ev.bound_box:
            pts.append(ev.matrix_world @ Vector(c))
    return pts


def shadow_points(points):
    """Where the bounding box corners land on the ground along the sun direction."""
    L = Vector(C.sun_direction())
    out = []
    for p in points:
        if p.z > 0:
            t = p.z / L.z
            out.append(Vector((p.x - L.x * t, p.y - L.y * t, 0.0)))
    return out


class Frame:
    """Pixel-exact orthographic framing. The world origin always lands on an integer
    pixel, so different renders of one asset (and different assets) share one grid."""

    def __init__(self, points, margin_px=C.EDGE_MARGIN_PX):
        R, U, _ = camera_axes()
        s = 1.0 / C.PPM
        xs = [p.dot(R) for p in points]
        ys = [p.dot(U) for p in points]
        m = margin_px * s
        self.left = math.floor((min(xs) - m) / s)
        self.top = math.ceil((max(ys) + m) / s)
        self.width = math.ceil((max(xs) + m) / s) - self.left
        self.height = self.top - math.floor((min(ys) - m) / s)
        # anchor = pixel of world origin, measured from the top-left corner (y down)
        self.anchor = (-self.left, self.top)

    def apply(self, scene):
        s = 1.0 / C.PPM
        cam = scene.camera
        if cam is None:
            cam_data = bpy.data.cameras.new("iso_cam")
            cam_data.type = "ORTHO"
            cam = bpy.data.objects.new("iso_cam", cam_data)
            scene.collection.objects.link(cam)
            scene.camera = cam
        cam.data.ortho_scale = max(self.width, self.height) * s
        cam.data.sensor_fit = "AUTO"
        cam.data.clip_start = 1.0
        cam.data.clip_end = 2000.0
        R, U, F = camera_axes()
        cx = (self.left + self.width / 2) * s
        cy = (self.top - self.height / 2) * s
        cam.matrix_world = Matrix.Translation(R * cx + U * cy + F * 500.0) @ camera_matrix()
        scene.render.resolution_x = self.width
        scene.render.resolution_y = self.height
        scene.render.resolution_percentage = 100
        scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.0


# -----------------------------------------------------------------------------
# Rendering
# -----------------------------------------------------------------------------
def _setup_cycles(scene, samples):
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_adaptive_sampling = False
    cy.use_denoising = False
    cy.max_bounces = 0
    cy.diffuse_bounces = 0
    cy.glossy_bounces = 0
    cy.transmission_bounces = 0
    cy.transparent_max_bounces = 4
    cy.pixel_filter_type = "BLACKMAN_HARRIS"
    cy.filter_width = 1.2
    cy.seed = 1
    scene.render.threads_mode = "AUTO"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.render.use_compositing = True
    scene.use_nodes = True


def _file_output(scene, outdir, slots, denoise=None):
    """Wire render passes to EXR files. slots: {file_prefix: pass_name}."""
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    fo = nt.nodes.new("CompositorNodeOutputFile")
    fo.base_path = outdir
    fo.format.file_format = "OPEN_EXR"
    fo.format.color_depth = "32"
    fo.format.exr_codec = "ZIP"
    fo.file_slots.clear()
    for prefix, pass_name in slots.items():
        fo.file_slots.new(prefix + "_")
        src = rl.outputs[pass_name]
        if denoise and pass_name in denoise:
            dn = nt.nodes.new("CompositorNodeDenoise")
            dn.prefilter = "ACCURATE"
            nt.links.new(src, dn.inputs["Image"])
            nt.links.new(rl.outputs["Normal"], dn.inputs["Normal"])
            nt.links.new(rl.outputs["DiffCol"], dn.inputs["Albedo"])
            src = dn.outputs["Image"]
        nt.links.new(src, fo.inputs[prefix + "_"])
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], comp.inputs["Image"])


def _load_exr(path):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape(h, w, 4)[::-1].copy()   # top row first


def _read_slots(outdir, slots):
    data = {}
    for prefix in slots:
        files = glob.glob(os.path.join(outdir, prefix + "_*.exr"))
        data[prefix] = _load_exr(files[0])
    return data


def render_main(scene, frame, tmp):
    _setup_cycles(scene, C.SAMPLES_MAIN)
    vl = scene.view_layers[0]
    vl.use_pass_diffuse_color = True
    vl.use_pass_ambient_occlusion = True
    vl.use_pass_normal = True
    vl.use_pass_position = True
    vl.use_pass_emit = True
    for name in ("rough", "wet", "winid"):
        if name not in vl.aovs:
            aov = vl.aovs.add()
            aov.name = name
            aov.type = "VALUE"
    scene.world.light_settings.distance = C.AO_DISTANCE_M
    frame.apply(scene)
    slots = {"alpha": "Alpha", "diffcol": "DiffCol", "ao": "AO", "normal": "Normal",
             "position": "Position", "emit": "Emit", "rough": "rough", "wet": "wet",
             "winid": "winid"}
    outdir = os.path.join(tmp, "main")
    _file_output(scene, outdir, slots, denoise={"AO"})
    bpy.ops.render.render(write_still=False)
    return _read_slots(outdir, slots)


def render_sun(scene, frame, tmp, ground_z):
    """Direct sun only, white clay material, ground plane: gives the baked sun
    visibility for the asset itself and the shadow it casts on the ground."""
    _setup_cycles(scene, C.SAMPLES_SUN)
    scene.render.film_transparent = False
    clay = materials.NodeBuilder("clay").finish((0.8, 0.8, 0.8, 1.0), 1.0)
    vl = scene.view_layers[0]
    vl.material_override = clay
    vl.use_pass_diffuse_color = True
    vl.use_pass_normal = True
    vl.use_pass_position = True
    ground = bpy.data.meshes.new("shadow_ground")
    ground.from_pydata([(-500, -500, ground_z), (500, -500, ground_z), (500, 500, ground_z),
                        (-500, 500, ground_z)], [], [(0, 1, 2, 3)])
    gobj = bpy.data.objects.new("shadow_ground", ground)
    scene.collection.objects.link(gobj)
    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = math.pi / 0.8          # -> radiance == cos(theta) * visibility
    sun_data.angle = math.radians(C.SUN_ANGLE_DEG)
    sun = bpy.data.objects.new("sun", sun_data)
    scene.collection.objects.link(sun)
    L = Vector(C.sun_direction())
    sun.rotation_euler = (-L).to_track_quat("-Z", "Y").to_euler()
    frame.apply(scene)
    slots = {"combined": "Image", "normal": "Normal", "position": "Position"}
    outdir = os.path.join(tmp, "sun")
    _file_output(scene, outdir, slots, denoise={"Image"})
    bpy.ops.render.render(write_still=False)
    data = _read_slots(outdir, slots)
    bpy.data.objects.remove(gobj, do_unlink=True)
    bpy.data.objects.remove(sun, do_unlink=True)
    vl.material_override = None
    return data


# -----------------------------------------------------------------------------
# Post processing
# -----------------------------------------------------------------------------
def _to_srgb8(lin):
    lin = np.clip(lin, 0.0, 1.0)
    s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
    return (np.clip(s, 0, 1) * 255 + 0.5).astype(np.uint8)


def _to8(x):
    return (np.clip(x, 0.0, 1.0) * 255 + 0.5).astype(np.uint8)


def _save(path, arr):
    from PIL import Image
    mode = {2: "L", 3: "RGB", 4: "RGBA"}[arr.shape[2]] if arr.ndim == 3 else "L"
    Image.fromarray(arr, mode).save(path, optimize=True)


def _crop_box(mask, pad=1):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return (max(xs.min() - pad, 0), max(ys.min() - pad, 0),
            min(xs.max() + pad + 1, mask.shape[1]), min(ys.max() + pad + 1, mask.shape[0]))


def postprocess(main, sun, main_frame, sun_frame, ground_z, out_dir, meta):
    R, U, F = (np.array(v) for v in camera_axes())
    a = main["alpha"][..., 0]
    inv = np.where(a > 1e-4, 1.0 / np.maximum(a, 1e-4), 0.0)

    def unpremul(x):
        return x * inv[..., None] if x.ndim == 3 else x * inv

    diff = unpremul(main["diffcol"][..., :3])
    ao = np.clip(unpremul(main["ao"][..., :3])[..., 0], 0, 1)
    albedo = diff * (0.15 + 0.85 * ao)[..., None]

    nw = unpremul(main["normal"][..., :3])
    nw /= np.maximum(np.linalg.norm(nw, axis=2, keepdims=True), 1e-6)
    ncam = np.stack([nw @ R, nw @ U, nw @ F], axis=2)
    ncam[..., 2] = np.maximum(ncam[..., 2], 0.0)
    ncam /= np.maximum(np.linalg.norm(ncam, axis=2, keepdims=True), 1e-6)

    height = np.clip(unpremul(main["position"][..., :3])[..., 2], 0.0, C.HEIGHT_RANGE_M)

    # sun visibility for the asset's own pixels, sampled from the sun render
    ox = sun_frame.anchor[0] - main_frame.anchor[0]
    oy = sun_frame.anchor[1] - main_frame.anchor[1]
    sc = sun["combined"][oy:oy + main_frame.height, ox:ox + main_frame.width, 0]
    sn = sun["normal"][oy:oy + main_frame.height, ox:ox + main_frame.width, :3]
    L = np.array(C.sun_direction())
    cos_t = sn @ L
    vis = np.where(cos_t > 0.03, sc / np.maximum(cos_t, 0.03), 0.0)
    vis = np.clip(vis, 0.0, 1.0)

    rough = unpremul(main["rough"][..., 0])
    wet = unpremul(main["wet"][..., 0])
    winid = np.round(unpremul(main["winid"][..., 0]) * 255.0)
    emit = unpremul(main["emit"][..., :3])

    box = _crop_box(a > 0.004)
    x0, y0, x1, y1 = box
    sl = (slice(y0, y1), slice(x0, x1))
    alpha8 = _to8(a)[sl]

    os.makedirs(out_dir, exist_ok=True)
    _save(os.path.join(out_dir, "albedo.png"),
          np.dstack([_to_srgb8(albedo)[sl], alpha8]))
    _save(os.path.join(out_dir, "normal.png"), _to8(ncam * 0.5 + 0.5)[sl])
    h16 = np.round(height / C.HEIGHT_RANGE_M * 65535.0).astype(np.uint32)
    hz = np.zeros_like(h16, dtype=np.uint8)
    _save(os.path.join(out_dir, "height.png"),
          np.dstack([(h16 >> 8).astype(np.uint8), (h16 & 255).astype(np.uint8), hz])[sl])
    _save(os.path.join(out_dir, "material.png"),
          np.dstack([_to8(rough), _to8(wet), winid.clip(0, 255).astype(np.uint8),
                     _to8(vis)])[sl])
    _save(os.path.join(out_dir, "emissive.png"), _to_srgb8(emit)[sl])

    meta["size_px"] = [int(x1 - x0), int(y1 - y0)]
    meta["anchor_px"] = [int(main_frame.anchor[0] - x0), int(main_frame.anchor[1] - y0)]
    meta["windows"] = int(winid.max())

    # ground shadow sprite
    if sun is not None and meta.get("casts_shadow", True):
        pz = sun["position"][..., 2]
        ground = np.abs(pz - ground_z) < 0.004
        shadow = np.where(ground, 1.0 - np.clip(sun["combined"][..., 0] / L[2], 0, 1), 0.0)
        sbox = _crop_box(shadow > 0.01)
        if sbox:
            sx0, sy0, sx1, sy1 = sbox
            s8 = _to8(shadow[sy0:sy1, sx0:sx1])
            z = np.zeros_like(s8)
            _save(os.path.join(out_dir, "shadow.png"), np.dstack([z, z, z, s8]))
            meta["shadow"] = {"size_px": [int(sx1 - sx0), int(sy1 - sy0)],
                              "anchor_px": [int(sun_frame.anchor[0] - sx0),
                                            int(sun_frame.anchor[1] - sy0)]}

    meta["ppm"] = C.PPM
    meta["height_range_m"] = C.HEIGHT_RANGE_M
    with open(os.path.join(out_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    return meta


def render_asset(out_dir, meta, casts_shadow=True):
    """Render everything currently in the scene as one asset."""
    scene = bpy.context.scene
    tmp = tempfile.mkdtemp(prefix="iso_")
    try:
        pts = asset_points()
        main_frame = Frame(pts)
        main = render_main(scene, main_frame, tmp)
        ground_z = -0.01 if casts_shadow else -50.0
        sun_pts = pts + shadow_points(pts) if casts_shadow else pts
        sun_frame = Frame(sun_pts)
        sun = render_sun(scene, sun_frame, tmp, ground_z)
        meta["casts_shadow"] = casts_shadow
        return postprocess(main, sun, main_frame, sun_frame, ground_z, out_dir, meta)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def render_beauty(path, frame=None, night=False, samples=128):
    """Optional full Cycles render with real lights, as a quality reference."""
    scene = bpy.context.scene
    _setup_cycles(scene, samples)
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.use_nodes = False
    (frame or Frame(asset_points())).apply(scene)
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
