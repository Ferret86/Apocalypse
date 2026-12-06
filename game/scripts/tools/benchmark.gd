class_name Benchmark
extends Node
## Automatic camera flight over a streamed layout (M2 stress test, GAME_DESIGN 8.4).
## Flies the same route at every zoom tier and records frame times, draw calls,
## video memory, visible lights and streamed sprites. The report is written to
## user://benchmark_<date>_<time>.txt (Windows: %APPDATA%/Godot/app_userdata/Apocalypse/).

signal finished(report_path: String)

const SEGMENTS := [
	{"name": "near", "zoom": 0.6, "seconds": 14.0},
	{"name": "mid", "zoom": 0.3, "seconds": 14.0},
	{"name": "far", "zoom": 0.14, "seconds": 14.0},
]
const SPEED_SCREEN_PX := 420.0      ## scroll speed in screen pixels per second
const WARMUP_MAX := 12.0            ## wait at most this long for streaming before a segment

var _show: Node
var _segment := -1
var _t := 0.0
var _warmup := 0.0
var _start := Vector2.ZERO
var _dir := Vector2.ZERO
var _frames := PackedFloat32Array()
var _draws := 0.0
var _lights := 0.0
var _sprites := 0.0
var _vmem_max := 0.0
var _results: Array[Dictionary] = []


func start(showcase: Node) -> void:
	_show = showcase
	var cam: Camera2D = _show.camera
	_start = cam.position
	# diagonal across the district: towards north-east in the world is "up-right"
	_dir = Iso.world_to_canvas(Vector3(1, 1, 0)).normalized()
	_next_segment()


func progress_text() -> String:
	if _segment < 0 or _segment >= SEGMENTS.size():
		return ""
	var seg: Dictionary = SEGMENTS[_segment]
	if _warmup >= 0.0:
		return "%s (%d/%d), loading" % [seg["name"], _segment + 1, SEGMENTS.size()]
	return "%s (%d/%d) %.0f s" % [seg["name"], _segment + 1, SEGMENTS.size(), seg["seconds"] - _t]


func _next_segment() -> void:
	_segment += 1
	if _segment >= SEGMENTS.size():
		_finish()
		return
	var seg: Dictionary = SEGMENTS[_segment]
	var cam: Camera2D = _show.camera
	cam.zoom = Vector2(seg["zoom"], seg["zoom"])
	cam.position = _start - _dir * SPEED_SCREEN_PX * seg["seconds"] * 0.5 / seg["zoom"]
	_t = 0.0
	_warmup = 0.0
	_frames.clear()
	_draws = 0.0
	_lights = 0.0
	_sprites = 0.0
	_vmem_max = 0.0


func _process(delta: float) -> void:
	if _segment < 0 or _segment >= SEGMENTS.size():
		return
	var seg: Dictionary = SEGMENTS[_segment]
	if _warmup >= 0.0:
		_warmup += delta
		var s: WorldStreamer = _show.streamer
		if (s.is_idle() and _warmup > 1.0) or _warmup > WARMUP_MAX:
			_warmup = -1.0
		return
	var cam: Camera2D = _show.camera
	cam.position += _dir * SPEED_SCREEN_PX * delta / seg["zoom"]
	_t += delta
	_frames.append(delta * 1000.0)
	_draws += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	_lights += IsoLights.stat_visible
	_sprites += (_show.streamer as WorldStreamer).stat_instances
	_vmem_max = maxf(_vmem_max, Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED))
	if _t >= seg["seconds"]:
		_results.append(_summarise(seg))
		_next_segment()


func _summarise(seg: Dictionary) -> Dictionary:
	var n := maxi(_frames.size(), 1)
	var sorted := _frames.duplicate()
	sorted.sort()
	var total := 0.0
	for f in _frames:
		total += f
	var avg_ms := total / n
	return {
		"name": seg["name"], "zoom": seg["zoom"], "frames": _frames.size(),
		"avg_fps": 1000.0 / maxf(avg_ms, 0.001),
		"avg_ms": avg_ms,
		"p99_ms": sorted[clampi(int(n * 0.99), 0, n - 1)] if _frames.size() > 0 else 0.0,
		"max_ms": sorted[n - 1] if _frames.size() > 0 else 0.0,
		"draw_calls": _draws / n,
		"lights": _lights / n,
		"sprites": _sprites / n,
		"vmem_mb": _vmem_max / 1048576.0,
	}


func _finish() -> void:
	var lines := PackedStringArray()
	var size := get_viewport().get_visible_rect().size
	lines.append("Apocalypse benchmark (M2 stress test)")
	lines.append("Date: %s" % Time.get_datetime_string_from_system(false, true))
	lines.append("Godot: %s" % Engine.get_version_info()["string"])
	lines.append("OS: %s   CPU: %s (%d threads)" % [OS.get_name(), OS.get_processor_name(),
		OS.get_processor_count()])
	lines.append("GPU: %s / %s" % [RenderingServer.get_video_adapter_vendor(),
		RenderingServer.get_video_adapter_name()])
	lines.append("Resolution: %dx%d   Lighting: %s   Lights on map: %d" % [size.x, size.y,
		IsoEnv.preset_name, IsoLights.get_light_count()])
	lines.append("")
	lines.append("tier  zoom  avg fps  avg ms  99%% ms  max ms  draws  lights  sprites  vram MB")
	for r in _results:
		lines.append("%-5s %4.2f  %7.1f  %6.2f  %6.2f  %6.1f  %5.0f  %6.1f  %7.0f  %7.0f" % [
			r["name"], r["zoom"], r["avg_fps"], r["avg_ms"], r["p99_ms"], r["max_ms"],
			r["draw_calls"], r["lights"], r["sprites"], r["vmem_mb"]])
	lines.append("")
	lines.append("Pass (GAME_DESIGN 8.4): every tier >= 30 fps on Steam Deck, video memory < 2048 MB.")
	var report := "\n".join(lines)
	var stamp := Time.get_datetime_string_from_system(false, false).replace(":", "").replace("-", "").replace("T", "_")
	var path := "user://benchmark_%s.txt" % stamp
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f:
		f.store_string(report)
		f.close()
	print(report)
	print(tr("BENCHMARK_DONE") % ProjectSettings.globalize_path(path))
	finished.emit(ProjectSettings.globalize_path(path))
	queue_free()
