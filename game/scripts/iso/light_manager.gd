extends Node
## Collects all point lights of the world (autoload "IsoLights") and uploads them
## into a small float texture that every iso_lit material reads.
##
## Texel layout per light i (row i):
##   (0, i) = position.xyz (world metres), radius
##   (1, i) = colour * energy (linear), flags (1 = downward cone, e.g. cobra head)
##
## Lights belong to a power group. Cutting a group's power (substation destroyed)
## switches all its lights off - the "lights out" moment of the game.

const MAX_LIGHTS := 256

var _lights: Array[Dictionary] = []
var _power := {}            # group -> 0..1
var _image: Image
var _texture: ImageTexture
var _dirty := true


func _ready() -> void:
	_image = Image.create(2, MAX_LIGHTS, false, Image.FORMAT_RGBAF)
	_texture = ImageTexture.create_from_image(_image)
	RenderingServer.global_shader_parameter_set("iso_lights", _texture)
	RenderingServer.global_shader_parameter_set("iso_light_count", 0)


## Returns a handle (index) for later updates.
func add_light(world_pos: Vector3, color: Color, energy: float, radius: float,
		cone := false, group := "grid") -> int:
	_lights.append({"pos": world_pos, "color": color, "energy": energy, "radius": radius,
		"cone": cone, "group": group, "enabled": true})
	_dirty = true
	return _lights.size() - 1


func set_light_enabled(handle: int, enabled: bool) -> void:
	_lights[handle]["enabled"] = enabled
	_dirty = true


func set_group_power(group: String, value: float) -> void:
	_power[group] = clampf(value, 0.0, 1.0)
	_dirty = true


func get_group_power(group: String) -> float:
	return _power.get(group, 1.0)


func _process(_delta: float) -> void:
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


func mark_dirty() -> void:
	_dirty = true
