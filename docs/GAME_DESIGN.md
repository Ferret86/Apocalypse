# Apocalypse – Game Design Document

> Arbeitstitel: **Apocalypse**
> Status: Entwurf v0.4 · Stand: 06.12.2026
> Engine: Godot 4 · Plattform: PC (Windows, Steam), Steam Deck als Zielgerät
> Spielsprache: **Englisch** (weitere Sprachen später, siehe Abschnitt 12)
>
> Punkte mit **[OFFEN]** sind noch nicht entschieden. Punkte mit **[VORSCHLAG]** sind Annahmen, die bestätigt oder geändert werden müssen.

### Änderungen in v0.4

- Neuer Abschnitt **8.4 Grafikqualität auf 12 × 12 km**: Bausatz-Prinzip, Speicherbudget, Zoomstufen, Licht-Kacheln.
- **M2** beginnt mit einem grafischen **Belastungstest** (1 × 1 km Stadtviertel).
- Licht-Budget in 8.2 an die Kachel-Lichtlisten angepasst.

### Änderungen in v0.3

- Stadtname **Port Halloway** steht fest.
- **Kartenlayout** festgelegt: Atlantikküste mit Bucht, großer Hafen, großes Industriegebiet am Hafen, eine Bahnlinie vom Hafen durch das Industriegebiet an der Stadt vorbei aus der Karte, eine Interstate zwischen Industriegebiet und Stadt (Abschnitt 7.3).
- Neuer Abschnitt **Hero-Shots** mit konkreten Bildzielen für die Grafik (5.5), dazu Wasser, Küste und Industrie-Effekte in der Rendering-Technik (6.5).

### Änderungen in v0.2


- Der Spieler steuert **die Zombies**. Sein Ziel ist es, die Menschheit auszurotten.
- Das Spiel beginnt damit, dass der Spieler **Patient Zero** auswählt.
- Schauplatz ist jetzt eine **amerikanische Großstadt** mit Umland.
- Gebäude sind **nicht begehbar**.
- Spielsprache Englisch, die Lokalisierung ist von Anfang an vorbereitet.

---

## 1. Vision

Eine Zombie-Apokalypse-Strategiesimulation aus isometrischer Vogelperspektive. **Der Spieler ist die Seuche.** Er wählt in einer lebendigen amerikanischen Großstadt ein erstes Opfer, sieht zu, wie sich die Infektion ausbreitet, und lenkt die wachsenden Horden. Ziel ist, die Menschheit in der ganzen Region auszulöschen.

Die Menschen wehren sich mit Polizei, Quarantäne, Nationalgarde und Militär. Diese Gegenwehr läuft als Simulation und steigert sich, je größer die Bedrohung wird.

Die Welt ist riesig und sieht aus wie von Hand gebaut: eine Downtown mit Wolkenkratzern, Backsteinviertel mit Feuerleitern, ein Hafen, endlose Vororte, Highways, Kleinstädte, Farmen und Wälder.

**Leitsatz:** *Die Grafik eines Cycles-Renders, die Leistung eines 2D-Spiels.*

### Referenzen (Stimmung, nicht Inhalt)

| Referenz | Was wir übernehmen |
|---|---|
| Blender-Gasse (Reel „Claude + Blender“) | Materialqualität, nasse Oberflächen, warmes Laternenlicht gegen kaltes Fensterlicht, Nebel, Regen, Filmkorn. Die Backsteingasse mit Feuerleiter passt genau zur amerikanischen Stadt. |
| Isometrischer Städtebau-Screenshot | Perspektive, Detaildichte, Lesbarkeit aus großer Höhe, klare Hinweise im Spiel |

Nachgebaut wird keine der Referenzen. Wir übernehmen nur das **Qualitätsniveau** und die Perspektive.

---

## 2. Design-Säulen

1. **Die Seuche als Spieler:** Spannend ist die Wahl des richtigen Moments und Ortes, nicht ständiges Anklicken. Eine gute Entscheidung zur richtigen Zeit (Patient Zero im Busbahnhof zur Rushhour, Angriff aufs Umspannwerk bei Nacht) entscheidet das Spiel.
2. **Atmosphäre zuerst:** Licht, Wetter und Tageszeit erzählen die Geschichte. Wenn der Spieler das Stromnetz kappt und ein Viertel nach dem anderen dunkel wird, ist das der Höhepunkt des Spiels („der Lampen-Moment“).
3. **Eine Welt, die von Hand gebaut wirkt:** Keine Fläche sieht generiert aus. Jedes Viertel hat einen Charakter, die Umgebung erzählt Geschichten.
4. **Eine Simulation, die von unten wächst:** Menschen reagieren glaubwürdig: Panik, Flucht, Barrikaden, Staus, Evakuierungen. Was ein Viertel zu Fall bringt, ergibt sich aus Systemen, nicht aus einem Skript.
5. **Sparsam mit Ressourcen:** Das Spiel läuft flüssig auf Mittelklasse-Hardware und auf dem Steam Deck.

---

## 3. Spielprinzip

### 3.1 Kern

Der Spieler ist die Infektion. Er gewinnt, wenn **kein nicht-infizierter Mensch** mehr in der Region lebt. Er verliert, wenn die Menschen die Seuche eindämmen, ausrotten oder ein Heilmittel finden (siehe Abschnitt 3.7).

### 3.2 Spielablauf

```
Patient Zero wählen ─► Stille Ausbreitung ─► Ausbruch ─► Eskalation ─► Endkampf
        │                    (unentdeckt)       (entdeckt)   (Militär)    (letzte Bastionen)
        └── Infektionspunkte sammeln ─► Mutationen ─► neue Zombie-Typen ─► Horden lenken ──┘
```

### 3.3 Patient Zero (Spielstart)

- Das Spiel beginnt am **Tag 0** in einer völlig normalen Stadt: Verkehr, Pendler, Schulbusse, Baseballspiel im Stadion.
- Der Spieler kann die Karte frei erkunden. Die Zeit läuft dabei langsam oder ist pausiert.
- Danach wählt er **einen einzelnen Menschen** als ersten Infizierten. Jeder Mensch ist anklickbar und hat ein kleines Profil:
  - Name, Beruf, Tagesablauf (z. B. „Busfahrer, Linie 12, Schicht 6–14 Uhr“)
  - Gesundheit und Fitness: Wie schnell erkrankt die Person, wie lange bleibt sie unentdeckt?
- **Strategische Faktoren:**
  - Bevölkerungsdichte
  - Verkehrsknoten: Busbahnhof, U-Bahn, Flughafen, Highway-Auffahrt
  - Abstand zu Polizei, Krankenhaus und Militär
  - Tageszeit und Wetter
- Der Tagesablauf trägt die Infektion weiter. Ein infizierter Busfahrer steckt entlang seiner Linie Menschen an, eine Krankenschwester infiziert das Krankenhaus.
- [OFFEN] Gibt es einen Startbonus pro Opfertyp (z. B. „Sportler: schnellerer erster Zombie“)?

