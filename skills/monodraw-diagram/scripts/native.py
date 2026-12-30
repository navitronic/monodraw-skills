"""Read, check and patch Monodraw persistence model 5 with no app dependency."""
from __future__ import annotations

import gzip
import io
import json
import os
from pathlib import Path
import re
import tempfile

MAGIC = b"\xffMONOPIC\x01"
LIMIT = 32 * 1024 * 1024
SHAPES = {3: "group", 5: "line", 7: "triangle", 20: "frame", 21: "diamond",
          25: "image", 26: "table", 28: "ellipse"}
POSITIONS = {11, 12, 16, 17, 19, 22, 23, 24}
OWNER_TYPES = {
    10: {5}, 12: {20, 26, 28}, 16: {5}, 17: {20, 26, 28},
    19: {5}, 22: {21}, 23: {21}, 24: {5},
}
POINT = re.compile(r"-?[0-9]+,-?[0-9]+")
SIZE = re.compile(r"[1-9][0-9]*,[1-9][0-9]*")
SINGLES = {
    "doc_ref": {0}, "frame_anchor_ref": POSITIONS, "anchor_point": POSITIONS,
    "position_ref": POSITIONS, "model_text": {27}, "model_text_ref": {27},
    "text_ref": {27}, "content_tixmap_ref": {18}, "content_tixels": {18},
    "border_tixels": {18}, "line_seg_pos_shape_ref": {9},
}
LISTS = {
    "canvas_refs": {1}, "position_refs": POSITIONS | {10},
    "segment_refs": {9}, "segment_end_refs": {10},
}
NEEDED = {0: ("canvas_refs",), 5: ("segment_refs", "segment_end_refs"),
          9: ("direction",), 10: ("position_ref",), 11: ("point",),
          12: ("rect_position",), 20: ("frame_anchor_ref", "frame_size",
                                      "content_tixels", "border_tixels"),
          21: ("anchor_point", "radius", "content_tixels"),
          26: ("frame_anchor_ref", "frame_size", "cells"),
          28: ("frame_anchor_ref", "frame_size", "model_text_ref"),
          29: ("cell_index", "text_ref")}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def keys(obj, allowed, context):
    require(isinstance(obj, dict), f"{context} must be an object")
    extra = obj.keys() - set(allowed.split())
    require(not extra, f"{context} has unknown fields {sorted(extra)}")


def pair(value):
    return tuple(map(int, value.split(",")))


def xy(point):
    return f"{point[0]},{point[1]}"


def duplicates(pairs):
    data = {}
    for k, v in pairs:
        require(k not in data, f"duplicate JSON key {k!r}")
        data[k] = v
    return data


def invalid_constant(value):
    raise ValueError(f"non-finite JSON number {value}")


def load(path):
    path = Path(path)
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "input exceeds 32 MiB")
    if raw.startswith(MAGIC):
        with gzip.GzipFile(fileobj=io.BytesIO(raw[len(MAGIC):])) as stream:
            raw = stream.read(LIMIT + 1)
        require(len(raw) <= LIMIT, "unpacked document exceeds 32 MiB")
    elif raw.startswith(b"\xffMONOPIC"):
        raise ValueError("unknown Monopic container version")
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=duplicates,
                      parse_constant=invalid_constant)
    return data


def encode(doc, ext):
    require(ext in (".monojson", ".monopic"), "use a .monojson or .monopic output path")
    if ext == ".monojson":
        raw = (json.dumps(doc, ensure_ascii=False, allow_nan=False, indent=2,
                          sort_keys=True) + "\n").encode()
    else:
        raw = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":"),
                         sort_keys=True).encode()
        require(len(raw) <= LIMIT, "unpacked output exceeds 32 MiB")
        data = bytearray(gzip.compress(raw, compresslevel=9, mtime=0))
        data[9] = 19  # Match the macOS gzip OS byte.
        raw = MAGIC + data
    require(len(raw) <= LIMIT, "output exceeds 32 MiB")
    return raw


def save(path, data, force=False):
    """Publish a complete file only. Never follow a destination symlink."""
    path = Path(path)
    require(not path.is_symlink(), f"refusing symlink output {path}")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        if force:
            os.replace(tmp, path)
        else:
            try:
                os.link(tmp, path)
            except FileExistsError:
                raise ValueError(f"{path} already exists, choose a fresh path or use --force") from None
    finally:
        tmp.unlink(missing_ok=True)


