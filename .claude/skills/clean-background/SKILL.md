---
name: clean-background
description: Turns an architect's drawing into a clean grey background for
  electrical work. Use when preparing a background for a new project, a new
  revision or a new layout design.
---

# Clean Background

When asked to prepare a background:

1. Load `bricscad-methods`
2. Use the background option from the brief, then the project file, then `firm-defaults.md`:
   - Single layer: everything on `ARCH-BG`, colour 8
   - Layer set: `ARCH-BG-WALLS`, `ARCH-BG-DOORS`, `ARCH-BG-TEXT` and so on, grouped by a layer filter called `ARCH-BG`
   - Keep original names: the architect's layers, recoloured grey
3. Find the copy of the plan to keep. Architects often keep several side by side. Use the one the architect's floor plan sheets show
4. **Checkpoint:** write a cleanup plan as a layer table in the report (keep, remove or grey, with counts)
5. Save a copy of the drawing to `drawings/` with `_.SAVEAS`, and open the copy
6. Erase everything the plan removes, in batches
7. Move what is left onto the background layers
8. Grey it out:
   - Walls and columns colour 8, everything else colour 9
   - Objects ByLayer, block contents and dimensions ByBlock
   - Remove colour codes from multiline text
9. Purge, audit, save, and delete the `.bak` file
10. Check the count on each background layer matches the plan exactly
11. Add a table of counts before and after to the report

## Rules
- In a revision run, compare the revisions before cleaning
- Follow the cleanup rules in the project file, then the firm defaults
- A layer that neither covers: keep it, grey it and list it in the report. Never erase what you don't recognise
- For design jobs, keep benches, counters, sinks and furniture, on their own layer such as `ARCH-BG-FURNITURE`
- Keep a layer set to about four to eight layers
- If the `ARCH-BG` layer filter can't be made from LISP, ask the engineer to add it once in the Layers panel
- Note where the ceiling plan is, for a later lighting background
- New cleanup rules go in the report. They become standing only when the engineer says so
