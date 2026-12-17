# Model-space windows of every paper-space viewport from a dbx_dump viewports TSV, and per-layer entity counts inside a window. Usage: python -B .claude\agent\tools\vp_regions.py <prefix> [x1 y1 x2 y2]
import csv
import sys
from collections import Counter

csv.field_size_limit(10**9)


def read(path):
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    return list(csv.DictReader(text.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE))


def windows(pre):
    out = []
    for v in read(pre + "_viewports.tsv"):
        if v["id"] == "1":   # the layout's own paper viewport
            continue
        pw, ph, vh = float(v["paper_w"]), float(v["paper_h"]), float(v["view_h"])
        vw = pw * vh / ph
        # view centre is in DCS, relative to the view target; with no twist or 3D view, WCS = centre + target
        cx = float(v["view_cx"]) + float(v.get("target_x") or 0)
        cy = float(v["view_cy"]) + float(v.get("target_y") or 0)
        out.append(dict(layout=v["layout"], id=v["id"], scale=round(vh / ph, 1),
                        win=(cx - vw / 2, cy - vh / 2, cx + vw / 2, cy + vh / 2),
                        frozen=v["frozen_layers"]))
    return out


def bbox(e):
    try:
        a = [float(t) for t in e["bbox"].split(",")]
        return a if len(a) == 4 else None
    except ValueError:
        return None


def inside(b, w):
    """bbox centre inside window"""
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    return w[0] <= cx <= w[2] and w[1] <= cy <= w[3]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pre = sys.argv[1]
    for w in windows(pre):
        x1, y1, x2, y2 = w["win"]
        print(f"{w['layout']:>3}/{w['id']}  1:{w['scale']:<6} x {x1:,.0f}..{x2:,.0f}  y {y1:,.0f}..{y2:,.0f}  frozen: {w['frozen']}")
    if len(sys.argv) == 6:
        win = tuple(float(t) for t in sys.argv[2:6])
        c = Counter()
        for e in read(pre + "_ents.tsv"):
            if e["space"] != "L:Model":
                continue
            b = bbox(e)
            if b and inside(b, win):
                c[e["layer"]] += 1
        print(f"\nlayers inside {win}: {sum(c.values())} entities")
        for k, n in sorted(c.items(), key=lambda kv: -kv[1]):
            print(f"{n:7d}  {k}")


if __name__ == "__main__":
    main()
