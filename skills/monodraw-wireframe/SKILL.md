---
name: monodraw-wireframe
description: Design editable Monodraw wireframes for a terminal UI, web or desktop screen, dialog, reusable component library or state board. Use when the result should be a .monojson or .monopic mock-up with separately movable controls.
---

# Lay out a screen or component board

Resolve paths from this SKILL.md. Use [the plan reference](../monodraw-document/references/plan.md), [capabilities](../monodraw-document/references/capabilities.md) and [a working terminal plan](assets/terminal.json). Set `MONO` to the absolute path of `../monodraw-document/scripts/mono.py`. Run `python3 "$MONO" doctor`. Save new files in the user's workspace.

1. Record the target columns and rows, key action, focus state and information visible without scrolling. Use a plausible compact desktop size when none is given. Use manual character coordinates. For a W × H screen start with a blank `panel` at `[0,0]` of `size: [W,H]`. Keep all nodes inside it.
2. Reserve the border and one gutter cell on each side. For a titled panel reserve the first interior row too. Align rows and controls to a few shared coordinates. Use one consistent marker for selection. Show realistic values including a long label and secondary detail.
3. Use `panel` for the visual boundary, `box` for a control, and `label` for borderless copy. A shared `group` makes a pane and its contents movable together. Group related controls, keep the outer frame behind groups, and avoid one group spanning multiple unrelated panels.
4. Keep table headings, rows and actions editable. Use separate labels, boxes and headless rules. Avoid experimental table objects. Use spaces for column alignment. For strict 7-bit output set `alphabet: ascii` and use ASCII labels and glyphs.
5. Put related states side by side or vertically on one visible canvas. Label every state and leave a gutter. Use a separate file per screen if showing them together would exceed the requested size. Preserve the plan for reuse.

```sh
python3 "$MONO" preview screen.json --strict
python3 "$MONO" build screen.json --strict -o screen.monojson
python3 "$MONO" check screen.monojson
```

Check dimensions, gutters, row alignment, clipping, focused action and keyboard hints. Review warnings and adjust the plan. If the Direct CLI is present run `python3 "$MONO" render screen.monojson`. Check the output against the requested dimensions. For a strict ASCII deliverable verify every rendered code point is below 128. For exact colors and layer order inspect in the Mac app. Return the editable document and distinguish native review from the local preview.
