extends Node
## Collects all point lights of the world (autoload "IsoLights").
##
## The map can hold thousands of lights. Every frame only the lights that can reach
## the visible screen are uploaded (at most MAX_VISIBLE), and the screen is split
## into tiles of TILE_PX pixels with a list of at most TILE_SLOTS lights each.
## iso_lit.gdshader only evaluates the lights of its pixel's tile.
##
## iso_lights (float texture), texel layout per visible light i (row i):
##   (0, i) = position.xyz (world metres), radius
##   (1, i) = colour * energy (linear), flags (1 = downward cone, e.g. cobra head)
## iso_light_tiles (RGBA8), per tile two texels = 8 slots, value = light index + 1
##   (0 = empty slot). Tile (tx, ty) lives at texels (2*tx, ty) and (2*tx + 1, ty).
##
## Lights belong to a power group. cut_power() plays the "lights out" sequence:
## the grid browns out, lamps flicker and die, windows go dark one by one.

signal power_changed(group: String, value: float)
signal lights_updated

const MAX_VISIBLE := 255
const TILE_PX := 128.0
const TILE_SLOTS := 8
const CELL_M := 32.0              # spatial hash cell for culling
const CUT_DURATION := 2.4
const RESTORE_DURATION := 1.6

var _lights: Array[Dictionary] = []
var _free: Array[int] = []
var _grid := {}                   # Vector2i cell -> Array[int] light handles
var _max_radius := 1.0
var _power := {}                  # group -> current 0..1 (includes flicker)
var _sequences := {}              # group -> {"t": float, "cut": bool}
var _image: Image
var _texture: ImageTexture
var _tile_texture: ImageTexture
var _tile_size := Vector2i.ZERO
var _visible: Array[Dictionary] = []
var _dirty := true
var _last_view := Transform2D()
var _last_size := Vector2.ZERO
var _rng := RandomNumberGenerator.new()

## Statistics for the benchmark HUD.
var stat_visible := 0
var stat_max_per_tile := 0


func _ready() -> void:
	_image = Image.create(2, MAX_VISIBLE, false, Image.FORMAT_RGBAF)
	_texture = ImageTexture.create_from_image(_image)
	RenderingServer.global_shader_parameter_set("iso_lights", _texture)
	RenderingServer.global_shader_parameter_set("iso_light_count", 0)
	_resize_tiles(Vector2i(16, 9))


## Returns a handle for later updates.
func add_light(world_pos: Vector3, color: Color, energy: float, radius: float,
		cone := false, group := "grid") -> int:
	var l := {"pos": world_pos, "color": color, "energy": energy, "radius": radius,
		"cone": cone, "group": group, "enabled": true, "seed": _rng.randf() * 100.0}
	var handle: int
	if _free.is_empty():
		handle = _lights.size()
		_lights.append(l)
	else:
		handle = _free.pop_back()
		_lights[handle] = l
	var cell := _cell_of(world_pos)
	if not _grid.has(cell):
		_grid[cell] = []
	_grid[cell].append(handle)
	_max_radius = maxf(_max_radius, radius)
	_dirty = true
	return handle


func remove_light(handle: int) -> void:
	if handle < 0 or handle >= _lights.size() or _lights[handle].is_empty():
		return
	var cell := _cell_of(_lights[handle]["pos"])
	if _grid.has(cell):
		_grid[cell].erase(handle)
		if _grid[cell].is_empty():
			_grid.erase(cell)
	_lights[handle] = {}
	_free.append(handle)
	_dirty = true


func set_light_enabled(handle: int, enabled: bool) -> void:
	_lights[handle]["enabled"] = enabled
	_dirty = true


func get_light_count() -> int:
	return _lights.size() - _free.size()


func get_group_power(group: String) -> float:
	return _power.get(group, 1.0)


func set_group_power(group: String, value: float) -> void:
	_sequences.erase(group)
	_apply_power(group, clampf(value, 0.0, 1.0))


func is_powered(group: String) -> bool:
	if _sequences.has(group):
		return not _sequences[group]["cut"]
	return get_group_power(group) > 0.5


func cut_power(group := "grid") -> void:
	_sequences[group] = {"t": 0.0, "cut": true}


func restore_power(group := "grid") -> void:
	_sequences[group] = {"t": 0.0, "cut": false}


## Active lights near the screen with their effective energy (fog halos etc.).
func get_active_lights() -> Array[Dictionary]:
	return _visible


func mark_dirty() -> void:
	_dirty = true


func _process(delta: float) -> void:
	_run_sequences(delta)
	var vp := get_viewport()
	var ct := vp.canvas_transform
	var size := vp.get_visible_rect().size
	if not _dirty and ct == _last_view and size == _last_size:
		return
	_dirty = false
	_last_view = ct
	_last_size = size
	_cull(ct, size)
	_build_tiles(ct, size)
	lights_updated.emit()


# --------------------------------------------------------------------------- culling

func _cell_of(p: Vector3) -> Vector2i:
	return Vector2i(floori(p.x / CELL_M), floori(p.y / CELL_M))