### 3.4 Steuerung

Die Steuerung ist eine Mischung aus **direkten Befehlen an Horden** und **übergeordneten Entscheidungen**:

**A) Horden lenken (direkt)**
- Zombies in der Nähe schließen sich automatisch zu **Horden** zusammen. Der Spieler wählt sie per Auswahlrahmen oder Klick aus.
- **Befehle:**
  - *Move*: zu einem Ziel ziehen
  - *Attack*: ein Gebäude oder eine Stellung angreifen
  - *Lurk*: still in Gassen und Kellern lauern, sodass die Horde unsichtbar für Menschen bleibt
  - *Swarm*: ausschwärmen, um mehr Fläche abzudecken
  - *Follow Noise*: Lärmquellen nachjagen
- Zombies ohne Befehl handeln **selbstständig**. Sie folgen Lärm, Licht und Geruch.

**B) Evolution (übergeordnet)**
- Jede Infektion bringt **Biomass**-Punkte. Damit kauft der Spieler Mutationen in vier Zweigen:
  - **Infection:** längere unentdeckte Inkubation, Ansteckung über Wasser, Tiere als Überträger
  - **Body:** Tempo, Zähigkeit, Regeneration, Klettern über Zäune
  - **Senses:** Nachtsicht, Gehör, Geruch über große Entfernung
  - **Swarm:** Hordengröße, Koordination, Rufe, die weitere Zombies anlocken
- **Sondertypen**, die durch Mutationen freigeschaltet werden (alle Namen sind Arbeitstitel):
  - **Runner:** schnell, aber zerbrechlich. Holt Flüchtende ein.
  - **Brute:** zäh, durchbricht Barrikaden und Autosperren.
  - **Howler:** schreit und zieht Zombies aus großer Entfernung an. Sammelpunkt für Horden.
  - **Bloater:** platzt und infiziert eine ganze Fläche. Gegen Menschenmengen.
  - **Lurker:** bewegt sich durch die Kanalisation und taucht hinter Sperren auf.

**C) Sabotage**
- Horden können **Infrastruktur** angreifen: Umspannwerke (Stromausfall), Wasserwerk, Funkmasten (die Menschen koordinieren sich schlechter), Brücken-Checkpoints.

### 3.5 Die Menschen (Gegenspieler-KI)

**Bevölkerung**
- Jeder Mensch folgt einem Tagesablauf: wohnen, pendeln, arbeiten, einkaufen.
- Nach dem Ausbruch reagieren die Menschen auf die Lage: Sie fliehen, verbarrikadieren sich in Gebäuden, bilden Gruppen oder greifen zu Waffen.

**Gebäude als Behälter** (sie sind nicht begehbar)
- Jedes Gebäude hat eine Anzahl Bewohner, Vorräte und einen **Befestigungsgrad**.
- Zombies belagern ein Gebäude. Ein Fortschrittsbalken zeigt den Einbruch. Ist der Einbruch geschafft, wird intern abgerechnet, sichtbar sind schreiende Silhouetten in den Fenstern und Licht, das erlischt.
- Überlebende fliehen auf Dächer: Hubschrauber-Rettung, Feuerleitern.

**Eskalationsstufen der Behörden**

| Stufe | Auslöser | Reaktion |
|---|---|---|
| 0 · Normal | – | Rettungsdienst behandelt „Kranke“, erste Hinweise |
| 1 · Police | Erste gemeldete Angriffe | Streifenwagen, Absperrungen, Krankenhaus überlastet |
| 2 · Quarantine | Ausbreitung über mehrere Blocks | SWAT, Quarantänezonen, Ausgangssperre, Medien |
| 3 · National Guard | Stadtteil verloren | Checkpoints, gesperrte Brücken, Evakuierungskonvois, Feldlazarett |
| 4 · Military | Stadt fällt | Panzer, Hubschrauber, Luftschläge, Brandschneisen |
| 5 · Sterilization | Lage aussichtslos | Countdown für einen finalen Schlag gegen die Region |

**Gegenmaßnahmen, auf die der Spieler reagieren muss**
- **CDC-Labor:** forscht an einem Heilmittel, der Fortschrittsbalken ist sichtbar. Es kann überrannt werden, dann zieht es um.
- **Evakuierung** über Flughafen, Hafen und Highways. Wer entkommt, zählt gegen den Spieler.
- **Bastionen:** Überlebende befestigen Einkaufszentrum, Stadion, Gefängnis und Kaserne.

### 3.6 Tag, Nacht und Wetter als Spielmechanik

- **Nacht:** Zombies sind aktiver und schneller, Menschen sehen weniger und brauchen Licht. Licht verrät Menschen.
- **Stromausfall:** Fällt ein Viertel aus, wird es dunkel. Die Menschen dort verlieren Kommunikation, Sicht und Mut.
- **Regen:** dämpft Geräusche und verwischt Gerüche. Gut für unbemerktes Vorrücken.
- **Nebel:** verringert die Sichtweite beider Seiten. Ideal für Überfälle.

### 3.7 Sieg und Niederlage

| Ergebnis | Bedingung |
|---|---|
| **Sieg** | Alle Menschen der Region sind infiziert oder tot |
| Niederlage | Alle Zombies vernichtet |
| Niederlage | Heilmittel fertig erforscht |
| Niederlage | Countdown „Sterilization“ läuft ab |
| Wertung | Anzahl Entkommener, Spieldauer, Verluste → Punkte und Ränge (Steam-Bestenliste) |

### 3.8 Spielmodi [VORSCHLAG]

- **Outbreak (Standard):** freie Wahl von Patient Zero, eine Region.
- **Scenarios:** feste Startbedingungen, z. B. „Patient Zero ist ein Pilot“, „Ausbruch während des Hurrikans“, „Die Stadt ist bereits gewarnt“.
- **Sandbox:** alle Mutationen frei, Regler für die Gegenwehr, frei zum Zuschauen.
- **Später:** weitere Karten, z. B. eine Küstenstadt oder eine Wüstenstadt, und Karten aus dem Workshop.

---

## 4. Perspektive und Kamera

- **Projektion:** orthografisch und dimetrisch im Verhältnis 2:1.
  - Blender-Kamera: Rotation X = 60°, Z = 45°, orthografisch.
  - Bodenkachel bei maximalem Zoom: **256 × 128 px**.
- **Feste Blickrichtung**, keine Kameradrehung.
- **Zoomstufen:** Nah (1:1), Mittel (1:2), Fern (1:4 und weiter), Übersichtskarte (stilisierte Kartenansicht mit Infektionsdichte).
- **Verdeckung durch Hochhäuser:** Das ist in einer amerikanischen Downtown ein Kernproblem.
  - Gebäude vor ausgewählten Horden oder dem Cursor werden **ab dem Erdgeschoss ausgeblendet** oder halb durchsichtig.
  - Bei Fern-Zoom gibt es einen optionalen **„Cutaway“-Modus**, der alle Gebäude auf 2 Stockwerke kürzt.

