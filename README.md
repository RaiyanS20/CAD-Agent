# CAD Agent

CAD Agent is an AI assistant for electrical drafting in BricsCAD. It runs inside Claude Code and works in its own BricsCAD window, taking care of the repetitive drafting. Design decisions are left to you.

> **Status:** working prototype. It has been used on live projects, but there are still rough edges, so check everything it produces.

## What it can do

| Ask it to | You get |
|---|---|
| Set up a project | Project folders, the architect's files filed and locked, and a project memory file |
| Clean a background | The architect's drawing stripped back to what you need and greyed out |
| Run a revision | What changed between the architect's revisions, which of your items are affected, and proposed fixes |
| Finalise after review | Your accept/reject decisions applied, the title block updated, and BOQ counts |
| Draft a new layout | A first draft of small power, lighting or reticulation in the firm's drafting style |
| Apply mark-ups | A reviewer's comments applied with each change marked, and anything it skipped flagged |

## What it won't do

- Make engineering decisions. Design loads, cable sizes, protection, diversity and DB positions are left as TBC or drawn as proposals on a review layer.
- Edit or save over an original. Architect files, reference projects and resources are made read-only when they're filed, and the safety guard blocks any writes to them.
- Change your work unless you asked it to in that session.
- Start other programs or write anywhere outside `C:\CAD-Agent`.
- Delete anything apart from its own scratch files and the `.bak` files BricsCAD leaves next to its drawings.

## What you need

