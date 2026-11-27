## 2.27.0-alpha.1 - GPLv3 community edition

- Removed paid feature gates and online/offline activation dependencies.
- All implemented editing and native printer exports are available without activation.
- Added GPLv3, contribution guidance and clean source-release preparation.
- Legacy projects and personal libraries remain compatible; generic source catalog has unknown TD.
- 100 automated tests and packaged startup smoke test pass. Clean-account upgrade and physical printing remain unverified.
## 2.25.2-alpha.1 — Zoom while picking image colors

- Add color from image now has +, minus, Fit, wheel zoom, drag panning and scrollbars in a resizable window. Selection controls stay alongside the image.
- Preview retains the original image detail instead of a small thumbnail. Click coordinates account for zoom and pan; dragging does not select a new color. Selection overlays preserve the current zoom.

## 2.25.1-alpha.1 — Library names in swap guides

- Every swap-guide stage now includes its selected library filament brand, line, color name and TD alongside the editable stage label and hex. This applies to manual TXT guides and native 3MF embedded guides, including painted stages and borders.
- Custom swatches are explicitly labeled Custom color. Re-export existing projects to update their guide; already-exported files are unchanged.

## 2.25.0-alpha.1 — Filament library scrolling and copies

- Mouse wheel over the filament list scrolls the list without moving the surrounding form. Wheel over the form scrolls its page, including when opened as a modal assignment picker. Use and Close remain fixed at the bottom.
- Duplicate filament saves a new starred personal record from the displayed values, with a unique identity and copy name. Edit and save the copy without changing the original catalog or personal entry.
- Product / range is now labeled Filament line, with Hyper PLA and PLA Matte examples. It identifies the manufacturer's product family, separate from material and color name.

## 2.24.0-alpha.1 — Advanced tutorial, new relief, HEIC and preview detail

- Help > Advanced Relief Tutorial: eight guided steps covering library assignments, painting, layer counts, connected regions, borders and export inspection. Back/Next navigate without changing work.
- File > New relief, Ctrl+N and a main-window button reset the project and offer Save/Discard/Cancel. Canceled or failed saves leave work intact. Personal library and preferences are retained.
- Open .heic/.heif/.hif photos directly using the bundled decoder. Uses the primary still frame, applies orientation and converts to 8-bit RGB; HDR/motion/depth data are not retained. No Windows HEIF extension is required.
- Known-filament descriptions omit the placeholder product text while preserving record metadata.
- 3D preview offers Fast (100), Detailed (200, default) and Fine (400) samples along the longest axis, bounded by export detail spacing. Fast geometry is shown during drag; selected detail returns on release. Preview quality never changes export settings. Refresh after artwork edits.

## 2.23.0-alpha.1 — More filament colors and visible names

- Added 42 MarsWork PLA Basic/Matte website swatches and 15 Creality measured-swatch entries; catalog total 1,017. Source URLs are stored per entry. Existing supplied profiles and personal overrides remain intact.
- New entries have unknown TD rather than assumed values. Leave TD blank when unavailable; unknown values persist in projects and export records. Preferred-TD tie breaking favors known TD at equal color distance.
- Assignment buttons show the known color name and TD status. Picker, paint and border descriptions also show product/range. Swatch text uses contrasting text for readability.
- Sources: https://www.marswork3d.com/products/pla-basic , https://www.marswork3d.com/products/pla-matte , https://filamentcolors.xyz/library/manufacturer/177/ . Manufacturer website swatches are not calibrated printed colors. Measured Creality swatches are independent measurements, not manufacturer guarantees.

## 2.22.0-alpha.1 — Personal filament favorites and suggestions

- Open the library from File or the main-window button, without opening an image.
- Save to personal library adds a persistent star. Starred records sort first; Remove star retains the record but removes it from personal suggestions. Previous manually created records count as personal unless explicitly unstarred.
- Assignment, paint and border pickers show closest personal suggestions with their TD. Optional preferred TD breaks equal-color-distance ties; it is not a printed-color prediction.
- Painting can opt into automatic matching from starred personal records. No favorites falls back to assigned colors with an explanation.

## 2.21.0-alpha.1 — Known filament library and hex editing