---

## 5. Kunststil

### 5.1 Grundstil

**Stilisierter Fotorealismus:** echte Materialien (Backstein, nasser Asphalt, rostige Feuerleitern, Glasfassaden, Holzschindeln) und filmische Beleuchtung. Die Formen sind leicht vereinfacht und überdeutlich, damit sie aus der Höhe lesbar bleiben.

### 5.2 Die acht Qualitätsstufen (unser Produktionsstandard)

Jedes Asset durchläuft die Stufen aus dem Reel. Die Stufen 1–4 liegen im Asset selbst, die Stufen 5–8 erledigt das Spiel in Echtzeit:

| # | Stufe | Wo | Umsetzung |
|---|---|---|---|
| 1 | Modell | Blender | Python-Skripte für prozedurale Modelle. Keine heruntergeladenen Modelle. |
| 2 | Grundfarbe | Blender | Materialbibliothek mit fester Palette |
| 3 | Textur | Blender | Prozedurale Shader: Schmutz, Risse, Flecken, Rost, Graffiti |
| 4 | Oberfläche | Blender → Godot | Rauheits- und Nässe-Maske werden mitgerendert |
| 5 | Licht | **Godot, Echtzeit** | Normal-Maps + 2D-Lichter: Straßenlaternen, Fenster, Neon, Blaulicht, Feuer, Tag/Nacht |
| 6 | Nebel | **Godot, Echtzeit** | Tiefen-Map + Höhennebel und Lichtkegel im Nebel |
| 7 | Regen | **Godot, Echtzeit** | Partikel, Spritzer und Ringe auf der Nässe-Maske |
| 8 | Nachbearbeitung | **Godot, Echtzeit** | Leuchten (Glow), Farb-LUT, Kontrast, Filmkorn, Vignette |

### 5.3 Farbe und Licht

- **Tag:** warmes amerikanisches Spätsommerlicht. Roter Backstein, gelbe Taxis, grüne Highway-Schilder, ausgeblichener Asphalt.
- **Nacht:** **Natriumdampf-Orange** der Straßenlaternen gegen **kaltes Blau** aus Fenstern, Mondlicht und TV-Flimmern, dazu Neonreklame in der Downtown.
- **Gefahr:** Blaulicht (rot/blau) von Polizei, Flammen, Mündungsfeuer und Leuchtspur sind die gesättigtsten Farben im Bild.
- **Verfall:** Die LUT verschiebt sich mit der Eskalationsstufe von warm-lebendig zu kalt-entsättigt. Rauchsäulen über der Stadt nehmen zu.

### 5.4 Wetter und Tageszeit

- Ein vollständiger Tag-Nacht-Zyklus, Wetter: klar, bewölkt, Nebel, Regen, Gewitter.
- Später eventuell Schnee und Hurrikan als Szenario.
- **Nässe ist ein Zustand der Welt:** Straßen glänzen nach Regen und trocknen langsam.
- **Brände** breiten sich aus und hinterlassen ausgebrannte Gebäude (Verfallsstufe).

### 5.5 Hero-Shots (Bildziele)

Die folgenden Szenen sind der **Qualitätsmaßstab**. Jede soll als Screenshot für die Steam-Seite taugen, ohne nachbearbeitet zu werden. Neue Technik und neue Assets werden daran gemessen, ob sie diese Bilder besser machen.

1. **Regennacht in der Old Town:** eine Backsteingasse mit Feuerleitern, eine einzelne Laterne, Pfützen spiegeln Fenster, Nebel im Lichtkegel. *(Die Referenz aus dem Reel.)*
2. **Blackout:** Ein Viertel nach dem anderen wird dunkel. Übrig bleiben Mündungsfeuer, Blaulicht und Brände.
3. **Hafen im Morgennebel:** Containerkräne als Silhouetten, Natriumlicht auf nassem Beton, ein Frachter mit Positionslichtern.
4. **Industrie bei Nacht:** Die Raffinerie-Fackel spiegelt sich im Hafenbecken, Dampf steigt aus den Kühltürmen, ein Güterzug rollt durch den Rangierbahnhof.
5. **Bay Bridge im Sonnenuntergang:** Stau aus Fluchtautos auf der Hängebrücke, goldenes Gegenlicht über dem Atlantik.
6. **Downtown-Neon im Regen:** Reflexionen auf dem Asphalt, Taxis, eine Horde zwischen Glasfassaden.
7. **Farm in der goldenen Stunde:** rote Scheune, Maisfeld im Wind, Staub über der Schotterstraße. Und am Horizont die Rauchsäulen der Stadt.
8. **Gewitter über der Küste:** Blitze erleuchten für einen Augenblick die ganze Szene, der Leuchtturm kreist.

**Was eine Szene „schön“ macht (Checkliste):**
- **Lichtkontrast:** warm gegen kalt, klare Lichtinseln in dunklen Flächen.
- **Tiefe:** Nebel und Dunst staffeln Vorder-, Mittel- und Hintergrund.
- **Bewegung:** Es gibt immer etwas, das sich bewegt: Wasser, Rauch, Laub, Fahrzeuge, Menschen, Vögel.
- **Detail auf zweiten Blick:** Umweltgeschichten, Spuren, Gebrauchsspuren.
- **Saubere Silhouetten:** Wichtige Dinge (Horden, Menschen, Ziele) sind auch bei Fern-Zoom lesbar.

---

## 6. Rendering-Technik („Pre-rendered + Live Light“)

### 6.1 Prinzip

Alle statischen Objekte sind **vorgerenderte 2D-Sprites** aus Blender (Cycles). Zu jedem Sprite werden mehrere Kanäle gerendert:

| Kanal | Inhalt | Verwendung in Godot |
|---|---|---|
| `albedo` | Grundfarbe mit eingebackener Umgebungsverdeckung (AO), **ohne** direktes Licht | `CanvasTexture.diffuse` |
| `normal` | Normalen im Kameraraum | `CanvasTexture.normal` → 2D-Lichter |
| `spec` | Rauheit und Nässe-Maske | `CanvasTexture.specular`, Pfützen-Shader |
| `depth` | Höhe über dem Boden (16 Bit) | Höhennebel, Verdeckung, Schatten |
| `emissive` | Fenster, Neon, Schilder (je Fenster eine ID) | Glow, einzeln schaltbar → Stromausfall |

Kanäle mit geringer Auflösung werden zusammen in eine Textur gepackt.

### 6.2 Hochhäuser modular

Ein 200-m-Wolkenkratzer wäre als ein einziger Sprite viel zu groß (über 10.000 px hoch). Deshalb wird jedes Hochhaus **aus gestapelten Segmenten** gerendert: Sockel, wiederholbares Regelgeschoss und Dachabschluss. Godot setzt die Segmente zusammen.

Das spart enorm viel Speicher und erlaubt beliebig hohe Gebäude. Das Ausblenden ab dem Erdgeschoss (Abschnitt 4) wird dadurch trivial.

### 6.3 Licht

