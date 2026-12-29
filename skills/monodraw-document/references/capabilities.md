# Monodraw release and capability guide

Use this guide with `python3 "$MONO" doctor`. It reports standard macOS app locations and the renderer. An explicit `MONODRAW_CLI` environment variable selects the executable. Paths containing spaces are supported. Only use an executable the user trusts.

## Release baseline

- [Direct distribution tracked by Homebrew](https://formulae.brew.sh/cask/monodraw) lists **1.7.1, build 118**. The [vendor changelog](https://updates.helftone.com/monodraw/monodraw-changelog-beta) describes 1.7.1. Its app bundle contains `Contents/Resources/monodraw`. [Helftone](https://monodraw.helftone.com/) lists macOS 11 or later.
- [Mac App Store, Australia](https://apps.apple.com/au/app/monodraw/id920404675?mt=12) lists **1.7**. This edition omits the CLI. Use the app to review and export.
- [The 1.7 format announcement](https://blog.helftone.com/monodraw-v1.7/) introduces plain JSON alongside binary saves and warns that previous releases cannot open new files. Preserve originals. On a newer release check a fresh small save for `header.v` and verify an actual render before promising compatibility. Stop editing a different model version.
- If the app is absent, use structural checks and the approximate preview. Report native compatibility as unverified. A CLI path alone does not establish a successful render.

## Choose the right feature

| Request | Available in the editor or observed in v5 | This toolkit |
| --- | --- | --- |
| Diagram, mind map or wireframe | Character grid, boxes, text, line attachments and groups | Native frames, labels, panels, ellipses, diamonds and one-level groups |
| Text | Alignment, padding, movement, sweep and FIGlet with bundled or custom fonts | Horizontal text, explicit breaks, alignment and three FIGlet IDs. Use the editor for other fonts, padding or vertical text. |
| Connections | Orthogonal and staircase routing, dashes, attachment points and line heads | Side anchors, bends, free points, pinned labels and common heads. Use the editor for custom ports and branches attached directly to a line. |
| Entity relationships | Three Crow's Foot variants | All three notation codes with explicit cardinalities. Check glyphs in the native rendering. |
| Emphasis | Color, border characters, shadows, backgrounds, hiding and locking | Basic borders, colors, fixed shadow, character fill, locked or hidden flags |
| Freehand art | Pencil, eraser, bucket, picker and image tracing | Preserve existing records. Use the app for drawing and tracing. |
| Reusable content | User snippets, multi-selection and groups | Generate named shapes and groups. For an actual snippet use the app's snippet workflow. |
| Tables | Internal records exist but reliable table rendering is unconfirmed | Compose frames, labels and rules. Do not promise a native spreadsheet or table control. |
| Delivery | Editable documents, text, PNG and SVG. Direct edition also exports CLI JSON. | Build and convert v5 files. Render text or export CLI JSON via Direct. Use the app for PNG/SVG. |

For a real export, `render FILE` requests Unicode and trimmed lines. `render FILE --mode default` uses the CLI's default alphabet. `render FILE --mode json` returns its export data, which has a separate purpose from an editable document. Confirm that the result contains meaningful content. To view locally on macOS use `open -a Monodraw "/absolute/path/to/file.monojson"` when a GUI review is appropriate.

See [Helftone's CLI notes](https://blog.helftone.com/monodraw-v1.3-command-line-tool-update/) for setup and [the snippet repository](https://github.com/helftone/monodraw-snippets) for editor-managed snippets. These are independent tools with no affiliation to Helftone.
