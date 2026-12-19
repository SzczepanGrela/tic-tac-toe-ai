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
```

Diagnostyczne wycinki PNG zapisują się do `redesign-wip/blender_scenes/tablet_crops/`.

## Aktualny status (2 z 6 scen 3D ukończone)

- **`attorney-office` (*Biuro mecenasa*)** — wstępnie zaakceptowane (`gouache-light/dark/preview.webp?v=14`, `scene-meta.json?v=7`, `tool-gouache-*.webp?v=4/5`).
- **`tablet-desk` (*Biurko z tabletem*)** — kawiarniany blat orzechowy w stylu matowego gwaszu v3 (`gouache-light/dark/preview.webp?v=3`, `scene-meta.json?v=3`, `tool-gouache-stylus.webp?v=2`): brak odblasków i białych prostokątów na lodzie, chmurkowe smugi mleczne na matchy, ręczny ukośny lukier na cynamonce, matowe okulary przeciwsłoneczne, wieczorna lampa wisząca + głęboki tryb ciemny OLED na iPadzie.
- **Stabilność UI w obu scenach 3D (`themes.css?v=24`, `app.js?v=22`)**: `0.00 px` przesunięcia planszy, siatki SVG, przycisków trybów (`.mode-tabs`), nagłówka `h1` oraz pól `Rozmiar planszy` / `Znaki do wygranej` przy przełączaniu `Człowiek kontra AI` ↔ `AI kontra AI` ↔ `Gra lokalna`.
- **Pozostałe 4 motywy do zbudowania w 3D**:
  1. `school-desk` (*Szkolna ławka*)
  2. `chalkboard-class` (*Klasa — tablica i kreda*)
  3. `architect-studio` (*Pracownia architekta*)
  4. `cozy-journal` (*Przytulny bullet journal*)
