# 3D Walkthrough — Typical Floor Plan

An interactive, self-contained 3D walkthrough of the "Typical Floor" architectural plan
(Global Enterprises Builders & Developers, Plot 222/223 + 518, Old Panvel — Atul Patel
Architects Studio), reconstructed from the vector data in the supplied PDF.

## Open it

Open `index.html` in any modern browser — no build step, no server needed. It loads
three.js v0.160 from a public CDN; everything else (geometry, textures, furniture) is
generated procedurally inside the file.

## What's inside

- **All 10 units** reconstructed with true dimensions from the plan labels:
  U01 2BHK, U02 3BHK, U03 2BHK, U04 2BHK, U05 1BHK, U06 1BHK, U07 2BHK,
  U08 2BHK, U09 1BHK, U10 1BHK — 67 rooms total.
- **Fully furnished interiors**: living rooms (sofa sets, TV units, coffee tables),
  bedrooms (beds, wardrobes, side tables), kitchens (counter runs, hob, sink,
  overhead cabinets), toilets (WC, wash basin, shower areas), dining sets, foyers.
- **Structure**: 150 mm internal / 230 mm external walls with real door and window
  openings, lintels, sills, chajja (balcony) projections with railings, two vertical
  cores (stair + lift, stretcher lift + stair), the 5'-wide passage, and the east lobby.
- **Lighting**: sun with shadows plus a ceiling light fixture in every room.

## Controls

| Mode | How |
|---|---|
| **Walk** | Click the scene to lock the mouse, then `WASD` to move, mouse to look, `Shift` to run |
| **Orbit** | Drag to rotate, scroll to zoom |
| **Tour** | Cinematic guided fly-through of the floor |
| **Jump to unit** | Buttons for U01–U10 teleport you inside each unit's living room |
| **Minimap** | Live top-down map with your position and facing |

## Data pipeline

1. `pymupdf` extracts vector lines and text from the source PDF
   (`words.json`, `allwalls.json`, `fills.json`).
2. `plan_gen.py` tiles rooms from the exact dimensions on the plan into a
   validated, overlap-free layout (`plan.json`, `plan_debug.png`).
3. `model_build.py` generates walls, door/window openings, entries, cores,
   chajjas and per-room openings (`model.json`).
4. `app_template.html` + `model.json` → `index.html` (single-file app).

## Geometry summary

217 wall segments · 67 doors · 6 unit entries · 103 windows · 82 chajjas ·
2 lift/stair cores · building footprint ≈ 60.7 m × 20.2 m.
