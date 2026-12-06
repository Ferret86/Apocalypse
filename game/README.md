# Apocalypse – Godot project

Godot **4.3 or newer** (standard build, no .NET needed yet).

## Open

1. Start Godot, choose *Import*, select `game/project.godot`.
2. The first import of the PNG assets takes a moment.
3. Press F5. This runs the M1 showcase, one Old Town block (`scenes/m1_block.tscn`).
   The M0 street corner is still there as `scenes/m0_corner.tscn`.
4. **M2 stress test:** open `scenes/m2_district.tscn` and press F6. About 1 x 1 km of
   Old Town (7,400 sprites, about 3,000 lights) streams in around the camera.
   Press **B** for the benchmark flight (see below).

## Benchmark (M2)

`B` in the district scene flies the same route at three zoom levels (near, mid, far,
14 s each) and records frame rate, slowest frames, draw calls, video memory, visible
lights and loaded sprites. The report is printed and saved as
`user://benchmark_<date>_<time>.txt`; on Windows that is
`%APPDATA%\Godot\app_userdata\Apocalypse\`. Target (GAME_DESIGN 8.4): every zoom
level at 30 fps or more on a Steam Deck, video memory below 2 GB.

## Texture import settings

`tools/godot/import_settings.py` writes the `.import` files: colour, normal, emissive
and shadow textures are GPU-compressed (BC7) with mipmaps; height and material
textures stay lossless without mipmaps (they hold exact numbers). Run it again after
rendering new assets, before Godot imports them.

## Showcase controls

| Key | Action |
|---|---|
| 1-6 | Lighting: day, dusk, rainy dusk, night, rainy night, blackout (smooth transition) |
| R | Rain on/off (fades over 3 s) |
| L | Power cut with brown-out flicker; windows go dark one by one. Again: power back |
| F | All effects on/off (reflections, screen-space shadows, bloom/grade) to compare cost |
| B | Benchmark flight (district scene only) |
| H | Hide the help line |
| Mouse wheel | Zoom |
| Right mouse drag, WASD, arrow keys | Pan |

## How it works

- `scripts/iso/iso.gd` (autoload `Iso`): projection world metres to canvas pixels.
- `scripts/iso/iso_sprite.gd` (`IsoSprite`): loads one asset folder, places it, sets up
  the lit material, the ground shadow and the asset's lights.
- `shaders/iso_lit.gdshader`: reconstructs the 3D position of every pixel from its height
  and lights it with sun/moon, point lights, wetness, sky reflection, windows and fog.
- `scripts/iso/light_manager.gd` (autoload `IsoLights`): all point lights live in a small
  float texture; power groups switch whole districts off.
- `scripts/iso/environment.gd` (autoload `IsoEnv`): lighting presets from
  `data/lighting_presets.json`, blended over time.
- `scripts/iso/iso_buffers.gd` (`IsoBuffers`): a half-resolution height buffer of the
  whole screen (one proxy sprite per asset on visibility layer 2). Used for screen-space
  shadows of lamps and sun and for puddle reflections.
- `shaders/post_reflect.gdshader`: puddle reflections. In this projection a mirrored ray
  goes straight up on screen, so the search is a short vertical march.
- `scripts/iso/world_streamer.gd` (`WorldStreamer`): loads large layouts chunk by chunk
  around the camera (60 m chunks, a limited number of sprites per frame).
- Lights are culled per screen tile of 128 px (`light_manager.gd`): every pixel only
  evaluates up to 8 lights, so the map can hold thousands of lamps.
- Zoom levels: near = all effects, mid = fewer shadow steps, far = no screen-space
  shadows and reflections.
- `scripts/tools/benchmark.gd`: the benchmark flight.
- `scripts/fx/fog_lights.gd`: light halos and light cones in fog and rain.
- `scripts/fx/rain.gd`: GPU particle rain and splashes.
- `shaders/post_final.gdshader`: bloom, colour grade, vignette, film grain.
- All player-facing text goes through `tr()` with keys in `localization/strings.csv`.
