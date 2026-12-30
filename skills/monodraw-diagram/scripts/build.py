"""Compile a prepared grid plan to a deterministic, single-canvas v5 graph."""
from __future__ import annotations

from collections import Counter
import uuid

from native import check, require, xy
from plan import ALIGN, BORDERS, FONTS, HEADS, ROUTES, SIDES, STYLES, VALIGN, anchor, width

DIAMOND_SIDES = {"top": 3, "bottom": 5, "left": 7, "right": 9}
SHAPE_TYPES = {1: 6, 3: 8, 5: 2, 21: 9, 28: 12}


def color(value):
    return int.from_bytes(bytes.fromhex(value[1:]) + b"\xff", "little")


def appearance(item):
    attrs = {"name": item.get("name", item["id"]), "name_edited": True}
    for flag in ("hidden", "locked"):
        if item.get(flag):
            attrs[flag] = True
    if item.get("shadow"):
        attrs.update(shadow_enabled=True, shadow_intensity=1, shadow_offset="1,1")
    if "borderColor" in item:
        attrs["mps_border_color"] = color(item["borderColor"])
    return attrs


class Writer:
    def __init__(self, plan):
        self.namespace = uuid.uuid5(uuid.NAMESPACE_URL, "monodraw-skills/" + plan["id"])
        self.objects = {}
        self.counters = Counter()
        self.layers = []
        self.ports = {}
        self.root = self.add("@doc", 0, alphabet=1 if plan["alphabet"] == "unicode" else 2)
        self.canvas = self.add("@canvas", 1, name=plan["name"])
        self.objects[self.root]["canvas_refs"] = [self.canvas]

    def add(self, key, type_id, **fields):
        ref = str(uuid.uuid5(self.namespace, key)).upper()
        require(ref not in self.objects, f"duplicate internal key {key}")
        if type_id:
            fields["doc_ref"] = self.root
        if type_id in SHAPE_TYPES or type_id == 20:
            fields.setdefault("shape_type", SHAPE_TYPES.get(type_id, 4))
            self.counters[str(fields["shape_type"])] += 1
        self.objects[ref] = dict(fields, type_id=type_id, object_id=ref)
        return ref

    def place(self, item, ref, depth, area=0):
        self.layers.append((depth, area, item.get("group"), ref))

    def text(self, key, n):
        attrs = dict(text=n["text"], alignment=ALIGN.index(n.get("align", "center")),
                     position=VALIGN.index(n.get("valign", "middle")))
        if "color" in n:
            attrs["color"] = color(n["color"])
        if "font" in n:
            attrs["letter_font_id"] = "com.helftone.monodraw.figlet-font." + n["font"]
            attrs["letter_font_name"] = FONTS[n["font"]]
        return self.add(key + "/text", 27, **attrs)

    def maps(self, key):
        return dict(content_tixels=self.add(key + "/content", 18, tixels={}),
                    border_tixels=self.add(key + "/border", 18, tixels={}))

    def pinned_label(self, item, pos, label, offset):
        key = item["id"] + "/caption"
        attrs = {"name": item.get("name", item["id"]) + " label"}
        for prop in ("hidden", "locked"):
            if item.get(prop):
                attrs[prop] = True
        if offset != [0, 0]:
            attrs["origin"] = xy(offset)
        model = self.text(key, {"text": label, **({"color": item["color"]} if "color" in item else {})})
        rows = label.split("\n")
        ref = self.add(key, 20, **attrs, **self.maps(key), shape_type=4,
                       model_text=model, frame_corner=5, frame_anchor_ref=pos,
                       frame_size=xy([max(1, max(map(width, rows))), len(rows)]),
                       position_refs=[], rectangular_border_enabled=False,
                       background_enabled=False)
        self.place(item, ref, 0)

    def node(self, n):
        key, kind = n["id"], n["kind"]
        attrs = appearance(n)
        diamond = kind == "diamond"
        point = anchor(n) if diamond else n["at"]
        static = self.add(key + "/anchor", 11, point=xy(point))
        positions = [static]
        codes = DIAMOND_SIDES if diamond else SIDES
        for side, code in codes.items():
            field = {"dpos": code} if diamond else {"rect_position": code}
            port = self.add(key + "/" + side, 22 if diamond else 12, **field)
            self.ports[(key, side)] = port
            positions.append(port)
        attrs["position_refs"] = positions
        if diamond:
            center = self.add(key + "/center", 22, dpos=1)
            positions.append(center)
            ref = self.add(key, 21, **attrs, anchor_pos=1, anchor_point=static,
                           radius=n["size"][0] // 2,
                           content_tixels=self.add(key + "/content", 18, tixels={}))
            if n["text"]:
                self.pinned_label(n, center, n["text"], [0, 0])
        else:
            attrs.update(frame_anchor_ref=static, frame_corner=1, frame_size=xy(n["size"]))
            model = self.text(key, n)
            if kind == "ellipse":
                ref = self.add(key, 28, model_text_ref=model, frame_offset="0,0", **attrs)
            else:
                border = n["border"]
                if border == "none":
                    attrs.update(rectangular_border_enabled=False, background_enabled=False)
                else:
                    attrs["rectangular_border"] = BORDERS[border]
                if border == "rounded":
                    attrs.update(border_tixel_tl="╭", border_tixel_tr="╮",
                                 border_tixel_bl="╰", border_tixel_br="╯")
                if "fill" in n:
                    attrs.update(background_enabled=True, background_type=3, background_tixel=n["fill"])
                ref = self.add(key, 20, **attrs, **self.maps(key), model_text=model,
                               shape_type=4 if kind == "label" else 1)
        depth = {"panel": 3, "label": 0}.get(kind, 2)
        self.place(n, ref, depth, n["size"][0] * n["size"][1] if depth == 3 else 0)

    def line(self, e, ascii_mode):
        key, attrs = e["id"], appearance(e)
        points, ports = e["_points"], e["_ports"]
        start, end = HEADS[e["start"]], HEADS[e["end"]]
        if "color" in e:
            attrs["content_color"] = color(e["color"])
        if max(start, end) >= 14:
            attrs["head_notation"] = {"orthogonal": 1, "diagonal": 2, "hat": 3}[e["notation"]]
        positions, ends, segments = [], [], []
        for i, point in enumerate(points):
            last = i == len(points) - 1
            port = ports[0] if i == 0 else ports[1] if last else None
            if port and port[0]:
                target = self.ports[port]
            else:
                target = self.add(f"{key}/point/{i}", 11, point=xy(point))
                positions.append(target)
            head = start if i == 0 else end if last else 0
            if ascii_mode and head in (1, 2):
                adjacent = points[1] if i == 0 else points[-2]
                side = port[1] if port else None
                if side:
                    glyph = {"left": ">", "right": "<", "bottom": "^", "top": "v"}[side]
                elif point[0] != adjacent[0]:
                    glyph = ">" if point[0] > adjacent[0] else "<"
                else:
                    glyph = "v" if point[1] > adjacent[1] else "^"
                attrs["line_head_end_tixel" if last else "line_head_start_tixel"] = glyph
            stop = self.add(f"{key}/end/{i}", 10, position_ref=target, head_type=head)
            positions.append(stop)
            ends.append(stop)
            if i:
                vertical = (points[i - 1][0] == point[0] or
                            (i == 1 and len(points) == 2 and ports[0][1] in ("top", "bottom")))
                segments.append(self.add(f"{key}/segment/{i}", 9, direction=2 if vertical else 1))
        if e.get("label"):
            pos = self.add(key + "/middle", 24, dirset=0, line_pt_idx=-1, line_pt_rel=0.5)
            positions.append(pos)
            self.pinned_label(e, pos, e["label"], e.get("labelOffset", [0, -1]))
        ref = self.add(key, 5, **attrs, position_refs=positions, segment_end_refs=ends,
                       segment_refs=segments, line_type=ROUTES[e["route"]],
                       line_style=STYLES[e["style"]],
                       content_tixmap_ref=self.add(key + "/content", 18, tixels={}))
        self.place(e, ref, 1)

    def finish(self):
        # The visible stack is independent of object_list order. Keep panels behind children.
        children, groups = [], {}
        for _, _, group, ref in sorted(self.layers, key=lambda entry: entry[:2]):
            if group:
                if group not in groups:
                    groups[group] = self.add("@group/" + group, 3, name=group, subshape_refs=[])
                    children.append(groups[group])
                self.objects[groups[group]]["subshape_refs"].append(ref)
            else:
                children.append(ref)
        self.objects[self.canvas]["subshape_refs"] = children
        self.objects[self.root]["shape_seq_numbers"] = dict(self.counters)
        doc = {"header": {"v": 5}, "object_list": [self.objects[k] for k in sorted(self.objects)]}
        check(doc)
        return doc


def build(plan):
    writer = Writer(plan)
    for n in plan["nodes"]:
        writer.node(n)
    for e in plan["edges"]:
        writer.line(e, plan["alphabet"] == "ascii")
    return writer.finish()
