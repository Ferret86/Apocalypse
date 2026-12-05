# Apocalypse – Game Design Document

> Arbeitstitel: **Apocalypse**
> Status: Entwurf v0.1 · Stand: 05.12.2026
> Engine: Godot 4 · Plattform: PC (Windows, Steam), Steam Deck als Zielgerät
>
> Punkte mit **[OFFEN]** sind noch nicht entschieden. Punkte mit **[VORSCHLAG]** sind Annahmen, die bestätigt oder geändert werden müssen.

---

## 1. Vision

Eine Zombie-Apokalypse-Simulation aus isometrischer Vogelperspektive über einer riesigen, handgestalteten Region: eine dicht bebaute Stadt, Vororte, Dörfer, Bauernhöfe, Wälder und Landstraßen.

Der Spieler sieht eine lebendige Welt kippen. Erst herrscht Alltag, dann setzen Ausbruch, Panik, Zusammenbruch und Überleben ein. Jede Straße, jeder Hinterhof und jedes Gehöft sieht aus, als hätte es jemand von Hand gebaut.

**Leitsatz:** *Die Grafik eines Cycles-Renders, die Leistung eines 2D-Spiels.*

### Referenzen (Stimmung, nicht Inhalt)

| Referenz | Was wir übernehmen |
|---|---|
| Blender-Gasse (Reel „Claude + Blender“) | Materialqualität, nasse Oberflächen, warmes Laternenlicht gegen kaltes Fensterlicht, Nebel, Regen, Filmkorn |
| Isometrischer Städtebau-Screenshot | Perspektive, Detaildichte, Lesbarkeit aus großer Höhe, europäische Stadtstruktur |

Nachgebaut wird keine der Referenzen. Wir übernehmen nur das **Qualitätsniveau** und die Perspektive.

---

## 2. Design-Säulen

1. **Atmosphäre zuerst:** Licht, Wetter und Tageszeit erzählen die Geschichte. Eine verregnete Nacht mit einer einzigen flackernden Laterne muss für sich allein bedrohlich wirken.
2. **Eine Welt, die von Hand gebaut wirkt:** Keine Fläche sieht generiert aus. Jedes Viertel hat einen Charakter, jeder Hof eine Geschichte (Umweltdetails, Spuren der Bewohner).
3. **Eine Simulation, die von unten wächst:** Die Seuche breitet sich durch Systeme aus, nicht durch ein Skript. Lärm, Geruch, Menschenmengen und Verkehr bestimmen, wie schnell eine Gegend fällt.
4. **Sparsam mit Ressourcen:** Das Spiel läuft flüssig auf Mittelklasse-Hardware und auf dem Steam Deck. Jede Grafik-Entscheidung wird gegen das Leistungsbudget geprüft.

---

## 3. Spielprinzip **[OFFEN – Vorschlag]**

### 3.1 Kern-Fantasie [VORSCHLAG]

Der Spieler führt eine kleine Gruppe Überlebender durch den Zusammenbruch der Region. Gesteuert wird indirekt wie in einer Kolonie-Simulation: Der Spieler gibt Aufträge und Prioritäten vor, die Überlebenden handeln dann selbstständig.

### 3.2 Spielschleife

```
Erkunden ──► Plündern ──► Befestigen ──► Überleben der Nacht
    ▲                                          │
    └──────── Ausbreiten / Umziehen ◄──────────┘
```

- **Tag:** Erkundungstrupps losschicken, Ressourcen sammeln (Nahrung, Wasser, Treibstoff, Medizin, Baumaterial), Überlebende finden.
- **Abend:** Zugänge verbarrikadieren, Wachen einteilen, Licht und Lärm kontrollieren.
- **Nacht:** Zombies sind aktiver. Licht lockt sie an, Dunkelheit schützt, macht aber blind.
- **Langfristig:** Die Stadt wird zur Falle. Lohnt sich ein Umzug aufs Land? Dort ist es ruhiger, aber es gibt weniger Ressourcen.

### 3.3 Phasen der Apokalypse

