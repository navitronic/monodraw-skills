"""Small, approximate plan reviewer. Monodraw itself is the authoritative renderer."""
from __future__ import annotations

from native import require
from plan import anchor, width

BORDER = {"light": "┌┐└┘─│", "heavy": "┏┓┗┛━┃", "double": "╔╗╚╝═║",
          "dashed": "┌┐└┘╌╎", "rounded": "╭╮╰╯─│"}
HEAD = {"square": "■", "diamond": "◆", "dot": "●", "circle": "○", "one": "|",
        "many": "*", "exactly-one": "|", "zero-or-one": "o",
        "one-or-many": "*", "zero-or-many": "*"}
LINES = {"LR": "─", "DU": "│", "DL": "┐", "DR": "┌", "LU": "┘", "RU": "└",
         "DLR": "┬", "DLU": "┤", "DRU": "├", "LRU": "┴", "DLRU": "┼"}


def line_points(edge):
    points = edge["_points"]
    path = [points[0]]
    for x, y in points[1:]:
        a, b = path[-1]
        via = []
        if a != x and b != y:
            horiz = edge["_ports"][0][1] not in ("top", "bottom")
            if edge["route"] == "diagram":
                middle = (a + x) // 2 if horiz else (b + y) // 2
                via = [(middle, b), (middle, y)] if horiz else [(a, middle), (x, middle)]
            else:
                via = [(x, b)] if horiz else [(a, y)]
        for end in [*via, (x, y)]:
            dx, dy = end[0] - path[-1][0], end[1] - path[-1][1]
            distance = abs(dx) + abs(dy)
            require(len(path) + distance < 20000, "line too long for preview")
            for _ in range(distance):
                path.append((path[-1][0] + dx // distance, path[-1][1] + dy // distance))
    return path


def preview(plan):
    ascii_mode = plan["alphabet"] == "ascii"
    cells, wires, ends, labels, warnings = {}, {}, {}, [], []
    nodes = [n for n in plan["nodes"] if not n.get("hidden")]
    edges = [e for e in plan["edges"] if not e.get("hidden")]
    bounds = [p for e in edges for p in e["_points"]]
    for n in nodes:
        x, y = n["at"]
        w, h = n["size"]
        bounds.extend(((x, y), (x + w - 1, y + h - 1)))
    require(bounds, "nothing visible to preview")
    xs, ys = zip(*bounds)
    require(max(xs) - min(xs) < 500 and max(ys) - min(ys) < 300,
            "preview is limited to 500 columns by 300 rows. Use build and native render for larger plans.")

    def put(x, y, s):
        prev = None
        for c in s:
            step = width(c)
            if not step:
                if prev:
                    cells[prev] += c
                continue
            prev = (x, y)
            cells[prev] = c
            if step == 2:
                cells[x + 1, y] = ""
            x += step

    def draw_text(n):
        x, y = n["at"]
        w, h = n["size"]
        rows = n["text"].split("\n")
        inset = int(n["border"] != "none")
        sy = y + {"top": inset, "middle": (h - len(rows)) // 2, "bottom": h - len(rows) - inset}[n["valign"]]
        for i, row in enumerate(rows):
            delta = w - width(row)
            sx = x + {"left": inset, "right": delta - inset, "center": delta // 2}[n["align"]]
            put(sx, sy + i, row)

    for n in sorted(nodes, key=lambda v: v["kind"] != "panel"):
        x, y = n["at"]
        w, h = n["size"]
        style = n["border"]
        if n["kind"] == "diamond":
            cx, cy = anchor(n)
            r = w // 2
            for dy in range(-r, r + 1):
                d = r - abs(dy)
                if dy == 0 or d == 0:
                    a, b = "+", "+"
                else:
                    a, b = ("/", "\\") if dy < 0 else ("\\", "/")
                cells[cx - d, cy + dy] = a
                cells[cx + d, cy + dy] = b
        elif style != "none":
            if n["kind"] == "ellipse":
                style = "rounded"
            tl, tr, bl, br, hor, vert = "++++-|" if ascii_mode else BORDER[style]
            put(x, y, tl + hor * (w - 2) + tr)
            put(x, y + h - 1, bl + hor * (w - 2) + br)
            for dy in range(1, h - 1):
                cells[x, y + dy] = cells[x + w - 1, y + dy] = vert
        if n["kind"] != "label":
            draw_text(n)
    for e in edges:
        path = line_points(e)
        for i, pos in enumerate(path):
            ports = wires.setdefault(pos, set())
            for near in path[max(0, i - 1):i + 2]:
                if near != pos:
                    ports.add("L" if near[0] < pos[0] else "R" if near[0] > pos[0] else
                              "U" if near[1] < pos[1] else "D")
        for name, pos, prev in (("start", path[0], path[1]), ("end", path[-1], path[-2])):
            head = e[name]
            if head == "none":
                continue
            direction = 0 if pos[0] < prev[0] else 1 if pos[0] > prev[0] else 2 if pos[1] < prev[1] else 3
            arrows = "<>^v" if ascii_mode else "◁▷△▽" if head == "open" else "◀▶▲▼"
            ends[pos] = HEAD.get(head, arrows[direction])
        if e.get("label"):
            x, y = path[(len(path) - 1) // 2]
            dx, dy = e.get("labelOffset", [0, -1])
            labels.append((x + dx - width(e["label"]) // 2, y + dy, e["label"], e["id"]))
        if any(cells.get(p, " ").strip() for p in path):
            warnings.append(f"{e['id']} may cross a shape or text, inspect routing")
    for p, ports in wires.items():
        if len(ports) == 1:
            ports = set("LR") if ports <= set("LR") else set("UD")
        key = "".join(sorted(ports))
        cells[p] = ends.get(p, ("-" if key == "LR" else "|" if key == "DU" else "+")
                            if ascii_mode else LINES.get(key, "+"))
    for n in nodes:
        if n["kind"] == "label":
            draw_text(n)
    for x, y, label, ident in labels:
        if any(cells.get((x + i, y), " ").strip() for i in range(width(label))):
            warnings.append(f"{ident} caption may obscure content, adjust labelOffset")
        put(x, y, label)
    require(cells, "no visible glyphs")
    xs, ys = zip(*cells)
    left, right = min(xs), max(xs)
    require(right - left < 500 and max(ys) - min(ys) < 300, "captions exceed preview bounds")
    lines = ["".join(cells.get((x, y), " ") for x in range(left, right + 1)).rstrip()
             for y in range(min(ys), max(ys) + 1)]
    return "\n".join(lines) + "\n", warnings