- Integrated the known-filament library and supplied 960-record catalog into the main app. Add/edit brand, product, material, color name, hex, TD in mm and source notes.
- Painting, row assignment and border pickers provide known-filament selection and direct six-digit hex entry with a live swatch.
- Projects save independent copies of filament records. Custom hex choices clear known-filament/TD identity; changing the library does not alter saved assignments.
- Native CFS slot reuse, combining, connected selection and compact export distinguish known filament identities, including differing TD values at the same hex color.
- TD is stored, not used for optical prediction in this step. Library names/materials do not automatically select temperature profiles; verify those in the slicer.

## 2.20.0-alpha.1 — Raise connected color areas

- Raise connected color area opens a zoomable assigned-color view. Click a line or region to highlight its connected pixels, including diagonal neighbors.
- Set layers above the current highest artwork stage. The selected area gets its own height stage with the same filament slot; other artwork stage heights are retained.
- A separate raised border retains its clearance above the new artwork height. This first version raises above the current artwork, not by an arbitrary offset within other filament bands.
- Frozen area selections and counts persist in projects and Undo/Redo. Available in detected-color mode, within the existing 16-artwork-stage limit.

## 2.19.0-alpha.1 — Combine matching height stages

- Painting can join an existing matching stage without adding another row. Already-compatible areas combine automatically.
- If heights differ, Yes moves the selected area to the matching stage; No adds a separate height stage sharing the filament slot.
- Assigning an existing color to a detected-color artwork row offers to combine rows. Surviving stage peak heights are retained using individual layer counts.
- Matching borders offer Yes to use an artwork-stage height or No to retain a separate raised border. The above-artwork height setting is ignored while combined.
- Combined source regions and border choices are saved in projects and Undo/Redo. Native export omits tool changes above the remaining mesh.

## 2.18.0-alpha.2 — Closest assigned filament

- Painting automatically matches a sampled source color to the nearest already assigned filament by RGB distance.
- Manual assignment turns automatic matching off; the checkbox turns it back on.
- Existing-color pickers list closest matches first and provide Use closest match. Border matching uses the current border color as its reference.
- Matches copy exact assigned colors, retaining shared native CFS slots. This compares digital swatches, not predicted printed colors or transmission distance.

## 2.18.0-alpha.1 — Reuse print colors

- Painting Assign filament, row Assign and Border color now offer existing print colors with named swatches, plus a custom-color option.
- Native CFS export reuses a project filament slot for identical colors, including returning paint stages and borders. Separate stage heights are retained; adjacent same-color stages need no tool change.
- Picking another source area retains a manually assigned paint filament.
- Preview reports unique filament slots separately from height stages. Reused painting/border colors do not trigger a new-color warning.
- Automated export checks cover return-to-earlier-slot changes, case-insensitive colors and adjacent stages. Physical slicer/print validation remains pending.

## 2.17.0-alpha.1 — Detail and experimental compact relief

- Main-app color-band surface detail preserves filament stage limits and the original swap schedule. New images use 0.25 mm detail spacing.
- Built-in compact relief: suggest compatible repeated base-color runs, manually select them, compare height, inspect 3D and export aligned per-filament STL parts.
- Multipart exports require manual slicer material assignment and support multiple colors per layer. No native compact 3MF or calibrated blend preservation yet.
- Local implementation only; no uploads. TD development remains separate.

## 2.15.0-alpha.3 — Single-step artwork arrows

- Artwork stage arrows change the count once per press. Disabled automatic mouse-button repeating, including when the over-eight warning opens.

## 2.15.0-alpha.2 — Stage warning and preview pan

- Yes/No warning when an addition exceeds eight stages, including the border. No cancels the addition; Yes allows it (up to 16 artwork stages plus border).
- Preview dragging now works at Fit and smaller zoom levels; Fit recenters the artwork.

## 2.15.0-alpha.1 — Pick color regions

- Add color from image: sample a source color, set tolerance, preview all matching or connected pixels, and assign a new filament stage.
- Selections follow layer reordering, saved projects, Undo/Redo and all color exports.
- Eight artwork stages maximum; re-detection, count/mode changes and reload clear selections.

