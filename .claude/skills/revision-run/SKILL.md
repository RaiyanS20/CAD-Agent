---
name: revision-run
description: Carries the engineer's electrical drawing onto a new architect
  revision and shows what changed. Use for "Rev D is in", "process the new
  revision", or a new drawing in the inbox or a project's architect folder.
---

# Revision Run

When a new revision comes in:

1. Load `bricscad-methods` and `clean-background`
2. Record the new drawing's fingerprint, move it from `inbox/` (or where the engineer put it) to `architect/rev-<X>/`, and make it read-only
3. Open both revisions read-only and check they line up: units, base point, grids and columns
4. Compare the revisions on the architect's original layers with `rev_compare.py`
5. Number the change zones C1, C2 ... and describe each by room or grid line
6. Make the new background with `clean-background`
7. Save the previous electrical drawing as a new draft, and point its xref at the new background
8. Flag (F1, F2 ...) every electrical item that is now:
   - Inside a wall or a door swing
   - No longer on a wall
   - Inside a change zone
   - In a room that changed or disappeared
9. Propose fixes (P1, P2 ...) as copies, only where a wall simply moved
10. Draw revision clouds around the change zones
11. Write `reports/<drawing>-rev<X>.md`, and tell the engineer how many changes, flags and proposals there are

## Rules
- If the building moved, rotated or changed scale, stop and ask. This is a hard stop in both modes
- Never move the engineer's items. Proposals are copies on `Z-REVIEW-PROPOSED`
- Review layers: `Z-REVIEW-ARCH-CHANGES`, `Z-REVIEW-FLAGS` and `Z-REVIEW-PROPOSED`
- Don't rely on object handles between revisions
- Use grid-based (raster) zoning. Box-based zoning joined a whole floor into one zone
- Comparison settings: the project file, then `firm-defaults.md`
- No images or PDFs. The clouds and flags in the draft show the changes
- The report has tables of changes, flags, proposals and BOQ counts (filled in after finalise)
- The engineer replies with decisions such as "accept P1 and P3, reject P2". Then use `review-finalise`
