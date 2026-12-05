# 3D Walkthrough — Typical Floor Plan

Interactive 3D walkthrough + rendered video tour of the "Typical Floor" plan
(Global Enterprises Builders & Developers, Plot 222/223 + 518, Old Panvel —
Atul Patel Architects Studio), reconstructed from the vector data in the PDF.

## Quick start

- **Video tour**: open [`walkthrough.mp4`](walkthrough.mp4) — 25 s Blender-rendered
  first-person walkthrough (lobby → passage → U01 → stair/lift core → U05 → U07 → U08).
- **Interactive app**: open [`index.html`](index.html) in any modern browser
  (three.js loads from CDN; no build step, no server needed).

## What's inside

- **All 10 units** with true plan dimensions: U01 2BHK, U02 3BHK, U03 2BHK,
  U04 2BHK, U05 1BHK, U06 1BHK, U07 2BHK, U08 2BHK, U09 1BHK, U10 1BHK — 67 rooms.
- **Furnished interiors**: sofa sets, TV units, beds, wardrobes, nightstands,
  kitchen counters with hob/sink/chimney/fridge, WCs, wash basins, mirrors,
  showers, dining sets, foyers.
- **Fixtures & services**: ceiling fans (animated in the app), split A/C units,
  geysers with inlet pipes, exhaust fans in toilets, ceiling lights in every room,
  linear tube lighting down the passage, lit stair/lift cores and lobby.
- **Structure**: 150/230 mm walls with door/window openings, lintels, sills,
  82 chajja balconies with railings, two cores (stair + lift, stretcher lift + stair),
  5'-wide passage, east entry lobby.

## Controls (interactive app)

| Mode | How |
|---|---|
| Walk | Click scene, then `WASD` + mouse, `Shift` to run |
| Orbit | Drag to rotate, scroll to zoom |
| Tour | Cinematic fly-through |
| Unit jump | Buttons U01–U10 |
| Minimap | Live top-down map with position/facing |

## Repository layout

- `index.html` — self-contained interactive walkthrough
- `walkthrough.mp4` — rendered video tour
- `model.json`, `plan.json` — reconstructed floor-plan geometry
- `plan_debug.png` — 2D layout validation render
- `source/` — build pipeline (`plan_gen.py`, `model_build.py`,
  `app_template.html`, `blender_scene.py` renders the video)

## Data pipeline

1. `pymupdf` extracts vector lines/text from the PDF.
2. `plan_gen.py` tiles rooms into a validated, overlap-free layout.
3. `model_build.py` generates walls, openings, entries, cores, chajjas.
4. `app_template.html` + `model.json` → `index.html`.
5. `blender_scene.py` (Blender 5 / bpy, Cycles) builds the full scene with
   furniture, plumbing, A/Cs, fans and lighting, and renders the video frames
   encoded to `walkthrough.mp4`.

Geometry summary: 217 wall segments · 67 doors · 6 entries · 103 windows ·
82 chajjas · footprint ≈ 60.7 m × 20.2 m.