- A Windows 10 or 11 PC
- BricsCAD, any licence level including Lite (see the note below)
- Python 3.11 or later, from [python.org](https://www.python.org/downloads/windows/)
- Claude Code, on a Claude plan that includes it (Pro, Max, Team, Enterprise or a Console account). The free plan doesn't include it.
- Git, to download the repo. [Git for Windows](https://git-scm.com/downloads/win) also gives Claude Code a Bash shell, which is handy but optional.
- Access to this GitHub repo

**A note on BricsCAD:** the agent starts its own copy, and only one copy of each BricsCAD version can run at a time. Either close yours while the agent is working, or install a second version just for the agent if your licence allows it.

## Setup

You only need to do this once. It takes about 20 minutes. Run all the commands in PowerShell.

1. **Install Python** from python.org. Tick "Add python.exe to PATH" during the install, then check it worked:
   ```powershell
   python --version
   ```

2. **Install Claude Code**, then open a new PowerShell window and check it:
   ```powershell
   irm https://claude.ai/install.ps1 | iex
   claude --version
   ```
   If the office PC blocks the script, try `winget install Anthropic.ClaudeCode` or ask IT.

3. **Download the agent into `C:\CAD-Agent`.** It has to be this exact folder, because the agent's rules point there.
   ```powershell
   cd C:\
   git clone https://github.com/RaiyanS20/CAD-Agent.git
   ```

4. **Install the BricsCAD connection:**
   ```powershell
   python -m pip install --user bricscad-mcp==0.2.0
   ```

5. **Point the connection at your Python.** Copy `.mcp.json.example` to `.mcp.json`. Then find your Python path:
   ```powershell
   (Get-Command python).Source
   ```
   Paste it into the `command` field, doubling every backslash. For example:
   `C:\\Users\\you\\AppData\\Local\\Programs\\Python\\Python313\\python.exe`

6. **Add the firm's files.** These stay on your PC and are never pushed to GitHub.
   - `resources\blocks\` for the block library
   - `resources\standards\` for SANS documents and other guides
   - `reference projects\` for two or three finished projects (DWG and PDF) whose drafting style the agent should follow

7. **Start Claude Code in the folder:**
   ```powershell
   cd C:\CAD-Agent
   claude
   ```
   Log in when asked and approve the `bricscad` server. Then type `/project-setup`. The agent checks the setup and fixes what it can, so if step 4 or 5 gave you trouble, it will sort those out here.

8. **Check the safety guard works:**
   ```powershell
   python -B .claude\hooks\test_guard.py
   ```
   The last line should read `failures: 0`.

## Using it

### Starting a session

```powershell
cd C:\CAD-Agent
claude
```

First close your own BricsCAD if it's the same version the agent uses. Once the agent opens its BricsCAD window, leave that window alone while it works.

### Giving it a job

Put any new files in `inbox\`, then type what you want, the same way you'd brief a junior drafter. For example:

| To do this | Type something like |
|---|---|
| Start a new project | `New project DEMO-01, office fit-out. The architect's ground floor plan is in the inbox. Set it up and make a clean background.` |
| Process a new revision | `Rev C for DEMO-01 is in the inbox. Do a revision run. Quick mode.` |
| Reply with your decisions | `DEMO-01 Rev C: accept P1 and P3, reject P2, move F4 300 mm left.` |
| Draft a new layout | `Draft the small power layout for DEMO-01 from the client brief in the inbox.` |
| Apply review comments | `The reviewer's mark-ups for DEMO-01 are in the inbox. Apply them. Quick mode.` |

You can also run a skill directly by typing its name, such as `/clean-background` or `/revision-run`, and then telling it which project.

### What you get back

- New drawings go in `projects\<job>\drawings\` as new versions (v1, v2 and so on). Your existing drawings are never overwritten.
- Each job gets a short report in `projects\<job>\reports\`. The first section lists what you need to check or decide.
- The agent keeps notes on each project in `.claude\agent\projects\<job>.md`: your decisions, any project rules, and a history of jobs. You can edit this file yourself.

Everything it wants you to look at goes on four review layers. None of them plot.

| Layer | What's on it | Labels |
|---|---|---|
| `Z-REVIEW-ARCH-CHANGES` | Clouds around what the architect changed | C1, C2 ... |
| `Z-REVIEW-FLAGS` | Your items that need a look | F1, F2 ... |
| `Z-REVIEW-PROPOSED` | Suggested fixes, drawn as copies | P1, P2 ... |
| `Z-REVIEW-FEEDBACK` | Changes made from a reviewer's comments | FB1, FB2 ... |

Use these labels when you reply, for example "accept P1, reject P2".

### Getting fewer questions

The agent would rather ask than guess. On the first job for a project it runs in careful mode and checks things with you. Later jobs on that project run in quick mode.

If it's asking too much:

- **Say "quick mode"** (or "just do it"). It stops asking, picks the safest option, and lists every assumption at the top of its report. Proposals still go on review layers, so you can simply reject a wrong guess.
- **Fill in a job brief.** Copy `templates\job-brief.md` to `projects\<job>\brief.md`, or paste it into the chat. It won't ask about anything you've filled in.
- **Keep `.claude\agent\firm-defaults.md` up to date.** It holds the firm's layers, colours, symbols, sheet numbers and title block, and the agent reads it before asking you anything. Items marked **(confirm)** only need checking once.
- **Reply "defaults"** to its first round of questions. It sends all its questions in one message with a suggested answer for each, so this accepts them all.

Even in quick mode, it will always stop and check with you if:

- an action would change an original or write outside `C:\CAD-Agent`
- the building has moved, rotated or changed scale between revisions
- BricsCAD shows a dialog or crashes, or a file is locked
- the counts don't add up

### Permission prompts

Claude Code asks you before doing anything risky. A safety guard (`.claude\hooks\guard.py`) looks at the agent's LISP, save and file commands first:

- If a command is clearly safe, the guard approves it and you aren't asked.
- If it breaks a rule, such as saving over an architect's original, the guard blocks it.
- If the guard isn't sure, Claude Code asks you as normal.

If you're being asked about every single LISP run, the guard isn't running. Check that `python --version` works in PowerShell.

## Known limitations

- The flagging and proposal steps in revision runs haven't been tested on a real electrical drawing yet. Check its flags carefully and report anything it missed.
- BricsCAD crashed twice during big jobs in December 2026. The agent works on copies, so nothing was lost, but expect the odd restart.
- Very large drawings (around 300 000 objects) are slow and have to be dumped in parts.
- Until `resources\blocks\` is filled, it draws simple stand-in symbols and labels them "NEW SYMBOL".
- The BricsCAD connection (bricscad-mcp 0.2.0) is early-stage software.
- Project notes are stored per PC, so two people on the same project don't share them yet.
- Windows only.

## Troubleshooting

| Problem | Fix |
|---|---|
| The agent says the `bricscad` tools aren't available | Check `.mcp.json` has the right Python path. Restart Claude Code and approve the `bricscad` server. |
| BricsCAD hangs while opening a drawing | Either the drawing is open in your own BricsCAD, or a stale `.dwl` file was left behind by a crash. Close the drawing, then tell the agent. |
| "BricsCAD not running", but its window is open | The connection restarted. Tell the agent to restart its BricsCAD. |
| The office PC blocks a program | Tell IT which file was blocked. Make sure you're using Python from python.org, since that's the signed build the agent expects. |
| The guard blocked an action | Read the reason it gives. If you think the guard got it wrong, raise an issue on GitHub. |
| You're asked about every LISP run | The guard isn't running. Check `python --version` works in PowerShell. |
| Too many questions | See [Getting fewer questions](#getting-fewer-questions). |

## Folder layout

```
C:\CAD-Agent\
  inbox\                  drop new files here
  projects\<job>\         architect\, drawings\, feedback\, reports\, brief.md
  reference projects\     finished projects to copy the style from
  resources\blocks\       the block library
  resources\standards\    SANS documents
  templates\job-brief.md  the job brief
  CLAUDE.md               the agent's main rules
  .claude\skills\         one folder per job type
  .claude\agent\          firm defaults, tools, project notes, scratch space
  .claude\hooks\          the safety guard and its tests
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The short version: the skills are written in plain English, so you can edit them directly. Keep client files out of git, and test any change on a past job before you share it.

## Credits

- BricsCAD connection: [bricscad-mcp](https://github.com/alesdev88/bricscad-mcp) by Aleš Dolenec (MIT licence), installed from PyPI.
- Built by Raiyan Sharif.
