# Monodraw skills

Ask a desktop coding agent for a diagram or wireframe and get an editable [Monodraw](https://monodraw.helftone.com/) document. Move a box, edit its label or revise a pane without redrawing the whole page. Four [Agent Skills](https://agentskills.io/specification) share a Python tool that writes native frames, groups, text models and attached lines.

## Install with skills.sh

Use [Vercel’s skills CLI](https://github.com/vercel-labs/skills) with Node.js 22.20+ to choose skills and agents interactively.

```sh
npx skills add navitronic/monodraw-skills
```

Each skill includes its own scripts, references and any example plans it uses. The scripts run offline with **Python 3.9+** and its standard library. You can install just one skill.

### OpenCode and Pi

Run this in the project where you want all four skills. Add `-g` to the install command for a user-wide installation.

```sh
npx skills add navitronic/monodraw-skills --skill '*' -a opencode pi -y
```

[OpenCode](https://opencode.ai/docs/skills/) and [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) discover the shared `.agents/skills` directory. Start a new session in the project and try a request below. In Pi you can also invoke `/skill:monodraw-diagram` directly.

| Task                           | Command                                                                                |
| ------------------------------ | -------------------------------------------------------------------------------------- |
| Preview available skills       | `npx skills add navitronic/monodraw-skills --list`                                     |
| Install only the diagram skill | `npx skills add navitronic/monodraw-skills --skill monodraw-diagram -a opencode pi -y` |
| Check project installs         | `npx skills list -a opencode pi`                                                       |

<details>
<summary>Alternative installation from a local checkout</summary>

From the repository root, run `python3 install.py --user` or `python3 install.py --project /path/to/project`. These commands link all four directories into `~/.agents/skills` or the project's `.agents/skills`. Keep the checkout in place. The installer refuses conflicts. Repeat the command with `--remove` to remove its links. Use `--directory PATH` for a custom destination.

For Pi alone, you can use `pi install ./monodraw-skills` from the parent of the checkout. The [Pi package](package.json) exposes just the skills. Use one installation method to avoid duplicate names.

</details>

## Try a request

| Skill                                                    | Example                                                                                                                                      |
| -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| [monodraw-document](skills/monodraw-document/SKILL.md)   | “Turn this sketch into a Monodraw file. Keep the labels editable and include a binary copy.”                                                 |
| [monodraw-diagram](skills/monodraw-diagram/SKILL.md)     | “Diagram the deployment jobs in this repository as a Monodraw flowchart. Show manual gates, label failure paths and attach every connector.” |
| [monodraw-wireframe](skills/monodraw-wireframe/SKILL.md) | “Mock up a job browser in an 80 × 24 terminal. Keep the list, logs and controls separately editable in Monodraw.”                            |
| [monodraw-edit](skills/monodraw-edit/SKILL.md)           | “In pipeline.monojson change the visible Failure log label to Job report. Keep the shape names, positions and links, and save a new copy.”   |

## Examples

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

_Local grid preview of the pipeline plan. Native layout and attachment behaviour still need a Mac review._

| Source plan                                                                       | Editable document                               | Grid preview                          |
| --------------------------------------------------------------------------------- | ----------------------------------------------- | ------------------------------------- |
| [Branching flow with pinned labels](skills/monodraw-diagram/assets/pipeline.json) | [pipeline.monojson](examples/pipeline.monojson) | [pipeline.txt](examples/pipeline.txt) |
| [Terminal with two grouped panes](skills/monodraw-wireframe/assets/terminal.json) | [terminal.monojson](examples/terminal.monojson) | [terminal.txt](examples/terminal.txt) |
| [Decision and ellipse](skills/monodraw-diagram/assets/decision.json)              | [decision.monojson](examples/decision.monojson) | [decision.txt](examples/decision.txt) |
| [Order model with Crow’s Foot ends](skills/monodraw-diagram/assets/orders.json)   | [orders.monojson](examples/orders.monojson)     | [orders.txt](examples/orders.txt)     |

## Run the tool directly

After a project install of `monodraw-diagram`, try the included pipeline plan. In a repository checkout, use `SKILL=skills/monodraw-diagram` instead.

```sh
SKILL=.agents/skills/monodraw-diagram
MONO="$SKILL/scripts/mono.py"
PLAN="$SKILL/assets/pipeline.json"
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
# Either edition
open -a Monodraw release.monojson

# Direct edition
python3 "$MONO" render release.monojson

# Direct edition, from the repository root
python3 tools/examples.py --native
```

The native check renders all four examples in both formats, compares their output and looks for missing text. In the app, drag Test to check the two branches and captions. Open the terminal example and move the Jobs group. Use the app for PNG and SVG exports.

Grid previews estimate positioning. They simplify ellipse outlines, ER markers, routing and Unicode widths, and omit styling such as shadows, fills and FIGlet expansion. A structural pass verifies known object links. Only native review can establish actual appearance and interaction.

## Development and evidence

Edit shared Python code and guides in [monodraw-document](skills/monodraw-document). Run the sync command after changes and commit the updated copies so individual installs stay self-contained. The offline tests check for drift and verify the [skills.sh directory groups](skills.sh.json).

```sh
python3 tools/sync_skills.py --write
python3 -m unittest discover -s tests -v
python3 tools/examples.py          # verify checked-in examples
python3 tools/examples.py --write  # refresh them after intentional changes
```

To exercise the actual CLI in temporary projects, run the same integration test as GitHub Actions. It checks discovery, installs all four skills together, then installs and runs each one separately.

```sh
npx --yes --package=skills@1.13.1 -- python3 tools/test_skills_cli.py
```

The [research report](docs/Monodraw-research.md) lists all 42 public sample revisions, the observed fields, community resources and remaining verification steps. The Python unit tests run offline and exercise both containers, the installer, error paths and command-line workflows. The automated test suite uses a stand-in to test renderer arguments. Native acceptance is a separate step.

## Test the skills with OpenCode prompts

Run the sample prompts in [tests/prompts.json](tests/prompts.json) through OpenCode. Each case runs in a fresh workspace with the skills linked into `.agents/skills`, and writes the resulting `.monojson`, a PNG thumbnail (via macOS Quick Look), a plain-text preview when the Monodraw CLI is available, the raw transcript and a summary report under `build/prompt-tests/`.

```sh
python3 tools/prompt_tests.py --list
python3 tools/prompt_tests.py --only family-tree
python3 tools/prompt_tests.py --model provider/model --jobs 2
```

Each case names a skill, a prompt and the expected `.monojson` filename. Add cases to the same JSON file or pass another list with `--prompts`.

This independent project has no affiliation with Helftone.
