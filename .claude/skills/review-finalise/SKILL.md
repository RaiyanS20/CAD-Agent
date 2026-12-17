---
name: review-finalise
description: Applies the engineer's decisions after a revision review and saves the final drawing. Use when the engineer replies with decisions such as "accept P1 and P3, reject P2, move F4".
---

# Review and Finalise

When the engineer gives their decisions:

1. Load `bricscad-methods`
2. Repeat each decision back in one line. Ask only if something is unclear
3. Apply them:
   - Accepted proposal: move the original to the proposal, then erase the proposal
   - Rejected proposal: erase the proposal only
   - Custom instruction: do exactly what was asked
   - Flags not mentioned: leave them, and list them in the report
4. Delete the review layers, or freeze them if the project file says so
5. Update the title block with the revision description
6. Save as `drawings/<drawing>-ELEC-rev<X>.dwg`. Keep the draft
7. Count the blocks and compare them with the previous revision for the BOQ
8. Update the existing report with the decisions, the final file and any open flags
9. Add a line to the job history in the project file

## Rules
- This is the only time you may change the engineer's items, and only as they instruct
- If the title block uses loose text, edit it by position and say so in the report
- Plot a PDF only if the engineer asks
- Don't start a new report. Update the one from the revision run