def check(doc):
    """Check the known reference graph. Accept sparse records saved by the editor."""
    require(isinstance(doc, dict) and isinstance(doc.get("header"), dict)
            and doc["header"].get("v") == 5 and type(doc["header"]["v"]) is int,
            "expected Monodraw header.v = 5. Re-save legacy files with Monodraw 1.7.x.")
    objects = doc.get("object_list")
    require(isinstance(objects, list) and objects, "missing or empty object_list")
    index = {}
    for n, obj in enumerate(objects):
        require(isinstance(obj, dict) and type(obj.get("type_id")) is int,
                f"object {n} needs an integer type_id")
        ref = obj.get("object_id")
        require(isinstance(ref, str) and ref, f"object {n} needs an object_id")
        require(ref not in index, f"duplicate object_id {ref}")
        index[ref] = obj
    roots = [o for o in objects if o["type_id"] == 0]
    require(len(roots) == 1, "expected exactly one document root")
    root = roots[0]
    require(root.get("canvas_refs"), "no canvases")
    owners, parents, used = {}, {}, set()
    for ref, obj in index.items():
        t = obj["type_id"]
        if t != 0:
            require(obj.get("doc_ref") == root["object_id"], f"{ref} has wrong doc_ref")
        for k in NEEDED.get(t, ()):
            require(k in obj, f"{ref} missing {k}")
        for k, types in SINGLES.items():
            if k in obj:
                target = obj[k]
                require(isinstance(target, str) and target in index and index[target]["type_id"] in types,
                        f"{ref} has a dangling or mistyped {k} {target!r}")
                used.add(target)
        for k, types in {**LISTS, "subshape_refs": None}.items():
            if k not in obj:
                continue
            refs = obj[k]
            require(isinstance(refs, list) and all(isinstance(r, str) for r in refs),
                    f"{ref} needs an ID array in {k}")
            require(len(set(refs)) == len(refs), f"{ref} repeats an ID in {k}")
            used.update(refs)
            for r in refs:
                require(r in index and (types is None or index[r]["type_id"] in types),
                        f"{ref} has a dangling or mistyped reference {r} in {k}")
                if k in ("canvas_refs", "subshape_refs", "position_refs"):
                    table = owners if k == "position_refs" else parents
                    require(r not in table, f"{r} has multiple owners")
                    table[r] = ref
                if k == "subshape_refs":
                    require(index[r]["type_id"] not in POSITIONS | {0, 1, 9, 10, 18, 27, 29},
                            f"{r} cannot be a subshape")
        for k in ("point", "frame_offset", "origin", "content_offset", "shadow_offset"):
            if k in obj:
                require(isinstance(obj[k], str) and POINT.fullmatch(obj[k]), f"{ref} invalid {k}")
        if "frame_size" in obj:
            require(isinstance(obj["frame_size"], str) and SIZE.fullmatch(obj["frame_size"]),
                    f"{ref} invalid frame_size")
        if t == 5:
            ends = obj["segment_end_refs"]
            require(len(ends) >= 2 and len(obj["segment_refs"]) == len(ends) - 1,
                    f"{ref} has inconsistent segment counts")
            require(set(ends) <= set(obj.get("position_refs", [])), f"{ref} must own its line ends")
        if t == 10:
            head = obj.get("head_type", 0)
            require(type(head) is int and 0 <= head <= 27, f"{ref} invalid head_type")
        if t == 9:
            require(obj["direction"] in (1, 2), f"{ref} invalid segment direction")
        if t == 12:
            require(type(obj["rect_position"]) is int and 1 <= obj["rect_position"] <= 25,
                    f"{ref} invalid rect_position")
        if "frame_corner" in obj:
            require(type(obj["frame_corner"]) is int and 1 <= obj["frame_corner"] <= 9,
                    f"{ref} invalid frame_corner")
        if t == 24 and "line_pt_rel" in obj:
            require(type(obj["line_pt_rel"]) in (int, float) and 0 <= obj["line_pt_rel"] <= 1,
                    f"{ref} invalid line_pt_rel")
        if t == 26:
            require(isinstance(obj["cells"], dict), f"{ref} invalid cell map")
            for slot, cell in obj["cells"].items():
                require(isinstance(cell, str) and cell in index and index[cell]["type_id"] == 29
                        and index[cell].get("cell_index") == slot, f"{ref} invalid cell at {slot}")
        if t == 27:
            require(isinstance(obj.get("text", ""), str), f"{ref} invalid text")
    for ref, obj in index.items():
        # Some editor saves retain unused static points. Never silently delete them.
        if obj["type_id"] in POSITIONS | {10} and (ref in used or obj["type_id"] != 11):
            require(ref in owners, f"position {ref} is unowned")
            expected = OWNER_TYPES.get(obj["type_id"])
            if expected:
                require(index[owners[ref]]["type_id"] in expected, f"{ref} has the wrong owner type")
        if obj["type_id"] in SHAPES or obj["type_id"] == 1:
            require(ref in parents, f"shape {ref} has no parent")
    # Iterative traversal also catches disconnected cycles, without a recursion limit.
    seen = set()
    todo = list(root["canvas_refs"])
    while todo:
        ref = todo.pop()
        require(ref not in seen, f"containment cycle at {ref}")
        seen.add(ref)
        todo.extend(index[ref].get("subshape_refs", []))
    require(seen == parents.keys(), "disconnected or cyclic subshape tree")
    return root, index, owners


