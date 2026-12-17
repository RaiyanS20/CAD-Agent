# CAD Agent

An AI assistant for electrical drafting in BricsCAD. It runs in Claude Code and controls its own BricsCAD window. It does the repetitive drafting, and you make every design decision.

**Status: working prototype.** It has been used on live projects, but expect rough edges. Check everything it produces before it leaves the office. You sign the drawing, so you check it.

## What it does

| Job | What you get |
|---|---|
| Set up a project | Project folders, the architect's files filed and locked, a project memory file |
| Clean background | The architect's drawing stripped to what you need and greyed out |
| Revision run | What changed between the architect's revisions, your items that are affected, and proposed fixes |
| Finalise after review | Your accept/reject decisions applied, title block updated, BOQ counts |
| New layout | A first draft of small power, lighting or reticulation, in the firm's drafting style |
| Apply mark-ups | A reviewer's comments applied, each change marked, skipped comments flagged |

It won't decide design loads, cable sizes, protection, diversity or DB positions. It leaves those as TBC or puts proposals on a review layer.

## What you need

- A Windows 10 or 11 PC.
- **BricsCAD** (any licence level, including Lite). The agent starts its own copy. Only one copy of each BricsCAD version can run at a time, so either close yours while the agent works, or install a second version for the agent if your licence allows.
- **Python 3.11 or later**, from [python.org](https://www.python.org/downloads/windows/). Tick "Add python.exe to PATH" when installing.
- **Claude Code**, with a Claude plan that includes it (Pro, Max, Team or Enterprise, or a Console account). The free plan doesn't.
- **Git**, to download this repo. [Git for Windows](https://git-scm.com/downloads/win) also gives Claude Code a Bash shell, which is optional.
- Access to this GitHub repo.

## One-time setup (about 20 minutes)

1. **Install Python** from python.org, with "Add python.exe to PATH" ticked. Open PowerShell and check:
   ```powershell
   python --version
   ```
2. **Install Claude Code** in PowerShell, then open a new PowerShell window and check it works:
   ```powershell
   irm https://claude.ai/install.ps1 | iex
   claude --version
   ```
   If the office PC blocks the script, ask IT, or try `winget install Anthropic.ClaudeCode`.
3. **Download the agent to `C:\CAD-Agent`.** Use exactly this folder, because the agent's rules expect it.
   ```powershell
   cd C:\
   git clone https://github.com/RaiyanS20/CAD-Agent.git
   ```
4. **Install the BricsCAD connection:**
   ```powershell
   python -m pip install --user bricscad-mcp==0.2.0
   ```
5. **Point the connection at your Python.** Copy `.mcp.json.example` to `.mcp.json`. Find your Python's path with the command below, and put it in `command`, with every `\` doubled (for example `C:\\Users\\you\\AppData\\Local\\Programs\\Python\\Python313\\python.exe`).
   ```powershell
   (Get-Command python).Source
   ```
6. **Add the firm's files.** These stay on your PC and never go to GitHub:
   - `resources\blocks\`: the block library.
   - `resources\standards\`: SANS documents and other guides.
   - `reference projects\`: two or three finished projects (DWG and PDF) whose drafting style the agent should copy.
7. **Start Claude Code in the folder:**
   ```powershell
   cd C:\CAD-Agent
   claude
   ```
   Log in when asked, and approve the `bricscad` server. Then type `/project-setup`. The agent checks everything and fixes what it can. If steps 4 and 5 didn't work, it will do them for you.
8. **Check the safety guard works:**
   ```powershell
   python -B .claude\hooks\test_guard.py
   ```
   The last line should say `failures: 0`.

## Using it

### Start a session

```powershell
cd C:\CAD-Agent
claude
```

Close your own BricsCAD if it's the same version the agent uses. Don't click in the agent's BricsCAD window. It's working.

### Give it a job

Drop new files into `inbox\`, then type what you want. Talk to it like you would to a junior drafter. Some examples:

| You want to | Type |
|---|---|
| Start a new project | `New project DEMO-01, office fit-out. The architect's ground floor plan is in the inbox. Set it up and make a clean background.` |
| Process a new revision | `Rev C for DEMO-01 is in the inbox. Do a revision run. Quick mode.` |
| Give decisions after a revision | `DEMO-01 Rev C: accept P1 and P3, reject P2, move F4 300 mm left.` |
| Draft a new layout | `Draft the small power layout for DEMO-01 from the client brief in the inbox.` |
| Apply review comments | `The reviewer's mark-ups for DEMO-01 are in the inbox. Apply them. Quick mode.` |
| Run a skill by name | `/clean-background` or `/revision-run`, then say which project |

### Get fewer questions

The agent asks before it guesses. That is safer, but it can be tiring. To cut the questions down:

1. **Say "quick mode"** (or "just do it"). It stops asking, makes the safest choice, flags it, and lists every assumption at the top of its report. Proposals still go on review layers, so a wrong guess costs nothing.
2. **Fill in a job brief.** Copy `templates\job-brief.md` to `projects\<job>\brief.md`, or paste it into the chat. Anything you fill in, it won't ask about.
3. **Keep `firm-defaults.md` up to date** (in `.claude\agent\`). It holds the firm's layers, colours, symbols, sheet numbers and title block. The agent reads it before asking anything. Items marked **(confirm)** need checking once.
4. **Reply "defaults"** to its first set of questions if its suggested answers are fine. It asks everything in one message, with a suggested answer for each.

The first job on a project runs in careful mode by default. Later jobs run in quick mode.

Even in quick mode, it always stops if:
- an action would change an original or write outside `C:\CAD-Agent`;
- the building moved, rotated or changed scale between revisions;
- BricsCAD shows a dialog, crashes, or a file is locked;
- the counts don't add up.

### Permission prompts

Claude Code asks before risky actions. A safety guard (`.claude\hooks\guard.py`) checks the agent's LISP, saves and file commands first:
- clearly safe: it approves them, so you aren't asked;
- breaks a rule (for example, saving over an architect's original): it blocks them;
- not sure: Claude Code asks you as usual.

If you get asked about every LISP run, the guard isn't running. Check that `python --version` works in PowerShell.

### What you get back

- `projects\<job>\drawings\`: new drawings, as new versions (v1, v2 ...). It never overwrites your work.
- `projects\<job>\reports\`: one plain-English report per job. It starts with what you need to check or decide.
- Review layers, which don't plot:
  - `Z-REVIEW-ARCH-CHANGES`: clouds around what the architect changed (C1, C2 ...).
  - `Z-REVIEW-FLAGS`: your items that need a look (F1, F2 ...).
  - `Z-REVIEW-PROPOSED`: suggested fixes, as copies (P1, P2 ...). Accept or reject them in your reply.
  - `Z-REVIEW-FEEDBACK`: changes made from a reviewer's comments (FB1, FB2 ...).
- `.claude\agent\projects\<job>.md`: the agent's memory of the project, holding your decisions, rules and history. You can edit it.

## What it will never do

- Edit or save over an original. Architect files, reference projects and resources are made read-only when filed, and the guard blocks writes to them.
- Change your work unless you told it to in that session.
- Make engineering decisions.
- Start other programs, write outside `C:\CAD-Agent`, or delete anything except its own scratch files and the `.bak` files BricsCAD leaves beside its drawings.

## Known limitations

- **Revision runs:** the flagging and proposal steps haven't been tested on a real electrical drawing yet. Check flags carefully, and report what it missed.
- **Crashes:** BricsCAD crashed twice during big jobs in December 2026. The agent works on copies, so nothing was lost, but expect the odd restart.
- **Very large drawings** (around 300 000 objects) are slow and need dumping in parts.
- **Symbols:** until `resources\blocks\` is filled, it invents simple symbols and marks them "NEW SYMBOL".
- **The BricsCAD connection** (bricscad-mcp 0.2.0) is early-stage software.
- **Project memory is per PC.** Two people on the same project don't share the agent's project file yet.
- Windows only.

## Troubleshooting

| Problem | What to do |
|---|---|
| The agent says the `bricscad` tools aren't available | Check `.mcp.json` has the right Python path. Restart Claude Code and approve the `bricscad` server. |
| BricsCAD hangs opening a drawing | The drawing is open in your BricsCAD, or a stale `.dwl` file is left over from a crash. Close the drawing, then tell the agent. |
| "BricsCAD not running" while its window is open | The connection restarted. Tell the agent to restart its BricsCAD. |
| The office PC blocks a program | Tell IT which file. Use the python.org Python. The agent expects that signed build. |
| The guard blocked an action | Read the reason. It is protecting an original. If the guard is wrong, raise an issue on GitHub. |
| Asked about every LISP run | The guard isn't running. Check `python --version` in PowerShell. |
| Too many questions | Say "quick mode", fill in a job brief, and update `firm-defaults.md`. |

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
  .claude\agent\          firm defaults, tools, project memory, scratch space
  .claude\hooks\          the safety guard and its tests
```

## Building on it

See [CONTRIBUTING.md](CONTRIBUTING.md). In short, edit the skills in plain English, keep client files out of git, and test changes on a past job before sharing them.

## Credits

- BricsCAD connection: [bricscad-mcp](https://github.com/alesdev88/bricscad-mcp) by Aleš Dolenec (MIT licence), installed from PyPI.
- Built by Raiyan Sharif.
