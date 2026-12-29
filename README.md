# Monodraw skills

Ask a desktop coding agent for a diagram or wireframe and get an editable [Monodraw](https://monodraw.helftone.com/) document. Move a box, edit its label or revise a pane without redrawing the whole page. Four [Agent Skills](https://agentskills.io/specification) share a Python tool that writes native frames, groups, text models and attached lines.

[Open the release pipeline](examples/pipeline.monojson) · [Read its source plan](skills/monodraw-diagram/assets/pipeline.json) · [Browse the format research](docs/Monodraw-research.md)

```text
 RELEASE PIPELINE   /   main

╭─────────────────────────────────────────────────────────────────────────╮
│                         Continuous integration                          │
│                                                                         │
│                                                                         │
│   ┌─────────┐       ┏━━━━━━━━━━━┓       ┌─────────┐ pass  ╔═════════╗   │
│   │  Push   │──────▶┃   Build   ┃──────▶│  Test   │──────▶║ Publish ║   │
│   └─────────┘       ┗━━━━━━━━━━━┛       └─────────┘       ╚═════════╝   │
│                                              │                          │
│                                              │ fail                     │
│                                              ▼                          │
│                                      ┌───────────────┐    ┌─────────┐   │
│                                      │  Failure log  │───▶│ Notify  │   │
│                                      └───────────────┘    └─────────┘   │
│                                                                         │
╰─────────────────────────────────────────────────────────────────────────╯
```

*Local grid preview of the pipeline plan. Native layout and attachment behaviour still need a Mac review.*

## Install

Use **Python 3.9+** and a local checkout. The generator uses the standard library, runs offline and needs no background service. Review the instructions and scripts before installing. Run one of these commands from the repository root.

```sh
# OpenCode and Pi, for the current user
python3 install.py --user

# Or limit installation to one existing project
python3 install.py --project /path/to/project
```

This links the four directories into `~/.agents/skills` or the project's `.agents/skills`. Keep the checkout in place. The installer refuses conflicts. Repeat the same command with `--remove` to remove its links. For a custom location use `--directory PATH`. For a copy-based installation keep all four directories side by side.

- **[OpenCode](https://opencode.ai/docs/skills/)** discovers the shared directory. Start a session in the project and request a named skill or describe the document. For OpenCode alone, `python3 install.py --directory "$HOME/.config/opencode/skills"` also works.
- **[Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md)** supports the same directory and explicit `/skill:monodraw-diagram` calls. As a separate option use `pi install ./monodraw-skills` from the parent of this checkout. The [Pi package](package.json) exposes just the skills. Use one installation method to avoid duplicate names.

## Try a request

| Skill | Example |
| --- | --- |
| [monodraw-document](skills/monodraw-document/SKILL.md) | “Turn this sketch into a Monodraw file. Keep the labels editable and include a binary copy.” |
| [monodraw-diagram](skills/monodraw-diagram/SKILL.md) | “Diagram the deployment jobs in this repository as a Monodraw flowchart. Show manual gates, label failure paths and attach every connector.” |
| [monodraw-wireframe](skills/monodraw-wireframe/SKILL.md) | “Mock up a job browser in an 80 × 24 terminal. Keep the list, logs and controls separately editable in Monodraw.” |
| [monodraw-edit](skills/monodraw-edit/SKILL.md) | “In pipeline.monojson change the visible Failure log label to Job report. Keep the shape names, positions and links, and save a new copy.” |

## Examples

| Source plan | Editable document | Grid preview |
| --- | --- | --- |
| [Branching flow with pinned labels](skills/monodraw-diagram/assets/pipeline.json) | [pipeline.monojson](examples/pipeline.monojson) | [pipeline.txt](examples/pipeline.txt) |
| [Terminal with two grouped panes](skills/monodraw-wireframe/assets/terminal.json) | [terminal.monojson](examples/terminal.monojson) | [terminal.txt](examples/terminal.txt) |
| [Decision and ellipse](skills/monodraw-diagram/assets/decision.json) | [decision.monojson](examples/decision.monojson) | [decision.txt](examples/decision.txt) |
| [Order model with Crow’s Foot ends](skills/monodraw-diagram/assets/orders.json) | [orders.monojson](examples/orders.monojson) | [orders.txt](examples/orders.txt) |

## Run the tool directly

```sh
MONO=skills/monodraw-document/scripts/mono.py
PLAN=skills/monodraw-diagram/assets/pipeline.json
python3 "$MONO" doctor
python3 "$MONO" preview "$PLAN" --strict
python3 "$MONO" build "$PLAN" --strict -o release.monojson
python3 "$MONO" check release.monojson
python3 "$MONO" inspect release.monojson
python3 "$MONO" convert release.monojson -o release.monopic
```

The [plan](skills/monodraw-document/references/plan.md) is ordinary JSON. The tool turns it into a single visible canvas with stable IDs. Reuse the same plan and node IDs for clean diffs. Use explicit coordinates for wireframes or cycles, and automatic rightward or downward layout for acyclic diagrams. Use a new filename when rebuilding after manual edits. Output replacement requires `--force`.

Choose `.monojson` for version control and `.monopic` for a compressed copy. Both use [model 5](skills/monodraw-document/references/format.md). For targeted edits, inspect the shape IDs and follow the [patch workflow](skills/monodraw-edit/SKILL.md). Older models require conversion in Monodraw first. The reader limits both packed and decoded input to 32 MiB.

## Check on a Mac

The target releases are Monodraw **1.7.1 (118) Direct** and **1.7 Mac App Store**. The [capability guide](skills/monodraw-document/references/capabilities.md) distinguishes editor features from those the writer supports. The Direct edition includes the vendor renderer. If it is installed outside the usual locations, set `MONODRAW_CLI` to the executable's absolute path.

```sh
# Direct edition
python3 "$MONO" render release.monojson
python3 tools/examples.py --native

# Either edition
open -a Monodraw examples/pipeline.monojson
```

The native check renders all four examples in both formats, compares their output and looks for missing text. In the app, drag Test to check the two branches and captions. Open the terminal example and move the Jobs group. Use the app for PNG and SVG exports.

Grid previews estimate positioning. They simplify ellipse outlines, ER markers, routing and Unicode widths, and omit styling such as shadows, fills and FIGlet expansion. A structural pass verifies known object links. Only native review can establish actual appearance and interaction.

## Development and evidence

```sh
python3 -m unittest discover -s tests -v
python3 tools/examples.py          # verify checked-in examples
python3 tools/examples.py --write  # refresh them after intentional changes
```

The [research report](docs/Monodraw-research.md) lists all 42 public sample revisions, the observed fields, community resources and remaining verification steps. The tests run offline and exercise both containers, the installer, error paths and command-line workflows. The automated test suite uses a stand-in to test renderer arguments. Native acceptance is a separate step.

This independent project has no affiliation with Helftone.
