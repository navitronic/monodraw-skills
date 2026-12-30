---
name: monodraw-diagram
description: Turn an architecture sketch, workflow or database schema into an editable Monodraw diagram. Use for flowcharts, dependency graphs, sequence diagrams, mind maps and ER models with attached connectors.
---

# Draw a diagram

Use Python 3.9 or later. Resolve `scripts/mono.py` relative to this SKILL.md, set `MONO` to its absolute path and run `python3 "$MONO" doctor`. Keep the working directory in the user's project. Read the [plan reference](references/plan.md) and consult [Monodraw capabilities](references/capabilities.md) for version or rendering limits.

1. Identify nodes, edge meanings, cardinalities, exceptions and any existing spatial constraints. Preserve uncertainty in labels. For sketches, identify each frame, caption and connection before placing it.
2. Pick `layout: right` for short pipelines or `down` for deeper acyclic graphs. Declare peers in reading order. Give parallel branches distinct source sides if they would share a path. For a cycle, a return path or a layout to preserve, use `manual` with an `at` for every node. Check [pipeline.json](assets/pipeline.json) for a branch in a panel.
3. Give boxes short labels. Use an ellipse for a terminator, a diamond for a decision, and a verb or condition on each branch. See [decision.json](assets/decision.json). Leave room outside the shape for the attachment point. For dense content use an ordinary box with a question.
4. Use `from` and `to` with `id.side` endpoints for live links. Let the router handle a clear lane. Use `via` for an orthogonal detour. Use free points for dividers and lifelines. Keep all visible captions out of the path using `labelOffset`. The default caption offset suits horizontal lines. Try `[4,0]` for vertical lines.
5. For ER models, list the entity and key fields in a multiline box. Put the cardinality for each entity at that entity's end. For one customer with zero or more orders, use `start: exactly-one` at Customer and `end: zero-or-many` at Order. Ask or label the relationship if optionality is unknown. See [orders.json](assets/orders.json). Check the real glyphs in Monodraw.
6. Save the plan as `flow.json`. Use one file per independent view. Choose `.monojson` for version control or `.monopic` for a binary document.

```sh
python3 "$MONO" preview flow.json --strict
python3 "$MONO" build flow.json --strict -o flow.monojson
python3 "$MONO" check flow.monojson
```

Fix warnings or explain remaining limits. If a native CLI is available, run `python3 "$MONO" render flow.monojson`. Confirm the branches, heads, directions, labels and absence of accidental joins. Return the editable file and identify which checks ran. The local preview only estimates layout.
