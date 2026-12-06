extends Node2D
## Showcase scene: loads a layout (data/*.json) and runs the full rendering stack.
##
## Keys: 1-6 lighting presets, R rain on/off, L power cut / restore,
##       F effects on/off (performance comparison), H hide help,
##       mouse wheel zoom, right mouse drag / WASD / arrow keys to pan.

@export_file("*.json") var layout_path := "res://data/m1_block.json"

const PRESET_KEYS := {KEY_1: "day", KEY_2: "dusk", KEY_3: "rain_dusk", KEY_4: "night",
	KEY_5: "night_rain", KEY_6: "blackout"}

var world: Node2D
var camera: Camera2D
var hud: Label
var buffers: IsoBuffers
var post: PostStack
var sprites: Array[IsoSprite] = []
var effects_on := true
var _dragging := false


func _ready() -> void:
	buffers = IsoBuffers.new()
	buffers.name = "IsoBuffers"
	add_child(buffers)

	world = Node2D.new()
	world.name = "World"
	world.y_sort_enabled = true
	add_child(world)
	buffers.attach_to_world(world)

	var f := FileAccess.open(layout_path, FileAccess.READ)
	var layout: Dictionary = JSON.parse_string(f.get_as_text())
	for inst in layout["instances"]:
		var s := IsoSprite.new()
		s.asset = inst["asset"]
		s.world_pos = Vector3(inst["pos"][0], inst["pos"][1], inst["pos"][2])
		s.window_seed = inst.get("window_seed", 0.0)
		world.add_child(s)
		sprites.append(s)

	var halos := FogLights.new()
	halos.name = "FogLights"
	add_child(halos)

	post = PostStack.new()
	post.name = "PostStack"
	add_child(post)

	camera = Camera2D.new()
	var cam: Array = layout.get("camera", [0, 0, 0])
	camera.position = Iso.world_to_canvas(Vector3(cam[0], cam[1], cam[2]))
	camera.zoom = Vector2(0.5, 0.5)
	add_child(camera)
	camera.make_current()

	var ui := CanvasLayer.new()
	ui.layer = 20
	add_child(ui)
	hud = Label.new()
	hud.position = Vector2(16, 12)
	hud.add_theme_color_override("font_color", Color(0.92, 0.9, 0.85))
	hud.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	hud.add_theme_constant_override("shadow_offset_x", 1)
	hud.add_theme_constant_override("shadow_offset_y", 1)
	ui.add_child(hud)

	RenderingServer.set_default_clear_color(Color(0.05, 0.055, 0.07))
	IsoEnv.apply_preset("night_rain", 0.0)
	_update_hud()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_L:
				if IsoLights.is_powered("grid"):
					IsoLights.cut_power("grid")
				else:
					IsoLights.restore_power("grid")
			KEY_R:
				var raining: bool = IsoEnv.current.get("rain", 0.0) > 0.05
				IsoEnv.override({"rain": 0.0 if raining else 1.0, "wetness": 0.25 if raining else 1.0},
					3.0)
			KEY_F:
				effects_on = not effects_on
				post.set_reflections(effects_on)
				post.set_grading(effects_on)
				buffers.set_shadow_steps(10 if effects_on else 0)
			KEY_H:
				hud.visible = not hud.visible
			_:
				if PRESET_KEYS.has(event.keycode):
					IsoEnv.apply_preset(PRESET_KEYS[event.keycode], 2.5)
		_update_hud.call_deferred()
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
	if hud.visible and Engine.get_frames_drawn() % 30 == 0:
		_update_hud()


func _zoom(factor: float) -> void:
	var z := clampf(camera.zoom.x * factor, 0.15, 2.0)
	camera.zoom = Vector2(z, z)


func _update_hud() -> void:
	hud.text = "%s: %s    %s: %s    %s: %s    FPS %d\n%s" % [
		tr("HUD_LIGHTING"), tr("PRESET_" + IsoEnv.preset_name.to_upper()),
		tr("HUD_POWER"), tr("HUD_ON") if IsoLights.is_powered("grid") else tr("HUD_OFF"),
		tr("HUD_EFFECTS"), tr("HUD_ON") if effects_on else tr("HUD_OFF"),
		Engine.get_frames_per_second(), tr("SHOWCASE_HINT")]
