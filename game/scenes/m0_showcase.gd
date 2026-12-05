extends Node2D
## M0 showcase: one Old Town street corner with the full lighting pipeline.
##
## Keys: 1-5 lighting presets, L power cut on/off, mouse wheel zoom,
##       right mouse drag / WASD / arrow keys to pan.

const LAYOUT_PATH := "res://data/m0_layout.json"
const PRESET_KEYS := {KEY_1: "day", KEY_2: "dusk", KEY_3: "night", KEY_4: "night_rain",
	KEY_5: "blackout"}

var world: Node2D
var camera: Camera2D
var hud: Label
var sprites: Array[IsoSprite] = []
var power_on := true
var _dragging := false


func _ready() -> void:
	world = Node2D.new()
	world.name = "World"
	world.y_sort_enabled = true
	add_child(world)

	var f := FileAccess.open(LAYOUT_PATH, FileAccess.READ)
	var layout: Dictionary = JSON.parse_string(f.get_as_text())
	for inst in layout["instances"]:
		var s := IsoSprite.new()
		s.asset = inst["asset"]
		s.world_pos = Vector3(inst["pos"][0], inst["pos"][1], inst["pos"][2])
		s.window_seed = inst.get("window_seed", 0.0)
		world.add_child(s)
		sprites.append(s)

	camera = Camera2D.new()
	camera.position = Iso.world_to_canvas(Vector3(2, -4, 4))
	camera.zoom = Vector2(0.6, 0.6)
	add_child(camera)
	camera.make_current()

	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	hud.position = Vector2(16, 12)
	hud.add_theme_color_override("font_color", Color(0.92, 0.9, 0.85))
	hud.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	hud.add_theme_constant_override("shadow_offset_x", 1)
	hud.add_theme_constant_override("shadow_offset_y", 1)
	layer.add_child(hud)

	RenderingServer.set_default_clear_color(Color(0.05, 0.055, 0.07))
	IsoEnv.apply_preset("night", 0.0)
	_update_hud()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if PRESET_KEYS.has(event.keycode):
			IsoEnv.apply_preset(PRESET_KEYS[event.keycode], 2.5)
			_update_hud()
		elif event.keycode == KEY_L:
			power_on = not power_on
			IsoLights.set_group_power("grid", 1.0 if power_on else 0.0)
			for s in sprites:
				s.set_power(1.0 if power_on else 0.0)
			_update_hud()
	elif event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			_zoom(1.15)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			_zoom(1.0 / 1.15)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			_dragging = event.pressed
	elif event is InputEventMouseMotion and _dragging:
		camera.position -= event.relative / camera.zoom


func _process(delta: float) -> void:
	var dir := Vector2(
		Input.get_axis("ui_left", "ui_right") + float(Input.is_key_pressed(KEY_D)) - float(Input.is_key_pressed(KEY_A)),
		Input.get_axis("ui_up", "ui_down") + float(Input.is_key_pressed(KEY_S)) - float(Input.is_key_pressed(KEY_W)))
	camera.position += dir * 900.0 * delta / camera.zoom.x


func _zoom(factor: float) -> void:
	var z := clampf(camera.zoom.x * factor, 0.15, 2.0)
	camera.zoom = Vector2(z, z)


func _update_hud() -> void:
	hud.text = "%s: %s    %s: %s\n%s" % [
		tr("HUD_LIGHTING"), tr("PRESET_" + IsoEnv.preset_name.to_upper()),
		tr("HUD_POWER"), tr("HUD_ON") if power_on else tr("HUD_OFF"),
		tr("M0_HINT")]
