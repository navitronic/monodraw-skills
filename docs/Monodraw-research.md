# Monodraw documents in desktop agents

Research snapshot · 29 December 2026

**Use UTF-8 `.monojson` for the editable, version-controlled file.** Keep a small source plan beside generated documents if the agent will make more changes. Use `.monopic` when someone requests a binary copy. An agent on any OS can generate the object graph. A Mac with the Direct edition can render it.

## Release evidence

| Source | What it establishes |
| --- | --- |
| [Helftone changelog](https://updates.helftone.com/monodraw/monodraw-changelog-beta) | 1.7 introduced the plain-text format. 1.7.1 added appearance overrides and corrected a PNG text color issue. |
| [Homebrew cask](https://formulae.brew.sh/cask/monodraw) | The tracked Direct distribution is 1.7.1, build 118. The renderer lives at `Contents/Resources/monodraw` inside the app bundle. |
| [Australian Mac App Store](https://apps.apple.com/au/app/monodraw/id920404675?mt=12) | The listing shows 1.7. Store and Direct versions can differ. |
| [Helftone’s 1.7 announcement](https://blog.helftone.com/monodraw-v1.7/) | Older releases cannot open either format after a 1.7 save. Manual JSON merges can corrupt files. |
| [Product features](https://monodraw.helftone.com/) and [CLI announcement](https://blog.helftone.com/monodraw-v1.3-command-line-tool-update/) | Editable shapes, attachments, groups, ER notation, FIGlet, freehand drawing, tracing and PNG/SVG exports. Only Direct ships the CLI, which also offers JSON export. |

Distinguish application version, container version and internal model version. The writer targets model **5**. Read the installed application version from its Info.plist and check the document header separately. CLI JSON export and the editable JSON save format serve different purposes.

## Findings from public documents

The sample consists of **42 public JSON documents from 34 repositories**, comprising **9,036 records**. It came from GitHub code search for the extension, excluding two extra copies of a run-engine diagram. Some files are variants of a single design. The sample shows storage conventions. It cannot establish which features the app exposes or how each file was produced.

| Observation | Implication for an agent |
| --- | --- |
| All files used `header.v = 5`, a flat `object_list` and one canvas. | Generate a single visible canvas. Give separate views their own files when one board would become hard to navigate. An array alone is weak evidence of usable page navigation. |
| 785 rectangular frames, 10 ellipses, 77 groups and 1,038 text models. | Keep visible text separate from sidebar names. Use a panel as a boundary and a group for shared movement. |
| 308 lines, 328 segments, 636 ends. Of the ends, 316 referenced standard box positions, 291 fixed points, 22 custom box positions and 7 line-relative positions. | Model connectors as references. Use live side positions for connections, fixed positions for rules and deliberate waypoints. |
| 696 of 785 frames omitted `frame_corner`. 1,841 of 1,878 map records omitted `tixels`. | Accept omitted defaults on read. Supply explicit defaults on write for stricter readers. Keep map records even for empty drawings. |
| Sample 36 retained six unreferenced type 11 records. | Preserve unused points and report them. Reject an active anchor with no owner. |
| Three variants contained type 26 tables and 243 type 29 cells in total. | Preserve existing table records. Reliable rendering remains unconfirmed. Compose new tables from editable frames, rules and labels. |

### Format mechanics

The document root holds ordered canvas references. A canvas or group orders children via `subshape_refs`. Independent examples place frontmost objects first. Large frames can hide their contents if stacked in front. Keep enclosing panels last and check stacking in the app.

A rectangular shape contains a frame anchor and size, border and content maps, and usually a text model. Point and size fields are decimal pairs such as `"12,4"`. Both the anchor and an origin displacement can affect position. Set new positions once. Move an existing frame by adjusting its displacement without replacing its references.

A line owns segment ends. The ends identify positions, often on other shapes. A rectangle's outside ports are 12 for top, 15 for left, 16 for right and 19 for bottom. A caption can reference a midpoint owned by the line. Verify that the caption and connector follow the node by dragging in the app.

A binary wrapper starts with the nine bytes `FF 4D 4F 4E 4F 50 49 43 01` followed by gzip data. An [older sample from immediately before its removal](https://github.com/taoensso/carmine/commit/56ba85b54caeaf123c4147f8af25800236ca4d56) had this prefix and contained model 3. The model 5 writer follows two community reports and uses the same envelope with a v5 object list. The tool refuses older models.

### Independent references

- [archeoss/monodraw-mcp reference](https://github.com/archeoss/monodraw-mcp/blob/f87fb392e71817c66e428c3e7d3ce0125e94670e/docs/monojson-v5-reference.md) and [community JSON Schema](https://github.com/archeoss/monodraw-mcp/blob/f87fb392e71817c66e428c3e7d3ce0125e94670e/docs/monojson-v5.schema.json) document record types, enums, color packing, ER heads and incomplete features.
- [p404/monodraw-llm format notes](https://github.com/p404/monodraw-llm/blob/main/.claude/skills/monodraw-llm/references/format.md) cover containers, frame positions, stacking, pins and rendering comparisons.
- [Caryyon/mcp-monodraw](https://github.com/Caryyon/mcp-monodraw/blob/cd39dce956215790d6590c9564a91fc075d61468/src/utils/cli.ts) illustrates renderer arguments. [Helftone’s snippets](https://github.com/helftone/monodraw-snippets) document a separate editor workflow.
- The [Agent Skills specification](https://agentskills.io/specification), [OpenCode discovery](https://opencode.ai/docs/skills/), [Pi discovery](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) and [Pi packages](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md) informed packaging.

The reviewed vendor materials included no persistence schema. Community descriptions disagree about some defaults, ownership and stacking. The writer follows observed saves for static anchor ownership and supplies explicit optional defaults. Diamond anchors and ER head values rely on community research.

## Verification and limits

- Parsed all 42 samples, checked known links, encoded each as binary v5 and decoded again. All 42 recovered the same JSON values. This comparison ignores original whitespace, key order and binary bytes.
- Generated four original examples. Checked their graphs and validated each against the community Draft 2020-12 schema. A strict schema applied indiscriminately to editor saves would reject sparse records.
- Independent agents exercised the skills on a branching checkout flow, a 64 × 16 podcast player and a targeted edit. The edit changed exactly one text record.
- On 30 December 2026, [Vercel’s skills CLI](https://github.com/vercel-labs/skills) 1.13.1 installed the collection in a clean project. OpenCode 1.19.6 and Pi 1.12.0 both discovered all four skills. The installation tests also run each skill's Python tool in isolation.
- Linux testing cannot establish successful opening, glyph layout or dragging in the Mac app. Use the Mac acceptance check below.

### Mac acceptance check

1. Run `python3 tools/examples.py --native` with Monodraw Direct. This renders each example in both containers, compares outputs and checks expected text. Inspect for clipping, crossed lines and stray characters.
2. Open the pipeline and move Test. Inspect both branches and their captions. Save and reopen a copy, then run the structural check.
3. Move a pane in the terminal wireframe. Check its text moves with it. Review the decision diamond, ellipse and order-model cardinalities.
4. For the App Store edition open each file manually. Check a PNG or SVG export for color. Record distribution, version and build before reporting compatibility.

## Sample index

These links identify the public revisions used for analysis. Sample contents remain with their authors. The repository ships original examples only.

| # | Source | Document | Records |
| --- | --- | --- | ---: |
| 1 | [triggerdotdev/trigger.dev](https://github.com/triggerdotdev/trigger.dev/blob/33ff850594f22d5bb0303c45cc9a5be500c6e039/internal-packages/run-engine/runengine-diagram.monojson) | runengine-diagram.monojson | 544 |
| 2 | [duncaneddy/brahe](https://github.com/duncaneddy/brahe/blob/313b8ae29f23314a8686d4d5d89a76c6afa53ec1/docs/assets/module_diagram.monojson) | module_diagram.monojson | 342 |
| 3 | [brandur/sorg](https://github.com/brandur/sorg/blob/083bad0d8b07c92d698a046196c85f155cb9b147/content/raws/second-wave-api-first/api-second-wave.monojson) | api-second-wave.monojson | 310 |
| 4 | [DataBiosphere/azul](https://github.com/DataBiosphere/azul/blob/ba3ff07778c24d7657eac07b7b22d1ae96758c0d/docs/claudehook.monojson) | claudehook.monojson | 621 |
| 5 | [dagraham/tklr-dgraham](https://github.com/dagraham/tklr-dgraham/blob/57373fdeae5a6f53912bc8bd98d2389b137683f9/screenshots/GTD.monojson) | GTD.monojson | 295 |
| 6 | [skmtc/skmtc](https://github.com/skmtc/skmtc/blob/5633d2d567d313b796cf0c442dc501bc168553e5/apps/docs/content/docs/tui.monojson) | tui.monojson | 103 |
| 7 | [Synphonyte/mesh-graph](https://github.com/Synphonyte/mesh-graph/blob/c031ade789b8658b9778b2281100b52f868b58bd/docs/can_collapse.monojson) | can_collapse.monojson | 259 |
| 8 | [scionassociation/scion-cppki_I-D](https://github.com/scionassociation/scion-cppki_I-D/blob/065b5ae3dd0dfede8353747f70241d4fed1af367/images/figure1.monojson) | figure1.monojson | 185 |
| 9 | [scionassociation/scion-cppki_I-D](https://github.com/scionassociation/scion-cppki_I-D/blob/065b5ae3dd0dfede8353747f70241d4fed1af367/images/figure2.monojson) | figure2.monojson | 298 |
| 10 | [j-greig/wibandwob-dos-tvision](https://github.com/j-greig/wibandwob-dos-tvision/blob/7068bae856e228597d43a1ca87586f3bdb35c30b/app/monodraw-demo-simple-primers.monojson) | monodraw-demo-simple-primers.monojson | 22 |
| 11 | [lifeisperfecto/erez](https://github.com/lifeisperfecto/erez/blob/f4d6b6a86b28dee3290f0e56cb8fd924684189fd/draw/lab.monojson) | lab.monojson | 131 |
| 12 | [hugoledoux/tintin](https://github.com/hugoledoux/tintin/blob/b269120b113dd1a6cf9d4e3f1f551a8608d2ac58/misc_tools/pipeline.monojson) | pipeline.monojson | 158 |
| 13 | [hohn/codeql-lab](https://github.com/hohn/codeql-lab/blob/07c9d15a769aefc4cb2ac5779de49c408ae04dcb/codeql-modeling.monojson) | codeql-modeling.monojson | 202 |
| 14 | [Celeths/Cawnsole-HTPC](https://github.com/Celeths/Cawnsole-HTPC/blob/a8b5aac612d96942915d588ecfdc557a786f7c31/Cawnonical%20Mono-Glyph%20Icon%20Suite/readme.monojson) | readme.monojson | 63 |
| 15 | [rootcell-ai/rootcell](https://github.com/rootcell-ai/rootcell/blob/64cdf77be90c126015778f3f3a32af25a68a6138/docs/diagrams/top_level.monojson) | top_level.monojson | 117 |
| 16 | [jamesmunns/calc-riff](https://github.com/jamesmunns/calc-riff/blob/4faa339ed92572a7a8a9583f7ba06d34b90195de/docs/picocalc.monojson) | picocalc.monojson | 410 |
| 17 | [wyattanderson/kpasskey](https://github.com/wyattanderson/kpasskey/blob/4ea39f1455165f18ce150a30fc9a41a89f4b9ae0/ui/main%20layout.monojson) | main layout.monojson | 189 |
| 18 | [yankeeinlondon/rusty-biscuit](https://github.com/yankeeinlondon/rusty-biscuit/blob/a60857738fdf0a96bbac70e674767c17c6e369f1/queue/assets/history.monojson) | history.monojson | 56 |
| 19 | [lewis-wow/virtual-webauthn-authenticator](https://github.com/lewis-wow/virtual-webauthn-authenticator/blob/4671a46e780b7cc54ab38d6861092a7e72a8c4e1/.architecture/src/architecture.monojson) | architecture.monojson | 235 |
| 20 | [j-greig/wibandwob-dos-tvision](https://github.com/j-greig/wibandwob-dos-tvision/blob/7068bae856e228597d43a1ca87586f3bdb35c30b/app/monodraw-complex-castle-with-characters.monojson) | monodraw-complex-castle-with-characters.monojson | 522 |
| 21 | [yankeeinlondon/rusty-biscuit](https://github.com/yankeeinlondon/rusty-biscuit/blob/a60857738fdf0a96bbac70e674767c17c6e369f1/queue/assets/main-window.monojson) | main-window.monojson | 164 |
| 22 | [pygumby/dead-parrot](https://github.com/pygumby/dead-parrot/blob/a033abebef3c57719056ea3385cb69e730275d1d/assets/architecture.monojson) | architecture.monojson | 178 |
| 23 | [yankeeinlondon/rusty-biscuit](https://github.com/yankeeinlondon/rusty-biscuit/blob/a60857738fdf0a96bbac70e674767c17c6e369f1/queue/assets/Insert%20Modal.monojson) | Insert Modal.monojson | 65 |
| 24 | [punkish/askzai](https://github.com/punkish/askzai/blob/ab958deeabab1115e7905dd347e83bb855f5a3f8/assets/columns.monojson) | columns.monojson | 133 |
| 25 | [SweetDate-Calendar/sd_docs](https://github.com/SweetDate-Calendar/sd_docs/blob/72827f6daee9885cd8798e91fc4020c03aaba1c1/resources/onboarding.monojson) | onboarding.monojson | 250 |
| 26 | [punkish/askzai](https://github.com/punkish/askzai/blob/ab958deeabab1115e7905dd347e83bb855f5a3f8/assets/semantic-cache.monojson) | semantic-cache.monojson | 146 |
| 27 | [punkish/askzai](https://github.com/punkish/askzai/blob/ab958deeabab1115e7905dd347e83bb855f5a3f8/assets/how-this-works.monojson) | how-this-works.monojson | 187 |
| 28 | [eveld/glitch](https://github.com/eveld/glitch/blob/9627f685a238474d2f462aae6104eb9c1c42c104/docs/glitch.monojson) | glitch.monojson | 194 |
| 29 | [mevanlc/aics](https://github.com/mevanlc/aics/blob/7c0f72f28d32c9ad3eef1bd664f1bcaf182aeebe/devdocs/mockups/filter_help.monojson) | filter_help.monojson | 50 |
| 30 | [jwdeane/sippy-delete-queue](https://github.com/jwdeane/sippy-delete-queue/blob/1838dde8b3acd5c1679dfb95f5b4d6abb237209f/sippy-delete-queue.monojson) | sippy-delete-queue.monojson | 117 |
| 31 | [Niv20/Data-Science](https://github.com/Niv20/Data-Science/blob/f1aba1cb8fded66fdec2fe2af9302a38603e5f23/homework/ex-1/diagram.monojson) | diagram.monojson | 194 |
| 32 | [mevanlc/agyline](https://github.com/mevanlc/agyline/blob/422278a001630d20f52cec9ea69e8ab307ea9cda/devdocs/wireframes/agyline-3part.monojson) | agyline-3part.monojson | 336 |
| 33 | [sagarp96/PdfLens](https://github.com/sagarp96/PdfLens/blob/abed0c1c83a1e93128f8e7a0091cb596cf1c8843/public/PdfLense_Diagram.monojson) | PdfLense_Diagram.monojson | 208 |
| 34 | [umbs/Notes](https://github.com/umbs/Notes/blob/7ad1978a011adba4677269b746babd27c4e0cc88/ASCII/TF%20to%20Apps.monojson) | TF to Apps.monojson | 60 |
| 35 | [mevanlc/agyline](https://github.com/mevanlc/agyline/blob/422278a001630d20f52cec9ea69e8ab307ea9cda/devdocs/wireframes/agyline-3part-alt.monojson) | agyline-3part-alt.monojson | 333 |
| 36 | [mevanlc/agyline](https://github.com/mevanlc/agyline/blob/422278a001630d20f52cec9ea69e8ab307ea9cda/devdocs/wireframes/agyline-3part-alt-alt.monojson) | agyline-3part-alt-alt.monojson | 336 |
| 37 | [conectado/Blog](https://github.com/conectado/Blog/blob/5f47f556aa67fd060c27d3b4c79ea125f9e55a10/content/concurrency-patterns/future-scheduling-model.monojson) | future-scheduling-model.monojson | 190 |
| 38 | [Deseteral/resistere](https://github.com/Deseteral/resistere/blob/f484b1d7d357533a81d4a297981aabdf2fc71739/resources/controller_flow_sequence_diagram.monojson) | controller_flow_sequence_diagram.monojson | 303 |
| 39 | [kek/generic-device](https://github.com/kek/generic-device/blob/3c0e08262830330b9b5a4e779a511c2dcf0a58e6/Generic%20device.monojson) | Generic device.monojson | 257 |
| 40 | [tuliopc23/HackerFolio-Tulio](https://github.com/tuliopc23/HackerFolio-Tulio/blob/5e04b63cb6e400de3e4a907353867d7834546632/TulioCUnha%20Ascii.monojson) | TulioCUnha Ascii.monojson | 22 |
| 41 | [fsteenkamp/workshops](https://github.com/fsteenkamp/workshops/blob/e8426a709a97ec165786ee0b8001f12e0f4cb5e5/python_1/diagrams.monojson) | diagrams.monojson | 177 |
| 42 | [sprited-ai/fenn](https://github.com/sprited-ai/fenn/blob/0b7c1c672fa16eb57a161b42fa21284f7f09505c/docs/designs/fenn-ascii.monojson) | fenn-ascii.monojson | 74 |