| Phase | Dauer (Spielzeit) | Welt |
|---|---|---|
| 0 · Alltag | Tag 1 | Verkehr, Fußgänger, offene Läden. Erste Krankenwagen. |
| 1 · Ausbruch | Tag 1–3 | Erste Infizierte, Polizeisperren, Panik, Staus auf den Ausfallstraßen. |
| 2 · Zusammenbruch | Tag 3–10 | Strom fällt stadtteilweise aus, Brände, Militär-Evakuierung scheitert. |
| 3 · Stille | ab Tag 10 | Leere Straßen, Horden, Natur erobert zurück, vereinzelte Gruppen. |

Der **Stromausfall** ist ein zentrales Bild: Ganze Viertel werden nacheinander dunkel. Das ist der Moment „wenn die Lampe ausgeht“, das Gegenstück zum Reel.

### 3.4 Offene Fragen zum Spielprinzip

- [OFFEN] Indirekte Steuerung wie in einer Kolonie-Simulation oder direkte Steuerung einzelner Figuren?
- [OFFEN] Gibt es ein Ende (Rettung, Heilmittel) oder ist es ein Endlosspiel?
- [OFFEN] Ist der Spieler ein Überlebender oder eine übergeordnete Instanz (Kommandant, Bürgermeister, Militär)?
- [OFFEN] Gibt es einen Sandbox-Modus (Ausbruch frei platzieren, nur zuschauen)?

---

## 4. Perspektive und Kamera

- **Projektion:** orthografisch und dimetrisch im Verhältnis 2:1 („Spiele-Isometrie“).
  - Blender-Kamera: Rotation X = 60°, Z = 45°, orthografisch.
  - Kachelraster: 2:1, eine Bodenkachel hat bei maximalem Zoom **256 × 128 px**.
- **Feste Blickrichtung:** Die Kamera dreht sich nicht. Bei vorgerenderten Sprites würde jede zusätzliche Blickrichtung Speicher und Renderaufwand vervielfachen (4 Richtungen = 4× Assets).
  - [OFFEN] Später eventuell 2 Richtungen (Nord/Süd). Für den Anfang bleibt es bei einer.
- **Zoomstufen:** 3 diskrete Stufen mit stufenlosem Übergang.
  - *Nah* (1:1): Figuren erkennbar, Detailansicht von Hinterhöfen.
  - *Mittel* (1:2): Häuserblock, Standard beim Spielen.
  - *Fern* (1:4 und weiter): Stadtteil-Übersicht, für Strategie und Horden-Bewegung.
- Für jede Zoomstufe gibt es **eigene Mipmap-Stufen und Detailstufen (LOD)** (siehe Abschnitt 8).
- Gebäude, die Figuren verdecken, werden **ausgeschnitten bzw. durchsichtig** (Kreis-Maske um ausgewählte Einheiten).

---

## 5. Kunststil

### 5.1 Grundstil

**Stilisierter Fotorealismus:** echte Materialien (Ziegel, nasser Asphalt, rostiges Metall, Holz) und filmische Beleuchtung. Die Formen sind leicht vereinfacht und überdeutlich, damit sie aus der Höhe lesbar bleiben. Vorbild sind die Stufen 3–8 des Reels.

### 5.2 Die acht Qualitätsstufen (unser Produktionsstandard)

Jedes Asset durchläuft die Stufen aus dem Reel. Die Stufen 1–4 liegen im Asset selbst, die Stufen 5–8 erledigt das Spiel in Echtzeit:

| # | Stufe | Wo | Umsetzung |
|---|---|---|---|
| 1 | Modell | Blender | Python-Skripte für prozedurale Modelle mit Fasen. Keine heruntergeladenen Modelle. |
| 2 | Grundfarbe | Blender | Materialbibliothek mit fester Palette |
| 3 | Textur | Blender | Prozedurale Shader: Schmutz, Risse, Flecken, Moos, Rost |
| 4 | Oberfläche | Blender → Godot | Rauheits- und Nässe-Maske werden mitgerendert |
| 5 | Licht | **Godot, Echtzeit** | Normal-Maps + 2D-Lichter: Laternen, Fenster, Feuer, Taschenlampen, Tag/Nacht |
| 6 | Nebel | **Godot, Echtzeit** | Tiefen-Map + Höhennebel und Lichtkegel im Nebel |
| 7 | Regen | **Godot, Echtzeit** | Partikel, Spritzer und Ringe auf der Nässe-Maske |
| 8 | Nachbearbeitung | **Godot, Echtzeit** | Leuchten (Glow), Farb-LUT, Kontrast, Filmkorn, Vignette |

