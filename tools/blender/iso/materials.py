"""Procedural material library.

Every material writes three shader AOVs next to its BSDF:
    rough  - roughness 0..1 (game: specular sharpness)
    wet    - how much water can collect here (puddles) 0..1
    winid  - window id / 255 for individually switchable windows (0 = none)

Colours are given in sRGB 0..255 and converted to linear for Blender.
All materials are non-metallic on purpose: the game shader is a cheap
diffuse + specular model, metals are expressed through colour and roughness.
"""
import bpy

_cache = {}


def srgb(r, g, b, a=255):
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a / 255.0)


class NodeBuilder:
    """Tiny helper to keep node graphs readable."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.nt.nodes.clear()
        self.out = self.node("ShaderNodeOutputMaterial")
        self.out.target = "CYCLES"

    def node(self, kind, **inputs):
        n = self.nt.nodes.new(kind)
        for k, v in inputs.items():
            if hasattr(n, k) and not k[0].isupper():
                setattr(n, k, v)
            else:
                self.set(n.inputs[k], v)
        return n

    def set(self, socket, value):
        if hasattr(value, "bl_idname") or isinstance(value, bpy.types.NodeSocket):
            self.link(value, socket)
        else:
            socket.default_value = value

    def link(self, out_socket, in_socket):
        if not isinstance(out_socket, bpy.types.NodeSocket):
            out_socket = out_socket.outputs[0]
        self.nt.links.new(out_socket, in_socket)

    # --- common building blocks -------------------------------------------------
    def position(self):
        return self.node("ShaderNodeNewGeometry").outputs["Position"]

    def math(self, op, a, b=0.0, clamp=False):
        n = self.node("ShaderNodeMath", operation=op)
        n.use_clamp = clamp
        self.set(n.inputs[0], a)
        self.set(n.inputs[1], b)
        return n.outputs[0]

    def mix(self, a, b, fac, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.set(n.inputs["Factor"], fac)
        self.set(n.inputs["A"], a)
        self.set(n.inputs["B"], b)
        return n.outputs["Result"]

    def noise(self, vector, scale, detail=4.0, rough=0.55):
        n = self.node("ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=rough)
        self.set(n.inputs["Vector"], vector)
        return n.outputs["Fac"]

    def ramp(self, fac, stops):
        n = self.node("ShaderNodeValToRGB")
        cr = n.color_ramp
        for i, (pos, col) in enumerate(stops):
            if i < len(cr.elements):
                el = cr.elements[i]
                el.position = pos
            else:
                el = cr.elements.new(pos)
            el.color = col if len(col) == 4 else (*col, 1.0)
        self.set(n.inputs["Fac"], fac)
        return n.outputs["Color"]

    def vec(self, x, y, z):
        n = self.node("ShaderNodeCombineXYZ")
        self.set(n.inputs[0], x)
        self.set(n.inputs[1], y)
        self.set(n.inputs[2], z)
        return n.outputs[0]

    def xyz(self, v):
        n = self.node("ShaderNodeSeparateXYZ")
        self.set(n.inputs[0], v)
        return n.outputs

    def bump(self, height, strength=0.5, distance=0.01):
        n = self.node("ShaderNodeBump", Strength=strength, Distance=distance)
        self.set(n.inputs["Height"], height)
        return n.outputs["Normal"]

    def grime(self, color, strength=0.35, height=1.4):
        """Darken and desaturate near the ground: splash dirt, the single most
        important 'lived in' cue at our viewing distance."""
        p = self.xyz(self.position())
        g = self.math("DIVIDE", p[2], height)
        g = self.math("SUBTRACT", 1.0, g, clamp=True)
        g = self.math("POWER", g, 2.0)
        n = self.noise(self.position(), 3.0, 6)
        g = self.math("MULTIPLY", g, self.math("ADD", n, 0.5))
        g = self.math("MULTIPLY", g, strength, clamp=True)
        return self.mix(color, srgb(60, 55, 48), g)

    def finish(self, color, rough=0.8, normal=None, wet=0.0, winid=0.0,
               emission=None, emission_strength=1.0, alpha=None):
        bsdf = self.node("ShaderNodeBsdfPrincipled")
        self.set(bsdf.inputs["Base Color"], color)
        self.set(bsdf.inputs["Roughness"], rough)
        self.set(bsdf.inputs["Metallic"], 0.0)
        if normal is not None:
            self.set(bsdf.inputs["Normal"], normal)
        if emission is not None:
            self.set(bsdf.inputs["Emission Color"], emission)
            self.set(bsdf.inputs["Emission Strength"], emission_strength)
        if alpha is not None:
            self.set(bsdf.inputs["Alpha"], alpha)
        self.link(bsdf.outputs["BSDF"], self.out.inputs["Surface"])
        for name, val in (("rough", rough), ("wet", wet), ("winid", winid)):
            aov = self.node("ShaderNodeOutputAOV")
            aov.aov_name = name
            self.set(aov.inputs["Value"], val)
        return self.mat


def cached(fn):
    def wrapper(*args, **kw):
        key = (fn.__name__, args, tuple(sorted(kw.items())))
        if key not in _cache or _cache[key].name not in bpy.data.materials:
            _cache[key] = fn(*args, **kw)
        return _cache[key]
    return wrapper


def reset_cache():
    _cache.clear()


# =============================================================================
# Building materials
# =============================================================================
@cached
def brick(tone="red"):
    tones = {
        "red": (srgb(146, 64, 46), srgb(112, 46, 34), srgb(165, 92, 70)),
        "brown": (srgb(118, 70, 52), srgb(88, 52, 40), srgb(140, 96, 74)),
        "yellow": (srgb(186, 150, 108), srgb(150, 118, 84), srgb(200, 172, 132)),
    }
    c1, c2, c3 = tones[tone]
    nb = NodeBuilder(f"brick_{tone}")
    p = nb.xyz(nb.position())
    uv = nb.vec(nb.math("ADD", p[0], p[1]), p[2], 0.0)
    br = nb.node("ShaderNodeTexBrick", offset=0.5, offset_frequency=2, squash=1.0,
                 squash_frequency=2)
    nb.set(br.inputs["Vector"], uv)
    nb.set(br.inputs["Color1"], c1)
    nb.set(br.inputs["Color2"], c2)
    nb.set(br.inputs["Mortar"], srgb(150, 142, 128))
    nb.set(br.inputs["Scale"], 1.0)
    nb.set(br.inputs["Mortar Size"], 0.011)
    nb.set(br.inputs["Mortar Smooth"], 0.2)
    nb.set(br.inputs["Bias"], 0.0)
    nb.set(br.inputs["Brick Width"], 0.215)
    nb.set(br.inputs["Row Height"], 0.072)
    col = br.outputs["Color"]
    # occasional lighter / burnt bricks
    spots = nb.noise(nb.vec(nb.math("MULTIPLY", p[0], 9), nb.math("MULTIPLY", p[2], 26),
                            p[1]), 1.0, 1)
    spots = nb.math("GREATER_THAN", spots, 0.62)
    col = nb.mix(col, c3, nb.math("MULTIPLY", spots, 0.5))
    # large scale weathering
    weather = nb.noise(nb.position(), 0.35, 5)
    col = nb.mix(col, srgb(70, 52, 44), nb.math("MULTIPLY",
                 nb.math("SUBTRACT", weather, 0.45, clamp=True), 0.9))
    # rain streaks: noise stretched along Z
    sv = nb.vec(nb.math("MULTIPLY", nb.math("ADD", p[0], p[1]), 6.0),
                nb.math("MULTIPLY", p[2], 0.25), 0.0)
    streak = nb.noise(sv, 2.5, 3)
    streak = nb.math("MULTIPLY", nb.math("SUBTRACT", streak, 0.55, clamp=True), 1.6)
    col = nb.mix(col, srgb(45, 40, 38), streak)
    col = nb.grime(col, 0.45, 1.6)
    height = nb.math("SUBTRACT", 1.0, br.outputs["Fac"])
    height = nb.math("ADD", height, nb.math("MULTIPLY", nb.noise(nb.position(), 40, 2), 0.25))
    return nb.finish(col, 0.88, nb.bump(height, 0.55, 0.006))


@cached
def stone(tone="limestone"):
    tones = {"limestone": srgb(178, 168, 148), "concrete": srgb(150, 148, 142),
             "granite": srgb(128, 126, 124), "dark": srgb(92, 88, 84)}
    nb = NodeBuilder(f"stone_{tone}")
    base = tones[tone]
    n = nb.noise(nb.position(), 6.0, 8, 0.6)
    col = nb.ramp(n, [(0.3, tuple(c * 0.78 for c in base[:3])), (0.7, base[:3])])
    dirt = nb.noise(nb.position(), 0.8, 4)
    col = nb.mix(col, srgb(80, 74, 66), nb.math("MULTIPLY",
                 nb.math("SUBTRACT", dirt, 0.5, clamp=True), 1.2))
    col = nb.grime(col, 0.35)
    return nb.finish(col, 0.75, nb.bump(n, 0.25, 0.01))


@cached
def painted_metal(color=(28, 30, 32), rust=0.35, rough=0.55):
    nb = NodeBuilder(f"metal_{color}_{rust}")
    n = nb.noise(nb.position(), 7.0, 8, 0.65)
    r = nb.math("MULTIPLY", nb.math("SUBTRACT", n, 1.0 - rust * 0.9, clamp=True), 4.0)
    r = nb.math("MINIMUM", r, 1.0)
    rust_col = nb.ramp(nb.noise(nb.position(), 30.0, 3),
                       [(0.3, srgb(92, 42, 20)[:3]), (0.7, srgb(140, 72, 34)[:3])])
    col = nb.mix(srgb(*color), rust_col, r)
    rough_v = nb.math("ADD", rough, nb.math("MULTIPLY", r, 0.35))
    return nb.finish(col, rough_v, nb.bump(r, 0.3, 0.004))


@cached
def paint(color=(214, 208, 194), rough=0.5, dirt=0.4):
    nb = NodeBuilder(f"paint_{color}")
    n = nb.noise(nb.position(), 5.0, 6)
    col = nb.mix(srgb(*color), srgb(98, 90, 80), nb.math("MULTIPLY",
                 nb.math("SUBTRACT", n, 0.5, clamp=True), dirt * 2))
    return nb.finish(col, rough)


@cached
def wood(color=(96, 64, 40), weathered=0.4, axis="Z"):
    nb = NodeBuilder(f"wood_{color}_{axis}")
    p = nb.xyz(nb.position())
    along = {"X": p[0], "Y": p[1], "Z": p[2]}[axis]
    across = nb.math("ADD", *([p[0], p[1]] if axis == "Z" else [p[2], p[0] if axis == "Y" else p[1]]))
    v = nb.vec(nb.math("MULTIPLY", across, 1.0), nb.math("MULTIPLY", along, 0.05), 0.0)
    grain = nb.noise(nb.vec(nb.math("MULTIPLY", across, 40), along, 0), 3.0, 6)
    w = nb.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="X")
    nb.set(w.inputs["Vector"], v)
    nb.set(w.inputs["Scale"], 7.0)
    nb.set(w.inputs["Distortion"], 2.0)
    base = srgb(*color)
    col = nb.ramp(nb.math("MULTIPLY", w.outputs["Fac"], grain),
                  [(0.0, tuple(c * 0.55 for c in base[:3])), (0.6, base[:3])])
    col = nb.mix(col, srgb(120, 118, 110), weathered * 0.5)
    return nb.finish(nb.grime(col, 0.3), 0.85, nb.bump(grain, 0.3, 0.004))


@cached
def roof_tar():
    nb = NodeBuilder("roof_tar")
    n = nb.noise(nb.position(), 30.0, 3)
    big = nb.noise(nb.position(), 0.4, 4)
    col = nb.ramp(n, [(0.3, srgb(44, 44, 46)[:3]), (0.8, srgb(70, 70, 70)[:3])])
    col = nb.mix(col, srgb(30, 30, 30), nb.math("MULTIPLY", big, 0.6))
    wet = nb.math("MULTIPLY", nb.math("SUBTRACT", big, 0.55, clamp=True), 3.0)
    return nb.finish(col, 0.8, nb.bump(n, 0.4, 0.01), wet=nb.math("MINIMUM", wet, 1.0))


def window_glass(win_id, seed):
    """Unique per window: the emission (interior light) varies, the id lets the game
    switch every window on and off individually (power cuts, people inside)."""
    import random
    rnd = random.Random(seed * 7919 + win_id)
    nb = NodeBuilder(f"glass_{win_id}")
    # interior colour: warm bulbs, a few cold TV / fluorescent rooms
    roll = rnd.random()
    if roll < 0.65:
        light = srgb(255, rnd.randint(170, 205), rnd.randint(95, 130))
    elif roll < 0.85:
        light = srgb(255, 228, 190)
    else:
        light = srgb(150, 185, 255)
    tc = nb.node("ShaderNodeTexCoord").outputs["Generated"]
    t = nb.xyz(tc)
    # curtains / blinds as simple procedural patterns over the generated coords
    style = rnd.choice(["open", "curtain_l", "curtain_r", "blinds", "half"])
    mask = 1.0
    if style == "curtain_l":
        mask = nb.math("GREATER_THAN", t[0], rnd.uniform(0.25, 0.45))
    elif style == "curtain_r":
        mask = nb.math("LESS_THAN", t[0], rnd.uniform(0.55, 0.75))
    elif style == "blinds":
        s = nb.math("SINE", nb.math("MULTIPLY", t[2], 120.0))
        mask = nb.math("ADD", nb.math("MULTIPLY", s, 0.35), 0.55)
    elif style == "half":
        mask = nb.math("LESS_THAN", t[2], rnd.uniform(0.4, 0.6))
    # soft falloff towards the edges, a room is never evenly lit
    cx = nb.math("ABSOLUTE", nb.math("SUBTRACT", t[0], 0.5))
    cz = nb.math("ABSOLUTE", nb.math("SUBTRACT", t[2], 0.35))
    fall = nb.math("SUBTRACT", 1.0, nb.math("MULTIPLY", nb.math("ADD", cx, cz), 0.9), clamp=True)
    fall = nb.math("MULTIPLY", fall, mask)
    emi = nb.mix(srgb(0, 0, 0), light, nb.math("ADD", nb.math("MULTIPLY", fall, 0.85), 0.15))
    glass = srgb(24, 30, 36)
    return nb.finish(glass, 0.06, winid=win_id / 255.0, emission=emi, emission_strength=1.0)


@cached
def emissive(color=(255, 196, 120), strength=1.0, base=(230, 230, 220)):
    nb = NodeBuilder(f"emissive_{color}")
    return nb.finish(srgb(*base), 0.3, emission=srgb(*color), emission_strength=strength)


@cached
def galvanized():
    nb = NodeBuilder("galvanized")
    n = nb.noise(nb.position(), 4.0, 6)
    spots = nb.noise(nb.position(), 18.0, 3)
    col = nb.ramp(n, [(0.25, srgb(105, 108, 108)[:3]), (0.75, srgb(150, 152, 150)[:3])])
    col = nb.mix(col, srgb(80, 74, 66), nb.math("MULTIPLY",
                 nb.math("SUBTRACT", spots, 0.6, clamp=True), 2.0))
    return nb.finish(nb.grime(col, 0.4, 1.0), 0.45, nb.bump(spots, 0.15, 0.003))


# =============================================================================
# Ground materials
# =============================================================================
@cached
def asphalt():
    nb = NodeBuilder("asphalt")
    pos = nb.position()
    aggregate = nb.noise(pos, 90.0, 2, 0.5)
    mid = nb.noise(pos, 2.5, 6)
    big = nb.noise(pos, 0.18, 4)
    col = nb.ramp(aggregate, [(0.35, srgb(46, 46, 48)[:3]), (0.75, srgb(78, 77, 76)[:3])])
    col = nb.mix(col, srgb(34, 34, 36), nb.math("MULTIPLY", mid, 0.5))
    # repaired patches (darker, newer asphalt)
    vor = nb.node("ShaderNodeTexVoronoi", feature="F1")
    nb.set(vor.inputs["Vector"], pos)
    nb.set(vor.inputs["Scale"], 0.25)
    patch = nb.math("GREATER_THAN", nb.xyz(vor.outputs["Color"])[0], 0.82)
    col = nb.mix(col, srgb(30, 30, 32), nb.math("MULTIPLY", patch, 0.8))
    # cracks: thin voronoi edges distorted by noise
    cr = nb.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    dv = nb.mix(pos, nb.vec(mid, big, 0.0), 0.35)
    nb.set(cr.inputs["Vector"], dv)
    nb.set(cr.inputs["Scale"], 0.9)
    crack = nb.math("LESS_THAN", cr.outputs["Distance"], 0.012)
    crack = nb.math("MULTIPLY", crack, nb.math("GREATER_THAN", big, 0.45))
    col = nb.mix(col, srgb(18, 18, 18), crack)
    # puddles collect in large low spots
    wet = nb.math("MULTIPLY", nb.math("SUBTRACT", big, 0.5, clamp=True), 6.0)
    wet = nb.math("MINIMUM", wet, 1.0)
    height = nb.math("ADD", aggregate, nb.math("MULTIPLY", crack, -1.5))
    return nb.finish(col, 0.82, nb.bump(height, 0.45, 0.004), wet=wet)


@cached
def sidewalk():
    nb = NodeBuilder("sidewalk")
    pos = nb.position()
    p = nb.xyz(pos)
    br = nb.node("ShaderNodeTexBrick", offset=0.0, offset_frequency=1)
    nb.set(br.inputs["Vector"], nb.vec(p[0], p[1], 0.0))
    nb.set(br.inputs["Color1"], srgb(156, 152, 144))
    nb.set(br.inputs["Color2"], srgb(140, 137, 130))
    nb.set(br.inputs["Mortar"], srgb(70, 68, 64))
    nb.set(br.inputs["Scale"], 1.0)
    nb.set(br.inputs["Mortar Size"], 0.012)
    nb.set(br.inputs["Brick Width"], 1.5)
    nb.set(br.inputs["Row Height"], 1.5)
    n = nb.noise(pos, 12.0, 6)
    col = nb.mix(br.outputs["Color"], srgb(110, 106, 98), nb.math("MULTIPLY", n, 0.45))
    stains = nb.noise(pos, 0.9, 4)
    col = nb.mix(col, srgb(85, 80, 72), nb.math("MULTIPLY",
                 nb.math("SUBTRACT", stains, 0.55, clamp=True), 2.5))
    # chewing gum dots
    gum = nb.node("ShaderNodeTexVoronoi", feature="F1")
    nb.set(gum.inputs["Vector"], pos)
    nb.set(gum.inputs["Scale"], 6.0)
    g = nb.math("LESS_THAN", gum.outputs["Distance"], 0.05)
    g = nb.math("MULTIPLY", g, nb.math("GREATER_THAN", nb.xyz(gum.outputs["Color"])[0], 0.6))
    col = nb.mix(col, srgb(60, 58, 56), g)
    wet = nb.math("MULTIPLY", nb.math("SUBTRACT", stains, 0.62, clamp=True), 5.0)
    height = nb.math("SUBTRACT", 1.0, br.outputs["Fac"])
    return nb.finish(col, 0.78, nb.bump(height, 0.6, 0.006), wet=nb.math("MINIMUM", wet, 1.0))


@cached
def road_paint(color=(222, 220, 210)):
    nb = NodeBuilder(f"road_paint_{color}")
    pos = nb.position()
    wear = nb.noise(pos, 8.0, 6)
    worn = nb.math("GREATER_THAN", wear, 0.62)
    col = nb.mix(srgb(*color), srgb(70, 70, 70), worn)
    return nb.finish(col, 0.6)


@cached
def iron_grate():
    nb = NodeBuilder("iron_grate")
    return nb.finish(srgb(30, 26, 24), 0.5)
