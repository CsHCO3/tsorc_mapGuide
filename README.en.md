[简体中文](README.md) | English

# The Story of Red Cloud · Offline Guide Map

> **Map scope**: This guide covers the test-version mod's adventure map (1.7.11). A guide for the official-release mod's (0.16.4) remix map was also made earlier (see [`remix-guide-wip/`](remix-guide-wip/), work in progress and without drops); the official-release mod's original map has not been covered.

> **Fastest way to use**: open the single-file offline build [`redcloud-guide/export/redcloud-guide-single.html`](redcloud-guide/export/redcloud-guide-single.html) (click Raw / download on GitHub, then double-click the saved file to open it in a browser; nothing to install, no network needed).
> **Online**: <https://cshco3.github.io/tsorc_mapGuide/>　**Offline download**: [Releases](https://github.com/CsHCO3/tsorc_mapGuide/releases)

This repository contains only our own offline guide site and data build tools; it does not include the Terraria game itself, tsorcRevamp sources or game saves.
During development the repository sits inside the Terraria game directory (usually `C:/Users/<user>/Documents/My Games/Terraria`), and that game directory
(`Players/`, `Worlds/`, `ResourcePacks/`, `tModLoader/`, `config.json`, `favorites.json`, `input profiles.json`) is never versioned.
Viewing the guide site (`redcloud-guide/index.html` or the single-file build) needs no game directory. The build scripts read `tModLoader/Worlds/*.twld`
to obtain the active mod list (override with `REDCLOUD_GAME_ROOT`); save files are only also needed when re-parsing `.wld` into raw data or rendering the defeated/save-state overlay.

## Features

- **Offline single page, zero dependencies**: open `redcloud-guide/index.html` or the single-file build `redcloud-guide/export/redcloud-guide-single.html` directly (works over `file://`, no server and no network needed).
- **Exploration progress (spoiler-safe)**: a first visit shows only the starting village. Reveal the map area by area from the 51 hand-drawn regions in the sidebar, or use the paint-to-reveal / reveal-all / hide-all / go-to-spawn buttons at the map's top right (next to the phase filter bar); you can also import explored areas from a Terraria / tModLoader `.map` file (this overwrites the browser progress and asks for confirmation first; the file picker starts in Documents, and percentages count only the accessible area excluding the 40-tile outer border). Progress is saved in the browser cache. Search, hit-testing, the minimap and exports only include revealed areas by default. Use "Reveal all" for a temporary full preview; search results can be sorted by distance from the current position. In the List dialog, "Areas" and "Place names" start off; clicking All / Pre / Hard / Super at the top turns on the matching area filter, and clicking the same button again cancels it (same as hiding Areas). See [exploration notes](doc/EXPLORATION.md).
- **Four views** (switch on the left):
  - **Treasure**: ★ key treasures, all chests (shadow chests / locked golden chests get special markers), highlight-all-chests toggle, 35 armor stands, secrets (14 soul skulls / 8 hanging skulls / 71 embers) and material markers.
  - **Materials**: ores and bars, regular gems, crystal shards, souls.
  - **Teleporters**: 89 teleporters in 45 pairs, circled and linked according to the wires connecting them.
  - **Combat**: 85 boss / elite event circles (circles = pre-hardmode, squares = hardmode, triangles = super hardmode, dashed = unknown), full boss drops and 66 translucent region-name watermarks (auto-avoid overlap; encounters at or beyond the viewport edge are not labelled, so text never piles up there).
- **Search and locate from the top bar**: search items (Chinese / English / internal names), bosses, drops (`掉落:` prefix), place names and coordinates; the "By distance" button sorts results by distance from the current position (a clicked map point or the selected marker); clicking a result jumps to it and opens the detail panel. Also supports click-to-pick on the map, minimap, zoom bar and keyboard shortcuts (`/` search, `Esc` close, `+`/`-` zoom, `0` reset, arrow keys pan).
- **Detail panel**: every item inside a chest is listed in full (treasure and materials merged, nothing folded away); boss details include the treasure bag, drop list, conditions, chances and source references.
- **Chinese / English**: one-click `EN/ZH` switch in the top bar (also `?lang=en` in the URL); missing translations fall back to English.
- **Full-map export**: three export buttons (Combat / Combat + Teleporters / Treasure + Materials). They only show a progress and preview panel; saving is done manually by the user, never by an automatic download prompt.
- **Map version**: keeps the map version selector (currently only 1.7.11).

## Screenshots

![Treasure view (English UI)](doc/images/overview-treasure.png)

*Treasure view (English UI): ★ key treasures, chests, armor stands, secrets and ember labels, with exploration progress and layers on the left.*

![Combat view (English UI)](doc/images/overview-combat.png)

*Combat view (English UI): boss / elite event circles with drop summaries and region-name watermarks; the List dialog holds the geography layers, areas and watermark opacity.*

## Directory Layout

| Path | Contents | Status |
|---|---|---|
| `redcloud-guide/` | Main offline single-page guide map (`index.html`, `export/redcloud-guide-single.html`, build scripts in `tools/`) | Maintained |
| `event-map-overlay/` | Event-circle renderer and Boss drop upstream (scripts, `boss_drops.json`, `map_overrides.json`; docs in `doc/`) | Maintained |
| `external/tsorcRevamp-1.4.4-tracked/` | tsorcRevamp source (Git submodule → `https://github.com/Zeodexic/tsorcRevamp.git`, branch `1.4.4-tracked`, pinned at commit `ca0cf628`) | Third-party, read-only |
| `external/TerraMap/` | TerraMap sources (Git submodule → `https://github.com/TerraMap/terramap.github.io.git`, `main`, pinned at commit `19ef83a`) | Third-party, read-only |
| `remix-guide-wip/` | Old guide site for the official-release mod's (0.16.4) remix map (work in progress, no boss drops, no longer maintained; open `index.html` or `export/redcloud-guide-0164-single.html`) | Archived |
| `doc/` | Handoff, statistics and design docs (`HANDOFF.md`, `MAP_NOTES.md`, `BOSS掉落统计_专家魂模式.md`, etc.) plus README screenshots in `doc/images/` | Docs |