### 5.3 Farbe und Licht

- **Tag:** gedämpftes, leicht entsättigtes Mitteleuropa mit grünen Bäumen, roten Ziegeln und grauem Beton.
- **Nacht:** Komplementärkontrast aus **warmem Natriumdampf-Orange** (Laternen, Fenster) und **kaltem Mondlicht-Blau**.
- **Gefahr:** Feuer, Blaulicht und Notbeleuchtung sind die einzigen gesättigten Farben im Bild.
- **Verfall über die Spielzeit:** Die LUT verschiebt sich mit der Phase (Abschnitt 3.3) von warm-lebendig zu kalt-entsättigt.

### 5.4 Wetter und Tageszeit

- Ein vollständiger Tag-Nacht-Zyklus mit Morgen- und Abenddämmerung.
- Wetter: klar, bewölkt, Nebel, Nieselregen, Starkregen, Gewitter (Blitze als Lichtblitz über das ganze Bild), später eventuell Schnee.
- **Nässe ist ein Zustand der Welt:** Nach Regen glänzen Straßen, Pfützen spiegeln das Licht und trocknen langsam wieder ab.

---

## 6. Rendering-Technik („Pre-rendered + Live Light“)

### 6.1 Prinzip

Alle statischen Objekte sind **vorgerenderte 2D-Sprites** aus Blender (Cycles). Damit das Licht im Spiel dynamisch bleibt, rendert Blender zu jedem Sprite mehrere Kanäle:

| Kanal | Inhalt | Verwendung in Godot |
|---|---|---|
| `albedo` | Grundfarbe mit eingebackener Umgebungsverdeckung (AO), **ohne** direktes Licht | `CanvasTexture.diffuse` |
| `normal` | Normalen im Kameraraum | `CanvasTexture.normal` → 2D-Lichter |
| `spec` | Rauheit und Nässe-Maske | `CanvasTexture.specular`, Pfützen-Shader |
| `depth` | Höhe über dem Boden (16 Bit) | Höhennebel, Verdeckung, Schatten-Fake |
| `emissive` | Selbstleuchtende Flächen (Fenster, Schilder, Laternenköpfe) | Glow, ein- und ausschaltbar pro Gebäude |

Kanäle mit geringer Auflösung werden zusammen in eine Textur gepackt (z. B. `spec` + `depth` + `emissive` in RGB), damit weniger Texturen geladen werden müssen.

### 6.2 Licht

- **Globales Licht:** Sonne und Mond als `DirectionalLight2D`, Umgebungsfarbe über `CanvasModulate`. Beides wird über die Tageszeit animiert.
- **Lokale Lichter:** `PointLight2D` mit Normal-Map-Unterstützung.
  - Lichter sind ein knappes Gut. Nur Lichter im Sichtbereich werden aktiviert (Licht-Pooling, maximal ca. 64 aktive).
  - Weit entfernte Lichter werden als **eingebackenes Leuchten** dargestellt (Sprite mit additivem Blending, sehr günstig).
- **Fenster:** Jedes Gebäude hat eine Emissive-Maske, in der jedes Fenster eine eigene ID trägt. So kann das Spiel einzelne Fenster ein- und ausschalten und Stromausfälle zeigen.
- **Schatten:** Die weichen Schatten der Sonne sind im Albedo eingebacken (Tageslicht von fester Seite). Lokale Lichter werfen günstige Schatten über `LightOccluder2D`-Polygone, die automatisch aus den Gebäude-Grundrissen erzeugt werden.
  - [OFFEN] Nach einem Test entscheiden: Schatten eingebacken, nur aus Grundrissen oder per Raymarching über die Tiefen-Map.

### 6.3 Nebel, Regen und Wasser

- **Höhennebel:** Shader über das ganze Bild, der aus der `depth`-Map pro Pixel die Weltposition berechnet. Lichtkegel im Nebel sind zusätzliche additive Sprites an Lichtquellen (die Szene ist 2D, echte Volumetrie ist nicht nötig).
- **Regen:** `GPUParticles2D` nur im sichtbaren Bildausschnitt, die Partikelanzahl hängt von der Zoomstufe ab. Spritzer und Ringe entstehen als Shader-Animation auf der Nässe-Maske. Dafür braucht es keine Partikel pro Tropfen am Boden.
- **Pfützen und Spiegelungen:** Der Pfützen-Shader liest den Bildschirminhalt (`BackBufferCopy`) **vertikal gespiegelt** aus und verzerrt ihn mit Ringen.
  - ⚠ Technisches Risiko: Dafür wird früh ein Prototyp gebaut (Meilenstein M1).