- **Globales Licht:** Sonne und Mond als `DirectionalLight2D`, Umgebungsfarbe über `CanvasModulate`.
- **Lokale Lichter:** `PointLight2D` mit Normal-Map. Es wird ein Pool von höchstens ca. 64 aktiven Lichtern im Sichtbereich verwendet, alles weiter Entfernte bekommt nur ein eingebackenes Leuchten (additive Sprites).
- **Fenster und Straßenlaternen** hängen am **Stromnetz-Modell** der Simulation: Fällt ein Umspannwerk aus, gehen alle zugehörigen Lichter aus, mit kurzem Flackern.
- **Schatten:** Die weichen Sonnenschatten sind im Albedo eingebacken. Lokale Lichter werfen einfache Schatten über automatisch erzeugte `LightOccluder2D`-Polygone.
  - [OFFEN] Nach Prototyp entscheiden, ob stattdessen Raymarching über die Tiefen-Map verwendet wird.

### 6.4 Nebel, Regen, Pfützen, Rauch

- **Höhennebel:** Shader über das ganze Bild auf Basis der `depth`-Map. Lichtkegel im Nebel sind additive Sprites.
- **Regen:** `GPUParticles2D` nur im Bildausschnitt. Spritzer und Ringe entstehen als Shader auf der Nässe-Maske.
- **Pfützen und nasse Straßen:** Der Shader liest den Bildschirminhalt (`BackBufferCopy`) **vertikal gespiegelt** aus und verzerrt ihn.
  - ⚠ Technisches Risiko: Dafür wird früh ein Prototyp gebaut (M1).
- **Rauch und Feuer:** Flipbook-Sprites aus Blender-Simulationen (vorgerendert), zusammen mit flackernden Lichtern.

### 6.5 Wasser, Küste und Industrie

Meer, Bucht und Hafen nehmen einen großen Teil des Bildes ein. Das Wasser muss deshalb besonders gut aussehen, darf aber wenig kosten:
- **Wasser-Shader auf den Wasserkacheln** mit zwei überlagerten, scrollenden Normal-Maps für Wellen. Die Farbe hängt von der Wassertiefe ab: türkis im Flachen, dunkelblau-grün in der Tiefe.
- **Spiegelungen:** Lichter an Land und auf Schiffen werfen **vertikale Lichtstreifen** auf das Wasser (klassischer Hafen-Look bei Nacht). Dazu kommt eine gespiegelte Abtastung des Bildschirminhalts wie bei den Pfützen.
- **Küstenlinie:** Gischt und Schaumbänder entstehen aus einer **Distanz-Map zur Küste**, die beim Kartenexport berechnet wird. Die Wellen laufen animiert am Strand auf.
- **Schiffe:** vorgerendert in 8 Richtungen, mit Kielwasser als Partikelspur. Kleine Boote schaukeln per Shader.
- **Industrie-Effekte:** Dampf aus Kühltürmen, Rauch aus Schornsteinen, die Raffinerie-Fackel (flackerndes Licht + Glow), Warnleuchten auf Kränen und Schornsteinen (rot blinkend).
- **Animierte Kulissen:** Containerkräne, Züge und der Verkehr auf der Interstate laufen als Simulation weiter. Die Welt wirkt dadurch auch aus großer Höhe lebendig.

### 6.6 Nachbearbeitung

1. Glow und Bloom über `WorldEnvironment` (2D-Glow)
2. Farbkorrektur über eine 3D-LUT (je nach Tageszeit und Eskalationsstufe überblendet)
3. Filmkorn, Vignette, leichte chromatische Aberration (abschaltbar)

### 6.7 Figuren und Fahrzeuge

- Menschen, Zombies, Polizei und Soldaten werden in Blender gerendert, mit **8 Blickrichtungen**, als Sprite-Sheets mit Albedo und Normal-Map.
- **Varianten:** Kleidung, Hautton und Haare kommen über Palette-Swap im Shader. Dazu Uniformen (Police, SWAT, National Guard, Army), Berufskleidung (Ärzte, Bauarbeiter, Fast-Food-Angestellte) und Zombie-Verfallsstufen.
- **Fahrzeuge** werden in 8 Richtungen gerendert: Sedan, Pickup, SUV, Taxi, Schulbus, Stadtbus, Sattelschlepper, Police Cruiser, Ambulance, Feuerwehr, Humvee, Panzer, Hubschrauber, Güterzug, Frachter, Schlepper. Jedes Fahrzeug gibt es auch als Wrack.
- Figurengröße bei Zoom 1:1: ca. 48–64 px.

---

## 7. Die Karte

### 7.1 Setting

**Port Halloway**, eine fiktive amerikanische Hafen- und Industriestadt an der **Atlantikküste** im Nordosten der USA. Backstein, Stahl, Werften, Industriegeschichte, vier Jahreszeiten. Umgeben ist sie vom fiktiven **Halloway County**.

### 7.2 Größe

| Wert | Festlegung |
|---|---|
| Maßstab | 1 Kachel = 2 × 2 m |
| Gesamtkarte | **6144 × 6144 Kacheln ≈ 12 × 12 km** |
| Chunk | 32 × 32 Kacheln (64 × 64 m) → 192 × 192 Chunks |
| Stadtgebiet | ca. 6 × 6 km, darum herum Vororte und Land |
| Einwohner (simuliert) | ca. 250.000–500.000 [OFFEN, Leistungstest in M2] |

### 7.3 Kartenlayout

Schematische Draufsicht (Norden oben, nicht maßstabsgetreu):

```
                              Kartenrand Nord
 ┌──────────────#═══I═════════════════════════════════════════════┐
 │ Wald, Hügel  #   I   Suburbs (Nord)      ~ Fluss    Farmen      │
 │ Fort Mercer  #   I                        ~         Kleinstadt  │
 │ (Militär)    #   I   Campus    Suburbs     ~                    │
 │ Airport      #   I                          ~   Suburbs (Ost)   │
 │              #   I   Residential ┌───────┐  ~      Farmen       │
 │ INDUSTRIAL   #   I   Old Town    │ DOWN- │ ~   Eastside         │
 │ Raffinerie  Rail-Yard I          │ TOWN  │~                     │
 │ Kraftwerk    #   I   Waterfront  └───────┘~        Kleinstadt   │
 │ Umspannwerk  #   I                       ~~         Strand      │
 │ HARBOR + Container-Terminal ~~~~~~ Halloway Bay ~~~~~~~~~~~~~~~~ │
 │ ~~~~~~~~~~~~~~~~~~~~~~~ Bay Bridge (I) ═════════ Halbinsel ═════►│
 │ ~~~~~~~~~~~~~~~~~~~~~~~~~~ ATLANTIK ~~~~~~~~~~~~~~~ Leuchtturm   │
 └─────────────────────────────────────────────────────────────────┘
   I = Interstate    # = Bahnlinie    ~ = Fluss / Küste
```

