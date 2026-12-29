"""Black-box regressions supplemented by independent graph assertions."""
import copy
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/monodraw-document/scripts"))

from build import build, color
from native import check, describe, encode, load, patch, save
from plan import prepare, width
from preview import preview


def flow():
    return {
        "id": "route", "layout": "right",
        "nodes": [{"id": "a", "text": "Client"}, {"id": "b", "text": "Service"}],
        "edges": [{"id": "call", "from": "a", "to": "b", "label": "POST"}]
    }


def generate(spec):
    return build(prepare(spec)[0])


def record(doc, kind=None, name=None):
    return next(o for o in doc["object_list"] if
                (kind is None or o["type_id"] == kind) and (name is None or o.get("name") == name))


class Graph(unittest.TestCase):
    def setUp(self):
        self.doc = generate(flow())

    def test_static_shape_anchor_ownership(self):
        root, index, owners = check(self.doc)
        self.assertEqual(len(root["canvas_refs"]), 1)
        frame = record(self.doc, name="a")
        self.assertEqual(owners[frame["frame_anchor_ref"]], frame["object_id"])
        self.assertEqual(index[frame["frame_anchor_ref"]]["point"], "2,2")
        self.assertEqual(index[frame["model_text"]]["text"], "Client")
        self.assertEqual(index[frame["content_tixels"]]["type_id"], 18)
        self.assertEqual(index[frame["border_tixels"]]["type_id"], 18)

    def test_native_attachment_and_pin(self):
        _, index, owners = check(self.doc)
        line = record(self.doc, 5)
        start, end = (index[k] for k in line["segment_end_refs"])
        self.assertEqual((start["head_type"], end["head_type"]), (0, 1))
        for stop, side, owner in ((start, 16, "a"), (end, 15, "b")):
            attachment = stop["position_ref"]
            self.assertEqual(index[attachment]["rect_position"], side)
            self.assertEqual(index[owners[attachment]]["name"], owner)
        pin = record(self.doc, 24)
        caption = record(self.doc, name="call label")
        self.assertEqual(pin["object_id"], caption["frame_anchor_ref"])
        self.assertEqual(pin["line_pt_idx"], -1)
        self.assertEqual(owners[pin["object_id"]], line["object_id"])

    def test_deterministic_ids_across_label_edits(self):
        spec = flow()
        self.assertEqual(generate(spec), self.doc)
        spec["nodes"][0]["text"] = "Caller"
        other = generate(spec)
        self.assertEqual(check(self.doc)[1].keys(), check(other)[1].keys())
        changed = [a for a, b in zip(self.doc["object_list"], other["object_list"]) if a != b]
        self.assertEqual([o["type_id"] for o in changed], [27])

    def test_native_shapes(self):
        d = load(ROOT / "examples/decision.monojson")
        _, index, owners = check(d)
        ellipse, diamond = record(d, 28), record(d, 21)
        self.assertEqual(index[ellipse["model_text_ref"]]["text"], "Request")
        label = record(d, name="hit label")
        self.assertEqual(owners[label["frame_anchor_ref"]], diamond["object_id"])
        self.assertEqual(index[label["frame_anchor_ref"]]["dpos"], 1)

    def test_group_and_layer_order(self):
        d = load(ROOT / "examples/terminal.monojson")
        _, objs, _ = check(d)
        self.assertEqual(objs[record(d, 1)["subshape_refs"][-1]]["name"], "frame")
        self.assertIn(record(d, name="log")["object_id"], record(d, 3, "Job detail")["subshape_refs"])
        self.assertEqual(color("#FF0000"), 4278190335)

    def test_cardinality(self):
        d = load(ROOT / "examples/orders.monojson")
        _, index, _ = check(d)
        ends = record(d, name="places")["segment_end_refs"]
        self.assertEqual([index[k]["head_type"] for k in ends], [16, 19])

    def test_waypoints_and_free_ends(self):
        spec = {"id": "trace", "nodes": [{"id": "key", "at": [0, 0], "text": "Route"}],
                "edges": [{"id": "path", "from": [0, 6], "to": [10, 10], "via": [[10, 6]]}]}
        d = generate(spec)
        line = record(d, 5)
        self.assertEqual(line["line_type"], 4)
        self.assertEqual(len(line["segment_end_refs"]), 3)
        self.assertEqual(len(line["segment_refs"]), 2)
        self.assertEqual(len(line["position_refs"]), 6)
        spec["edges"][0]["via"] = [[3, 7]]
        with self.assertRaisesRegex(ValueError, "horizontal"):
            generate(spec)

    def test_sparse_editor_defaults(self):
        for obj in self.doc["object_list"]:
            for field in ("shape_type", "frame_corner", "tixels", "alphabet"):
                obj.pop(field, None)
        check(self.doc)

    def test_stale_unused_point_survives(self):
        point = dict(record(self.doc, 11), object_id="extra")
        self.doc["object_list"].append(point)
        self.assertEqual(describe(self.doc)["unused_static_points"], ["extra"])
        self.assertIn(point, json.loads(encode(self.doc, ".monojson"))["object_list"])

    def test_invalid_graphs(self):
        for name, mutation in [
            ("duplicate", lambda d: d["object_list"].append(record(d, 9))),
            ("version", lambda d: d["header"].update(v=6)),
            ("endpoint", lambda d: record(d, 10).update(position_ref="missing")),
            ("segment", lambda d: record(d, 5).update(segment_refs=[])),
            ("parent", lambda d: record(d, 1)["subshape_refs"].pop()),
            ("cache", lambda d: record(d, 20).pop("content_tixels")),
            ("owner", lambda d: record(d, name="a")["position_refs"].pop(0)),
            ("size", lambda d: record(d, 20).update(frame_size="0,1")),
            ("root", lambda d: record(d, 20).update(doc_ref="bad")),
            ("model", lambda d: record(d, 20).update(model_text=record(d, 11)["object_id"])),
            ("pin", lambda d: record(d, 24).update(line_pt_rel=2)),
            ("head", lambda d: record(d, 10).update(head_type=-1)),
            ("corner", lambda d: record(d, 20).update(frame_corner=0)),
        ]:
            with self.subTest(problem=name), self.assertRaises(ValueError):
                broken = copy.deepcopy(self.doc)
                mutation(broken)
                check(broken)

    def test_wrong_owner(self):
        frame = record(self.doc, name="a")
        port = frame["position_refs"].pop()
        record(self.doc, 5)["position_refs"].append(port)
        with self.assertRaisesRegex(ValueError, "wrong owner type"):
            check(self.doc)

    def test_limited_patch_preserves_unknowns_and_ids(self):
        frame = record(self.doc, name="a")
        frame["future"] = {"opaque": [True, 42]}
        before = copy.deepcopy(self.doc)
        patch(self.doc, [{"id": frame["object_id"], "text": "Mobile"}])
        diff = [(a, b) for a, b in zip(before["object_list"], self.doc["object_list"]) if a != b]
        self.assertEqual(len(diff), 1)
        old, new = diff[0]
        self.assertEqual(dict(old, text="Mobile"), new)
        patch(self.doc, [{"id": frame["object_id"], "name": "mobile", "move": [5, -2], "size": [21, 5]}])
        self.assertEqual((frame["origin"], frame["frame_size"], frame["name"]), ("5,-2", "21,5", "mobile"))

    def test_locked_group(self):
        d = load(ROOT / "examples/terminal.monojson")
        record(d, 3, "Jobs")["locked"] = True
        with self.assertRaisesRegex(ValueError, "locked"):
            patch(d, [{"id": record(d, name="next")["object_id"], "text": "cancel"}])


