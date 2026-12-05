class_name IsoSprite
extends Sprite2D
## One pre-rendered asset (folder under res://assets/ produced by tools/blender).
## Positions itself from a world position, sets up the lit material, its ground
## shadow and registers the asset's light points with IsoLights.

const LIT_SHADER := preload("res://shaders/iso_lit.gdshader")
const SHADOW_SHADER := preload("res://shaders/iso_shadow.gdshader")

const Z_GROUND := -20
const Z_SHADOW := -10

@export var asset: String = ""            ## e.g. "buildings/brick_walkup_a"
@export var world_pos := Vector3.ZERO      ## metres
@export var window_seed := 0.0
@export var power_group := "grid"

var meta := {}
var light_handles: Array[int] = []


func _ready() -> void:
	if asset != "":
		setup()


func setup() -> void:
	var dir := "res://assets/%s/" % asset
	var f := FileAccess.open(dir + "meta.json", FileAccess.READ)
	if f == null:
		push_error("IsoSprite: missing %smeta.json" % dir)
		return
	meta = JSON.parse_string(f.get_as_text())

	texture = load(dir + "albedo.png")
	centered = false
	var anchor := Vector2(meta["anchor_px"][0], meta["anchor_px"][1])
	offset = -anchor
	position = Iso.world_to_canvas(world_pos)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR

	var mat := ShaderMaterial.new()
	mat.shader = LIT_SHADER
	mat.set_shader_parameter("normal_tex", load(dir + "normal.png"))
	mat.set_shader_parameter("height_tex", load(dir + "height.png"))
	mat.set_shader_parameter("material_tex", load(dir + "material.png"))
	mat.set_shader_parameter("emissive_tex", load(dir + "emissive.png"))
	mat.set_shader_parameter("height_range", float(meta.get("height_range_m", 128.0)))
	mat.set_shader_parameter("window_seed", window_seed)
	material = mat

	if meta.get("type", "") == "ground":
		z_index = Z_GROUND
		z_as_relative = false

	if meta.has("shadow") and FileAccess.file_exists(dir + "shadow.png"):
		var sh := Sprite2D.new()
		sh.name = "Shadow"
		sh.texture = load(dir + "shadow.png")
		sh.centered = false
		var sa := Vector2(meta["shadow"]["anchor_px"][0], meta["shadow"]["anchor_px"][1])
		sh.offset = -sa
		sh.z_index = Z_SHADOW
		sh.z_as_relative = false
		var smat := ShaderMaterial.new()
		smat.shader = SHADOW_SHADER
		sh.material = smat
		add_child(sh)

	for l in meta.get("lights", []):
		var p := Vector3(l["pos"][0], l["pos"][1], l["pos"][2]) + world_pos
		var c := Color(l["color"][0], l["color"][1], l["color"][2])
		light_handles.append(IsoLights.add_light(p, c, l["energy"], l["radius"],
			l.get("cone", false), power_group))


## Cut or restore this asset's power (windows and its own lights).
func set_power(value: float) -> void:
	(material as ShaderMaterial).set_shader_parameter("power", value)
	for h in light_handles:
		IsoLights.set_light_enabled(h, value > 0.5)