**Küste und Bucht**
- Die Atlantikküste bildet den Süden der Karte. Die **Halloway Bay** schneidet tief ins Land, der Fluss mündet darin.
- Westufer der Bucht: Hafen und Industrie. Nordufer: Downtown und Waterfront. Ostseite: eine Halbinsel mit Strand, Fischerdorf und Leuchtturm.

**Hafen (groß)**
- **Container-Terminal** mit Containerkränen, Straddle Carriern und Stapelfeldern.
- Kais mit Frachtern, Tankern und Schleppern, Trockendock bzw. Werft, Fischereihafen, Fähranleger, Hafenbehörde, Zoll.
- Getreidesilos und Kühlhäuser, Seemannsbars am Rand.
- **Gameplay:** Der Hafen ist eine **Evakuierungsroute per Schiff** und später ein Stützpunkt der Navy.

**Industriegebiet (groß, direkt am Hafen)**
- Raffinerie mit Tanklager und Fackel (Flare), Stahlwerk, Kraftwerk mit Kühltürmen und Schornsteinen.
- **Umspannwerke** (Strom für die ganze Stadt), Chemiewerk, Schrottplatz, Lagerhallen und Speditionen.
- Brachen mit verlassenen Fabriken, Wohnwagen der Arbeiter, Truck Stops.
- **Gameplay:** Hier sitzen die Sabotageziele: Strom, Treibstoff und eine Chemie-Explosion als Großereignis.

**Bahnlinie**
- Sie beginnt am Container-Terminal und führt durch das Industriegebiet zum großen **Rangierbahnhof (Rail Yard)**.
- Von dort läuft sie nach Norden, westlich parallel zur Interstate an der Stadt vorbei, und verlässt die Karte am Nordrand.
- Abzweig zum Hauptbahnhof (Halloway Union Station) am Rand der Downtown.
- **Gameplay:** Ein Güterzug, der Infizierte mitnimmt, ist ein möglicher „Patient Zero“-Pfad. Später fahren Evakuierungszüge.

**Interstate**
- Sie kommt vom Nordrand herein und führt als Trennlinie **zwischen Industriegebiet und Stadt** nach Süden.
- Auf Stelzen und als Hochstraße entlang der Waterfront, mit Kleeblattkreuzen und Auffahrten zur Downtown.
- Dann überquert sie die Bucht über die **Halloway Bay Bridge** (große Hängebrücke) und verlässt die Karte im Osten.
- **Gameplay:** Die Hauptroute für Flucht und Konvois. Die Brücke ist der wichtigste Engpass. Das Militär sperrt sie oder sprengt sie (Großereignis).

### 7.4 Gebiete

**Port Halloway (Stadt)**
- **Downtown:** Wolkenkratzer, Glas und Art déco, Rasterstraßen, Rathaus, Gerichtsgebäude, U-Bahn-Stationen, Parkhäuser.
- **Old Town / Warehouse District:** Backsteinbauten mit Feuerleitern, Gassen, Bars, umgebaute Lofts. *Das ist die Welt der Reel-Gasse.*
- **Waterfront:** Promenade, Piers, Fischmarkt, Aquarium, Uferpark unter der Hochstraße.
- **Harbor und Industrial:** siehe Abschnitt 7.3.
- **Residential:** Brownstones und Reihenhäuser, Wohnblocks und Sozialbauten, Corner Stores, Basketballplätze.
- **University Campus:** Backsteinhörsäle, Wohnheime, Footballstadion, **Forschungslabor** (Ort für das Heilmittel).
- **Suburbs:** Einfamilienhäuser mit Garagen, Sackgassen, Pools, Strip Malls, Highschool, Kirchen, Fast-Food.
- **Wichtige Orte:**
  - St. Mary’s Hospital
  - Police HQ und Reviere, Fire Stations
  - City Jail
  - Baseballstadion, Shopping Mall
  - Busbahnhof, Hauptbahnhof
  - **Airport** (Evakuierungsroute)
  - National-Guard-Armory
- **Verkehr:** Interstate und Bahn (Abschnitt 7.3), Flussbrücken als natürliche Engpässe, U-Bahn.
  - Die U-Bahn wird als **abstraktes Netz** zwischen den Stationen simuliert. Sie ist ein Schnellweg für Infizierte und für Lurker.

**Halloway County (Umland)**
- 4–6 **Kleinstädte** mit Main Street, Diner, Tankstelle, Sheriff’s Office, Kirche und Wasserturm.
- 10–15 **Farmen:** rote Scheunen, Silos, Maisfelder, Viehweiden.
- **Weitere Orte:** Trailer Park, Motel am Highway, Truck Stop, Holzfällercamp, Sommercamp am See, Steinbruch, Schrottplatz.
- **Militärbasis** (Fort …) als Ausgangspunkt der Eskalationsstufen 3–5.
- **Küste:** Strand mit Holzstegen, Fischerdorf, Leuchtturm, Ferienhäuser, Salzwiesen.
- **Natur:** Mischwald, Hügel, Flussauen, Stromtrassen quer durchs Land.

### 7.5 Wie die Karte von Hand gestaltet wirkt

1. **Grobplan von Hand:** Straßenraster, Highways, Fluss, Viertelgrenzen und wichtige Orte als Plan mit Farbzonen.
2. **Regelbasiertes Füllen:** Ein Werkzeug füllt die Grundstücke aus einer **kuratierten Gebäudebibliothek**, nach den Regeln des jeweiligen Viertels (Bauweise, Höhe, Alter, Einkommen).
3. **Feinschliff von Hand:** Jeder Block wird nachbearbeitet. Mindestens ein **Umweltdetail pro Block**: Food Truck, Basketballkorb über der Garage, Hochzeit vor der Kirche, Graffiti, Straßenmusiker.

Zusätzlich wird ein **simulierter Alltag** angelegt: Pendlerströme, Lieferwagen, Schulbusse, Nachtschichten. Das sind genau die Wege, über die sich die Infektion später verbreitet.

### 7.6 Ebenen der Karte (in Godot)

| Ebene | Inhalt | Technik |
|---|---|---|
| Boden | Asphalt, Gehweg, Gras, Erde, Sand, Felder, Gleise | `TileMapLayer` mit Übergangskacheln (Autotiling) |
| Bodendetail | Markierungen, Gullys, Laub, Risse, Müll, Blut | Decal-Sprites, Mehrfachinstanzen |
| Objekte | Gebäude (modular), Bäume, Zäune, Autos, Laternen | Y-sortierte Sprites mit Mehrkanal-Texturen |
| Akteure | Menschen, Zombies, Fahrzeuge, Hubschrauber | Y-sortiert, in der Masse als Instanzen |
| Wasser | Meer, Bucht, Fluss, Hafenbecken | Eigener Wasser-Shader (Abschnitt 6.5) |
| Wetter/Licht | Regen, Nebel, Rauch, Lichtkegel | Screen-Space |
| Übersicht | Infektionsdichte, Stromnetz, Eskalationszonen | Daten-Overlay (umschaltbar) |

### 7.7 Gebäude

