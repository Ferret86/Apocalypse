class_name WorldStreamer
extends Node
## Streams a large instance list (compact layout, see tools/map/gen_district.py) in
## and out around the camera. Instances are bucketed into square world chunks; a
## chunk is loaded when its screen footprint comes near the view and unloaded with
## some hysteresis once it is well outside. Spawning is spread over frames so
## scrolling never stalls.

@export var chunk_size_m := 60.0
@export var load_margin_px := 600.0       ## screen pixels around the view that load
@export var unload_margin_px := 1400.0    ## further out than this, chunks unload
@export var spawn_budget := 60            ## instances created per frame at most

var world: Node2D
var assets: PackedStringArray
var _chunks := {}            # Vector2i -> {"rows": Array, "rect": Rect2 (canvas), "nodes": Array}
var _loaded := {}            # Vector2i -> true
var _queue: Array = []       # [chunk key, row index, chunk generation] still to spawn

## Statistics for the benchmark HUD.
var stat_chunks := 0
var stat_instances := 0


func setup(layout: Dictionary, target: Node2D) -> void:
	world = target
	assets = PackedStringArray(layout["assets"])
	for row in layout["rows"]:
		var key := Vector2i(floori(row[1] / chunk_size_m), floori(row[2] / chunk_size_m))
		if not _chunks.has(key):
			var c0 := Vector3(key.x * chunk_size_m, key.y * chunk_size_m, 0.0)
			_chunks[key] = {"rows": [], "nodes": [], "rect": _canvas_rect(c0), "gen": 0}
		_chunks[key]["rows"].append(row)


## Canvas rect of a chunk including everything that can stand on it (40 m tall)
## and the ground pieces that overhang its border.
func _canvas_rect(c0: Vector3) -> Rect2:
	var s := chunk_size_m
	var r := Rect2(Iso.world_to_canvas(c0), Vector2.ZERO)
	for dx in [-8.0, s + 8.0]:
		for dy in [-8.0, s + 8.0]:
			for z in [0.0, 40.0]:
				r = r.expand(Iso.world_to_canvas(c0 + Vector3(dx, dy, z)))
	return r


func _process(_delta: float) -> void:
	if world == null:
		return
	var vp := get_viewport()
	var ct := vp.canvas_transform
	var inv := ct.affine_inverse()
	var size := vp.get_visible_rect().size
	var zoom := ct.x.x
	var view := Rect2(inv * Vector2.ZERO, size / zoom)
	var near := view.grow(load_margin_px / zoom)
	var far := view.grow(unload_margin_px / zoom)

	for key in _chunks:
		var ch: Dictionary = _chunks[key]
		var inside: bool = (ch["rect"] as Rect2).intersects(near)
		if inside and not _loaded.has(key):
			_loaded[key] = true
			for i in ch["rows"].size():
				_queue.append([key, i, ch["gen"]])
		elif _loaded.has(key) and not (ch["rect"] as Rect2).intersects(far):
			_unload(key)

	var budget := spawn_budget
	while budget > 0 and not _queue.is_empty():
		var job: Array = _queue.pop_front()
		if not _loaded.has(job[0]) or _chunks[job[0]]["gen"] != job[2]:
			continue    # chunk was unloaded (and maybe reloaded) meanwhile
		_spawn(job[0], _chunks[job[0]]["rows"][job[1]])
		budget -= 1
	stat_chunks = _loaded.size()


func _spawn(key: Vector2i, row: Array) -> void:
	var s := IsoSprite.new()
	s.asset = assets[int(row[0])]
	s.world_pos = Vector3(row[1], row[2], row[3])
	s.window_seed = row[4]
	s.tint = Color(row[5], row[6], row[7])
	world.add_child(s)
	_chunks[key]["nodes"].append(s)
	stat_instances += 1


func _unload(key: Vector2i) -> void:
	_loaded.erase(key)
	var ch: Dictionary = _chunks[key]
	ch["gen"] += 1
	for n in ch["nodes"]:
		if is_instance_valid(n):
			n.queue_free()
			stat_instances -= 1
	ch["nodes"].clear()


func is_idle() -> bool:
	return _queue.is_empty()
