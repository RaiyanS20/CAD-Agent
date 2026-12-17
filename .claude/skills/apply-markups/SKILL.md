---
name: apply-markups
description: Applies a reviewer's mark-up comments (usually marked-up PDFs) to the engineer's drawing. Use for "apply the review comments", "here's the feedback from the reviewer", or mark-up PDFs in the inbox.
---

# Apply Mark-ups

When the engineer gives you review mark-ups:

1. Load `bricscad-methods`
2. File the mark-up PDFs in `projects/<project>/feedback/` and record their fingerprints
3. Read each mark-up with the Read tool, page by page. Number every comment FB1, FB2 ... and note the sheet and where on the sheet it is
4. Sort each comment into: do, check only, needs the engineer, or needs the client
5. **Checkpoint:** list the comments and what you plan to do with each
6. Save the drawing as a new version in `drawings/` and work on that
7. Apply the "do" comments. Mark each change with a rectangle labelled with its FB number on `Z-REVIEW-FEEDBACK`
8. Put a flag on `Z-REVIEW-FLAGS` for every comment you skipped
9. Compare a dump before and after, and check that only the commented items changed
10. Write `reports/<drawing>-feedback.md` with a table: FB number, sheet, comment in short, result

## Rules
- This job allows changes on the engineer's layers, but only where a comment asks for it. Change nothing else
- If two comments conflict, follow the later one and say so in the report
- Don't change the title block or revision unless a comment asks for it
- A comment that needs a design decision (ratings, loads, DB positions) is "needs the engineer". Flag it, don't decide it
- Recount legend quantities after the changes