Gebäude sind **nicht begehbar**. Sie sind Kulissen und gleichzeitig Behälter für Simulationsdaten (Bewohner, Vorräte, Befestigung).

Sichtbare Zustände:
- Licht an oder aus
- Barrikaden an Fenstern und Türen
- Einbruchsschäden, Brand, ausgebrannt
- Überlebende auf dem Dach

---

## 8. Leistung und Ressourcen

### 8.1 Zielhardware

| | Minimum | Empfohlen |
|---|---|---|
| Ziel | 1080p / 30 fps | 1440p / 60 fps |
| GPU | GTX 1050 Ti / Steam Deck | GTX 1660 / RX 5600 |
| RAM | 8 GB | 16 GB |
| VRAM-Budget | ≤ 2 GB | ≤ 3 GB |
| Download | ≤ 8 GB | |

### 8.2 Grafik-Techniken

- **Chunk-Streaming**, Texturatlanten pro Viertel.
- **Texturkompression:** BC7 für Farbe, BC5 für Normalen, Mipmaps.
- **Batching:** `MultiMeshInstance2D` für wiederkehrende Objekte (Bäume, Autos, Laternen, Zombies in der Masse).
- **Modulare Hochhäuser** (Abschnitt 6.2) und **Imposter** bei Fern-Zoom (ein ganzer Block als eine einzige Kachel).
- **Licht-Budget:** bis zu 256 dynamische Lichter im Bild, pro Pixel höchstens 8 (Kachel-Lichtlisten, siehe 8.4). Weiter entfernte Lichter nur als gebackenes Leuchten und Lichthof.
- **Qualitätsstufen im Menü:** Nachbearbeitung, Regendichte, Lichtanzahl, Auflösungsskalierung (FSR 1).

### 8.3 Simulations-Detailstufen (LOD)

| Stufe | Bereich | Berechnung |
|---|---|---|
| **Voll** | Sichtbereich | Einzelne Agenten mit Wegfindung (Flow-Fields), Animation und Kampf, ca. 2.000–5.000 Agenten |
| **Vereinfacht** | Nachbar-Chunks | Grobe Bewegung, keine Animation, Takt 2–5 Hz |
| **Statistisch** | Rest der Karte | Pro Chunk nur Zahlen (gesund, infiziert, Zombies, Militär). Ausbreitung als Diffusionsmodell über Straßen- und Verkehrsnetz, Takt ca. 1 Hz |

- **Flow-Fields** für Horden-Befehle, die alle Mitglieder einer Horde gemeinsam nutzen.
- **Reizfelder** für Lärm, Licht und Geruch als grobe Raster.
- **Tagesabläufe** der Menschen laufen in der Statistik-Stufe nur als Pendlerströme zwischen Chunks, nicht pro Person.
- Die Simulation läuft in einem **eigenen Thread**. Die rechenintensiven Teile kommen in C++ (GDExtension) oder C#.

### 8.4 Grafikqualität auf 12 × 12 km

**Grundsatz:** Alle teuren Effekte (Bildschirm-Schatten, Pfützen-Spiegelungen, Nebel, Regen, Glow) rechnen nur auf dem sichtbaren Bild. Ihre Kosten hängen an der **Bildschirmauflösung, nicht an der Kartengröße**. Die Kartengröße belastet Speicher, Nachladen und Arbeitsaufwand, nicht die Bildrate.

**Was nicht geht:** Die Karte als lauter verschiedene Bilder. Ein 2-m-Feld hat 256 × 128 Pixel, also rund 8.000 Pixel pro m². Bei 144 km² wären das etwa 1,2 Billionen Pixel pro Kanal.

**Bausatz statt Unikate**

- Bibliothek von **ca. 200–400 Bausteinen**: Häuser, Hallen, Höfe, Straßen- und Bodenstücke, Bäume, Kleinkram.
- **Variation im Shader statt neuer Bilder:** Farbton von Ziegel und Fensterrahmen, Fensterbeleuchtung (bereits vorhanden), Verschmutzung, Graffiti, Schäden, Brandspuren als Decals.
- **Von Hand gestaltet** wirkt die Karte durch Platzierung, Übergänge und Geschichten (abgestellte Autos, Absperrungen, Müll, Baustellen), siehe 7.5.
- Gefahr Wiederholung: Jede Gebäudefamilie braucht mehrere Grundrisse und Höhen. Gleiche Bausteine nie direkt nebeneinander (Regel im Karteneditor).

**Speicherbudget (Grafikkarte)**

| Posten | Annahme |
|---|---|
| Ungepackt, großes Haus (6 Kanäle) | ca. 80 MB – so nicht ladbar |
| Gepackt (BC7 Farbe/Material, BC5 Normalen, BC4 Höhe) | ca. 15–20 MB pro großem Haus |
| Normaler Zoom (Mip-Stufe 1) | ca. 4–5 MB pro großem Haus |
| Gleichzeitig geladene verschiedene Bausteine | ca. 150–250 |
| **Arbeitsmenge im Betrieb** | **Ziel ≤ 2 GB** (Minimum), ≤ 3 GB (empfohlen), siehe 8.1 |

- **Nachladen nach Kartenausschnitt** in Chunks (z. B. 256 × 256 m), Bausteine nach Bedarf in der passenden Mip-Stufe.
- Höhe und Material brauchen keine volle Auflösung: halbe Auflösung reicht meist.
- Download: Bibliothek gepackt geschätzt 4–6 GB, passt in die 8 GB aus 8.1.

**Zoomstufen der Grafik**

| Stufe | Zoom | Was gerechnet wird |
|---|---|---|
| **Nah** | Straßenebene | Alles wie in M1: Bildschirm-Schatten, Spiegelungen, Regen-Ringe, Lichthöfe |
| **Mittel** | Viertel | Weniger Schattenschritte, Spiegelungen in halber Auflösung, nur hellste Lichter mit Schatten |
| **Fern** | Stadtteil | Imposter: ganzer Block als ein vorgerendertes Bild (Tag- und Nachtvariante), keine Bildschirm-Schatten, Lichter nur als Punkte/Glow |
| **Karte** | Ganze Region | Gemalte Übersichtskarte mit Infektionsdaten |

**Viele Lichter: Kachel-Lichtlisten**

- Der Bildschirm wird in Kacheln (z. B. 64 × 64 Pixel) geteilt. Pro Kachel eine Liste der Lichter, die sie erreichen.
- Jeder Pixel rechnet nur die Lichter seiner Kachel (höchstens 8). Damit sind tausende Laternen auf der Karte möglich.
- Umbau des Licht-Shaders in M2 (bisher prüft jeder Pixel alle Lichter).

**Renderzeit der Bausteine**

- CPU: ca. 3–5 min pro Haus, 300 Bausteine ≈ 1 Tag. Mit GPU (Cycles auf der Grafikkarte) ein Vielfaches schneller.
- Neu rendern ist jederzeit möglich, weil alles aus Generatoren entsteht.

**Belastungstest (Beginn von M2)**