class Plans(unittest.TestCase):
    def test_stable_layout(self):
        spec = flow()
        spec["layout"] = "down"
        spec["edges"][0]["labelOffset"] = [4, 0]
        plan, warnings = prepare(spec)
        self.assertFalse(warnings)
        self.assertGreater(plan["nodes"][1]["at"][1], plan["nodes"][0]["at"][1])
        self.assertEqual(plan["edges"][0]["_ports"], [("a", "bottom"), ("b", "top")])

    def test_preview_dimensions_and_wide_text(self):
        self.assertEqual(width("e\u0301北"), 3)
        lines = (ROOT / "examples/terminal.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 20)
        self.assertEqual({width(line) for line in lines}, {78})

    def test_ascii(self):
        spec = dict(flow(), alphabet="ascii")
        self.assertTrue(preview(prepare(spec)[0])[0].isascii())
        self.assertEqual(record(generate(spec), 0)["alphabet"], 2)
        spec["nodes"][0]["text"] = "東京"
        with self.assertRaisesRegex(ValueError, "ASCII"):
            prepare(spec)

    def test_bad_plans(self):
        for key, val in [("id", "b"), ("text", "a\tb"), ("size", [1, 2]), ("color", "#efg"),
                         ("size", [True, 3]), ("font", []), ("at", [1, 2]), ("typo", 1)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                spec = flow()
                spec["nodes"][0][key] = val
                prepare(spec)
        spec = flow()
        spec["edges"][0]["to"] = "nowhere"
        with self.assertRaisesRegex(ValueError, "unknown endpoint"):
            prepare(spec)

    def test_cycle_and_overlap(self):
        spec = flow()
        spec["edges"].append({"id": "back", "from": "b", "to": "a"})
        with self.assertRaisesRegex(ValueError, "cyclic"):
            prepare(spec)
        spec = {"id": "overlap", "nodes": [{"id": "a", "at": [1, 2]}, {"id": "b", "at": [2, 1]}]}
        self.assertIn("overlap", prepare(spec)[1][0])

    def test_figlet_and_shadow(self):
        spec = flow()
        spec["nodes"][0].update(font="small", size=[80, 12], shadow=True)
        plan, warnings = prepare(spec)
        self.assertIn("FIGlet", warnings[0])
        doc = build(plan)
        frame = record(doc, name="a")
        self.assertTrue(frame["shadow_enabled"])
        self.assertEqual(check(doc)[1][frame["model_text"]]["letter_font_name"], "Standard - Small")


class Containers(unittest.TestCase):
    def test_both_encodings(self):
        doc = generate(flow())
        with tempfile.TemporaryDirectory() as d:
            for ext in (".monojson", ".monopic"):
                path = Path(d) / ("checkout" + ext)
                data = encode(doc, ext)
                self.assertEqual(data, encode(doc, ext))
                if ext == ".monopic":
                    self.assertEqual(data[:11], bytes.fromhex("ff4d4f4e4f504943011f8b"))
                    self.assertEqual(json.loads(gzip.decompress(data[9:])), doc)
                save(path, data)
                self.assertEqual(load(path), doc)
                with self.assertRaisesRegex(ValueError, "already exists"):
                    save(path, b"overwritten")
                self.assertEqual(path.read_bytes(), data)

    def test_invalid_input(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.monopic"
            for data in [b'{"id":"one","id":"two"}', b'{"x":NaN}', b'\xffMONOPIC\x02']:
                p.write_bytes(data)
                with self.assertRaises(ValueError):
                    load(p)
            p.write_bytes(b'\xffMONOPIC\x01' + gzip.compress(b'{"header":{"v":3},"objects":{}}'))
            with self.assertRaisesRegex(ValueError, "header.v"):
                check(load(p))


if __name__ == "__main__":
    unittest.main()
