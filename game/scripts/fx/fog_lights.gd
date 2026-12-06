class_name FogLights
extends Node2D
## Light halos and light cones in fog and rain: additive glow around every active
## lamp plus a soft cone down to the ground for downward lights. Strength follows
## the preset's 'halo' value, the fog density and each lamp's power (flicker).

const GLOW_RADIUS_M := 2.2
const CONE_TOP_M := 0.25
const CONE_BOTTOM_M := 3.2

var _glow: Texture2D


func _ready() -> void:
	z_index = 40
	z_as_relative = false
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	material = mat
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	g.add_point(0.25, Color(1, 1, 1, 0.45))
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 128
	tex.height = 128
	_glow = tex
	IsoLights.lights_updated.connect(queue_redraw)
	IsoEnv.changed.connect(queue_redraw)


func _draw() -> void:
	var env := IsoEnv.current
	var halo: float = env.get("halo", 0.0)
	if halo <= 0.001:
		return
	var fog: float = clampf(env.get("fog_density", 0.0) * 2.5 + env.get("rain", 0.0) * 0.4, 0.0, 1.5)
	var k := halo * (0.35 + fog)
	for l in IsoLights.get_active_lights():
		var e: float = l["energy"] / 8.0
		var c: Color = l["color"]
		var tint := Color(c.r, c.g, c.b) * clampf(e * k, 0.0, 2.0)
		var pos: Vector3 = l["pos"]
		var cp := Iso.world_to_canvas(pos)
		# glow around the lamp head
		var r := GLOW_RADIUS_M * Iso.PPM * (0.8 + 0.4 * e)
		draw_texture_rect(_glow, Rect2(cp - Vector2(r, r * 0.8), Vector2(2 * r, 1.6 * r)), false,
			Color(tint.r, tint.g, tint.b, 0.55))
		draw_texture_rect(_glow, Rect2(cp - Vector2(r, r) * 0.3, Vector2(r, r) * 0.6), false,
			Color(tint.r, tint.g, tint.b, 0.9))
		if l["cone"]:
			_draw_cone(pos, tint)


func _draw_cone(pos: Vector3, tint: Color) -> void:
	# a vertical light cone: lamp head -> ellipse on the ground, fading downward
	var top := Iso.world_to_canvas(pos)
	var ground := Iso.world_to_canvas(Vector3(pos.x, pos.y, 0.0))
	var wt := CONE_TOP_M * Iso.PPM
	var wb := CONE_BOTTOM_M * Iso.PPM
	var a_top := Color(tint.r, tint.g, tint.b, 0.22)
	var a_bot := Color(tint.r, tint.g, tint.b, 0.0)
	var pts := PackedVector2Array([top + Vector2(-wt, 0), top + Vector2(wt, 0),
		ground + Vector2(wb, 0), ground + Vector2(-wb, 0)])
	var cols := PackedColorArray([a_top, a_top, a_bot, a_bot])
	draw_polygon(pts, cols)
	# a brighter, narrower core
	var core := PackedVector2Array([top + Vector2(-wt * 0.5, 0), top + Vector2(wt * 0.5, 0),
		ground + Vector2(wb * 0.45, 0), ground + Vector2(-wb * 0.45, 0)])
	var c2 := Color(tint.r, tint.g, tint.b, 0.18)
	draw_polygon(core, PackedColorArray([c2, c2, a_bot, a_bot]))