- Ein ganzes Viertel von **ca. 1 × 1 km** aus wiederholten und variierten M1-Bausteinen.
- Mit Zoomstufen, Chunk-Nachladen, Kachel-Lichtlisten und einigen hundert Lichtern.
- Messen auf dem Entwickler-PC und möglichst auf einem Steam Deck: Bildrate je Zoomstufe, Grafikspeicher, Ladezeit beim schnellen Scrollen.
- **Bestanden**, wenn auf dem Steam Deck in allen Zoomstufen stabil 30 fps erreicht werden und der Grafikspeicher unter 2 GB bleibt. Dann gilt die Antwort für die ganze Karte.

---

## 9. Asset-Pipeline

```
Blender-Skript (Python)
   │  erzeugt Modell + Materialien (parametrisch)
   ▼
Render (Cycles, orthografische Iso-Kamera)
   │  albedo / normal / spec / depth / emissive
   ▼
Nachbearbeitung (Python)
   │  zuschneiden, Ankerpunkt, Kanäle packen, Atlas, Metadaten
   ▼
Godot-Import
      .tres-Ressource mit CanvasTexture + Metadaten (Grundriss, Verdeckung, Lichtpunkte, Fenster-IDs)
```

- **Alles ist Code:** Jedes Asset entsteht aus einem Skript mit Parametern (Stockwerke, Fensterachsen, Fassadenmaterial, Dachform, Verfallsgrad).
- **Verfallsstufen:** intakt / verbarrikadiert / aufgebrochen / abgebrannt.
- **Ordner im Repository:**
  - `tools/blender/` für die Generatoren
  - `game/` für das Godot-Projekt
  - `game/assets/` für die exportierten Sprites

### 9.1 Erste Asset-Liste (Vertical Slice: ein Viertel der Old Town)

- **Gebäude:** Backstein-Wohnhaus mit Feuerleiter (3 Varianten), Eckladen, Bar, Lagerhalle, Brownstone, ein modulares Hochhaus
- **Straße:** Asphalt, Gehweg, Bordstein, Kreuzung, Zebrastreifen, Gully, Gasse
- **Stadtmöbel:** Laterne (Cobra-Head), Hydrant, Müllcontainer, Mülltonne, Zeitungsbox, Ampel, Strommast mit Leitungen, Briefkasten, Parkuhr
- **Vegetation:** 3 Straßenbäume, Hecke, Gras-Decals
- **Fahrzeuge:** Sedan, Pickup, Taxi, Police Cruiser, Ambulance (intakt und Wrack)
- **Figuren:**
  - Zivilist-Basis mit Animationen für Gehen, Rennen, Panik und Sterben
  - Zombie-Basis mit Animationen für Schlurfen, Rennen, Angriff und Fressen
  - Polizist mit Animationen für Gehen, Schießen und Sterben

---

## 10. Audio (Kurzfassung)

- Klang der Stadt: Verkehr, Sirenen, Hubschrauber, Hundegebell, Schüsse in der Ferne, Regen, Gewitter.
- Zombie-Stöhnen, dessen Lautstärke von der Hordengröße abhängt.
- **Polizeifunk und Nachrichten** als akustische Rückmeldung zur Eskalation (englische Sprachaufnahmen bzw. Texteinblendungen).
- Dynamische Musik: ruhig während der stillen Ausbreitung, bedrohlich bei Eskalation.
- **Lärm ist eine Spielmechanik:** Schüsse und Alarmanlagen locken Zombies an.

---

## 11. Benutzeroberfläche

- **Stil [VORSCHLAG]: „CDC-Akte“.** Die CDC (*Centers for Disease Control and Prevention*) ist die US-Seuchenschutzbehörde. Die Oberfläche sieht aus wie deren Ermittlungsunterlagen zum Ausbruch:
  - Fallakten mit Foto für Patient Zero und Schlüsselpersonen, Stempel wie „CLASSIFIED“ oder „CONFIRMED CASE“
  - Lagekarte mit roten Markierungen, Stecknadeln und Infektionsgebieten
  - Schreibmaschinenschrift, Papier, Büroklammern, handschriftliche Notizen
  - Der Spieler sieht so die Akten der Leute, die ihn jagen. Das unterstreicht die Rolle als Seuche.
- **HUD:**
  - Tag und Uhrzeit, Spielgeschwindigkeit
  - Infizierte / Zombies / Überlebende
  - Biomass-Punkte
  - Eskalationsstufe und Fortschritt des Heilmittels
  - Evakuierte
- **Nachrichtenticker** („BREAKING: Mayor declares state of emergency“) zeigt die Reaktionen der Menschen an.
- **Hinweise im Spiel** sind klar und knapp, wie im Städtebau-Referenzbild.
- Volle Controller-Bedienung (Steam Deck).

---

## 12. Sprache und Lokalisierung

- **Spielsprache ist zunächst Englisch.** Alle Texte im Spiel, Namen und Orte sind amerikanisch-englisch.
- **Von Anfang an vorbereitet:**
  - Es gibt **keinen fest im Code stehenden Text**. Alle Texte laufen über Schlüssel (`tr("UI_START_GAME")`) mit Godot `TranslationServer`.
  - Übersetzungen liegen als CSV- oder PO-Dateien in `game/localization/`.
  - Schriften mit großem Zeichenumfang (Latin Extended, Kyrillisch). Für CJK eine eigene Schrift als Fallback.
  - Die UI-Layouts vertragen **+40 % Textlänge** (Deutsch und Französisch sind länger als Englisch).
  - Zahlen, Datum und Uhrzeit werden je nach Gebietsschema formatiert.
  - Sprachaufnahmen (Funk, Nachrichten) sind optional bzw. untertitelt.
- **Spätere Sprachen [VORSCHLAG]:** Deutsch, Französisch, Spanisch, Portugiesisch (BR), Russisch, Polnisch, vereinfachtes Chinesisch, Japanisch.
- Die Planungsdokumente (wie dieses) bleiben auf Deutsch.

---

## 13. Steam-Integration

- **GodotSteam** für Achievements (z. B. „Patient Zero was a pilot“, „Lights Out“), Statistiken, Bestenlisten, Cloud-Speicherstände und Rich Presence.
- **Steam Deck verifiziert** als Ziel.
- **Später:** Steam Workshop für Karten und Szenarien, daher ein offenes, versioniertes Kartenformat.
- Early Access, sobald eine vollständige Stadt mit Umland spielbar ist.
- [OFFEN] Studio- bzw. Entwicklername, Steamworks-Konto, App-ID.

---

## 14. Technische Architektur (Überblick)

