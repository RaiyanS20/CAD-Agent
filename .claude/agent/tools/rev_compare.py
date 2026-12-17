# Compare two dbx_dump entity TSVs (old/new revision) by category inside a window: exact/tolerance matches, moves, added/removed, change zones. Usage: python -B .claude\agent\tools\rev_compare.py <spec.json>
"""
spec.json keys:
  old, new            entity TSVs (dbx_dump format)
  window              [x1, y1, x2, y2]; only entities whose bbox centre is inside are compared
  categories          {category: [layer names]}
  tolerance_mm, search_radius_mm, change_zone_buffer_mm
  min_zone_items      zones with fewer changed items are listed as minor (default 1)
  labels              {"rooms": [layers], "grids": [layers]} used to describe zones (from new revision)
  floors              optional [[name, x1, y1, x2, y2], ...]
  out                 output JSON path
"""
import json
import math
import sys
from collections import defaultdict

sys.path.insert(0, "tools")
import vp_regions as v

sys.stdout.reconfigure(encoding="utf-8")


def nums(s):
    out = []
    for part in s.replace("|", ";").replace("C:", "").replace("O:", "").replace("fit:", "").replace("ctl:", "").split(";"):
        for t in part.split(","):
            t = t.strip()
            if not t:
                continue
            try:
                out.append(float(t))
            except ValueError:
                pass
    return out


def load(path, win, cat_of):
    ents = []
    for e in v.read(path):
        if e["space"] != "L:Model":
            continue
        cat = cat_of.get(e["layer"])
        if not cat:
            continue
        b = v.bbox(e)
        if not b or not v.inside(b, win):
            continue
        e["cat"] = cat
        e["b"] = b
        e["c"] = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        e["size"] = (b[2] - b[0], b[3] - b[1])
        e["sig"] = signature(e)
        ents.append(e)
    return ents


def r(x, q=1.0):
    return round(x / q) * q


def signature(e):
    t = e["type"]
    g = e["geom"]
    if t == "AcDbLine":
        p = (r(float(e["x"])), r(float(e["y"])))
        q = tuple(r(z) for z in nums(g)[:2])
        return (t, tuple(sorted([p, q])))
    if t in ("AcDbPolyline", "AcDb2dPolyline", "AcDb3dPolyline", "AcDbSpline"):
        n = [r(z) for z in nums(g)]
        pts = [tuple(n[i:i + 2]) for i in range(0, len(n) - 1, 2)]
        return (t, g[:2], min(tuple(pts), tuple(reversed(pts))) if pts else ())
    if t in ("AcDbText", "AcDbMText", "AcDbMLeader"):
        return (t, e["text"], r(float(e["x"] or 0)), r(float(e["y"] or 0)))
    if t == "AcDbBlockReference":
        return (t, e["name"], r(float(e["x"])), r(float(e["y"])), e["rot"], e["sx"], e["sy"])
    if t in ("AcDbArc", "AcDbCircle"):
        return (t, r(float(e["x"])), r(float(e["y"])), g)
    return (t, tuple(r(z) for z in e["b"]))


def segments(e):
    """polyline approximations of an entity's linework (hatches skipped; text and blocks as bbox outline)"""
    t, g = e["type"], e["geom"]
    try:
        if t == "AcDbLine":
            return [[(float(e["x"]), float(e["y"])), tuple(nums(g)[:2])]]
        if t in ("AcDbPolyline", "AcDb2dPolyline", "AcDb3dPolyline", "AcDbSpline"):
            src = g.split("|ctl:")[-1] if t == "AcDbSpline" else g
            n = nums(src)
            pts = [tuple(n[i:i + 2]) for i in range(0, len(n) - 1, 2)]
            if g.startswith("C:") and pts:
                pts.append(pts[0])
            return [pts]
        if t in ("AcDbArc", "AcDbCircle"):
            kv = dict(p.split("=") for p in g.split(";"))
            rr = float(kv["r"])
            a0, a1 = float(kv.get("a0", 0)), float(kv.get("a1", 2 * math.pi))
            if a1 <= a0:
                a1 += 2 * math.pi
            k = max(4, int((a1 - a0) * rr / 50))
            cx, cy = float(e["x"]), float(e["y"])
            return [[(cx + rr * math.cos(a0 + (a1 - a0) * i / k), cy + rr * math.sin(a0 + (a1 - a0) * i / k)) for i in range(k + 1)]]
        if t == "AcDbHatch":
            return []
    except (ValueError, KeyError, IndexError):
        pass
    b = e["b"]
    return [[(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3]), (b[0], b[1])]]


