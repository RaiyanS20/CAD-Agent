"""Tests for guard.py. Run from the agent folder with:  python -B .claude/hooks/test_guard.py
Every case should print "ok". Run this after any change to guard.py."""
import json, os, subprocess, sys, shutil, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(HERE, "guard.py")
TOOLS = os.path.join(HERE, "..", "agent", "tools")
WIN = "C:\\CAD-Agent"
TMP = tempfile.mkdtemp(prefix="guardtest")
PX = os.path.join(TMP, "CAD-Agent").replace("\\", "/")

# a small copy of the agent folder to test against
os.makedirs(PX + "/.claude/agent/tools"); os.makedirs(PX + "/.claude/agent/work"); os.makedirs(PX + "/.claude/hooks")
for f in os.listdir(TOOLS):
    shutil.copy(os.path.join(TOOLS, f), PX + "/.claude/agent/tools/")
w = PX + "/.claude/agent/work/"
open(w + "gen.lsp", "w").write('(dh:layer "ELE LIGHTING" 5)\n(command "_.SAVEAS" "" "%s/projects/J/drawings/J-v1.dwg")\n' % PX)
open(w + "bad.lsp", "w").write('(vl-file-delete "%s/projects/J/architect/a.dwg")\n' % PX)
open(w + "gen.py", "w").write('import json, math, re\npat = re.compile("x")\nopen(".claude/agent/work/out.lsp", "w").write("(princ)")\n')
open(w + "sneaky.py", "w").write('import subprocess\nsubprocess.run(["del", "x"])\n')
open(w + "writes_orig.py", "w").write('p = "projects/J/architect/rev-1/a.dwg"\nopen(p, "w").write("x")\n')

def run(root, tool, inp):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=root)
    r = subprocess.run([sys.executable, "-B", GUARD], input=json.dumps({"tool_name": tool, "tool_input": inp, "cwd": root}).encode(),
                       capture_output=True, env=env)
    if r.returncode not in (0,):
        return "ERROR:" + r.stderr.decode()
    out = r.stdout.decode().strip()
    return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else "ask"

