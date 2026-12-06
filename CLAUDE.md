# Apocalypse – Übergabe für Claude

Diese Datei liest Claude Code beim Start automatisch. Sie fasst zusammen, wo das
Projekt steht. Der vollständige Chatverlauf der ersten Sitzung liegt in
`docs/chat/verlauf_2026-12-05_bis_06.md`.

## Projekt

- Isometrische Zombie-Apokalypse-Simulation. **Der Spieler steuert die Zombies** und will die
  Menschheit ausrotten. Start: Wahl von Patient Zero.
- Schauplatz: die fiktive US-Hafenstadt **Port Halloway** (mit H) und das Halloway County
  (12 × 12 km). Dazu gehören Atlantikküste und Bucht, Hafen, großes Industriegebiet, eine Bahnlinie
  vom Hafen aus der Karte und eine Interstate mit Hängebrücke über die Bucht.
- Gebäude sind nicht begehbar. Engine: **Godot 4** (PC des Nutzers: `F:\programme\godot`).
  Ziel: Steam-Release, Steam Deck als Leistungsmaßstab.
- Grafikziel: Qualität der Blender-Referenz (Licht, Nebel, Regen, Pfützen,
  Nachbearbeitung) bei möglichst wenig Leistung.

## Regeln

- Mit dem Nutzer **Deutsch** sprechen; Planungsdokumente auf Deutsch.
- Spieltexte **Englisch**, immer über `tr()`-Schlüssel in `game/localization/strings.csv`.
- Keine fremden Assets: alles entsteht aus Python-Generatoren in `tools/blender/`.
- Keine Spiele oder Figuren nachbauen. Es entsteht ein eigenes Spiel.
- Shader-Mathematik in `game/shaders/iso_lit.gdshader` und `tools/preview/compose.py` gleich halten.

## Technik in Kürze

- Vorgerenderte Isometrie, Projektion 2:1 (Kamera X 60°, Z 45°, orthografisch).
  1 Kachel = 2 m = 256 px, PPM = 90.50966799 px/m. Welt: X Ost, Y Nord, Z oben.
  Sichtbar sind Süd- und Ostseiten.
- Jedes Asset hat diese Kanäle:
  - albedo (mit gebackener Umgebungsverdeckung)
  - Kamera-Normalen
  - Höhe (16 Bit, verteilt auf R und G)
  - Material (R Rauheit, G Pfützen, B Fenster-ID, A Sonnensicht)
  - Leuchten
  - Schatten
  - meta.json
- Die Sonne ist fest (Azimut 215°, Höhe 40°). Nur Farbe und Stärke wechseln.
- Der Shader rekonstruiert pro Pixel die 3D-Position und berechnet daraus Sonne,
  Lampen, Nässe, Nebel und Fenster.
- Ein Höhenpuffer des Bildschirms liefert die Bildschirm-Schatten und die Pfützen-Spiegelungen.
- Lichter werden pro Bildschirm-Kachel (128 px) gefiltert, höchstens 8 pro Pixel.
- Große Karten werden in 60-m-Chunks nachgeladen (`world_streamer.gd`).
- Details: `docs/GAME_DESIGN.md` (v0.4), `game/README.md`, `tools/README.md`.

## Stand (06.12.2026)

- **M0** fertig: Pipeline und Licht.
- **M1** fertig: Altstadt-Block, Regen, Nebel, Pfützen, Stromausfall
  (`game/scenes/m1_block.tscn`).
- **M2 Teil 1** fertig: Belastungstest-Viertel von 1 × 1 km (`game/scenes/m2_district.tscn`,
  Taste B = Benchmark), kachelbare Bodenstücke, Streaming, Zoomstufen, Texturkompression.
- **Wichtig: Der Godot-Code wurde noch nie in Godot ausgeführt.** In der Cloud-Sitzung durfte
  Godot nicht starten. Die Bilder in `docs/renders/` stammen aus der numpy-Vorschau. Beim
  ersten Start sind Skript- oder Shaderfehler wahrscheinlich: zuerst beheben.

## Nächste Schritte

1. Projekt in Godot öffnen, Fehler beheben, M1-Szene prüfen.
2. Benchmark im Viertel laufen lassen (Bericht in `%APPDATA%\Godot\app_userdata\Apocalypse\`).
   Ziel: 30 fps je Zoomstufe auf dem Steam Deck, unter 2 GB Grafikspeicher.
   Falls die Fern-Stufe es verfehlt: Imposter für ganze Blöcke.
3. **M2 Teil 2:** Simulation mit 50.000 Menschen und Zombies, drei Detailstufen,
   Ausbreitung und Horden-Befehle (`docs/GAME_DESIGN.md`, Abschnitte 3 und 8.3).

## Befehle (Windows)

```
py -3.11 -m venv .venv-bpy
.venv-bpy\Scripts\pip install bpy==4.2.0 pillow numpy
.venv-bpy\Scripts\python tools\blender\build_asset.py --list
.venv-bpy\Scripts\python tools\preview\compose.py night_rain
python tools\map\gen_district.py
python tools\godot\import_settings.py      # nach neuen Renders, vor dem Godot-Import
```
