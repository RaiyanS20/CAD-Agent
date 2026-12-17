"""Safety guard for the CAD agent. Claude Code runs it before risky actions (a PreToolUse hook).

It gives one of three answers:
  allow     the action is clearly safe, so Claude Code doesn't ask the engineer
  deny      the action breaks a golden rule, so it is blocked and Claude is told why
  (silent)  the guard isn't sure, so Claude Code asks the engineer as usual

If this script can't run, Claude Code asks the engineer as usual. The guard never
lets anything through by failing.

The real lock on originals is Windows' read-only flag (attrib +R). This guard
catches mistakes, like a seatbelt.

Standard library only, so it runs on office PCs that block unsigned programs.
"""
import json
import os
import posixpath
import re
import sys

# ---------------------------------------------------------------- paths

ROOT = ""


def norm(p):
    """A path as a lower-case forward-slash absolute path, resolved against the agent folder."""
    p = p.strip().strip('"').strip("'")
    p = p.replace("\\\\", "/").replace("\\", "/")
    if not (re.match(r"^[A-Za-z]:", p) or p.startswith("/")):
        p = ROOT + "/" + p
    return posixpath.normpath(p).lower()


def zone(p):
    """write: the agent may write here. protected: originals. inside: elsewhere in the agent
    folder. outside: anywhere else on the PC."""
    p = norm(p)
    if p != ROOT and not p.startswith(ROOT + "/"):
        return "outside"
    rel = p[len(ROOT) + 1:]
    parts = rel.split("/")
    if parts[0] == "projects" and len(parts) >= 3:
        if parts[2] == "drawings":
            return "write"
        if parts[2] in ("architect", "feedback"):
            return "protected"
        return "inside"
    if parts[0] in ("reference projects", "resources", "inbox"):
        return "protected"
    if rel == ".claude/agent/work" or rel.startswith(".claude/agent/work/"):
        return "write"
    if rel.startswith(".claude/hooks") or rel.startswith(".claude/settings"):
        return "protected"
    return "inside"


def looks_like_path(s):
    return ("/" in s or "\\" in s) or re.search(r"\.(dwg|dxf|dwt|pdf|png|jpg|bmp|wmf|lsp|py|tsv|csv|txt|json)$", s, re.I)


def read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


# ---------------------------------------------------------------- answers

def answer(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))
    log(decision, reason)
    sys.exit(0)


def unsure(reason):
    log("ask", reason)
    sys.exit(0)


def log(decision, reason):
    try:
        with open(os.path.join(ROOT, ".claude", "hooks", "guard.log"), "a", encoding="utf-8") as f:
            f.write(f"{decision}\t{TOOL}\t{reason}\n")
    except OSError:
        pass


# ---------------------------------------------------------------- LISP

LISP_DENY = [
    (r"\bvl-file-delete\b", "deletes a file"),
    (r"\bvl-file-rename\b", "renames or moves a file"),
    (r"\bvl-file-copy\b", "copies files (move files with PowerShell instead)"),
    (r"\bstartapp\b", "starts a program"),
    (r"\bvl-registry-(write|delete)\b", "changes the Windows registry"),
    (r"wscript\.shell|shell\.application|scripting\.filesystemobject", "uses a Windows scripting object"),
    (r"\bvlax-(get-or-)?create-object\b", "creates a Windows object"),
    (r"\bvla-save(as)?\b", "uses vla-save, which opens a dialog or fails (use _.QSAVE or _.SAVEAS)"),
    (r"\(\s*setvar\s+\"isavebak\"", "changes ISAVEBAK"),
    (r"\(\s*setvar\s+\"secureload\"", "changes SECURELOAD"),
]
LISP_UNSURE = [
    (r"\beval\b", "builds code at run time (eval)"),
    (r"\(\s*read\s", "builds code at run time (read)"),
    (r"\bvl-symbol-value\b", "builds code at run time"),
    (r"\bvla-wblock\b", "writes blocks to a file"),
]
DENY_COMMANDS = {"shell", "sh", "quit", "exit", "closeall", "del", "run", "start", "explorer", "notepad"}
WRITE_COMMANDS = {"saveas", "save", "wblock", "dxfout", "export", "plot", "publish", "etransmit",
                  "bmpout", "pngout", "jpgout", "wmfout"}
