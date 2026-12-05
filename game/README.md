# Apocalypse – Godot project

Godot **4.3 or newer** (standard build, no .NET needed yet).

## Open

1. Start Godot, choose *Import*, select `game/project.godot`.
2. The first import of the PNG assets takes a moment.
3. Press F5. This runs the M0 showcase (`scenes/m0_showcase.tscn`).

## M0 showcase controls

| Key | Action |
|---|---|
| 1-5 | Lighting: day, dusk, night, rainy night, blackout (with a smooth transition) |
| L | Power cut on/off: street lamps, door lamp and windows go dark |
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
- All player-facing text goes through `tr()` with keys in `localization/strings.csv`.