### 6.4 Nachbearbeitung

Das gesamte Bild wird in einer Kette weniger Shader nachbearbeitet:

1. Glow und Bloom über `WorldEnvironment` (2D-Glow)
2. Farbkorrektur über eine 3D-LUT (je Tageszeit und Phase eine LUT, dazwischen wird überblendet)
3. Filmkorn, Vignette, leichte chromatische Aberration (kann im Menü abgeschaltet werden)

### 6.5 Figuren

- Zombies, Überlebende und Tiere werden **ebenfalls in Blender gerendert**: 8 Blickrichtungen mal Animationen, als Sprite-Sheets mit Albedo und Normal-Map.
- **Varianten statt Einzelmodelle:** Körper, Kleidung und Hautton werden über eine Palette eingefärbt (Palette-Swap im Shader). So entstehen tausende verschiedene Figuren aus wenigen Sheets.
- Figurengröße bei Zoom 1:1: ca. 48–64 px hoch.

---

## 7. Die Karte

### 7.1 Setting [VORSCHLAG]

Eine **fiktive mitteleuropäische Region**, angelehnt an eine deutsche Mittelstadt mit Umland. Arbeitsname der Stadt: **„Altenbrück“**. Ein Fluss teilt die Stadt, eine Autobahn läuft am Rand vorbei, dazu kommen Hügel, Wälder und Felder.

### 7.2 Größe

| Wert | Festlegung |
|---|---|
| Maßstab | 1 Kachel = 2 × 2 m |
| Gesamtkarte | **4096 × 4096 Kacheln ≈ 8 × 8 km** |
| Chunk | 32 × 32 Kacheln (64 × 64 m) → 128 × 128 Chunks |
| Stadtgebiet | ca. 3 × 3 km im Zentrum |

### 7.3 Gebiete

**Stadt Altenbrück**
- **Altstadt:** Fachwerk, Kopfsteinpflaster, Marktplatz mit Brunnen, Kirche, Rathaus, enge Gassen und Hinterhöfe.
- **Innenstadt:** Gründerzeit-Blöcke mit Läden im Erdgeschoss, Kaufhaus, Bahnhof, Busbahnhof.
- **Plattenbausiedlung:** Hochhäuser mit Balkonen, Spielplätzen und Parkplätzen. Hier ist die Bevölkerung am dichtesten.
- **Villenviertel:** Einfamilienhäuser, Gärten, Hecken.
- **Gewerbe- und Industriegebiet:** Lagerhallen, Tankstelle, Baumarkt, Supermarkt, Kläranlage, Umspannwerk (wichtig für den Strom!).
- **Wichtige Orte:** Krankenhaus (Ausbruchsort), Polizeiwache, Feuerwache, Kaserne am Stadtrand, Schule, Stadion, Gefängnis.
- **Fluss:** Brücken als natürliche Engpässe, Hafenbecken, Uferpromenade.

**Umland**
- 4–6 **Dörfer** mit eigenem Charakter: Straßendorf, Haufendorf mit Kirche, Dorf am See, Bergdorf mit Sägewerk.
- 10–15 **Bauernhöfe** (Vierseithof, Aussiedlerhof, Milchviehbetrieb, Gärtnerei).
- **Infrastruktur:** Autobahn mit Raststätte, Bundesstraße, Bahnstrecke, Stromtrassen, Funkmast.
- **Natur:** Mischwald, Fichtenforst, Felder (je nach Jahreszeit), Weinberg, Steinbruch, Stausee.
- **Besondere Orte:** Militärsperrzone, Ferienlager, Kloster, Schrottplatz, Wetterstation.

### 7.4 Wie die Karte von Hand gestaltet wirkt

Eine Karte dieser Größe allein von Hand zu bauen ist nicht realistisch. Gleichzeitig soll sie nicht generiert wirken. Wir arbeiten deshalb in drei Schichten:

