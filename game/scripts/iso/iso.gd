extends Node
## Isometric projection helpers (autoload "Iso").
## Must match tools/blender/iso/config.py and the constants in shaders/iso_lit.gdshader.
##
## World space: metres, X = east, Y = north, Z = up.
## Canvas space: Godot 2D pixels at zoom 1:1, y pointing down.

const TILE_SIZE_M := 2.0
const TILE_WIDTH_PX := 256.0
const PPM := 90.50966799187809          # pixels per metre (TILE_WIDTH_PX / (2 * 2 * cos45))
const C45 := 0.7071067811865476
const AXIS_R := Vector3(C45, C45, 0.0)                   # screen right
const AXIS_U := Vector3(-0.35355339, 0.35355339, 0.8660254)  # screen up
const AXIS_F := Vector3(0.61237244, -0.61237244, 0.5)    # towards the camera

## Direction TOWARDS the sun (baked into every asset's shadows - never change at runtime).
const SUN_AZIMUTH_DEG := 215.0
const SUN_ELEVATION_DEG := 40.0


static func sun_direction() -> Vector3:
	var az := deg_to_rad(SUN_AZIMUTH_DEG)
	var el := deg_to_rad(SUN_ELEVATION_DEG)
	return Vector3(cos(el) * sin(az), cos(el) * cos(az), sin(el))


static func world_to_canvas(p: Vector3) -> Vector2:
	return Vector2(PPM * p.dot(AXIS_R), -PPM * p.dot(AXIS_U))


## Inverse projection for a known height (e.g. z = 0 for the ground under the mouse).
static func canvas_to_world(c: Vector2, z := 0.0) -> Vector3:
	var s := c.x / (PPM * C45)
	var t := (-c.y / PPM - AXIS_U.z * z) / (0.5 * C45)
	return Vector3((s - t) * 0.5, (s + t) * 0.5, z)