def cells_of(e, cell):
    out = set()
    for pl in segments(e):
        for (x1, y1), (x2, y2) in zip(pl, pl[1:]):
            n = max(1, int(math.hypot(x2 - x1, y2 - y1) / (cell / 2)))
            for i in range(n + 1):
                out.add((int((x1 + (x2 - x1) * i / n) // cell), int((y1 + (y2 - y1) * i / n) // cell)))
    return out


def raster_zones(old, new, cell, buf):
    """cells touched only in one revision, clustered by buffer distance"""
    co, cn = set(), set()
    for e in old:
        co |= cells_of(e, cell)
    for e in new:
        cn |= cells_of(e, cell)
    diff = co ^ cn
    k = max(1, int(round(buf / cell)))
    comp, seen = {}, set()
    zid = 0
    for c0 in diff:
        if c0 in seen:
            continue
        stack = [c0]
        seen.add(c0)
        while stack:
            c = stack.pop()
            comp[c] = zid
            for dx in range(-k, k + 1):
                for dy in range(-k, k + 1):
                    nb = (c[0] + dx, c[1] + dy)
                    if nb in diff and nb not in seen:
                        seen.add(nb)
                        stack.append(nb)
        zid += 1
    return comp, k


def clean(i):
    return {k: ([round(z) for z in val] if k == "b" else val) for k, val in i.items() if k not in ("c", "ents")}


def describe(e):
    t = e["type"].replace("AcDb", "")
    if e["name"]:
        t += f" {e['name']}"
    if e["text"] and e["type"] != "AcDbBlockReference":
        t += f" '{e['text'][:40]}'"
    return t


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8-sig"))
    for a in sys.argv[2:]:          # overrides, e.g. change_zone_buffer_mm=200 out=path.json
        k, val = a.split("=", 1)
        try:
            spec[k] = float(val)
        except ValueError:
            spec[k] = val
    win = spec["window"]
    tol = spec.get("tolerance_mm", 5)
    rad = spec.get("search_radius_mm", 2000)
    buf = spec.get("change_zone_buffer_mm", 500)
    cat_of = {lay: c for c, lays in spec["categories"].items() for lay in lays}
    old = load(spec["old"], win, cat_of)
    new = load(spec["new"], win, cat_of)
    print(f"old {len(old)}  new {len(new)}")

    # 1. exact signature match (category-agnostic for layer renames, but same category)
    pool = defaultdict(list)
    for e in old:
        pool[(e["cat"], e["sig"])].append(e)
    left_new, matched = [], []
    for e in new:
        k = (e["cat"], e["sig"])
        if pool.get(k):
            o = pool[k].pop()
            matched.append((o, e))
        else:
            left_new.append(e)
    left_old = [e for lst in pool.values() for e in lst]

    # 2. tolerance match on type + category + bbox corners
    def grid_key(e, q):
        return (e["cat"], e["type"], int(e["c"][0] // q), int(e["c"][1] // q))

    def close(a, b, t):
        return all(abs(x - y) <= t for x, y in zip(a["b"], b["b"])) and \
            (a["type"] != "AcDbBlockReference" or a["name"] == b["name"]) and \
            (a["type"] not in ("AcDbText", "AcDbMText") or a["text"] == b["text"])

    idx = defaultdict(list)
    for e in left_old:
        idx[grid_key(e, 1000)].append(e)
    used = set()
    ln2 = []
    for e in left_new:
        found = None
        c, t, gx, gy = grid_key(e, 1000)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for o in idx.get((c, t, gx + dx, gy + dy), []):
                    if id(o) not in used and close(o, e, tol):
                        found = o
                        break
                if found:
                    break
            if found:
                break
        if found:
            used.add(id(found))
            matched.append((found, e))
        else:
            ln2.append(e)
    lo2 = [e for e in left_old if id(e) not in used]

    # 3. same object, different layer within category already handled; now pair moves / modifications
    def similar(a, b):
        if a["type"] != b["type"] or a["cat"] != b["cat"]:
            return False
        if a["type"] == "AcDbBlockReference":
            return a["name"] == b["name"]
        if a["type"] in ("AcDbText", "AcDbMText", "AcDbMLeader"):
            return True
        sa, sb = a["size"], b["size"]
        return all(abs(x - y) <= max(50, 0.05 * max(x, y)) for x, y in zip(sa, sb))

    moves, mods = [], []
    used = set()
    lo3 = []
    for o in lo2:
        best, bd = None, None
        for e in ln2:
            if id(e) in used or not similar(o, e):
                continue
            d = math.dist(o["c"], e["c"])
            if d <= rad and (bd is None or d < bd):
                best, bd = e, d
        if best is None:
            lo3.append(o)
            continue
        used.add(id(best))
        txt = o["type"] in ("AcDbText", "AcDbMText", "AcDbMLeader")
        if txt and o["text"] != best["text"] and bd <= 300:
            mods.append(dict(kind="modified", old=o, new=best, d=bd))
        elif txt and o["text"] != best["text"]:
            lo3.append(o)
            used.discard(id(best))
        else:
            moves.append(dict(kind="moved", old=o, new=best, d=bd))
    ln3 = [e for e in ln2 if id(e) not in used]

    items = []
    for e in ln3:
        items.append(dict(kind="added", cat=e["cat"], layer=e["layer"], what=describe(e), b=e["b"], c=e["c"], ents=[e]))
    for o in lo3:
        items.append(dict(kind="removed", cat=o["cat"], layer=o["layer"], what=describe(o), b=o["b"], c=o["c"], ents=[o]))
    for m in moves + mods:
        o, e = m["old"], m["new"]
        b = [min(o["b"][0], e["b"][0]), min(o["b"][1], e["b"][1]), max(o["b"][2], e["b"][2]), max(o["b"][3], e["b"][3])]
        w = describe(e) if m["kind"] == "moved" else f"{describe(o)} -> '{e['text'][:40]}'"
        items.append(dict(kind=m["kind"], cat=e["cat"], layer=e["layer"], what=w, b=b, c=e["c"], ents=[o, e],
                          shift=(round(e["c"][0] - o["c"][0]), round(e["c"][1] - o["c"][1]))))
    # layer changes among matched
    relayer = defaultdict(int)
    for o, e in matched:
        if o["layer"] != e["layer"]:
            relayer[(o["layer"], e["layer"])] += 1

    # 4. change zones
    if spec.get("zone_method") == "raster":
        cell = spec.get("cell_mm", 100)
        comp, k = raster_zones(old, new, cell, buf)
        zcells = defaultdict(list)
        for c, z in comp.items():
            zcells[z].append(c)
        groups = defaultdict(list)
        for it in items:
            votes = defaultdict(int)
            for e in it["ents"]:
                for c in cells_of(e, cell):
                    if c in comp:
                        votes[comp[c]] += 1
            if not votes:      # e.g. hatch or text whose linework is unchanged: nearest zone within buffer
                cx, cy = int(it["c"][0] // cell), int(it["c"][1] // cell)
                for dx in range(-k, k + 1):
                    for dy in range(-k, k + 1):
                        if (cx + dx, cy + dy) in comp:
                            votes[comp[(cx + dx, cy + dy)]] += 1
            groups[max(votes, key=votes.get) if votes else "unzoned"].append(it)
        zbox = {z: [min(c[0] for c in cs) * cell, min(c[1] for c in cs) * cell,
                    (max(c[0] for c in cs) + 1) * cell, (max(c[1] for c in cs) + 1) * cell] for z, cs in zcells.items()}
        zarea = {z: len(cs) for z, cs in zcells.items()}
        for it in items:
            it.pop("ents", None)
        return finish(spec, old, new, matched, relayer, items, groups, zbox, zarea)
    for it in items:
        it.pop("ents", None)
    n = len(items)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    bb = [[it["b"][0] - buf, it["b"][1] - buf, it["b"][2] + buf, it["b"][3] + buf] for it in items]
    order = sorted(range(n), key=lambda i: bb[i][0])
    active = []
    for i in order:
        active = [j for j in active if bb[j][2] >= bb[i][0]]
        for j in active:
            if bb[j][1] <= bb[i][3] and bb[i][1] <= bb[j][3]:
                a, b2 = find(i), find(j)
                if a != b2:
                    parent[a] = b2
        active.append(i)
    groups = defaultdict(list)
    for i in range(n):
        groups[find(i)].append(items[i])
    return finish(spec, old, new, matched, relayer, items, groups, {}, {})


def finish(spec, old, new, matched, relayer, items, groups, zbox, zarea):
    # labels for description
    rooms = []
    lab = spec.get("labels", {})
    for e in new:
        if e["type"] in ("AcDbText", "AcDbMText") and e["text"]:
            if e["layer"] in lab.get("rooms", []):
                rooms.append((e["text"].replace("\\P", " / "), e["c"]))
    floors = spec.get("floors", [])

    def floor_of(c):
        for f in floors:
            if f[1] <= c[0] <= f[3] and f[2] <= c[1] <= f[4]:
                return f[0]
        return ""

    zones = []
    unzoned = groups.pop("unzoned", [])
    for z in zbox:
        groups.setdefault(z, [])
    for zk, g in groups.items():
        b = zbox.get(zk) or [min(i["b"][0] for i in g), min(i["b"][1] for i in g), max(i["b"][2] for i in g), max(i["b"][3] for i in g)]
        c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        near = sorted(rooms, key=lambda rm: math.dist(rm[1], c))[:2]
        kinds = defaultdict(int)
        cats = defaultdict(int)
        for i in g:
            kinds[i["kind"]] += 1
            cats[i["cat"]] += 1
        zones.append(dict(bbox=[round(z) for z in b], centre=[round(z) for z in c], floor=floor_of(c),
                          rooms=[f"{nm} ({math.dist(p, c) / 1000:.1f} m)" for nm, p in near],
                          kinds=dict(kinds), cats=dict(cats), n=len(g), cells=zarea.get(zk, 0),
                          items=[clean(i) for i in g]))
    zones.sort(key=lambda z: (z["floor"], -z["centre"][1], z["centre"][0]))
    out = dict(old=len(old), new=len(new), matched=len(matched), relayer={f"{a} -> {b}": k for (a, b), k in relayer.items()},
               counts={k: sum(1 for i in items if i["kind"] == k) for k in ("added", "removed", "moved", "modified")},
               zones=zones, unzoned=[clean(i) for i in unzoned])
    json.dump(out, open(spec["out"], "w", encoding="utf-8"), indent=1)
    print(f"matched {len(matched)}  ", out["counts"], " zones", len(zones), " unzoned", len(unzoned))
    for a, k in out["relayer"].items():
        print("  relayer", k, a)


if __name__ == "__main__":
    main()