1. **Grobplan von Hand:** Straßennetz, Flusslauf, Viertelgrenzen und wichtige Orte werden als Vektorplan bzw. Bild mit Farbzonen festgelegt.
2. **Regelbasiertes Füllen:** Ein Werkzeug füllt die Grundstücke aus einer **handkuratierten Bibliothek** von Gebäuden und Höfen, nach den Regeln des jeweiligen Viertels (Bauweise, Dichte, Alter).
3. **Feinschliff von Hand:** Jeder Block wird im Editor nachbearbeitet. Ein Biergarten kommt dazu, ein Unfallwagen, ein Kinderfahrrad im Vorgarten. Für **Geschichten aus der Umgebung** ist ein Budget von mindestens 1 Detail pro Block eingeplant.

Die **Geschichte des Ausbruchs** wird in die Karte gelegt. Die Spur vom Krankenhaus über die Notaufnahme und die Polizeisperre bis zum Stau an der Autobahnauffahrt ist sichtbar, wenn man genau hinschaut.

### 7.5 Ebenen der Karte (in Godot)

| Ebene | Inhalt | Technik |
|---|---|---|
| Boden | Gras, Asphalt, Pflaster, Erde, Wasser | `TileMapLayer` mit Übergangskacheln (Autotiling) |
| Bodendetail | Markierungen, Gullys, Laub, Risse, Müll | Decal-Sprites, Mehrfachinstanzen |
| Objekte | Gebäude, Bäume, Zäune, Autos, Laternen | Y-sortierte Sprites mit Mehrkanal-Texturen |
| Dächer | Abnehmbare Dächer für Innenansichten | Eigene Ebene, wird bei Auswahl ausgeblendet |
| Akteure | Menschen, Zombies, Fahrzeuge | Y-sortiert, ab einer Masse als Instanzen (siehe Abschnitt 8) |
| Wetter/Licht | Regen, Nebel, Lichtkegel | Screen-Space |

### 7.6 Innenräume [OFFEN]

Variante A: Gebäude sind nur Kulissen, man sieht Symbole darin („3 Überlebende, Nahrung“).
Variante B: Wichtige Gebäude haben abnehmbare Dächer und begehbare Innenräume.

Empfehlung: **B, aber nur für etwa 10 % der Gebäude** (Schlüsselorte und mögliche Stützpunkte). Alle anderen Gebäude bleiben Kulissen mit Inventar.

---

## 8. Leistung und Ressourcen

### 8.1 Zielhardware

| | Minimum | Empfohlen |
|---|---|---|
| Ziel | 1080p / 30 fps | 1440p / 60 fps |
| GPU | GTX 1050 Ti / Steam Deck | GTX 1660 / RX 5600 |
| RAM | 8 GB | 16 GB |
| VRAM-Budget | ≤ 2 GB | ≤ 3 GB |
| Download | ≤ 6 GB | |

**Das Steam Deck ist der Maßstab.** Läuft das Spiel dort mit 30 fps, läuft es überall.

### 8.2 Grafik-Techniken

- **Chunk-Streaming:** Geladen werden nur die Chunks im Sichtbereich plus ein Rand. Die Texturen gehören zu Atlanten pro Viertel.
- **Texturkompression:** VRAM-Kompression (BPTC/BC7 für Farbe, BC5 für Normalen), Mipmaps für die Fern-Zoomstufe.
- **Batching:** Gleiche Objekte (Bäume, Laternen, Autos) laufen über `MultiMeshInstance2D`, also ein Draw-Call für hunderte Instanzen.
- **Detailstufen (LOD):** Bei Fern-Zoom werden Häuserblöcke als **eine einzige vorgerenderte Kachel** angezeigt statt als Einzelgebäude (Imposter).
- **Licht-Budget:** maximal 64 dynamische Lichter, alles darüber hinaus als gebackenes Leuchten.
- **Qualitätsstufen im Menü:** Nachbearbeitung, Regendichte, Lichtanzahl, Auflösungsskalierung (FSR 1 bzw. Skalierung des Bildbereichs).

### 8.3 Simulations-Detailstufen (LOD)

Die Simulation ist das teuerste System und wird in Stufen gerechnet:

