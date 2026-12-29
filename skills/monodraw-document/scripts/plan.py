"""Authoring plan, grid layout and layout diagnostics. Coordinates are cells."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
import re
import unicodedata

from native import keys, require

ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}")
SIDES = {"top": 12, "left": 15, "right": 16, "bottom": 19}
BORDERS = {"light": 4, "heavy": 5, "double": 6, "dashed": 7, "rounded": 4, "none": 1}
STYLES = {"light": 3, "heavy": 4, "double": 5, "dashed": 6}
HEADS = {"none": 0, "arrow": 1, "open": 2, "square": 3, "diamond": 6, "dot": 9,
         "circle": 10, "one": 14, "many": 15, "exactly-one": 16, "zero-or-one": 17,
         "one-or-many": 18, "zero-or-many": 19}
ROUTES = {"step": 1, "elbow": 2, "diagram": 3, "manual": 4, "staggered": 5}
ALIGN = ("left", "center", "right")
VALIGN = ("top", "middle", "bottom")
FONTS = {"standard": "Standard", "small": "Standard - Small", "digital": "Digital"}


def width(text):
    return sum(0 if unicodedata.combining(c) else
               2 if unicodedata.east_asian_width(c) in ("F", "W") else 1 for c in text)


def vector(value, label, low=-100000, high=100000):
    require(isinstance(value, list) and len(value) == 2 and
            all(type(n) is int and low <= n <= high for n in value),
            f"{label} needs two integers in [{low}, {high}]")
    return value


def string(value, context, multiline=False):
    require(isinstance(value, str) and len(value) <= 32768 and
            all(c.isprintable() or (multiline and c == "\n") for c in value),
            f"{context} must be printable text, with no tabs or control characters")
    return value


def choice(item, key, default, available):
    item.setdefault(key, default)
    require(isinstance(item[key], str) and item[key] in available,
            f"{item.get('id', 'plan')}.{key} must be one of {', '.join(available)}")


def common(item, used, alphabet):
    ident = item.get("id")
    require(isinstance(ident, str) and ID.fullmatch(ident) and ident not in used,
            f"invalid or duplicate id {ident!r}")
    used.add(ident)
    for k in ("hidden", "locked", "shadow"):
        require(type(item.get(k, False)) is bool, f"{ident}.{k} must be boolean")
    for k in ("color", "borderColor"):
        if k in item:
            require(isinstance(item[k], str) and re.fullmatch(r"#[0-9a-fA-F]{6}", item[k]),
                    f"{ident}.{k} must be #RRGGBB")
    for k in ("name", "group"):
        if k in item:
            require(string(item[k], f"{ident}.{k}").strip(), f"{ident}.{k} is blank")
    for k in ("text", "label"):
        if k in item:
            string(item[k], f"{ident}.{k}", multiline=(k == "text"))
            if alphabet == "ascii":
                require(item[k].isascii(), f"{ident}.{k} has non-ASCII characters")


def node_size(n, warnings):
    k, label = n["kind"], n["text"]
    rows = label.split("\n")
    w, h = max(map(width, rows)), len(rows)
    if any(ord(c) > 127 and (width(c) != 1 or unicodedata.category(c) == "So") for c in label):
        warnings.append(f"{n['id']} has font-dependent cell widths, check in Monodraw")
    if k == "diamond":
        r = max(2, (w + 1) // 2 + (h + 1) // 2)
        natural = [2 * r + 1] * 2
        minimum = natural
    elif k == "ellipse":
        natural = [max(9, 2 * w + 5), max(5, 2 * h + 3)]
        minimum = [w + 4, h + 2]
    elif n["border"] == "none":
        natural = minimum = [max(w, 1), h]
    else:
        natural = [max(7, w + 4 + (w % 2 == 0)), h + 2]
        minimum = [max(w + 2, 3), h + 2]
    if "font" in n:
        require("size" in n and isinstance(n["font"], str) and n["font"] in FONTS
                and k in ("label", "box"),
                f"{n['id']} needs a supported font and an explicit box or label size")
        warnings.append(f"{n['id']} uses FIGlet, verify its expanded width and height in Monodraw")
    sw, sh = vector(n.setdefault("size", natural), n["id"] + ".size", 1, 4096)
    require(sw >= minimum[0] and sh >= minimum[1],
            f"{n['id']} text or border would clip, use at least {minimum[0]}x{minimum[1]}")
    if k == "diamond":
        require(sw == sh and sw % 2, f"{n['id']} needs an odd square size")
    if k == "panel":
        require(h == 1, "use a single-line panel title, then separate child nodes")


def endpoint(ref, nodes, label):
    if isinstance(ref, list):
        vector(ref, label)
        return None, None
    require(isinstance(ref, str), f"{label} needs an id, id.side or [x,y]")
    ident, dot, side = ref.partition(".")
    require(ident in nodes and (not dot or side in SIDES), f"{label} unknown endpoint {ref!r}")
    return ident, side or None


def layout(plan, nodes):
    """Longest-path ranks on a DAG. Equal ranks follow declaration order."""
    if plan["layout"] == "manual":
        for n in nodes.values():
            vector(n.get("at"), n["id"] + ".at")
        return
    require(all("at" not in n for n in nodes.values()), "use layout manual for explicit at")
    outgoing = {k: [] for k in nodes}
    incoming = dict.fromkeys(nodes, 0)
    rank = dict.fromkeys(nodes, 0)
    for e in plan["edges"]:
        src = endpoint(e["from"], nodes, e["id"])[0]
        dst = endpoint(e["to"], nodes, e["id"])[0]
        require(src and dst and not e["via"], "free endpoints and waypoints need layout manual")
        outgoing[src].append(dst)
        incoming[dst] += 1
    todo = deque(k for k in nodes if not incoming[k])
    while todo:
        start = todo.popleft()
        for end in outgoing[start]:
            rank[end] = max(rank[end], rank[start] + 1)
            incoming[end] -= 1
            if not incoming[end]:
                todo.append(end)
    require(not any(incoming.values()), "cyclic flow needs layout manual and explicit at positions")
    along = int(plan["layout"] == "down")
    across = 1 - along
    gap = plan["gap"]
    longest = max((width(e.get("label", "")) for e in plan["edges"]), default=0)
    forward = gap[along] if along else max(gap[along], longest + 4)
    columns = [[] for _ in range(max(rank.values()) + 1)]
    for k, n in nodes.items():
        columns[rank[k]].append(n)
    breadths = [sum(n["size"][across] for n in col) + gap[across] * (len(col) - 1)
                for col in columns]
    start = 2
    for col, breadth in zip(columns, breadths):
        at = (max(breadths) - breadth) // 2 + 2
        span = max(n["size"][along] for n in col)
        for n in col:
            n["at"] = [0, 0]
            n["at"][along] = start + (span - n["size"][along]) // 2
            n["at"][across] = at
            at += n["size"][across] + gap[across]
        start += span + forward


def anchor(n, side=None):
    x, y = n["at"]
    w, h = n["size"]
    cx, cy = x + (w - 1) // 2, y + (h - 1) // 2
    return {"top": (cx, y - 1), "bottom": (cx, y + h), "left": (x - 1, cy),
            "right": (x + w, cy), None: (cx, cy)}[side]


def resolve(e, nodes, orientation):
    parsed = [endpoint(e[key], nodes, e["id"]) for key in ("from", "to")]
    pts = [anchor(nodes[id_]) if id_ else tuple(e[key])
           for (id_, _), key in zip(parsed, ("from", "to"))]
    dx, dy = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
    horizontal = orientation == "right" or (orientation == "manual" and abs(dx) >= 2 * abs(dy))
    if horizontal:
        auto = ("right", "left") if dx >= 0 else ("left", "right")
    else:
        auto = ("bottom", "top") if dy >= 0 else ("top", "bottom")
    for i, (ident, side) in enumerate(parsed):
        if ident:
            side = side or auto[i]
            pts[i] = anchor(nodes[ident], side)
            parsed[i] = ident, side
    e["_ports"] = parsed
    e["_points"] = [pts[0], *map(tuple, e["via"]), pts[1]]
    for a, b in zip(e["_points"], e["_points"][1:]):
        require(a != b, f"{e['id']} has a zero-length segment, allow a wider gap")
    if e["route"] == "manual":
        require(all(a[0] == b[0] or a[1] == b[1]
                    for a, b in zip(e["_points"], e["_points"][1:])),
                f"{e['id']} manual segments must be horizontal or vertical")


def overlaps(nodes, warnings):
    visible = [n for n in nodes.values() if not n.get("hidden")]
    for i, n in enumerate(visible):
        x, y = n["at"]
        w, h = n["size"]
        for other in visible[i + 1:]:
            a, b = other["at"]
            u, v = other["size"]
            if a >= x + w or x >= a + u or b >= y + h or y >= b + v:
                continue
            if n["kind"] == "panel" and x < a and y + bool(n["text"]) < b and x + w > a + u and y + h > b + v:
                continue
            if other["kind"] == "panel" and a < x and b + bool(other["text"]) < y and a + u > x + w and b + v > y + h:
                continue
            if len(warnings) < 100:
                warnings.append(f"overlap between {n['id']} and {other['id']}")


def prepare(spec):
    plan = deepcopy(spec)
    keys(plan, "id name layout gap alphabet nodes edges", "plan")
    require(isinstance(plan.get("id"), str) and ID.fullmatch(plan["id"]), "supply a stable plan id")
    require(string(plan.setdefault("name", plan["id"]), "name").strip(), "blank canvas name")
    choice(plan, "alphabet", "unicode", ("unicode", "ascii"))
    choice(plan, "layout", "manual", ("manual", "right", "down"))
    vector(plan.setdefault("gap", [9, 5]), "gap", 3, 500)
    require(isinstance(plan.get("nodes"), list) and 1 <= len(plan["nodes"]) <= 1000,
            "supply 1 to 1000 nodes")
    require(isinstance(plan.setdefault("edges", []), list) and len(plan["edges"]) <= 2000,
            "supply an array of up to 2000 edges")
    used, nodes, warnings = set(), {}, []
    for n in plan["nodes"]:
        keys(n, "id kind name text at size border align valign color borderColor shadow "
                "group locked hidden font fill", "node")
        common(n, used, plan["alphabet"])
        choice(n, "kind", "box", ("box", "label", "panel", "ellipse", "diamond"))
        kind = n["kind"]
        n.setdefault("text", "")
        if kind in ("diamond", "ellipse"):
            require(not (set(n) & {"border", "align", "valign", "fill"}),
                    f"{kind} uses a fixed border and centered text")
        choice(n, "border", "none" if kind == "label" else "light", BORDERS)
        choice(n, "align", "left" if kind == "label" else "center", ALIGN)
        choice(n, "valign", "top" if kind in ("panel", "label") else "middle", VALIGN)
        if kind == "panel":
            require(n["valign"] == "top", "use top alignment for panels")
        if "fill" in n:
            char = string(n["fill"], n["id"] + ".fill")
            require(len(char) == 1 and width(char) == 1 and ord(char) < 65536 and
                    (plan["alphabet"] == "unicode" or char.isascii()), "fill needs a single cell")
        require(n["border"] != "rounded" or plan["alphabet"] == "unicode", "rounded needs Unicode")
        node_size(n, warnings)
        nodes[n["id"]] = n
    for e in plan["edges"]:
        keys(e, "id from to name label labelOffset start end notation style route via "
                "color group hidden locked", "edge")
        common(e, used, plan["alphabet"])
        for key in ("from", "to"):
            endpoint(e.get(key), nodes, e["id"] + "." + key)
        choice(e, "style", "light", STYLES)
        choice(e, "start", "none", HEADS)
        choice(e, "end", "arrow", HEADS)
        choice(e, "notation", "orthogonal", ("orthogonal", "diagonal", "hat"))
        via = e.setdefault("via", [])
        require(isinstance(via, list) and len(via) <= 64, "via needs up to 64 points")
        for p in via:
            vector(p, e["id"] + ".via")
        choice(e, "route", "manual" if via else "diagram", ROUTES)
        require(not via or e["route"] == "manual", "use manual routing with via")
        if "labelOffset" in e:
            require(e.get("label"), "labelOffset needs a label")
            vector(e["labelOffset"], e["id"] + ".labelOffset")
    layout(plan, nodes)
    for e in plan["edges"]:
        resolve(e, nodes, plan["layout"])
    overlaps(nodes, warnings)
    return plan, warnings
