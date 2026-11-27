## 2.27.0-alpha.1 - GPLv3 community edition

- Removed paid feature gates and online/offline activation dependencies.
- All implemented editing and native printer exports are available without activation.
- Added GPLv3, contribution guidance and clean source-release preparation.
- Legacy projects and personal libraries remain compatible; generic source catalog has unknown TD.
- 100 automated tests and packaged startup smoke test pass. Clean-account upgrade and physical printing remain unverified.
## 2.26.0-alpha.12 — Shape button packaging fix (local test)

- Fix the installed Shape / image framing button: the dynamic import left its dialog module out of alpha.11. Use a regular import that the packager can discover.
- Add packaged-executable verification that invokes the actual button and checks that the framing window opens.
- Report framing errors visibly and validate settings before creating a modal dialog.
- Local unsigned build only; no GitHub publication authorized.

## 2.26.0-alpha.11 — Shaped reliefs (local test)

- Add circle, oval, and rounded-rectangle footprints, framing controls, curved borders, transparent PNG exteriors, and watertight STL/3MF geometry.
- Preserve source images, save shape settings, and support Undo/Redo. Reframing confirms reset of edited color assignments.
- Add scrollable main controls and a shape Help topic. Oval border width is measured along the principal axes using an inset oval.
- 104 automated tests and GUI/project/packaged smoke checks passed. Physical print testing remains pending. Local unsigned installer; no GitHub release authorized.
- Retain alpha.10 color detection and outlines. Transmission-distance development is paused at the user's request while they obtain more filament brands for testing.

## 2.26.0-alpha.10 — Color detection and outlines

- User tested and accepted for the main local build on 2026-10-21.
- Preserve vivid accents and Balanced shading palette choices; vivid accents is the new-image default.
- Adjustable dark-outline preservation uses existing stages; default 0.5 for new images.
- Save and restore palette style and outline strength, with older projects retaining their prior rendering until edited or redetected.
- 99 automated tests, GUI checks, and watertight six-material 3MF checks passed. Local unsigned installer only; no GitHub publication authorized.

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

## 2.17.0-alpha.2 — App wording and compact relief guidance

- Removed external product names from app text, help and exported instructions.
- Explained the repeated base-color requirement when nesting is unavailable, and clarified that compact changes apply to the separate parts export.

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

# Release history

## 2.14.0-alpha.1 — 2026-09-11

- Added grayscale bands, custom endpoint color scales, two-height B/W and exactly-two-print-layer B/W modes.
- Added brightness contrast/inversion and B/W threshold controls.
- Shared brightness mapping across flat/3D previews and STL/3MF/PNG exports.
- Persisted modes and controls in projects and Undo/Redo, with legacy projects defaulting to detected colors.
- Exactly-two-layer mode overrides base/depth/counts, disallows borders and reports images with no second-layer region.
- Added mapping, inversion, two-layer native export and packaged project round-trip checks.

## 2.13.0-alpha.2 — 2026-09-11

- Fixed clipped tutorial controls by reserving footer rows and allowing only instructions to expand/shrink.
- Added minimum sizes based on control requirements and equal-width Back/Close/Next buttons.
- Added packaged regression checks for every tutorial step at compact/default sizes in both themes.

## 2.13.0-alpha.1 — 2026-09-11

- Added Help > First Print Tutorial with eight scrollable steps, Back/Next and action buttons.
- Covered image setup, dimensions, colors, profiles, preview/border, .relief save, native CFS 3MF export and slicer checks.
- Added remembered Don't show at startup option; direct project-file launches skip startup display.
- Navigation does not modify work or assume successful saving/export. Loading a replacement image from the tutorial asks before replacing existing work.
- Added preference preservation tests and packaged walkthrough/action-routing checks.

## 2.12.0-alpha.1 — 2026-09-11

- Added software-rendered 3D grayscale and color relief orbit previews.
- Added drag rotation, right-drag pan, wheel zoom, four preset views and Fit.
- Added Refresh and clearly labeled display-only height exaggeration.
- Reduced preview mesh detail independently of export detail; includes backing and color borders.
- Added geometry/rendering tests and packaged UI coverage. No new print validation required for view-only geometry changes; user interaction review remains pending.

## 2.11.0-alpha.1 — 2026-09-11

- Bundled versioned Creality CFS printer/PLA profiles with their inherited dependencies, license and source notice.
- Added 20-change Undo/Redo for settings, palettes, filament order and borders.
- Added zoom, Fit, scrollbars and drag panning to both previews.
- Added undoable Reload original image using the embedded source.
- Updated Help and packaging for offline profile availability.
- Automated and packaged verification recorded in GitHub issues #16–19. Physical printing and clean-machine installer validation remain open.

## 2.10.0-alpha.1 — 2026-09-10

- Added Help > Feature guide, with seven selectable topics and scrollable explanations.
- Added View > Dark mode and the same toggle in File > Settings.
- Remembered appearance across launches without overwriting printer preferences.
- Preserved filament swatch and image colors when switching appearance.
- Marked the app, help and installer as alpha; central app version lives in version.py.
- Added a development feature tracker and updated the installer workflow.

## 2.9

- Added a per-user Windows 11 installer, shortcuts and uninstall support.
- Added .relief file registration on install and repair through File > Settings.
- Opened saved projects passed from Windows Explorer.

## 2.8

- Saved complete .relief projects with embedded source images.
- Added individual color layer counts.

Earlier feature and validation notes remain in README.md.