| Stufe | Bereich | Berechnung |
|---|---|---|
| **Voll** | Sichtbereich | Einzelne Agenten mit Wegfindung (Flow-Fields), Animation und Kampf, ca. 2.000 Agenten |
| **Vereinfacht** | Nachbar-Chunks | Agenten ohne Animation, grobe Bewegung, Takt 2–5 Hz |
| **Statistisch** | Rest der Karte | Pro Chunk nur Zahlen (Menschen, Zombies, Infizierte). Ausbreitung als Diffusionsmodell, Takt ca. 1 Hz |

Wechselt ein Chunk die Stufe, werden die Agenten aus den Statistikwerten erzeugt bzw. wieder darin aufgelöst. Das Spiel kann so **hunderttausende Zombies** auf der Karte führen.

- **Flow-Fields** statt Einzel-Wegfindung: ein Feld pro Ziel (Lärmquelle, Spieler-Basis), von allen Zombies gemeinsam genutzt.
- **Reizfelder:** Lärm, Licht und Geruch liegen als niedrig aufgelöste Raster vor. Zombies folgen ihrem Gefälle.
- Die Simulation läuft in einem **eigenen Thread**. Die rechenintensiven Teile kommen in **C# oder GDExtension (C++)**, alles andere in GDScript.

---

## 9. Asset-Pipeline

```
Blender-Skript (Python)
   │  erzeugt Modell + Materialien
   ▼
Render (Cycles, orthografische Iso-Kamera)
   │  albedo / normal / spec / depth / emissive
   ▼
Nachbearbeitung (Python)
   │  zuschneiden, Ankerpunkt (Fußpunkt), Kanäle packen, Atlas
   ▼
Godot-Import
      .tres-Ressource mit CanvasTexture + Metadaten (Grundriss, Verdeckungspolygon, Lichtpunkte)
```

- **Alles ist Code:** Jedes Asset entsteht aus einem Skript mit Parametern (z. B. Etagen, Fensterachsen, Dachform, Verfallsgrad). Varianten kosten dadurch fast nichts.
- **Fester Maßstab:** 1 Blender-Einheit = 1 m, Kachelgröße 2 m, Kamera und Lichtsetup aus einer gemeinsamen Szene.
- **Verfallsstufen:** Jedes Gebäude gibt es intakt / geplündert / verbarrikadiert / abgebrannt. Die Stufe ist ein Skriptparameter.
- **Ordner im Repository:**
  - `tools/blender/` für die Generator-Skripte
  - `art/source/` für die Blender-Dateien, falls nötig
  - `game/assets/` für die exportierten Sprites

### 9.1 Erste Asset-Liste (Vertical Slice)

- 6 Gebäudetypen (Gründerzeit, Plattenbau, Fachwerk, Einfamilienhaus, Laden, Lagerhalle) mit je 3 Varianten
- Straßenset: Asphalt, Gehweg, Bordstein, Kreuzung, Zebrastreifen, Gully
- Stadtmöbel: Laterne, Mülltonne, Bank, Ampel, Hydrant, Zaun, Strommast
- Vegetation: 3 Laubbäume, 2 Nadelbäume, Hecke, Büsche, Gras-Decals
- Fahrzeuge: Kleinwagen, Kombi, Transporter, Polizei, Krankenwagen (intakt und Wrack)
- Figuren: 1 Zivilist-Basis, 1 Zombie-Basis mit Animationen für Gehen, Rennen, Angriff, Sterben und Ruhe

---

## 10. Audio (Kurzfassung)

- Räumlicher Klang für Regen, Wind, entfernte Sirenen, Schüsse, Hunde und Zombie-Stöhnen. Die Lautstärke hängt von der Anzahl der Zombies in der Nähe ab.
- Musik nur dynamisch: ruhige Ambient-Flächen, Spannung bei nahen Horden.
- **Lärm ist eine Spielmechanik:** Was der Spieler hört, hören auch die Zombies.

---

## 11. Benutzeroberfläche

- Zurückhaltend und klar lesbar, im Stil von Papier und Notizbuch (Karten, handschriftliche Notizen, Polaroids). Die Bedienelemente sollen nicht wie ein Science-Fiction-Interface wirken.
- Das HUD umfasst Zeit und Tag, Wetter, Ressourcen, Gruppenstatus und Warnungen.
- **Hinweise im Spiel** sollen klar und knapp sein (wie im Städtebau-Referenzbild).
- Volle Controller-Bedienung (Steam Deck).

