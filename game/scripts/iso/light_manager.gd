extends Node
## Collects all point lights of the world (autoload "IsoLights") and uploads them
## into a small float texture that every iso_lit material reads.
##
## Texel layout per light i (row i):
##   (0, i) = position.xyz (world metres), radius
##   (1, i) = colour * energy (linear), flags (1 = downward cone, e.g. cobra head)
##
## Lights belong to a power group. cut_power() plays the "lights out" sequence:
## the grid browns out, lamps flicker and die, windows go dark one by one.

signal power_changed(group: String, value: float)
signal lights_updated

const MAX_LIGHTS := 256
const CUT_DURATION := 2.4
const RESTORE_DURATION := 1.6

var _lights: Array[Dictionary] = []
var _power := {}            # group -> current 0..1 (includes flicker)
var _sequences := {}        # group -> {"t": float, "cut": bool}
var _image: Image
var _texture: ImageTexture
var _dirty := true
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_image = Image.create(2, MAX_LIGHTS, false, Image.FORMAT_RGBAF)
	_texture = ImageTexture.create_from_image(_image)
	RenderingServer.global_shader_parameter_set("iso_lights", _texture)
	RenderingServer.global_shader_parameter_set("iso_light_count", 0)


## Returns a handle (index) for later updates.
func add_light(world_pos: Vector3, color: Color, energy: float, radius: float,
		cone := false, group := "grid") -> int:
	_lights.append({"pos": world_pos, "color": color, "energy": energy, "radius": radius,
		"cone": cone, "group": group, "enabled": true, "seed": _rng.randf() * 100.0})
	_dirty = true
	return _lights.size() - 1


func set_light_enabled(handle: int, enabled: bool) -> void:
	_lights[handle]["enabled"] = enabled
	_dirty = true


func get_group_power(group: String) -> float:
	return _power.get(group, 1.0)


func set_group_power(group: String, value: float) -> void:
	_sequences.erase(group)
	_apply_power(group, clampf(value, 0.0, 1.0))


func is_powered(group: String) -> bool:
	if _sequences.has(group):
		return not _sequences[group]["cut"]
	return get_group_power(group) > 0.5


func cut_power(group := "grid") -> void:
	_sequences[group] = {"t": 0.0, "cut": true}


func restore_power(group := "grid") -> void:
	_sequences[group] = {"t": 0.0, "cut": false}


## Active lights with their effective colour (for fog halos etc.).
func get_active_lights() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var lamps_on: float = IsoEnv.current.get("lamps_on", 1.0)
	for l in _lights:
		var e: float = l["energy"] * get_group_power(l["group"]) * lamps_on
		if l["enabled"] and e > 0.001:
			out.append({"pos": l["pos"], "color": l["color"], "energy": e, "cone": l["cone"],
				"radius": l["radius"]})
	return out


func mark_dirty() -> void:
	_dirty = true


func _process(delta: float) -> void:
	for group in _sequences.keys():
		var seq: Dictionary = _sequences[group]
		seq["t"] += delta
		var t: float = seq["t"]
		var v: float
		if seq["cut"]:
			# brown-out: dips and flickers, then dies
			var k := t / CUT_DURATION
			var base := 1.0 - smoothstep(0.55, 1.0, k)
			var flick := 1.0 if _rng.randf() > 0.35 + 0.4 * k else _rng.randf_range(0.05, 0.4)
			v = base * flick
			if t >= CUT_DURATION:
				v = 0.0
				_sequences.erase(group)
		else:
			# power comes back: a few hesitant flashes, then steady
			var k := t / RESTORE_DURATION
			v = smoothstep(0.0, 1.0, k)
			if k < 0.7 and _rng.randf() < 0.5:
				v *= _rng.randf_range(0.0, 0.5)
			if t >= RESTORE_DURATION:
				v = 1.0
				_sequences.erase(group)
		_apply_power(group, v)

	if not _dirty:
		return
	_dirty = false
	var lamps_on: float = IsoEnv.current.get("lamps_on", 1.0)
	var n := 0
	for l in _lights:
		if n >= MAX_LIGHTS:
			break
		var e: float = l["energy"] * get_group_power(l["group"]) * lamps_on
		if not l["enabled"] or e <= 0.001:
			continue
		var p: Vector3 = l["pos"]
		var c: Color = l["color"]
		_image.set_pixel(0, n, Color(p.x, p.y, p.z, l["radius"]))
		_image.set_pixel(1, n, Color(c.r * e, c.g * e, c.b * e, 1.0 if l["cone"] else 0.0))
		n += 1
	_texture.update(_image)
	RenderingServer.global_shader_parameter_set("iso_light_count", n)
	lights_updated.emit()


func _apply_power(group: String, value: float) -> void:
	if is_equal_approx(get_group_power(group), value):
		return
	_power[group] = value
	_dirty = true
	power_changed.emit(group, value)
