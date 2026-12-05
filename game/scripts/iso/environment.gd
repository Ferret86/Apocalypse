extends Node
## Time of day, weather and power state (autoload "IsoEnv").
## Blends between lighting presets from data/lighting_presets.json and feeds the
## global shader parameters used by iso_lit.gdshader and iso_shadow.gdshader.

const PRESETS_PATH := "res://data/lighting_presets.json"
const KEYS := ["sun_color", "sun_intensity", "amb_sky", "amb_ground", "amb_intensity",
	"fog_color", "fog_density", "fog_height", "wetness", "lamps_on",
	"window_lit_fraction", "emissive_gain", "exposure"]
const REFERENCE_SUN := 2.6     # sun intensity at which baked shadows are fully dark

var presets := {}
var current := {}
var preset_name := ""
var _from := {}
var _to := {}
var _t := 1.0
var _duration := 1.0


func _ready() -> void:
	var f := FileAccess.open(PRESETS_PATH, FileAccess.READ)
	presets = JSON.parse_string(f.get_as_text())
	presets.erase("_comment")
	RenderingServer.global_shader_parameter_set("iso_sun_dir", Iso.sun_direction())
	apply_preset("day", 0.0)


func apply_preset(name: String, duration := 2.0) -> void:
	if not presets.has(name):
		push_warning("Unknown lighting preset: %s" % name)
		return
	preset_name = name
	_from = current.duplicate() if not current.is_empty() else presets[name].duplicate()
	_to = presets[name]
	_duration = maxf(duration, 0.0001)
	_t = 0.0 if duration > 0.0 else 1.0
	if duration <= 0.0:
		_push(_to)


func _process(delta: float) -> void:
	if _t >= 1.0:
		return
	_t = minf(_t + delta / _duration, 1.0)
	var k := smoothstep(0.0, 1.0, _t)
	var mixed := {}
	for key in KEYS:
		var a = _from.get(key, _to[key])
		var b = _to[key]
		if b is Array:
			mixed[key] = [lerpf(a[0], b[0], k), lerpf(a[1], b[1], k), lerpf(a[2], b[2], k)]
		else:
			mixed[key] = lerpf(a, b, k)
	_push(mixed)


func _push(env: Dictionary) -> void:
	current = env.duplicate()
	RenderingServer.global_shader_parameter_set("iso_sun_color", _v3(env["sun_color"]) * env["sun_intensity"])
	RenderingServer.global_shader_parameter_set("iso_amb_sky", _v3(env["amb_sky"]) * env["amb_intensity"])
	RenderingServer.global_shader_parameter_set("iso_amb_ground", _v3(env["amb_ground"]) * env["amb_intensity"])
	RenderingServer.global_shader_parameter_set("iso_fog_color", _v3(env["fog_color"]))
	RenderingServer.global_shader_parameter_set("iso_fog_density", env["fog_density"])
	RenderingServer.global_shader_parameter_set("iso_fog_height", env["fog_height"])
	RenderingServer.global_shader_parameter_set("iso_wetness", env["wetness"])
	RenderingServer.global_shader_parameter_set("iso_lamps_on", env["lamps_on"])
	RenderingServer.global_shader_parameter_set("iso_window_lit", env["window_lit_fraction"])
	RenderingServer.global_shader_parameter_set("iso_emissive_gain", env["emissive_gain"])
	RenderingServer.global_shader_parameter_set("iso_exposure", env["exposure"])
	RenderingServer.global_shader_parameter_set("iso_shadow_strength",
		minf(env["sun_intensity"] / REFERENCE_SUN, 1.0))
	if has_node("/root/IsoLights"):
		IsoLights.mark_dirty()


static func _v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