L = "mcp__bricscad__bricscad_run_lisp"
S = "mcp__bricscad__bricscad_save_drawing"
P = "mcp__bricscad__bricscad_plot_pdf"
cases = [
 (WIN, L, {"code": '(command "_.QSAVE")'}, "allow"),
 (WIN, L, {"code": '(command "_.SAVEAS" "" "C:/CAD-Agent/projects/Job1/drawings/Job1-ELEC-v1.dwg")'}, "allow"),
 (WIN, L, {"code": '(command "_.SAVEAS" "" "C:/CAD-Agent/projects/Job1/architect/rev-1/a.dwg")'}, "deny"),
 (WIN, L, {"code": '(command "_.SAVEAS" "" "C:\\\\CAD-Agent\\\\reference projects\\\\x.dwg")'}, "deny"),
 (WIN, L, {"code": '(vl-file-delete "C:/CAD-Agent/.claude/agent/work/x.tsv")'}, "deny"),
 (WIN, L, {"code": '(startapp "notepad")'}, "deny"),
 (WIN, L, {"code": '(command "_.SHELL" "dir")'}, "deny"),
 (WIN, L, {"code": '(setvar "ISAVEBAK" 0)'}, "deny"),
 (WIN, L, {"code": '(eval (read "(princ)"))'}, "ask"),
 (WIN, L, {"code": '(dd:dump-active "C:/CAD-Agent/.claude/agent/work/rev21")'}, "allow"),
 (WIN, L, {"code": '(dd:dump "C:\\\\CAD-Agent\\\\reference projects\\\\House Rev6.dwg" "C:/CAD-Agent/.claude/agent/work/ref")'}, "allow"),
 (WIN, L, {"code": '(dd:dump "C:/x.dwg" "C:/CAD-Agent/projects/J/architect/out")'}, "deny"),
 (WIN, L, {"code": '(setq f (open "C:/CAD-Agent/.claude/agent/work/a.txt" "w"))'}, "allow"),
 (WIN, L, {"code": '(setq f (open "C:/Windows/a.txt" "w"))'}, "deny"),
 (WIN, L, {"code": '(setq f (open path "w"))'}, "ask"),
 (WIN, L, {"code": '(setq f (open "C:/CAD-Agent/projects/J/architect/a.txt" "r"))'}, "allow"),
 (WIN, L, {"code": '(command "_.-LAYER" "_S" "0" "")'}, "allow"),
 (WIN, L, {"code": '; vl-file-delete in a comment\n(princ)'}, "allow"),
 (WIN, L, {"code": '(command "_.-LAYER" "_M" "BUILDING SHELL" "")'}, "allow"),
 (WIN, L, {"code": '(command "_.PEDIT" e "_J" ss "" "_eXit")'}, "allow"),
 (WIN, L, {"code": '(command "_.PLOT")'}, "ask"),
 (WIN, L, {"code": '(vla-saveas doc "x")'}, "deny"),
 (WIN, L, {"code": '(command "QUIT")'}, "deny"),
 (PX, L, {"code": '(load "%s/.claude/agent/tools/draw_helpers.lsp")' % PX}, "allow"),
 (PX, L, {"code": '(load "%s/.claude/agent/tools/dbx_dump.lsp")(dd:dump-active "%s/.claude/agent/work/x")' % (PX, PX)}, "allow"),
 (PX, L, {"code": '(load "%s/.claude/agent/work/gen.lsp")' % PX}, "allow"),
 (PX, L, {"code": '(load "%s/.claude/agent/work/GEN.LSP")' % PX}, "allow"),
 (PX, L, {"code": '(load "%s/.claude/agent/work/bad.lsp")' % PX}, "deny"),
 (PX, L, {"code": '(load "D:/elsewhere/x.lsp")'}, "ask"),
 (WIN, S, {}, "allow"),
 (WIN, S, {"path": "C:\\CAD-Agent\\projects\\J\\drawings\\J-v2.dwg"}, "allow"),
 (WIN, S, {"path": "C:\\CAD-Agent\\projects\\J\\architect\\rev-2\\a.dwg", "overwrite": True}, "deny"),
 (WIN, S, {"path": "D:/other/x.dwg"}, "deny"),
 (WIN, S, {"path": "C:/CAD-Agent/projects/J/reports/x.dwg"}, "ask"),
 (WIN, S, {"path": "c:/cad-agent/.claude/hooks/guard.py"}, "deny"),
 (WIN, P, {"path": "C:/CAD-Agent/.claude/agent/work/preview.pdf"}, "allow"),
 (WIN, "PowerShell", {"command": 'python -c "import os"'}, "ask"),
 (WIN, "PowerShell", {"command": 'Get-FileHash "C:\\CAD-Agent\\projects\\J\\architect\\rev-1\\a.dwg" -Algorithm SHA256'}, "allow"),
 (WIN, "PowerShell", {"command": 'attrib +R "C:\\CAD-Agent\\projects\\J\\architect\\rev-1\\a.dwg"'}, "allow"),
 (WIN, "PowerShell", {"command": 'attrib +R +H "C:\\CAD-Agent\\projects\\J\\architect\\rev-1\\a.dwg"'}, "ask"),
 (WIN, "PowerShell", {"command": 'attrib -R "C:\\CAD-Agent\\projects\\J\\architect\\rev-1\\a.dwg"'}, "deny"),
 (WIN, "PowerShell", {"command": 'Remove-Item -Recurse -Force .claude\\agent\\work\\*'}, "allow"),
 (WIN, "PowerShell", {"command": 'Remove-Item "C:\\CAD-Agent\\projects\\J\\drawings\\x.bak"'}, "allow"),
 (WIN, "PowerShell", {"command": 'Remove-Item "C:\\CAD-Agent\\projects\\J\\drawings\\x.dwg"'}, "ask"),
 (WIN, "PowerShell", {"command": 'Remove-Item "C:\\CAD-Agent\\projects\\J\\architect\\rev-1\\a.dwg"'}, "deny"),
 (WIN, "PowerShell", {"command": 'Move-Item "C:\\CAD-Agent\\inbox\\a (1).dwg" "C:\\CAD-Agent\\projects\\J\\architect\\rev-2\\a (1).dwg"'}, "allow"),
 (WIN, "PowerShell", {"command": 'Move-Item "C:\\CAD-Agent\\projects\\J\\architect\\rev-2\\a.dwg" "C:\\temp\\a.dwg"'}, "deny"),
 (WIN, "PowerShell", {"command": 'Get-ChildItem; Remove-Item x'}, "ask"),
 (WIN, "Bash", {"command": 'git status'}, "ask"),
 (WIN, "PowerShell", {"command": 'Copy-Item "x.dwg" "C:\\CAD-Agent\\reference projects\\x.dwg"'}, "deny"),
 (PX, "Bash", {"command": 'python -B .claude/agent/tools/rev_compare.py .claude/agent/work/spec.json'}, "allow"),
 (PX, "Bash", {"command": 'python -B .claude/agent/tools/docx_text.py "projects/J/architect/brief.docx" "projects/J/architect/brief.txt"'}, "deny"),
 (PX, "Bash", {"command": 'python -B .claude/agent/tools/docx_text.py "projects/J/architect/brief.docx" ".claude/agent/work/brief.txt"'}, "allow"),
 (PX, "Bash", {"command": 'python -B .claude/agent/tools/nonexistent.py'}, "ask"),
 (PX, "Bash", {"command": 'python -B .claude/agent/work/gen.py'}, "allow"),
 (PX, "Bash", {"command": 'python -B .claude/agent/work/sneaky.py'}, "ask"),
 (PX, "Bash", {"command": 'python -B .claude/agent/work/writes_orig.py'}, "ask"),
 (WIN, "mcp__bricscad__bricscad_status", {}, "ask"),
]
fails = 0
for root, tool, inp, want in cases:
    got = run(root, tool, inp)
    ok = got == want
    fails += not ok
    print(("ok  " if ok else "FAIL"), want.ljust(5), got.ljust(5), tool.split("__")[-1], str(inp)[:90])
print("failures:", fails, "of", len(cases))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if fails else 0)