STRING = r'"((?:[^"\\]|\\.)*)"'


def strip_comments(code):
    out, i, n, in_str = [], 0, len(code), False
    while i < n:
        c = code[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(code[i + 1])
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif code.startswith(";|", i):
            end = code.find("|;", i + 2)
            i = n if end < 0 else end + 2
            continue
        elif c == ";":
            end = code.find("\n", i)
            i = n if end < 0 else end
            continue
        else:
            out.append(c)
        i += 1
    return "".join(out)


def cmd_name(s):
    return s.lstrip("_.-+'").lower()


def check_lisp(code, problems, doubts, trusted=False):
    code = strip_comments(code)
    low = code.lower()
    for pat, why in LISP_DENY:
        if re.search(pat, low):
            problems.append(f"the LISP {why}")
    if trusted:
        return
    for pat, why in LISP_UNSURE:
        if re.search(pat, low):
            doubts.append(f"the LISP {why}")

    lits = [m for m in re.finditer(STRING, code)]
    # command names: the first string after (command / (command-s / (vl-cmdf, and any "_.XXX" string
    first_args = set()
    for m in re.finditer(r"\(\s*(command|command-s|vl-cmdf)\b", low):
        nxt = re.compile(STRING).search(code, m.end())
        if nxt:
            first_args.add(nxt.start())
    for k, m in enumerate(lits):
        s = m.group(1)
        if not (m.start() in first_args or re.match(r"^_?\.", s)):
            continue
        name = cmd_name(s)
        if name in DENY_COMMANDS:
            problems.append(f"the LISP runs the {s} command")
        elif name in WRITE_COMMANDS:
            target = next((t.group(1) for t in lits[k + 1:k + 8] if looks_like_path(t.group(1))), None)
            if target is None:
                doubts.append(f"the LISP runs {s} and the guard can't see where it writes")
            else:
                check_write(target, problems, doubts, f"{s} writes to")

    for m in re.finditer(r"\(\s*open\s+(" + STRING + r"|[^\s()]+|\([^()]*\))\s+\"([wa])\"", code, re.I):
        target = m.group(1)
        if target.startswith('"'):
            check_write(target[1:-1], problems, doubts, "the LISP writes a file at")
        else:
            doubts.append("the LISP writes a file whose path the guard can't see")

    arg = r'("(?:[^"\\]|\\.)*"|[^\s()]+)'
    for m in re.finditer(r"\(\s*dd:dump\s+" + arg + r"\s+" + arg + r"\s*\)", code, re.I):
        out = m.group(2)
        if out.startswith('"'):
            check_write(out.strip('"'), problems, doubts, "the dump writes to")
        else:
            doubts.append("the dump's output path isn't visible")
    for m in re.finditer(r"\(\s*dd:dump-active\s+" + arg + r"\s*\)", code, re.I):
        out = m.group(1)
        if out.startswith('"'):
            check_write(out.strip('"'), problems, doubts, "the dump writes to")
        else:
            doubts.append("the dump's output path isn't visible")

    for m in re.finditer(r"\(\s*load\s+(" + STRING + r"|\S+)", code, re.I):
        arg = m.group(1)
        if not arg.startswith('"'):
            doubts.append("the LISP loads a file whose path the guard can't see")
            continue
        path = arg[1:-1]
        full = norm(path)
        tools = ROOT + "/.claude/agent/tools/"
        work = ROOT + "/.claude/agent/work/"
        if not (full.startswith(tools) or full.startswith(work)):
            doubts.append(f"the LISP loads {path}, outside the tools and work folders")
            continue
        try:
            text = read_text(path_on_disk(full))
        except OSError:
            doubts.append(f"the guard couldn't read {path}")
            continue
        check_lisp(text, problems, doubts, trusted=full.startswith(tools))


def path_on_disk(lowered):
    """The guard lower-cases paths to compare them. Windows doesn't care about case, but
    other systems do, so find the real file under the agent folder when testing elsewhere."""
    if os.path.exists(lowered):
        return lowered
    rel = lowered[len(ROOT) + 1:]
    cur = ROOT_REAL
    for part in rel.split("/"):
        try:
            match = next(e for e in os.listdir(cur) if e.lower() == part)
        except (OSError, StopIteration):
            return lowered
        cur = os.path.join(cur, match)
    return cur


def check_write(target, problems, doubts, what):
    z = zone(target)
    if z == "write":
        return
    if z in ("protected", "outside"):
        problems.append(f"{what} {target}, which is {'an original' if z == 'protected' else 'outside the agent folder'}")
    else:
        doubts.append(f"{what} {target}, outside drawings/ and work/")


# ---------------------------------------------------------------- shell commands

PY_DENY = ["subprocess", "os.system", "os.popen", "os.spawn", "os.exec", "os.remove", "os.unlink",
           "os.rmdir", "os.removedirs", "os.rename", "os.replace", "os.chmod", "shutil", ".unlink(",
           ".rmdir(", ".rename(", "socket", "urllib", "requests", "http.", "ftplib", "smtplib", "ctypes",
           "winreg", "__import__", "importlib", "exec(", "eval(", "pickle", "marshal",
           "webbrowser", "popen", "startfile"]
DELETE_VERBS = {"remove-item", "rm", "del", "erase", "rd", "rmdir", "ri"}
MOVE_VERBS = {"move-item", "mv", "move", "mi", "rename-item", "ren", "rni"}
WRITE_VERBS = {"copy-item", "cp", "copy", "cpi", "set-content", "sc", "add-content", "ac", "out-file",
               "new-item", "ni", "set-itemproperty", "sp", "icacls", "takeown"}


def tokens(cmd):
    return [t.strip('"').strip("'") for t in re.findall(r'"[^"]*"|\'[^\']*\'|\S+', cmd)]


def check_python_script(path):
    """None if the generated script looks safe, else the reason for doubt."""
    try:
        text = read_text(path_on_disk(norm(path)))
    except OSError:
        return "the guard couldn't read the script"
    low = text.lower()
    bad = [w for w in PY_DENY if w in low]
    if bad:
        return "the script uses " + ", ".join(bad)
    writes = re.search(r"open\([^)]*[\"'](w|a|wb|ab|x)[\"']|write_text|write_bytes|json\.dump\(|to_csv", low)
    for m in re.finditer(r'"([^"\n]*)"|\'([^\'\n]*)\'', text):
        s = m.group(1) if m.group(1) is not None else m.group(2)
        if looks_like_path(s) and ("/" in s or "\\" in s):
            z = zone(s)
            if z == "outside" and re.match(r"^[A-Za-z]:|^/", s.replace("\\\\", "/")):
                return f"the script mentions {s}, outside the agent folder"
            if z == "protected" and writes:
                return f"the script writes files and mentions {s}, an original"
    return None


def check_shell(cmd):
    if re.search(r"[;&|`<>\n]|\$\(", cmd):
        unsure("the command has more than one part")
    t = tokens(cmd)
    if not t:
        unsure("empty command")
    verb = t[0].lower()
    base = verb.replace("\\", "/").rsplit("/", 1)[-1]
    args = t[1:]
    paths = [a for a in args if not a.startswith("-") and looks_like_path(a)]

    if base in ("python", "python.exe", "py", "py.exe", "python3", "python3.exe"):
        flags = []
        rest = list(args)
        while rest and rest[0].startswith("-"):
            flags.append(rest.pop(0))
        if any(f in ("-c", "-m") for f in flags) or not rest:
            unsure("python runs code that isn't a script file")
        script = norm(rest[0])
        if script.startswith(ROOT + "/.claude/agent/tools/") and script.endswith(".py") \
                and os.path.isfile(path_on_disk(script)):
            tool_paths = [a for a in rest[1:] if not a.startswith("-") and looks_like_path(a)]
            if any(zone(a) == "outside" for a in tool_paths):
                unsure("the tool is given a path outside the agent folder")
            if len(tool_paths) >= 2 and zone(tool_paths[-1]) == "protected":
                answer("deny", "the tool would write over an original (golden rule 1)")
            answer("allow", "runs one of the agent's own tools")
        if script.startswith(ROOT + "/.claude/agent/work/") and script.endswith(".py"):
            why = check_python_script(rest[0])
            if why:
                unsure(why)
            answer("allow", "runs a generated script that passed the guard's checks")
        unsure("python runs a script outside the tools and work folders")

    if base in ("get-filehash", "sha256sum") or (base == "certutil" and "-hashfile" in [a.lower() for a in args]):
        answer("allow", "only reads a file's fingerprint")

    if base == "attrib":
        if any(a.lower() == "-r" for a in args):
            if any(zone(p) == "protected" for p in paths):
                answer("deny", "originals stay read-only (golden rule 1)")
            unsure("attrib removes a read-only flag")
        flags_ok = all(a.lower() in ("+r", "/s", "/d") for a in args if a[:1] in "+-/" and not looks_like_path(a[1:]))
        if flags_ok and "+r" in [a.lower() for a in args] and all(zone(p) != "outside" for p in paths):
            answer("allow", "only marks files read-only")
        unsure("attrib with unusual arguments")

    if base in DELETE_VERBS:
        if any(zone(p) == "protected" for p in paths):
            answer("deny", "never delete an original (golden rule 1)")
        if paths and all(zone(p) == "write" and (norm(p).startswith(ROOT + "/.claude/agent/work") or norm(p).endswith(".bak"))
                         for p in paths):
            answer("allow", "deletes scratch files or .bak files only")
        unsure("deletes files")

    if base in MOVE_VERBS:
        if len(paths) >= 2:
            src, dst = paths[0], paths[-1]
            if zone(src) == "protected" and not norm(src).startswith(ROOT + "/inbox"):
                answer("deny", "never move or rename an original once it is filed (golden rule 1)")
            dz = norm(dst)
            if norm(src).startswith(ROOT + "/inbox/") and re.match(
                    re.escape(ROOT) + r"/projects/[^/]+/(architect|feedback)(/|$)", dz):
                answer("allow", "files a new original from the inbox")
        unsure("moves or renames files")

    if base in WRITE_VERBS:
        if any(zone(p) == "protected" for p in paths):
            answer("deny", "never write over or change an original (golden rule 1)")
        unsure("writes or changes files")

    if any(zone(p) == "protected" for p in paths):
        unsure("the command touches an original")
    unsure("not one of the commands the guard knows")


# ---------------------------------------------------------------- main

TOOL = "?"
ROOT_REAL = ""


def main():
    global ROOT, ROOT_REAL, TOOL
    data = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace") or "{}")
    ROOT_REAL = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    ROOT = norm(ROOT_REAL) if re.match(r"^[A-Za-z]:|^/", ROOT_REAL.replace("\\", "/")) else posixpath.normpath(ROOT_REAL).lower()
    TOOL = data.get("tool_name", "")
    inp = data.get("tool_input") or {}

    if TOOL in ("Bash", "PowerShell"):
        check_shell(inp.get("command", ""))

    if not TOOL.startswith("mcp__bricscad__"):
        unsure("not a tool the guard checks")
    name = TOOL.split("__")[-1]

    if name == "bricscad_run_lisp":
        problems, doubts = [], []
        check_lisp(inp.get("code", ""), problems, doubts)
        if problems:
            answer("deny", "Blocked by the CAD agent's guard: " + "; ".join(problems) + ". Stop and tell the engineer.")
        if doubts:
            unsure("; ".join(doubts))
        answer("allow", "LISP passed the guard's checks")

    if name in ("bricscad_save_drawing", "bricscad_export_dxf", "bricscad_plot_pdf"):
        path = inp.get("path")
        if not path:
            answer("allow", "re-saves the open drawing (originals are opened read-only and marked read-only)")
        z = zone(path)
        if z == "write":
            answer("allow", "writes inside drawings/ or work/")
        if z in ("protected", "outside"):
            answer("deny", f"Blocked by the CAD agent's guard: {path} is "
                           f"{'an original' if z == 'protected' else 'outside the agent folder'}. "
                           "Save to the project's drawings folder instead.")
        unsure(f"writes to {path}")

    unsure("not a tool the guard checks")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # never let a guard bug approve anything
        print(f"CAD agent guard error: {e}", file=sys.stderr)
        sys.exit(1)
