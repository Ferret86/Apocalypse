class_name RainFX
extends CanvasLayer
## Screen-space rain: falling streaks and small splashes. Intensity follows the
## preset's 'rain' value. GPU particles only, nothing per drop on the CPU.

const MAX_DROPS := 2400
const MAX_SPLASHES := 700

var _drops: GPUParticles2D
var _splashes: GPUParticles2D
var _size := Vector2.ZERO


func _ready() -> void:
	layer = 11
	_drops = GPUParticles2D.new()
	_drops.amount = MAX_DROPS
	_drops.lifetime = 0.7
	_drops.preprocess = 1.0
	_drops.texture = _streak_texture()
	var dm := ParticleProcessMaterial.new()
	dm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	dm.direction = Vector3(0.1, 1.0, 0.0)
	dm.spread = 2.0
	dm.initial_velocity_min = 1700.0
	dm.initial_velocity_max = 2300.0
	dm.gravity = Vector3.ZERO
	dm.scale_min = 0.5
	dm.scale_max = 1.1
	dm.particle_flag_align_y = true
	dm.color = Color(0.75, 0.8, 0.9, 0.32)
	_drops.process_material = dm
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_drops.material = add
	add_child(_drops)

	_splashes = GPUParticles2D.new()
	_splashes.amount = MAX_SPLASHES
	_splashes.lifetime = 0.22
	_splashes.texture = _ring_texture()
	var sm := ParticleProcessMaterial.new()
	sm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	sm.gravity = Vector3.ZERO
	sm.initial_velocity_min = 0.0
	sm.initial_velocity_max = 0.0
	var curve := Curve.new()
	curve.add_point(Vector2(0.0, 0.2))
	curve.add_point(Vector2(1.0, 1.0))
	var ct := CurveTexture.new()
	ct.curve = curve
	sm.scale_curve = ct
	sm.scale_min = 0.6
	sm.scale_max = 1.2
	var fade := Gradient.new()
	fade.set_color(0, Color(0.8, 0.85, 0.95, 0.5))
	fade.set_color(1, Color(0.8, 0.85, 0.95, 0.0))
	var ft := GradientTexture1D.new()
	ft.gradient = fade
	sm.color_ramp = ft
	_splashes.process_material = sm
	_splashes.material = add
	add_child(_splashes)
	IsoEnv.changed.connect(_on_env)
	_on_env()


func _process(_delta: float) -> void:
	var s := get_viewport().get_visible_rect().size
	if s == _size:
		return
	_size = s
	var dm := _drops.process_material as ParticleProcessMaterial
	_drops.position = Vector2(s.x * 0.5, -120.0)
	dm.emission_box_extents = Vector3(s.x * 0.6, 20.0, 0.0)
	_drops.lifetime = (s.y + 240.0) / 2000.0
	var sm := _splashes.process_material as ParticleProcessMaterial
	_splashes.position = s * 0.5
	sm.emission_box_extents = Vector3(s.x * 0.5, s.y * 0.5, 0.0)


func _on_env() -> void:
	var r: float = IsoEnv.current.get("rain", 0.0)
	_drops.emitting = r > 0.01
	_splashes.emitting = r > 0.01
	_drops.amount_ratio = clampf(r, 0.0, 1.0)
	_splashes.amount_ratio = clampf(r, 0.0, 1.0)


static func _streak_texture() -> Texture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 0))
	g.set_color(1, Color(1, 1, 1, 1))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = 2
	t.height = 44
	t.fill_from = Vector2(0.5, 0.0)
	t.fill_to = Vector2(0.5, 1.0)
	return t


static func _ring_texture() -> Texture2D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.6, 0.8, 1.0])
	g.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0), Color(1, 1, 1, 1),
		Color(1, 1, 1, 0)])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = 24
	t.height = 12
	return t
