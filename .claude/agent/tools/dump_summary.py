# Summarise a dbx_dump.lsp TSV set: layers with counts per space/type, block inserts per layer, text styles/heights. Usage: python -B .claude\agent\tools\dump_summary.py <prefix>
import csv
import sys
from collections import Counter, defaultdict

csv.field_size_limit(10**9)


def read(path):
    # BricsCAD LISP writes in the Windows code page on this PC, despite asking for utf8
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    return list(csv.DictReader(text.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE))


def main():
    pre = sys.argv[1]
    sys.stdout.reconfigure(encoding="utf-8")
    layers = {r["name"]: r for r in read(pre + "_layers.tsv")}
    ents = read(pre + "_ents.tsv")
    blocks = read(pre + "_blocks.tsv")

    top = [e for e in ents if not e["space"].startswith("B:")]
    spaces = Counter(e["space"] for e in top)
    print("== spaces ==")
    for s, n in spaces.most_common():
        print(f"{n:7d}  {s}")

    print("\n== layers (top-level entities) ==")
    by_layer = defaultdict(Counter)
    for e in top:
        sp = "M" if e["space"] == "L:Model" else "P"
        by_layer[e["layer"]][sp + ":" + e["type"].replace("AcDb", "")] += 1
    for name in sorted(layers, key=str.lower):
        l = layers[name]
        c = by_layer.get(name, Counter())
        flags = ("" if l["on"] == "-1" else " OFF") + (" FROZEN" if l["frozen"] == "-1" else "") + (" NOPLOT" if l["plottable"] != "-1" else "")
        detail = ", ".join(f"{k}={v}" for k, v in c.most_common(6))
        print(f"{name} | col {l['color']} | {l['linetype']} | lw {l['lineweight']}{flags} | {sum(c.values())} | {detail}")

    print("\n== block inserts (top-level, by name / layer / space) ==")
    ins = Counter()
    for e in top:
        if e["type"] == "AcDbBlockReference":
            ins[(e["name"], e["layer"], "M" if e["space"] == "L:Model" else e["space"])] += 1
    for (n, l, s), c in sorted(ins.items(), key=lambda kv: (kv[0][1], -kv[1])):
        print(f"{c:5d}  {n}  [{l}]  {s}")

    print("\n== block definitions with attributes / xrefs ==")
    for b in blocks:
        if b["attdefs"] or b["is_xref"] == "-1":
            print(f"{b['name']} | xref={b['is_xref']} {b['path']} | ents={b['entities']} | {b['attdefs']}")

    print("\n== text styles and heights (top-level text) ==")
    th = Counter()
    for e in top:
        if e["type"] in ("AcDbText", "AcDbMText"):
            th[(e["style"], e["height"], e["layer"])] += 1
    for (s, h, l), c in th.most_common(40):
        print(f"{c:5d}  style={s} h={h} [{l}]")


if __name__ == "__main__":
    main()
