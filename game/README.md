# Apocalypse – Godot project

Godot **4.3 or newer** (standard build, no .NET needed yet).

## Open

1. Start Godot, choose *Import*, select `game/project.godot`.
2. The first import of the PNG assets takes a moment.
3. Press F5. This runs the M1 showcase, one Old Town block (`scenes/m1_block.tscn`).
   The M0 street corner is still there as `scenes/m0_corner.tscn`.

## Showcase controls

| Key | Action |
|---|---|
| 1-6 | Lighting: day, dusk, rainy dusk, night, rainy night, blackout (smooth transition) |
| R | Rain on/off (fades over 3 s) |
| L | Power cut with brown-out flicker; windows go dark one by one. Again: power back |
| F | All effects on/off (reflections, screen-space shadows, bloom/grade) to compare cost |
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
- `scripts/fx/fog_lights.gd`: light halos and light cones in fog and rain.
- `scripts/fx/rain.gd`: GPU particle rain and splashes.
- `shaders/post_final.gdshader`: bloom, colour grade, vignette, film grain.
- All player-facing text goes through `tr()` with keys in `localization/strings.csv`.
