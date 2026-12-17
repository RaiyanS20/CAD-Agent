# Building on the CAD Agent

Most of the agent is plain English. You can improve it without writing code.

## How it's put together

| File | What it does | Edit it when |
|---|---|---|
| `CLAUDE.md` | The standing rules for every job | A rule should apply to all jobs. Keep it short |
| `.claude/skills/<job>/SKILL.md` | Step-by-step instructions for one kind of job | A job's steps need changing |
| `.claude/agent/firm-defaults.md` | The firm's layers, colours, symbols, sheets and title block | The firm's practice changes, or the agent keeps asking the same thing |
| `templates/job-brief.md` | The job brief engineers fill in | A question comes up often enough to belong in the brief |
| `.claude/agent/tools/` | LISP and Python helpers the agent reuses | Rarely. The guard trusts these files, so review changes carefully |
| `.claude/hooks/guard.py` | The safety guard | Only with a test case (see below) |
| `.claude/settings.json` | Permissions and the guard hook | Rarely |

## Ground rules

- **Never commit client files.** `.gitignore` keeps out `projects/`, `inbox/`, `reference projects/`, `resources/` and the agent's project memory. Run `git status` before every commit and check the list.
- Work on a branch and open a pull request. Ask someone to look at it before merging.
- Restart Claude Code after changing `CLAUDE.md`, a skill or the settings.

## Changing a skill

- One idea per bullet, in short sentences.
- The `name` and `description` at the top decide when the skill is used. Keep them accurate.
- Mark a step where careful mode should stop with **Checkpoint:**. Quick mode skips checkpoints.
- Hard stops (things that always stop, in both modes) belong in `CLAUDE.md`. Keep them out of skills.
- Put what you learned from a job at the bottom, under "Lessons learned".

## Adding a skill

1. Copy an existing skill folder and rename it.
2. Change its `name` and `description`.
3. Add it to the skills list in `CLAUDE.md`.
4. Add an example prompt to the table in `README.md`.

## Adding or changing a tool

- Python: standard library only. Office PCs block extra packages.
- Run Python as `python -B`.
- LISP in `tools/` is trusted by the guard, so it is never scanned for risky calls beyond the basic blocklist. Don't put file deletion, program starts or saves to fixed paths in a tool.

## Changing the guard

1. Add a test case to `.claude/hooks/test_guard.py` for the new behaviour.
2. Change `guard.py`.
3. Run `python -B .claude\hooks\test_guard.py` and check it says `failures: 0`.

The guard should approve only what is clearly safe. When it isn't sure, it stays silent so Claude Code asks the engineer. A guard that crashes approves nothing.

## Testing a change before sharing it

Keep a test job on your PC: a finished project where you know the right answer.

- For revision runs: copy a finished job's background, move a few walls and doors yourself, and write down what you changed. Run `revision-run` and compare its changes, flags and proposals with your list.
- For layouts: draft a layout you've already done by hand, and compare.

Note what it got right, what it missed and what it flagged wrongly. Run the same tests after every change to a skill, so you know whether the change helped.

## Ideas list

- A set of revision-run test cases with known answers, run after every change.
- A Relux round trip: write rooms to Relux's ReCAD XML format, and read the calculated luminaire positions back into BricsCAD.
- Shared project memory on a network drive, so two engineers on one project see the same history.
- A full block library in `resources/blocks/`.
