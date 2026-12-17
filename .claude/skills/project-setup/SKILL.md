---
name: project-setup
description: Sets up the agent on a new PC, and starts new projects. Use for
  "run setup", the first session on a PC, or when a project is used with the
  agent for the first time.
---

# Project Setup

When setting up a new PC:

1. Check `python --version` in PowerShell shows Python 3.11 or later. If not, ask the engineer to install it from python.org, with "Add to PATH" ticked
2. If the `bricscad` tools aren't available:
   - Install them with `python -m pip install --user bricscad-mcp==0.2.0`
   - If `.mcp.json` doesn't exist, copy `.mcp.json.example` to `.mcp.json` and put the full path of `python.exe` in `command` (find it with `(Get-Command python).Source`)
   - Ask the engineer to restart Claude Code and approve the `bricscad` server
3. Run `bricscad_list_versions`. If two versions are installed, suggest one for the agent and one for the engineer
4. Start BricsCAD and check `bricscad_status`
5. Check `resources/blocks/` has the block library and `reference projects/` has at least one finished project. If not, tell the engineer. The agent works without them, but it will invent symbols
6. Read `firm-defaults.md`. Ask only for what it doesn't cover

When starting a new project:

1. Create `projects/<project>/` with `architect/`, `drawings/` and `reports/`
2. Create the project file `.claude/agent/projects/<project>.md`, using the outline below
3. File the architect drawings (from `inbox/` or where the engineer says) in `architect/rev-<X>/`. Record their fingerprints and make them read-only with `attrib +R`
4. Copy any existing electrical drawing into `drawings/`. Leave the engineer's original where it is
5. Inspect each architect drawing: units, layers, layouts, xrefs and counts
6. Use the background option from the brief, or the firm default (see `clean-background`)
7. **Checkpoint:** propose a cleanup plan in `reports/<project>-setup.md`
8. If the electrical work is inside the architect's file, propose moving it into its own drawing at the same coordinates
9. Make the background with `clean-background`, and attach it to the electrical drawing
10. If there is a previous revision, do a trial `revision-run` and compare it with what the engineer knows changed

## Rules
- Attach the background as an overlay xref called `ARCH-BG`, at 0,0,0, scale 1, rotation 0, with a relative path
- Keep the background and the electrical drawing together in `drawings/`
- Default cleanup: see the Background section of `firm-defaults.md`
- For design jobs, suggest a layer set so furniture can be switched off
- Never touch the engineer's original files
- Keep `CLAUDE.md` and `.claude/` visible, and `.mcp.json` hidden
- The project file records only what differs from `firm-defaults.md`

## Project file outline
```
# <Project name>
## Drawings
## Engineer's layers (only if they differ from the firm defaults)
## Background
## Cleanup rules
## Revision settings (only what differs from the defaults)
## Decisions (D1, D2 ... word for word)
## Open items
## Fingerprints (SHA-256)
## Job history
```
