---
name: new-layout-design
description: Drafts a new small power, lighting or reticulation layout, following reference drawings and the client's brief. Use when the engineer asks for a new layout design.
---

# New Layout Design

When asked to draft a new layout:

1. Load `bricscad-methods` and `clean-background`
2. Read `firm-defaults.md`. Study the reference drawings in `reference projects/` only for what it doesn't cover:
   - Layers, blocks and symbols for each service
   - How symbols sit on walls, and how mounting heights are shown
   - How circuits are marked, and whether routes are drawn
   - Text, legend and title block
3. Read the client's brief with `docx_text.py` and list the electrical requirements
4. Write the conventions, the rules to confirm and the brief requirements in the project file and the report
5. **Checkpoint:** careful mode asks the engineer to confirm them, in one message with suggested answers. Quick mode carries on. Either way, mark anything unknown as TBC
6. Make the background with `clean-background`, keeping benches and furniture
7. Create `drawings/<job>-ELEC-v1.dwg` and attach the background
8. Make a room schedule. Careful mode shows it to the engineer with the step 5 questions, or at this point if the background wasn't ready then
9. Place the items and circuits
10. Draw the reticulation in the reference's style
11. Check every room, circuit and label against the rules
12. Write `reports/<job>-v1.md` with the room schedule, circuit schedule and block counts

## Rules
- The engineer makes every engineering decision. Never invent points per circuit, cable sizes, protection or diversity
- Record the engineer's decisions as D1, D2 ... word for word
- A placeholder like `[X] W` means a value is still needed. Use a provisional value, clearly marked
- If the brief leaves a big choice open, draft the options side by side and let the engineer choose
- Keep items off door swings, windows and walls, and respect clearances near sinks
- Use blocks from `resources/blocks/`. Copying a symbol from a reference is allowed in quick mode if it is listed in the report. In careful mode, ask first
- Firm defaults explain what words mean at this firm, for example "reticulation"
- Take the drafting style from the reference, but take quantities from the brief and the engineer
- Changes after review go into a new version (v2, v3 ...). Never edit an earlier version
