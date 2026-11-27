# Feature status

## 2.27.0-alpha.1 — GPLv3 community edition

Published November 27, 2026. Application source is available in [app/](app/README.md) under GPL-3.0-only.

- Removed paid feature checks and online/offline activation from startup, editing and exports.
- Included sculpted relief, stage editing, painting, connected areas, native CFS/Flash Studio exports and the existing experimental compact workflow without activation.
- Preserved project/personal-library formats and upgrade identifiers; old activation files are ignored.
- Public source includes generic swatches with unknown TD. Imported catalogs, credentials, owner tools and private history are excluded.
- 100 automated tests and packaged startup verification passed; installer compiled successfully.
- The Windows installer is unsigned. Clean-account installation/upgrade and physical-print validation remain pending.

[Release and downloads](https://github.com/radfordwill/relief-studio/releases/tag/v2.27.0-alpha.1). Historical notes below describe earlier versions and their publication status at the time.

Implemented means available in the community source and current build. Physical-print and clean-machine validation are tracked separately.

| Feature | Status | Evidence / limits |
|---|---|---|
| Image import, grayscale heightmap, contrast and inversion | Implemented | Successful user test prints |
| Width, height, relief depth and solid backing | Implemented | Single-mesh STL/3MF export |
| Automatic color detection and editable filament stages | Implemented | User-confirmed multicolor prints; individual printer configurations still need testing |
| Pick and recolor connected or matching image regions | Implemented | Selections retained in projects and exports |
| Border color, width and height | Implemented | User-confirmed white-border print |
| Individual stage layer counts and color-count warnings | Implemented | Broader custom-count print validation pending |
| Grayscale/custom color scales and two-height/two-layer modes | Implemented | Broader physical validation pending |
| Native Creality CFS 3MF and bundled printer profiles | Implemented | Automatic filament assignments; broader profile testing pending |
| Save/open .relief projects, Undo/Redo, original image reload | Implemented | Automated and packaged app checks |
| Preview zoom, pan and 3D orbit | Implemented | Packaged app checks; usability feedback remains useful |
| Help, first-print tutorial, themes and About | Implemented | Packaged app checks |
| Windows installer and .relief association | Implemented | Clean-machine install/upgrade/uninstall validation pending |
| Fine 0.25 mm default detail and surface detail inside color bands | Implemented, 2.17 | Mesh checks passed; comparison prints pending |
| Compact relief | Experimental, 2.17 | Requires compatible repeats of the first filament color; separate aligned STL parts export, manual slicer material assignment |
| Personal filament library | Implemented | Community catalog has five illustrative swatches with unknown TD; import measured personal data |
| Transmission-distance preview | Experimental local TD development | Uncalibrated approximation; no print-color guarantee |

STL itself does not store filament assignments. The regular native CFS 3MF export carries them. The experimental compact workflow exports aligned material parts with a color manifest instead.

## 2.18.0-alpha.1 — Existing print colors

Painting, row assignments and borders can select a named existing print color. Native CFS 3MF shares identical-color filament slots while retaining separate height stages. Adjacent matching stages need no tool change. Assignments copy colors; later edits are independent. 49 automated tests and packaged picker checks passed; physical slicer/print validation pending.

## 2.18.0-alpha.2 — Closest assigned colors

Painting now automatically picks the nearest assigned filament by RGB distance. Manual choices disable automatic matching until re-enabled. Border and assignment pickers rank matches and offer Use closest match. Matching uses digital swatches, not optical print predictions. 50 automated tests and packaged app checks passed.

## 2.19.0-alpha.1 — Combine matching stages

Matching paint colors can combine into existing height stages. Height changes require Yes/No confirmation; No retains a separate stage sharing the filament slot. Existing artwork rows can combine, and borders can use an artwork-stage height. Projects retain the choices. 54 automated tests and packaged checks passed; physical slicer/print validation remains pending.

## 2.20.0-alpha.1 — Connected-area heights

Added Raise connected color area in detected-color mode. Click the assigned-color preview to highlight a connected line or region, including diagonal neighbors. Zoom and pan help with thin lines. Set layers above the current highest artwork stage; the selected area becomes an independent top stage using the existing filament slot. Other artwork stage heights remain unchanged. A separate raised border follows the new artwork height. This first version does not support arbitrary local offsets within intervening filament bands. Frozen masks and counts persist in .relief projects and Undo/Redo; the 16-stage limit remains.

Validation: 57 automated tests passed, including disconnected same-color regions, diagonal connectivity, mask restoration and watertight raised geometry. Packaged checks exercised click selection, three added layers, save/open and Undo/Redo. Physical print validation pending. App files remain local.

## 2.21.0-alpha.1 — Known filament library

Integrated the known-filament library and supplied 960-profile catalog into the main app. Add/edit brand, product, material, color name, hex, TD in millimeters and source notes. Assignment, painting and border pickers provide library selection plus direct six-digit hex editing with a live swatch. Project assignments are independent copies. Custom hex clears known-filament identity. Same-hex filaments with different identity or TD remain separate in native CFS slots, combining, connected selection and compact parts. Native exports include a filament-record manifest.

TD is stored only in this step; no optical prediction or optimization was added to the main app. Library material identity does not automatically choose printer temperature profiles. Supplied TD values remain unverified.

Validation: 61 automated tests and packaged GUI/project checks passed. Main Windows build includes the catalog. Physical slicer/print validation remains pending. Source, data and builds remain local.

## 2.22.0-alpha.1 — Personal filament favorites

Added File > Filament library and a main-window library button. Save catalog or new filaments to a persistent personal library; starred entries sort first and can be unstarred. Assignment, border and paint color pickers suggest personal filaments and display their known TD. Painting optionally auto-matches sampled colors to personal filaments.

Suggestions rank by digital RGB proximity. An optional preferred TD breaks ties between equally close colors; this is not a calibrated prediction of the best printed color or TD. Known filament identity remains attached to assignments.

Validation: 63 automated tests and packaged GUI/project checks passed. Physical print validation remains pending. Source, catalog data and builds stay local.

## 2.23.0-alpha.1 — Catalog colors and names

Added 42 MarsWork PLA Basic/Matte website swatches and 15 Creality measured-swatch entries, for 1,017 catalog records. Each new record includes its source URL. Existing personal records remain intact. Sources: [MarsWork Basic](https://www.marswork3d.com/products/pla-basic), [MarsWork Matte](https://www.marswork3d.com/products/pla-matte), and [FilamentColors Creality measurements](https://filamentcolors.xyz/library/manufacturer/177/).

Assigned filament buttons now show the color name and TD status. Picker, border and painting descriptions include product/range. New entries retain unknown TD rather than guessed values; blank TD is supported in the library, projects and export metadata. Website swatches are not calibrated print measurements; independent measurements are not manufacturer guarantees.

Validation: 64 automated tests and packaged GUI/project/export checks passed. Physical print validation remains pending. App source, catalog and installers remain local.

## 2.24.0-alpha.1 — Advanced workflow and preview detail

Added Help > Advanced Relief Tutorial with eight steps for personal filaments, painting, layer counts, connected-area raising, borders and native export checks. Navigation does not change work.

Added File > New relief, Ctrl+N and a main-window button. Save/Discard/Cancel protects current work; canceling or failing the save keeps the existing project. Library and preferences are retained.

HEIC/HEIF/HIF import uses a bundled decoder, with no separate Windows image extension required. Imports the primary still image with orientation into 8-bit RGB; motion/depth/HDR information is not retained. Known-filament descriptions hide the unspecified-product placeholder without deleting metadata.

3D inspection now offers Fast (100), Detailed (200, default) and Fine (400) longest-axis sample limits, bounded by export spacing. Dragging uses fast geometry and restores chosen detail on release. Export geometry/settings are unchanged.

Validation: 67 automated tests passed, including HEIC decode and preview-resolution bounds. Packaged checks passed for decoder availability, tutorial navigation and New relief cancellation/reset, plus existing project/export coverage. Physical print and clean-machine checks remain pending. Only tracking text is published; app files remain local.

## 2.25.0-alpha.1 — Filament scrolling and copies

Fixed filament library mouse-wheel routing: the list scrolls independently, while the surrounding editing form scrolls under the pointer even in the modal assignment picker. Use and Close stay fixed at the bottom.

Added Duplicate filament. It saves the displayed values as a starred personal copy with a fresh identity and unique copy name, selects it for editing, and leaves the original unchanged. Catalog IDs are not reused. Renamed Product / range to Filament line with examples Hyper PLA and PLA Matte.

Validation: 68 automated tests passed. Packaged checks verified list/form scrolling in a grabbed dialog, independent duplicate creation and existing project/export flows. User validation remains pending. App files remain local; only tracking text is published.

## 2.25.1-alpha.1 — Swap-guide filament names

Fixed swap-guide lines to include the selected library filament's brand, line, color name and TD alongside the editable stage label and hex. Manual text guides and native 3MF embedded guides share this behavior, including picked/painted stages and borders. Custom swatches are labeled Custom color. Existing exported guides require re-export from the saved project.

Validation: 69 automated tests passed, including explicit library-name assertions for generic stage labels, painted stages, borders and custom labels in both guide formats. Packaged application checks passed. App files remain local.

## 2.25.2-alpha.1 — Zoomed image color selection

Add color from image now uses a resizable zoomable preview with plus/minus, Fit, mouse-wheel magnification, drag panning and scrollbars. Original image detail is retained rather than a small thumbnail. Click selection accounts for the displayed image coordinates; dragging does not pick another color. Overlay refresh preserves zoom. Selection controls sit beside the image.

Validation: 69 automated tests and packaged checks passed. New packaged checks exercise zoomed canvas selection and drag without reselection. App files remain local.
