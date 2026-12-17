---
name: bricscad-methods
description: Explains how to open, read, draw in and save drawings in BricsCAD
  safely. Use with every other job skill, and whenever BricsCAD hangs, crashes
  or stops answering.
---

# Working with BricsCAD

When working in BricsCAD:

1. Read the job brief, the project file in `.claude/agent/projects/` (including the last job history entry) and `.claude/agent/firm-defaults.md`
2. Decide the mode (see "Modes and questions" in `CLAUDE.md`). Ask any questions now, in one message
3. Check what is already done, so finished work isn't repeated
4. Check each drawing isn't open in the engineer's own BricsCAD:
   - Test it in PowerShell with `[IO.File]::Open(path,'Open','Read','None')`
   - If it's locked, ask the engineer to close it
   - A `.dwl` or `.dwl2` file with no BricsCAD running is a stale lock. Tell the engineer, and delete it only with their agreement
5. Record the SHA-256 fingerprint of each original in the project file, and make each original read-only with `attrib +R`
6. Open drawings read-only. To edit one, save a copy to `drawings/` first
7. Read the drawing with `dbx_dump.lsp`:
   - `dd:dump-active` for the drawing that is open (the default)
   - `dd:dump` without opening it, only for small drawings
   - Over about 100 000 objects: dump model space, paper space and viewports separately
8. Summarise the dump with `dump_summary.py` and `vp_regions.py`
9. **Checkpoint:** write a plan. Careful mode: stop for approval. Quick mode: put the plan in the report and carry on
10. Draw:
   - Small edits (up to a few hundred objects): use `bricscad_create_entities`, `bricscad_modify_entities`, `bricscad_erase_entities`, `bricscad_set_layer` and `bricscad_set_attributes`. Each call is one undo step
   - Bulk work: a one-off Python script in `work/` writes the LISP and the expected count per layer. Load `draw_helpers.lsp`, then the generated LISP, in chunks (start with about 500 objects per chunk)
   - Check the counts match exactly with `dh:counts`
11. At the end of the job:
   - Check the originals' fingerprints haven't changed
   - Delete the `.bak` files beside drawings you created
   - Empty `.claude/agent/work/`
   - Update the project file's "Drawings" and "Open items" sections
   - Add one to three lines to the job history in the project file

## Rules
- Run Python as `python -B`
- Scratch files go only in `.claude/agent/work/`
- Reuse the tools in `.claude/agent/tools/`. Ask before adding or changing one
- In LISP, use forward slashes in paths, and save with `_.QSAVE` or `_.SAVEAS`
- Load LISP files only from `.claude/agent/tools/` or `.claude/agent/work/`, so the safety hook can check them
- Take previews one at a time, and never save them in the engineer's folders
- Delete BricsCAD's default viewport before adding your own to a new layout
- Never close the engineer's BricsCAD, and never change `ISAVEBAK`
- Never use ObjectDBX on large drawings. It crashed BricsCAD at about 300 000 objects
- If BricsCAD hangs opening a drawing, the file is probably open elsewhere. Check for locks
- If BricsCAD is silent for a long time and not busy, a dump is stuck. Tell the engineer
- If `bricscad_status` says "not running" while BricsCAD is open, the connection restarted. Close only the copy you started, then start again
- If BricsCAD crashes, say so in the report, with the step it was on. Its crash report is `crash_report.txt` beside the drawing

## Lessons learned
- BricsCAD's LISP engine crashed twice during jobs in December 2026. The cause isn't confirmed. Sending LISP in chunks and avoiding ObjectDBX dumps are the first things to try
