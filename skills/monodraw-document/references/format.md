# Monodraw persistence model 5

These observations come from public documents and community format research. Treat them as compatibility notes for the 1.7 family. Helftone's [announcement](https://blog.helftone.com/monodraw-v1.7/) warns about manual edits and merge corruption. Save revisions separately and check the entire graph.

## Containers and identity

- `.monojson` is UTF-8 JSON. The top level has `header.v = 5` and a flat `object_list` array. Exactly one document object holds `canvas_refs`. Its ID is the `doc_ref` for other records.
- `.monopic` has a nine-byte prefix `FF 4D 4F 4E 4F 50 49 43 01` followed by gzip. Inspect the uncompressed header separately. Older binary files can have `v = 3` with an `objects` map. Use the app to migrate those files.
- The generator derives uppercase UUIDs from stable plan and item IDs, sorts the object array by ID, and stores the visible stack separately. Keep the original order of every reference array while editing. Reordering `object_list` never fixes a hidden child.
- Points and sizes are comma-separated decimal strings. Coordinates can be negative. A simple ungrouped frame with top-left corner 1 uses the anchor point plus its `origin` displacement. Other corners, pins and group offsets affect placement. A name in the sidebar and the text on the canvas can differ.

## Records and links

| Type ID | Role | Relevant fields |
| --- | --- | --- |
| 0 | Document | `canvas_refs`, `alphabet` (1 Unicode, 2 ASCII), `shape_seq_numbers` |
| 1, 3 | Canvas and group | Ordered `subshape_refs`. Emit captions in front and large enclosing panels last. |
| 20 | Rectangular frame | `frame_anchor_ref`, `frame_size`, `model_text`, `border_tixels` and `content_tixels`. `shape_type` distinguishes rectangles (1) from text fields (4). |
| 27 | Editable text | `text`, `enabled`, `alignment`, `position`, optional font or color |
| 18 | Sparse drawing data | Empty records may omit `tixels` entirely. Keep the records even if no glyph is drawn. |
| 11, 12, 17 | Absolute, rectangular and custom positions | `point`, `rect_position` or `content_point`. Exterior middle ports are top 12, left 15, right 16 and bottom 19. |
| 28 | Ellipse | Uses `model_text_ref` and a frame anchor. |
| 21, 22, 23 | Diamond and its positions | Centre point and radius. Use a text frame attached at `dpos = 1` for an editable caption. |
| 5, 9, 10 | Line, segment and segment end | Follow `segment_end_refs` through `position_ref` to the actual anchor. A line with N ends needs N−1 segments. `head_type` belongs to each end. |
| 16, 19, 24 | Line-relative positions | A line can own a type 24 position with `line_pt_idx = -1` and `line_pt_rel = 0.5`. Attach a frame there to follow its midpoint. |
| 7, 25, 26, 29 | Triangle, image, table and cell | Preserve untouched records. The generator omits these types. Type 13 is a clipboard container. |

## Interoperability details

Each generated position belongs in one owner's `position_refs`. Ordinary frames own their static anchor and side ports. Free line points, ends and line-relative pins belong to a line. A pinned caption references the owner's position without owning a second copy. A segment end can therefore reference a different shape's port. Broken links can yield valid JSON and an empty drawing.

The app omits many default fields. Explicit `frame_corner` and `tixels` are useful when writing for stricter third-party readers. Accept their omission on input. For a rectangle the dash switch is `border_dash` and the pattern is `border_dash_enabled`. Lines use `line_dash_enabled` for the switch. Color values are packed as ABGR integers with alpha in the high byte. Plain-text rendering cannot preserve color.

`check` verifies known links, types, hierarchy, position ownership, point syntax, required core fields and line counts. It does not fully decode every native feature, predict rasterization or prove successful opening. The tool retains additional fields during conversion and patching. For difficult files, prefer a native edit over manual reconstruction.

## Evidence

- [Community model reference](https://github.com/archeoss/monodraw-mcp/blob/f87fb392e71817c66e428c3e7d3ce0125e94670e/docs/monojson-v5-reference.md) and [JSON Schema](https://github.com/archeoss/monodraw-mcp/blob/f87fb392e71817c66e428c3e7d3ce0125e94670e/docs/monojson-v5.schema.json)
- [Second implementation's format observations](https://github.com/p404/monodraw-llm/blob/main/.claude/skills/monodraw-llm/references/format.md)
- Public examples of [frames and pins](https://github.com/triggerdotdev/trigger.dev/blob/33ff850594f22d5bb0303c45cc9a5be500c6e039/internal-packages/run-engine/runengine-diagram.monojson), [ellipses](https://github.com/Synphonyte/mesh-graph/blob/c031ade789b8658b9778b2281100b52f868b58bd/docs/can_collapse.monojson) and [groups](https://github.com/scionassociation/scion-cppki_I-D/blob/065b5ae3dd0dfede8353747f70241d4fed1af367/images/figure1.monojson)
