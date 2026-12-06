extends Node
## Time of day, weather and grading (autoload "IsoEnv").
## Blends between lighting presets from data/lighting_presets.json and feeds the
## global shader parameters used by the iso_* and post_* shaders.

signal changed

const PRESETS_PATH := "res://data/lighting_presets.json"
const REFERENCE_SUN := 2.6     # sun intensity at which baked shadows are fully dark
const DEFAULTS := {
	"sun_color": [1.0, 1.0, 1.0], "sun_intensity": 1.0,
	"amb_sky": [0.3, 0.35, 0.45], "amb_ground": [0.1, 0.1, 0.1], "amb_intensity": 1.0,
	"fog_color": [0.5, 0.5, 0.55], "fog_density": 0.0, "fog_height": 15.0,
	"wetness": 0.0, "rain": 0.0, "lamps_on": 0.0, "window_lit_fraction": 0.0,
	"emissive_gain": 0.0, "exposure": 1.0, "halo": 0.0,
	"bloom": 0.3, "bloom_threshold": 0.7, "saturation": 1.0, "contrast": 1.0,
	"tint": [1.0, 1.0, 1.0], "lift": [0.0, 0.0, 0.0], "grain": 0.03, "vignette": 0.3,
}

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
	for k in presets:
		var full := DEFAULTS.duplicate(true)
		full.merge(presets[k], true)
		presets[k] = full
	RenderingServer.global_shader_parameter_set("iso_sun_dir", Iso.sun_direction())
	apply_preset("day", 0.0)


func apply_preset(name: String, duration := 2.0) -> void:
	if not presets.has(name):
		push_warning("Unknown lighting preset: %s" % name)
		return
	preset_name = name
	_from = current.duplicate(true) if not current.is_empty() else presets[name].duplicate(true)
	_to = presets[name]
	_duration = maxf(duration, 0.0001)
	_t = 0.0 if duration > 0.0 else 1.0
	if duration <= 0.0:
		_push(_to)


## Change single values on top of the current state (e.g. rain on/off).
func override(values: Dictionary, duration := 2.0) -> void:
	_from = current.duplicate(true)
	_to = current.duplicate(true)
	_to.merge(values, true)
	_duration = maxf(duration, 0.0001)
	_t = 0.0


func _process(delta: float) -> void:
	if _t >= 1.0:
		return
	_t = minf(_t + delta / _duration, 1.0)
	var k := smoothstep(0.0, 1.0, _t)
	var mixed := {}
	for key in DEFAULTS:
		var a = _from.get(key, _to[key])
		var b = _to[key]
		if b is Array:
			mixed[key] = [lerpf(a[0], b[0], k), lerpf(a[1], b[1], k), lerpf(a[2], b[2], k)]
		else:
			mixed[key] = lerpf(a, b, k)
	_push(mixed)


func _push(env: Dictionary) -> void:
	current = env.duplicate(true)
	var g := func(n: String, v): RenderingServer.global_shader_parameter_set(n, v)
	g.call("iso_sun_color", _v3(env["sun_color"]) * env["sun_intensity"])
	g.call("iso_amb_sky", _v3(env["amb_sky"]) * env["amb_intensity"])
	g.call("iso_amb_ground", _v3(env["amb_ground"]) * env["amb_intensity"])
	g.call("iso_fog_color", _v3(env["fog_color"]))
	g.call("iso_fog_density", env["fog_density"])
	g.call("iso_fog_height", env["fog_height"])
	g.call("iso_wetness", env["wetness"])
	g.call("iso_rain", env["rain"])
	g.call("iso_lamps_on", env["lamps_on"])
	g.call("iso_window_lit", env["window_lit_fraction"])
	g.call("iso_emissive_gain", env["emissive_gain"])
	g.call("iso_exposure", env["exposure"])
	g.call("iso_shadow_strength", minf(env["sun_intensity"] / REFERENCE_SUN, 1.0))
	g.call("iso_bloom", env["bloom"])
	g.call("iso_bloom_threshold", env["bloom_threshold"])
	g.call("iso_saturation", env["saturation"])
	g.call("iso_contrast", env["contrast"])
	g.call("iso_tint", _v3(env["tint"]))
	g.call("iso_lift", _v3(env["lift"]))
	g.call("iso_grain", env["grain"])
	g.call("iso_vignette", env["vignette"])
	if has_node("/root/IsoLights"):
		IsoLights.mark_dirty()
	changed.emit()


static func _v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
