class_name IsoSprite
extends Sprite2D
## One pre-rendered asset (folder under res://assets/ produced by tools/blender).
## Positions itself from a world position, sets up the lit material, its ground
## shadow, its G-buffer proxy and registers the asset's light points with IsoLights.
## Lights and proxy are removed again when the sprite leaves the tree (streaming).

const LIT_SHADER := preload("res://shaders/iso_lit.gdshader")
const SHADOW_SHADER := preload("res://shaders/iso_shadow.gdshader")

const Z_GROUND := -20
const Z_SHADOW := -10

@export var asset: String = ""            ## e.g. "buildings/brick_walkup_a"
@export var world_pos := Vector3.ZERO      ## metres
@export var window_seed := 0.0
@export var tint := Color(1, 1, 1)         ## colour variation of saturated surfaces (brick)
@export var power_group := "grid"

## Per-asset data shared by all instances: meta.json and the loaded textures.
static var _cache := {}

var meta := {}
var light_handles: Array[int] = []
var proxy: Sprite2D


func _ready() -> void:
	if asset != "":
		setup()


static func get_asset(name: String) -> Dictionary:
	if _cache.has(name):
		return _cache[name]
	var dir := "res://assets/%s/" % name
	var f := FileAccess.open(dir + "meta.json", FileAccess.READ)
	if f == null:
		push_error("IsoSprite: missing %smeta.json" % dir)
		return {}
	var meta: Dictionary = JSON.parse_string(f.get_as_text())
	var entry := {
		"meta": meta,
		"albedo": load(dir + "albedo.png"),
		"normal": load(dir + "normal.png"),
		"height": load(dir + "height.png"),
		"material": load(dir + "material.png"),
		"emissive": load(dir + "emissive.png"),
		"shadow": load(dir + "shadow.png") if meta.has("shadow") and ResourceLoader.exists(dir + "shadow.png") else null,
	}
	_cache[name] = entry
	return entry


func setup() -> void:
	var a := get_asset(asset)
	if a.is_empty():
		return
	meta = a["meta"]

	texture = a["albedo"]
	centered = false
	var anchor := Vector2(meta["anchor_px"][0], meta["anchor_px"][1])
	offset = -anchor
	position = Iso.world_to_canvas(world_pos)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var is_ground: bool = meta.get("type", "") == "ground"
	if is_ground:
		z_index = Z_GROUND
		z_as_relative = false

	var height_range := float(meta.get("height_range_m", 128.0))
	var mat := ShaderMaterial.new()
	mat.shader = LIT_SHADER
	mat.set_shader_parameter("normal_tex", a["normal"])
	mat.set_shader_parameter("height_tex", a["height"])
	mat.set_shader_parameter("material_tex", a["material"])
	mat.set_shader_parameter("emissive_tex", a["emissive"])
	mat.set_shader_parameter("height_range", height_range)
	mat.set_shader_parameter("window_seed", window_seed)
	mat.set_shader_parameter("tint", Vector3(tint.r, tint.g, tint.b))
	mat.set_shader_parameter("ss_sun_shadows", not is_ground)
	mat.set_shader_parameter("power", IsoLights.get_group_power(power_group))
	material = mat

	if a["shadow"] != null:
		var sh := Sprite2D.new()
		sh.name = "Shadow"
		sh.texture = a["shadow"]
		sh.centered = false
		var sa := Vector2(meta["shadow"]["anchor_px"][0], meta["shadow"]["anchor_px"][1])
		sh.offset = -sa
		sh.z_index = Z_SHADOW
		sh.z_as_relative = false
		sh.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		var smat := ShaderMaterial.new()
		smat.shader = SHADOW_SHADER
		sh.material = smat
		add_child(sh)

	if IsoBuffers.instance:
		proxy = IsoBuffers.instance.add_proxy(self, a, height_range)

	for l in meta.get("lights", []):
		var p := Vector3(l["pos"][0], l["pos"][1], l["pos"][2]) + world_pos
		var c := Color(l["color"][0], l["color"][1], l["color"][2])
		light_handles.append(IsoLights.add_light(p, c, l["energy"], l["radius"],
			l.get("cone", false), power_group))
	IsoLights.power_changed.connect(_on_power_changed)


func _on_power_changed(group: String, value: float) -> void:
	if group == power_group:
		(material as ShaderMaterial).set_shader_parameter("power", value)


func _exit_tree() -> void:
	if is_instance_valid(proxy):
		proxy.queue_free()
	for h in light_handles:
		IsoLights.remove_light(h)
	light_handles.clear()
	if IsoLights.power_changed.is_connected(_on_power_changed):
		IsoLights.power_changed.disconnect(_on_power_changed)