func _cull(ct: Transform2D, size: Vector2) -> void:
	_visible.clear()
	var lamps_on: float = IsoEnv.current.get("lamps_on", 1.0)
	var inv := ct.affine_inverse()
	var margin := _max_radius * Iso.PPM
	var c0 := inv * Vector2.ZERO - Vector2(margin, margin)
	var c1 := inv * size + Vector2(margin, margin)
	# world AABB of the visible canvas rect for heights 0..12 m (lights hang low)
	var mn := Vector2(INF, INF)
	var mx := Vector2(-INF, -INF)
	for c in [c0, Vector2(c1.x, c0.y), c1, Vector2(c0.x, c1.y)]:
		for z in [0.0, 12.0]:
			var w := Iso.canvas_to_world(c, z)
			mn = mn.min(Vector2(w.x, w.y))
			mx = mx.max(Vector2(w.x, w.y))
	var canvas_rect := Rect2(c0, c1 - c0)
	var n := 0
	for cx in range(floori(mn.x / CELL_M), floori(mx.x / CELL_M) + 1):
		for cy in range(floori(mn.y / CELL_M), floori(mx.y / CELL_M) + 1):
			var cell := Vector2i(cx, cy)
			if not _grid.has(cell):
				continue
			for h in _grid[cell]:
				var l: Dictionary = _lights[h]
				var e: float = l["energy"] * get_group_power(l["group"]) * lamps_on
				if not l["enabled"] or e <= 0.001:
					continue
				var cp := Iso.world_to_canvas(l["pos"])
				var r: float = l["radius"] * Iso.PPM
				if not canvas_rect.grow(r - margin).has_point(cp):
					continue
				if n >= MAX_VISIBLE:
					break
				var p: Vector3 = l["pos"]
				var col: Color = l["color"]
				_image.set_pixel(0, n, Color(p.x, p.y, p.z, l["radius"]))
				_image.set_pixel(1, n, Color(col.r * e, col.g * e, col.b * e,
					1.0 if l["cone"] else 0.0))
				_visible.append({"pos": p, "color": col, "energy": e, "cone": l["cone"],
					"radius": l["radius"], "canvas": cp})
				n += 1
	_texture.update(_image)
	stat_visible = n
	RenderingServer.global_shader_parameter_set("iso_light_count", n)


func _resize_tiles(tiles: Vector2i) -> void:
	_tile_size = tiles
	var img := Image.create(tiles.x * 2, tiles.y, false, Image.FORMAT_RGBA8)
	_tile_texture = ImageTexture.create_from_image(img)
	RenderingServer.global_shader_parameter_set("iso_light_tiles", _tile_texture)


func _build_tiles(ct: Transform2D, size: Vector2) -> void:
	var tiles := Vector2i(ceili(size.x / TILE_PX), ceili(size.y / TILE_PX))
	if tiles != _tile_size:
		_resize_tiles(tiles)
	var count := tiles.x * tiles.y
	var score := PackedFloat32Array()
	score.resize(count * TILE_SLOTS)
	score.fill(0.0)
	var slot := PackedByteArray()
	slot.resize(count * TILE_SLOTS)
	slot.fill(0)
	var zoom := ct.x.x
	stat_max_per_tile = 0
	for i in _visible.size():
		var l: Dictionary = _visible[i]
		var sp: Vector2 = ct * (l["canvas"] as Vector2)
		var r: float = l["radius"] * Iso.PPM * zoom
		var tx0 := maxi(floori((sp.x - r) / TILE_PX), 0)
		var tx1 := mini(floori((sp.x + r) / TILE_PX), tiles.x - 1)
		var ty0 := maxi(floori((sp.y - r) / TILE_PX), 0)
		var ty1 := mini(floori((sp.y + r) / TILE_PX), tiles.y - 1)
		for ty in range(ty0, ty1 + 1):
			for tx in range(tx0, tx1 + 1):
				# importance: energy over squared distance to the tile centre
				var centre := (Vector2(tx, ty) + Vector2(0.5, 0.5)) * TILE_PX
				var d := maxf(centre.distance_to(sp) / (Iso.PPM * zoom) - TILE_PX * 0.7 / (Iso.PPM * zoom), 0.0)
				if d > l["radius"]:
					continue
				var s: float = l["energy"] / (d * d + 1.0)
				var base := (ty * tiles.x + tx) * TILE_SLOTS
				var weakest := 0
				for k in TILE_SLOTS:
					if score[base + k] < score[base + weakest]:
						weakest = k
				if s > score[base + weakest]:
					score[base + weakest] = s
					slot[base + weakest] = i + 1
	for t in count:
		var used := 0
		for k in TILE_SLOTS:
			if slot[t * TILE_SLOTS + k] > 0:
				used += 1
		stat_max_per_tile = maxi(stat_max_per_tile, used)
	# layout: row ty, texel 2*tx holds slots 0-3, texel 2*tx+1 slots 4-7 -> same byte order
	var img := Image.create_from_data(tiles.x * 2, tiles.y, false, Image.FORMAT_RGBA8, slot)
	_tile_texture.update(img)


# --------------------------------------------------------------------------- power

func _run_sequences(delta: float) -> void:
	for group in _sequences.keys():
		var seq: Dictionary = _sequences[group]
		seq["t"] += delta
		var t: float = seq["t"]
		var v: float
		if seq["cut"]:
			# brown-out: dips and flickers, then dies
			var k := t / CUT_DURATION
			var base := 1.0 - smoothstep(0.55, 1.0, k)
			var flick := 1.0 if _rng.randf() > 0.35 + 0.4 * k else _rng.randf_range(0.05, 0.4)
			v = base * flick
			if t >= CUT_DURATION:
				v = 0.0
				_sequences.erase(group)
		else:
			# power comes back: a few hesitant flashes, then steady
			var k := t / RESTORE_DURATION
			v = smoothstep(0.0, 1.0, k)
			if k < 0.7 and _rng.randf() < 0.5:
				v *= _rng.randf_range(0.0, 0.5)
			if t >= RESTORE_DURATION:
				v = 1.0
				_sequences.erase(group)
		_apply_power(group, v)


func _apply_power(group: String, value: float) -> void:
	if is_equal_approx(get_group_power(group), value):
		return
	_power[group] = value
	_dirty = true
	power_changed.emit(group, value)