| Modul | Sprache | Aufgabe |
|---|---|---|
| `world/` | GDScript | Chunks laden, Karte und Ebenen, Gebäude-Zustände |
| `render/` | Shader | Licht, Nebel, Regen, Pfützen, Rauch, Nachbearbeitung |
| `sim/` | C++ (GDExtension) oder C# | Agenten, Horden, Flow-Fields, Reizfelder, Statistik-Ebene, Stromnetz |
| `ai/` | GDScript, später nativ | Behörden-KI, Eskalation, Evakuierung, Heilmittel |
| `game/` | GDScript | Patient Zero, Mutationen, Befehle, Sieg und Niederlage |
| `ui/` | GDScript | HUD, Menüs, Ticker, Lokalisierung |
| `platform/` | GDScript + GodotSteam | Steam, Spielstände, Einstellungen |
| `tools/` | Python | Blender-Pipeline, Karten-Werkzeuge |

---

## 15. Meilensteine

| | Meilenstein | Inhalt | Ziel |
|---|---|---|---|
| **M0** | Pipeline | Blender-Generator für 1 Backsteinhaus mit Feuerleiter + Laterne, alle Kanäle, Import in Godot | Bildqualität nachgewiesen |
| **M1** | Lichtprototyp | 1 Block der Old Town: Tag/Nacht, Laternen, Regen, Nebel, Pfützen, Nachbearbeitung, Stromausfall | „Der Lampen-Moment“ funktioniert |
| **M2** | Belastungstest + Simulationsprototyp | Zuerst grafischer Belastungstest 1 × 1 km (8.4), dann 50.000 Menschen und Zombies, 3 Simulationsstufen, Ausbreitung, Horden-Befehle | Stabile Bildrate auf dem Steam Deck |
| **M3** | Vertical Slice | Old Town + Downtown-Rand + eine Kleinstadt, Patient Zero bis Eskalationsstufe 3 spielbar | Intern spielbar, Trailer-Material |
| **M4** | Kartenwerkzeuge + Region | Ganze Stadt und County, Eskalationsstufen 4–5, Heilmittel, Evakuierung | Komplette Kampagne |
| **M5** | Early Access | Inhalte, Balancing, Steam-Integration, Optimierung | Steam-Release (Englisch) |
| M6 | Lokalisierung | Weitere Sprachen | Nach Early Access |

---

### Stand M0 (05.12.2026)

- Blender-Pipeline fertig: Backsteinhaus mit Feuerleiter, zwei Straßenlaternen, Straßenecke (alle Kanäle, siehe `tools/README.md`).
- Godot-Projekt mit Licht-Shader, Lichtverwaltung, Tag/Nacht-Presets und Stromausfall (siehe `game/README.md`). **In Godot selbst noch nicht getestet.**
- Vorschaubilder derselben Lichtberechnung: `docs/renders/m0_*.jpg`.
- Offen für M1: Leuchthöfe der Lampen im Nebel, Regenpartikel, Pfützen-Spiegelungen, Schatten von Lampenlicht, Nachbearbeitung (Glow, LUT, Filmkorn).

### Stand M1 (06.12.2026)

- Ein Altstadt-Block: drei Backsteinhäuser (rot, gelb, braun), vier Laternen, Müllcontainer, längere Straße. Zebrastreifen korrigiert (Balken in Fahrtrichtung, je Fahrtrichtung nur eine Haltelinie).
- Neu in Godot: Höhenpuffer des ganzen Bildschirms, daraus Bildschirm-Schatten (Laternen und Sonne) und Pfützen-Spiegelungen; Lichthöfe und Lichtkegel im Nebel; Regen mit Spritzern und Ringen in Pfützen; Glow, Farbkorrektur, Vignette, Filmkorn.
- Stromausfall mit Flackern, Fenster gehen nacheinander aus („Lampen-Moment“). Neue Stimmung „Regen-Dämmerung“.
- Showcase-Tasten: 1–6 Stimmungen, R Regen, L Strom, F Effekte an/aus (Leistungsvergleich), H Hilfe.
- Vorschaubilder: `docs/renders/m1_block_*.jpg`, Animation `m1_block_powercut.gif`. **In Godot selbst weiterhin ungetestet** – erster Test auf dem PC, Fehlermeldungen bitte an mich.

### Stand M2, Teil 1: Belastungstest vorbereitet (06.12.2026)

- Kachelbare Bodenstücke von 15 × 15 m: Straße in beiden Richtungen, Kreuzung mit Zebrastreifen, Hof, Kiesfläche, Parkplatz. Sie fügen sich ohne sichtbare Nähte zusammen.
- Testviertel von ca. 1 × 1 km (13 × 16 Blöcke): rund 7.400 Sprites, 2.400 Häuser mit Farbvariation, ca. 3.000 Lichter. Erzeugt von `tools/map/gen_district.py`.
- Godot: Nachladen in 60-m-Chunks, Kachel-Lichtlisten (höchstens 8 Lichter pro Pixel), drei Zoomstufen, Texturkompression mit Mipmaps, Benchmark-Flug mit Bericht (Taste B in `scenes/m2_district.tscn`).
- Vorschau: `docs/renders/district_small_*.jpg`. **Die Messung selbst steht aus**: Sie braucht Godot auf dem PC (und möglichst einen Steam Deck). Den Bericht bitte an mich schicken.
- Noch nicht umgesetzt: Imposter für ganze Blöcke (erst nötig, falls die Fern-Stufe die 30 fps verfehlt).

## 16. Risiken

| Risiko | Gegenmaßnahme |
|---|---|
| Pfützen-Spiegelung und Nebel wirken in 2D falsch | Früher Prototyp in M1, notfalls Spiegelungen einbacken |
| Hochhäuser verdecken die Sicht | Ausblenden, Cutaway-Modus, modulare Segmente |
| Die Menge der Assets für 12×12 km | Parametrische Generatoren, Gebäudebibliothek, Priorität auf Stadt und Kleinstädte |
| Grafikspeicher und Nachladen bei 12×12 km | Bausatz, Texturkompression, Chunk-Nachladen, Imposter bei Fern-Zoom, Belastungstest am Anfang von M2 (8.4) |
| Wiederholungen im Stadtbild | Shader-Variation, Decals, mehrere Grundrisse pro Familie, Abstandsregel im Karteneditor |
| Simulation von Hunderttausenden Menschen | Drei LOD-Stufen, Statistik-Ebene, eigener Thread, native Erweiterung |
| Spieler verliert bei großen Horden den Überblick | Horden-Gruppierung, Übersichtskarte, Benachrichtigungen |
| Balancing zwischen Seuche und Gegenwehr | Früh testbar machen (Sandbox mit Reglern) |

---

## 17. Offene Entscheidungen (Sammelliste)

1. Startbonus je nach Typ von Patient Zero? (Abschnitt 3.3)
2. Wie viel direkte Steuerung? Reichen Befehle an Horden, oder sollen auch einzelne Zombies steuerbar sein? (Abschnitt 3.4)
3. Simulierte Einwohnerzahl (nach Leistungstest in M2)
4. UI-Stil „CDC-Akte“ – bestätigen? (Abschnitt 11)
5. Schattentechnik (Abschnitt 6.3)
6. C++ oder C# für die Simulation (Abschnitt 14)
7. Studio- bzw. Entwicklername und Steamworks (Abschnitt 13)
