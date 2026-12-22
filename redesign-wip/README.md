# Redesign WIP — 3D Workstation Themes Preview

Samodzielny podgląd redesignu UI z motywami biurek 2.5D/3D (Blender 4.5 Cycles + Freestyle + Kuwahara `gouache`).
Katalog roboczy jest celowo odseparowany od produkcyjnego `web/static/` i backendu FastAPI, aby umożliwić spokojną kontynuację prac nad pozostałymi motywami na innym stanowisku.

Struktura zachowuje względne położenie katalogów `ttt-redesign-preview/` i `blender_scenes/`, dzięki czemu skrypty Blendera działają bez zmian ścieżek (`OUT_DIR = ../ttt-redesign-preview/assets/scenes/...`).

## Uruchomienie podglądu

```bash
python -m http.server 8765 --bind 127.0.0.1 --directory redesign-wip/ttt-redesign-preview
```

Następnie otwórz w przeglądarce: `http://127.0.0.1:8765/`

## Renderowanie scen w Blenderze 4.5

```bash
# Scena 2: Biurko z tabletem (kawiarnia — Iced Matcha, cynamonka, okulary)
blender --background --python redesign-wip/blender_scenes/build_tablet_desk.py -- --modes light,dark,crops

# Scena 1: Biuro mecenasa (render stylu gouache + kontur)
blender --background --python redesign-wip/blender_scenes/render_attorney_styles.py

# Scena 3: Klasa — tablica i kreda (najpierw tekstury PIL/Natural Earth)
python3 redesign-wip/blender_scenes/generate_chalkboard_textures.py
~/.local/opt/blender-4.5/blender --background --factory-startup --python redesign-wip/blender_scenes/build_chalkboard_class.py -- --modes light,dark,tools --samples 64

# Scena 4: Alpejski pociąg zimą / Bernina Express (najpierw tekstury panoramiczne Alp i bilety PL/EN)
python3 redesign-wip/blender_scenes/generate_alpine_textures.py
~/.local/opt/blender-4.5/blender --background --python redesign-wip/blender_scenes/build_alpine_train.py -- --modes light,dark --samples 64
```

Diagnostyczne wycinki PNG zapisują się do `redesign-wip/blender_scenes/tablet_crops/`, `chalkboard_crops/` i `alpine_crops/`.

## Aktualny status (4 z 6 scen 3D ukończone)

- **`attorney-office` (*Biuro mecenasa*)** — wstępnie zaakceptowane (`gouache-light/dark/preview.webp?v=14`, `scene-meta.json?v=7`, `tool-gouache-*.webp?v=4/5`).
- **`tablet-desk` (*Biurko z tabletem*)** — kawiarniany blat orzechowy w stylu matowego gwaszu v3 (`gouache-light/dark/preview.webp?v=3`, `scene-meta.json?v=3`, `tool-gouache-stylus.webp?v=2`).
- **`chalkboard-class` (*Klasa — tablica i kreda*)** — polska sala lekcyjna v4 w spójnym stylu gwasz + miękki kontur (`gouache-light/dark/preview.webp?v=4`, `scene-meta.json?v=3`, `tool-gouache-*.webp?v=3`): stały kolor ścian w trybie ciemnym, lokalizowane `PL/EN` nakładki `multiply` na gazetce i pudełku kredy, ergonomiczne szafki bez zamka na klucz, kompaktowy matowy dzwonek po lewej, globus Natural Earth 23,5° i zegar UTC po prawej.
- **`alpine-train` (*Alpejski pociąg zimą / InterCity*)** — v4 (`gouache-light/dark/preview.webp?v=6`, `scene-meta.json?v=7`, `alpine-loop-{light,dark}.mp4?v=1`, `themes.css?v=35`, `presets.js?v=35`, `app.js?v=29`): **prawdziwa zapętlona scena 3D z Blendera Cycles (RX 9070 HIP-RT)** za oknem (`878×844`, `24 fps`, `4 s` bezszwowa pętla `108 km/h` z prawdziwym *motion blurem*, terenem, 3D świerkami, domkami, wiaduktem i trakcją), **plansza ~16–18 cm bliżej nas** (`~5%` okna), **biało-brązowy kubek papierowy *to-go* bez biletu**, **czysto maskowe wycieranie pary** przez `backdrop-filter` + `#alpine-condensation-mask`.
- **Stabilność UI w scenach 3D (`themes.css?v=35`, `presets.js?v=35`, `app.js?v=29`)**: `0.00 px` przesunięcia planszy, siatki SVG, przycisków trybów (`.mode-tabs`), nagłówka `h1` oraz kompaktowej karty ustawień przy przełączaniu trybów gry.
- **Pozostałe 2 motywy do zbudowania w 3D**:
  1. `school-desk` (*Szkolna ławka*)
  2. `architect-studio` (*Pracownia architekta*)