---

## 12. Steam-Integration

- **GodotSteam** (GDExtension) für Achievements, Statistiken, Cloud-Speicherstände und Rich Presence.
- **Steam Deck verifiziert** als Ziel: Controller-Bedienung, lesbare Schrift in 800p, Leistungsprofil „Deck“.
- **Später:** Steam Workshop für eigene Karten und Szenarien. Dafür muss das Kartenformat von Anfang an offen und versioniert sein.
- Early Access ist möglich, sobald die Simulation und eine Stadt mit Umland spielbar sind.
- [OFFEN] Studio- bzw. Entwicklername, Steamworks-Konto, App-ID.

---

## 13. Technische Architektur (Überblick)

| Modul | Sprache | Aufgabe |
|---|---|---|
| `world/` | GDScript | Chunks laden, Karte und Ebenen |
| `render/` | Shader (GLSL-ähnlich) | Licht, Nebel, Regen, Pfützen, Nachbearbeitung |
| `sim/` | C# oder GDExtension (C++) | Agenten, Flow-Fields, Reizfelder, Statistik-Ebene |
| `game/` | GDScript | Spiellogik, Aufträge, Ressourcen, Fraktionen |
| `ui/` | GDScript | HUD, Menüs |
| `platform/` | GDScript + GodotSteam | Steam, Spielstände, Einstellungen |
| `tools/` | Python | Blender-Pipeline, Karten-Werkzeuge |

[OFFEN] C# oder C++ für die Simulation. Empfehlung: C++ über GDExtension, weil es am schnellsten ist und keine .NET-Laufzeit braucht. Fürs Prototyping reicht zunächst GDScript.

---

## 14. Meilensteine

| | Meilenstein | Inhalt | Ziel |
|---|---|---|---|
| **M0** | Pipeline | Blender-Generator für 1 Gebäude + Laterne, alle Kanäle, Import in Godot | Bildqualität nachgewiesen |
| **M1** | Lichtprototyp | 1 Straßenblock: Tag/Nacht, Laternen, Regen, Nebel, Pfützen, Nachbearbeitung | „Der Lampen-Moment“ funktioniert |
| **M2** | Simulationsprototyp | 10.000 Zombies, 3 Simulationsstufen, Flow-Fields, Lärm | Stabile Bildrate auf dem Steam Deck |
| **M3** | Vertical Slice | Ein Stadtviertel + ein Dorf + ein Hof, Kernspielschleife spielbar | Intern spielbar, Material für Trailer |
| **M4** | Kartenwerkzeuge | Grobplan → Füllen → Feinschliff, ganze Region | Komplette Karte |
| **M5** | Early Access | Inhalte, Balancing, Steam-Integration, Optimierung | Steam-Release |

---

## 15. Risiken

| Risiko | Gegenmaßnahme |
|---|---|
| Pfützen-Spiegelung und Nebel wirken in 2D falsch | Früher Prototyp in M1, notfalls Spiegelungen einbacken |
| Die Menge der Assets für 8×8 km sprengt den Rahmen | Generatoren mit Parametern, Bibliothek statt Einzelstücke, Gebiete nach Priorität |
| Speicherbedarf vieler Mehrkanal-Sprites | Kanäle packen, Kompression, Imposter-LOD, Streaming |
| Generierte Karte wirkt eintönig | Feinschliff von Hand im Plan fest eingeplant, Budget für Umweltgeschichten |
| Simulation kostet zu viel Rechenzeit | Drei LOD-Stufen, eigener Thread, native Erweiterung |

---

## 16. Offene Entscheidungen (Sammelliste)

1. Spielprinzip: indirekte Steuerung wie in einer Kolonie-Simulation oder direkte Steuerung? (Abschnitt 3)
2. Spielerrolle und Spielziel bzw. Ende (Abschnitt 3.4)
3. Setting „Altenbrück“, fiktive deutsche Region – bestätigen? (Abschnitt 7.1)
4. Innenräume: Variante A oder B? (Abschnitt 7.6)
5. Eine oder zwei Kamerarichtungen (Abschnitt 4)
6. Schattentechnik (Abschnitt 6.2)
7. C# oder C++ für die Simulation (Abschnitt 13)
8. Studio- bzw. Entwicklername und Steamworks (Abschnitt 12)