The basemap comes from the TerraMap-exported 1.7.11 world map (`redcloud-guide/tools/versions/1.7.11/basemap.png`, copied to `assets/basemap.png` during the build).
Event-circle rendering optionally reads `tModLoader/Worlds/*.wld/.twld` from the game directory for the "defeated / active mods" state; override it with `REDCLOUD_GAME_ROOT`, and the step is skipped automatically when the directory is missing.

## Dependencies and Ignore Declarations

- Python 3.9+ (3.12 recommended; tested on Python 3.12.10): the practical floor comes from `numpy>=2.0` (Python 3.9+) and `Pillow>=10` (Python 3.10+). The ranges in `requirements.txt` let pip pick versions compatible with the interpreter. Install with `python -m pip install -r requirements.txt`.
- Node 24: used only for `node --check` front-end syntax checks and optional TerraMap render scripts; the guide site itself has zero runtime dependencies.
- `.gitignore` lives at the repository root: it ignores historical probes and `*0164*` intermediates, manually exported `export/*.png`, world saves `*.wld` / `*.twld`, Python caches, Node `node_modules/`, and local OS/editor junk; `external/` is managed by `.gitmodules` instead of being ignored.
- Optional environment overrides (for moving machines or repositories): `REDCLOUD_WS`, `REDCLOUD_REPO`, `REDCLOUD_OVERLAY`, `REDCLOUD_TERRAMAP`, `REDCLOUD_GAME_ROOT`, `REDCLOUD_BASEMAP`.
- Historical probe scripts `redcloud-guide/tools/_*.py` and `*_0164.*` intermediates belong to earlier rounds; they are not part of the active build pipeline and are kept locally but excluded by `.gitignore`.

## Common Commands (run from the repository root)

```powershell
python -m pip install -r requirements.txt
node --check redcloud-guide\js\app.js

# Only needed when changing the supplement logic: reads external/tsorcRevamp localization -> content/full_drops_extra.json
python -X utf8 redcloud-guide\tools\build_full_drops_extra.py

# Merge event-map-overlay/boss_drops.json + full_drops_extra.json -> content/full_drops.json
python -X utf8 redcloud-guide\tools\import_full_drops.py

# Rebuild data/*.js + assets/basemap.png (default version 1.7.11; raw inputs in tools/versions/1.7.11)
python -X utf8 redcloud-guide\tools\build_data.py

# Generate the single-file offline build export/redcloud-guide-single.html
python -X utf8 redcloud-guide\tools\export_single.py

# Event-circle toolchain self-test (external repos, basemap, overrides, circle count)
python event-map-overlay\selftest.py
```

`event-map-overlay/` keeps only the 8 scripts / JSON files needed for maintenance (`render_event_map.py`, `map_style.py`, `build_boss_drops.py`, `selftest.py`,
`crosscheck_boss_pos.py`, `make_secret_crops.py`, `boss_drops.json`, `map_overrides.json`); all Markdown docs live in `doc/`.
Rendered PNG overlays are not kept in the repository; regenerate them with `python event-map-overlay\render_event_map.py --all --tag final`.

Handoff and design docs: `redcloud-guide/HANDOFF.md`, `redcloud-guide/DESIGN_NOTES.md`, `redcloud-guide/USER_REQUESTS.md`,
`doc/HANDOFF.md`, `doc/MAP_NOTES.md`.

## Repository and Publishing

This repository is published on GitHub: <https://github.com/CsHCO3/tsorc_mapGuide> (branch `main`, license GPL-3.0).

- **Single-repository layout**: `redcloud-guide/` (offline guide site + data pipeline), `event-map-overlay/` (event circles and boss drop upstream), `doc/` and the root documents.
- **Clone**: `git clone --recurse-submodules https://github.com/CsHCO3/tsorc_mapGuide.git`; for an existing clone use `git submodule update --init --recursive`.
- **Offline use**: open `redcloud-guide/index.html` directly, or use the single-file build [`redcloud-guide/export/redcloud-guide-single.html`](redcloud-guide/export/redcloud-guide-single.html) (click Raw / download it on GitHub, then open it).
- **Third-party repositories (Git submodules)**:
  - `external/tsorcRevamp-1.4.4-tracked` → `https://github.com/Zeodexic/tsorcRevamp.git` (branch `1.4.4-tracked`, pinned at `ca0cf628`).
  - `external/TerraMap` → `https://github.com/TerraMap/terramap.github.io.git` (branch `main`, pinned at `19ef83a`).
- **Not included in the repository**: historical probes and 0.16.4 intermediates, game saves `*.wld` / `*.twld`, and manually exported `export/*.png` screenshots (all excluded by `.gitignore`). The remaining binary data needed for builds is committed with plain Git; Git LFS is not used.
- **License and third-party notices**: our own work is GPL-3.0 (see [`LICENSE`](LICENSE)); third-party attribution and licenses are in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