## 2.14.0-alpha.2 — App artwork

- User-provided cosmic relief artwork for the app, installer, shortcuts and associated project icon.
- About window displays the artwork alongside the existing credits and version.

# Relief Studio development tracker

2.14.0-alpha.1: [#26](https://github.com/radfordwill/relief-studio/issues/26) adds
grayscale/custom color scales and B/W two-height/exactly-two-layer modes.
Physical-print validation remains pending.

2.13.0-alpha.2 fixes tutorial footer visibility: [#25](https://github.com/radfordwill/relief-studio/issues/25).
Regression coverage checks all steps at compact/default sizes in light and dark modes.

Latest release: 2.13.0-alpha.1. [#23](https://github.com/radfordwill/relief-studio/issues/23)
adds the First Print Tutorial: eight steps, action buttons, Back/Next and remembered
startup display. 33 automated tests and packaged walkthrough checks pass;
first-time-user readability review remains pending.

Current release: 2.12.0-alpha.1. [#21](https://github.com/radfordwill/relief-studio/issues/21)
adds 3D relief orbit previews with pan, zoom, presets, refresh and display-only
height exaggeration. Automated rendering and packaged UI checks cover both source
modes; user interaction/performance review remains pending.

Use one row per feature or bug. Status flow: Idea → Planned → In progress → Testing → Released.
Released means included in a build; record user/print validation separately.

| ID | Feature | Status | Version | Validation / next step |
|---|---|---|---|---|
| RS-001 | Grayscale relief, solid backing, STL/3MF/PNG | Released | Existing | User confirmed successful prints |
| RS-002 | Color detection, assignments and native Creality CFS export | Released | Existing | User confirmed multicolor print; broader printer testing pending |
| RS-003 | Border color, width and height | Released | Existing | User confirmed white-border print |
| RS-004 | Save/open embedded-image .relief projects | Released | 2.8 | Automated and packaged smoke tests |
| RS-005 | Individual color layer counts | Released | 2.8 | Automated tests; physical custom-count print pending |
| RS-006 | Installer and Windows project association | Released | 2.9 | Installer compiled; clean-machine install/uninstall test pending |
| RS-007 | In-app feature guide | Released | 2.10.0-alpha.1 | Packaged GUI smoke test; user readability review pending |
| RS-008 | Persistent light/dark appearance | Released | 2.10.0-alpha.1 | Both modes exercised in packaged GUI; user visual review pending |
| RS-009 | Alpha version labeling | Released | 2.10.0-alpha.1 | Main title, About, help and installer version |
| RS-010 | Clean-machine installation and association validation | Planned | Unscheduled | Install, double-click path with spaces, repair, upgrade and uninstall |
| RS-011 | Filament transparency / transmission calibration | Idea | Unscheduled | Define calibration workflow before implementation |
| RS-012 | Optical printed-color simulation | Idea | Unscheduled | Needs calibrated filament data |
| RS-013 | Native Bambu AMS export | Idea | Unscheduled | Needs supported printer/profile scope and validation |

For each new bug record: app version, Windows/slicer version, steps, expected
result, actual result, and a sample .relief project or screenshot when useful.
Assign a priority and target release before starting work. Update this tracker
and CHANGELOG.md with each release. Ideas are suggestions, not commitments.

When moving to GitHub, turn IDs into Issues and use a Project board with the
same statuses. Keep release milestones and a separate validation checklist.


## 2.11.0-alpha.1 additions

| GitHub issue | Feature | Status |
|---|---|---|
| [#16](https://github.com/radfordwill/relief-studio/issues/16) | Bundled Creality CFS profiles | Released; automated/packaged checks passed; user validation pending |
| [#17](https://github.com/radfordwill/relief-studio/issues/17) | 20-change Undo/Redo | Released; automated/packaged checks passed; user validation pending |
| [#18](https://github.com/radfordwill/relief-studio/issues/18) | Zoomable previews | Released; automated/packaged checks passed; user validation pending |
| [#19](https://github.com/radfordwill/relief-studio/issues/19) | Reload original source | Released; automated/packaged checks passed; user validation pending |