def unused_points(index, owners):
    return [ref for ref, obj in index.items() if obj["type_id"] == 11 and ref not in owners]


def describe(doc):
    root, index, owners = check(doc)
    rows = []
    todo = [(ref, None) for ref in reversed(root["canvas_refs"])]
    while todo:
        ref, parent = todo.pop()
        obj = index[ref]
        kind = obj["type_id"]
        row = {"id": ref, "parent": parent, "name": obj.get("name", ""),
               "kind": "canvas" if kind == 1 else SHAPES.get(kind, f"type-{kind}")}
        for key in ("origin", "frame_size", "frame_corner", "hidden", "locked"):
            if key in obj:
                row[key] = obj[key]
        if "frame_anchor_ref" in obj:
            anchor = index[obj["frame_anchor_ref"]]
            row["anchor"] = anchor.get("point", anchor["object_id"])
        text = obj.get("model_text") or obj.get("model_text_ref")
        if text:
            row["text"] = index[text].get("text", "")
        if kind == 5:
            row["ends"] = []
            for end in obj["segment_end_refs"]:
                p = index[end]["position_ref"]
                row["ends"].append({"owner": owners[p], "position": p,
                                    "head": index[end].get("head_type", 0)})
        rows.append(row)
        todo.extend((child, ref) for child in reversed(obj.get("subshape_refs", [])))
    return {"model": 5, "canvases": len(root["canvas_refs"]), "objects": len(index),
            "unused_static_points": unused_points(index, owners),
            "alphabet": root.get("alphabet", 1), "shapes": rows}


def patch(doc, operations):
    """Change only addressed fields. The CLI checks a complete copy before saving."""
    _, index, _ = check(doc)
    require(isinstance(operations, list) and operations, "patch must be a nonempty array")
    parents = {child: obj for obj in index.values() for child in obj.get("subshape_refs", [])}
    seen = set()
    for op in operations:
        keys(op, "id text name move size", "patch")
        ref = op.get("id")
        require(isinstance(ref, str) and ref in index and ref not in seen and len(op) >= 2,
                f"missing, unknown, repeated or empty patch for {ref!r}")
        seen.add(ref)
        obj = index[ref]
        kind = obj["type_id"]
        require(kind in (1, 3, 5, 20, 28), f"unsupported patch target {ref}")
        parent = obj
        while parent:
            require(not parent.get("locked"), f"{ref} or its parent is locked")
            parent = parents.get(parent["object_id"])
        if "name" in op:
            require(isinstance(op["name"], str) and op["name"].strip(), f"{ref} needs a name")
            obj.update(name=op["name"], name_edited=True)
        if "text" in op:
            model = obj.get("model_text") or obj.get("model_text_ref")
            require(model and isinstance(op["text"], str), f"{ref} needs editable text")
            require(index[model].get("enabled", True), f"{ref} text model is disabled")
            index[model]["text"] = op["text"]
        for field in ("move", "size"):
            if field not in op:
                continue
            p = op[field]
            require(kind in (20, 28) and isinstance(p, list) and len(p) == 2
                    and all(type(n) is int and abs(n) <= 100000 for n in p),
                    f"{ref} {field} requires an integer pair on a frame or ellipse")
            if field == "size":
                require(min(p) > 0, "sizes must be positive")
                obj["frame_size"] = xy(p)
            else:
                old = pair(obj.get("origin", "0,0"))
                obj["origin"] = xy([v + d for v, d in zip(old, p)])
    check(doc)
    return doc
