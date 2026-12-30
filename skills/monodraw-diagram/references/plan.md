# Plan reference

A plan is plain JSON input to `scripts/mono.py`. Give it a `.json` name. The generated `.monojson` and `.monopic` files contain native Monodraw objects. A plan describes one visible canvas. Input is strict and unknown fields are errors.

## Document

| Key | Meaning |
| --- | --- |
| `id` | Required persistent document key. Use 1–80 ASCII letters, digits, underscores or hyphens, starting with a letter or digit. |
| `name` | Canvas name. Defaults to the document key. |
| `nodes` | Array of 1–1,000 nodes. |
| `edges` | Up to 2,000 lines. Default empty. |
| `layout` | `manual` (default), `right` or `down`. Automatic layouts require a directed acyclic graph with no explicit positions, free points or waypoints. |
| `gap` | Automatic clearances [columns, rows], default `[9,5]`, minimum 3. Widen for branches and labels. |
| `alphabet` | `unicode` (default) or `ascii`. For ASCII supply printable ASCII text. Verify the actual export for arrowheads and ER symbols. |

Use a single set of unique node and edge IDs with the same syntax as the document key. IDs drive deterministic object UUIDs. Keep them stable across revisions. Both nodes and edges accept `name` for the sidebar, `color` as `#RRGGBB`, optional boolean `locked` and `hidden` flags and an optional `group` name. Items sharing a group name belong to one native group. Group membership affects stacking. There is one level of author-defined groups.

## Nodes

```json
{"id":"worker","kind":"box","at":[4,2],"size":[19,5],"text":"Worker\n3 replicas","border":"heavy","shadow":true}
```

| Field | Meaning |
| --- | --- |
| `kind` | `box` (default), `label`, `panel`, `ellipse` or `diamond`. |
| `text` | Exact visible label. Use `\n` for a new row. Empty by default. Tabs and control characters are rejected. |
| `at` | Required for manual layout. Top left [column, row] in cells. Right and down are positive. |
| `size` | [width, height] including the border, 1–4,096 per axis. Defaults to a natural size. Use odd sizes for centred ports. A diamond needs an odd square. Allow extra space in ellipses. |
| `border` | `light`, `heavy`, `double`, `dashed`, `rounded` or `none`. Labels default to none. Rounded corners need Unicode. |
| `align` and `valign` | `left`, `center` or `right` and `top`, `middle` or `bottom`. Labels default to top left. Boxes default to centred. Panels have a single top title. |
| `borderColor` and `shadow` | Optional `#RRGGBB` and boolean. Color requires an image export or the app to review. |
| `fill` | Optional single printable one-cell character. |
| `font` | Optional FIGlet `standard`, `small` or `digital` on a box or label. Supply the expanded `size` and check the rendered text manually. |

Ellipse and diamond borders and alignment are fixed. Their labels are centred. Diamond text is a separate frame pinned to the centre. Panels are visual containers. Give contents absolute coordinates and add a group to move them together. Put the entire child inside the border and below any title. Set names to help the recipient find parts.

## Edges

```json
{"id":"reply","from":"worker.bottom","to":"api.bottom","via":[[13,12],[40,12]],"end":"open","label":"result"}
```

| Field | Meaning |
| --- | --- |
| `from`, `to` | Required node ID, `id.top`, `id.bottom`, `id.left`, `id.right` or a fixed `[x,y]`. A bare ID chooses a side by direction. Use explicit sides on a return path. |
| `start`, `end` | `none`, `arrow`, `open`, `square`, `diamond`, `dot`, `circle`, `one`, `many`, `exactly-one`, `zero-or-one`, `one-or-many` or `zero-or-many`. Default none → arrow. Use `"end":"none"` for a rule. |
| `notation` | ER notation variant. Choose `orthogonal` (default), `diagonal` or `hat`. |
| `style` | `light`, `heavy`, `double` or `dashed`. |
| `route` | `diagram` (automatic bend, default), `elbow`, `step`, `staggered` or `manual`. |
| `via` | Up to 64 absolute bend points. Implies manual routing. Each successive segment must be horizontal or vertical. |
| `label` and `labelOffset` | Single-line caption pinned to the middle of the line. Offset from its centre in cells, default `[0,-1]`. Move a vertical caption sideways by half its width plus a gutter. |

An outside right port is at `[x+w, y+floor((h-1)/2)]`. A bottom port is at `[x+floor((w-1)/2), y+h]`. Left and top use `x-1` and `y-1`. These are the planner's estimates. Odd sizes avoid midpoint ambiguity. A manual waypoint stays fixed when an attached node moves.

## Review limits

`preview` reads a plan. It approximates borders, text and orthogonal paths within a 500 × 300 region. It simplifies line styles, ellipse outlines, Unicode width, arrowheads and ER glyphs. It omits FIGlet expansion, shadows, fills, color, layer compositing and native routing. `build --strict` runs the same preview checks and rejects any warning. Standard `build` checks dimensions, known references and node overlap without rendering. Run `render` on the native file for actual output.
