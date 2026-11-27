from tkinter import ttk
import tkinter as tk
from version import VERSION

TOPICS = {
'Relief shapes and image framing': '''Open an image, then use Shape / image framing on the main window. Choose Rectangle, Circle, Oval, or Rounded rectangle. Circle uses width as its diameter. Rounded rectangle has a corner radius in millimeters.

Zoom (1 to 8) crops the image without stretching. Position (-1 to 1) moves it within the available crop; positive values move right/down. Apply confirms the dimensions and framing. Changing framing resets existing color assignments and painting after confirmation; Undo restores the previous state. Save a copy first if you need both versions.

Open color detection after applying the shape. Borders follow the outline. Oval borders use an inset oval (the requested width is measured on the principal axes, rather than a constant perpendicular distance everywhere). Border width must be at least the detail spacing for shaped reliefs. Exterior pixels are transparent in exported PNGs and absent from the printable mesh.

STL and 3MF use one closed mesh with a solid backing. Use 3D preview to inspect the result, then check it in your slicer. Custom silhouettes and cutout holes are not supported in this version.''', 
'Personal filament library': '''Open File > Filament library, or use Filament library / personal colors on the first window. No image is required. Choose a catalog filament or enter a new one, then click Save to personal library. Personal entries have a star and appear first. Remove star keeps the record but excludes it from personal suggestions. Records are saved locally in filament-library.json beside the app and are retained across restarts.

Color, paint and border pickers suggest up to three personal filaments closest to the requested digital color. Use closest personal match applies the first suggestion. Optional preferred TD breaks ties between equally close color matches; color proximity still takes priority. No best TD can be inferred from a hex color alone, and these suggestions do not predict printed blending.

In painting, enable Use starred personal filaments for automatic matching. Each image click chooses the nearest personal swatch while preserving its identity and TD. Without starred records, it falls back to assigned colors and tells you. Choosing a filament manually turns automatic matching off. Matching from your personal library may introduce an additional filament slot.''',
'Known filaments and hex colors': '''Open Filament library: add / edit from the color window, or Known filaments from an Assign, paint or border picker. Search the supplied catalog or click New. Enter brand, product/range, material, color name, six-digit hex, positive TD in millimeters, and a published source or measurement note. Save to library retains the record for reuse. Use these values assigns a saved copy to the current selection.

Hex fields accept #RRGGBB or RRGGBB and show a live swatch. A custom hex choice clears the known-filament/TD assignment; choose a library record to keep it. Matching chooses the closest digital swatch, not the closest predicted printed color.

Assigned records survive project save/open and Undo/Redo. Library edits do not silently change projects. Two known filaments with the same hex but different identity or TD use separate native CFS slots. Connected-area selection and combining also respect that distinction.

The community catalog contains five illustrative swatches with unknown TD. Import measured filament data into your personal library. Personal library records are stored in filament-library.json beside the app. TD is stored only in this version; optical simulation and optimization are future work. Library material names do not change slicer temperatures. Check each project filament profile before printing.''',
'Raise connected color areas': '''In the color relief window, choose Raise connected color area. This feature uses Detected image colors. Click a colored line or region in the assigned-color view: connected matching pixels, including diagonal neighbors, turn magenta. Separate islands of the same color remain unselected. Wheel zoom and drag pan help select thin lines. Connectivity uses the current print detail grid, so very thin gaps or lines may require finer detail spacing.

Enter the number of layers ABOVE THE CURRENT HIGHEST ARTWORK STAGE. The window shows the resulting height. Apply creates an independent top artwork stage, reusing the selected filament slot and preserving other artwork stage heights. This is not a local offset within an intervening filament band. A separate raised border moves up to keep its clearance. Combined borders continue to follow their matching artwork stage.

The new row is named Raised connected area; its Layers value controls the new stage. Individual layer counts are enabled automatically. The usual stage limit applies. Selection masks are saved with the project and Undo/Redo can reverse the operation. Re-detecting colors clears the selected stages. Refresh the filament-color 3D preview to inspect the shape.''',
'Combine matching stages': '''When painting with an assigned filament, Apply color can reuse its existing height stage. Regions already at that stage combine automatically. If their heights differ, Yes moves the selected area to the existing stage and No adds a separate height stage while sharing the filament slot. Overlapping combined paint selections use the last applied selection.

In detected-color mode, Assign on an artwork row can combine it with another matching row after confirmation. Source regions are retained. Other surviving stage peaks are preserved by switching to individual layer counts. Removing the highest stage may reduce the total relief height.

Choosing a matching border color offers Yes to move the border to the matching artwork-stage height, or No to retain a separate raised border. Combined borders ignore the above-artwork height setting; the preview status identifies the target stage. Choose Border color again and answer No to restore a raised border.

Save/open and Undo/Redo retain combinations. Re-detection and print-mode changes reset manual color selections. Inspect the 3D preview after accepting a height change.''',
'Reuse print colors': '''Painting defaults to Match sampled color to closest assigned filament. Each source click uses the nearest existing RGB swatch. Choosing a filament manually switches automatic matching off; re-enable its checkbox to resume. All print-color pickers show nearest matches first and a Use closest match button. Border matching compares against the current border color. These are digital color comparisons, not predictions of printed color or transparency.

Click Assign filament in Add color from image, Assign on a filament row, or Border color. The picker lists existing print colors with names and swatches. Select one to copy its exact color, or choose a new custom color. Painting keeps this assignment when you click another source area. Cancel leaves the current assignment unchanged.

Native CFS 3MF export uses one project filament slot per identical color. A painted area and border may have separate height stages while sharing one slot. Returning to an earlier color switches back to its slot; adjacent stages with the same color need no switch. The preview reports the unique slot count. Standard STL cannot store colors.

Assignments copy the color rather than linking the rows: editing the original row later does not recolor other stages. Save/open and Undo/Redo preserve the assigned values.''',
'Compact relief and surface detail': '''The main color window includes Surface detail within color bands (0–1). Zero keeps the previous flat color stages. Higher values use image brightness to vary height within each stage, leaving at least one layer of that filament and keeping the stage peak. The base and border remain flat. Use Refresh preview and 3D color preview to inspect the result. Standard STL/3MF exports keep the existing filament change schedule. New images default to 0.25 mm detail spacing; existing projects retain their spacing.

Compact color relief / nesting opens an experimental multipart workflow. It takes a snapshot of the current palette. Auto-selected checkboxes identify returns to the exact first filament color where both runs progress consistently in the same brightness direction. Untick candidates to compare. This first version does not nest arbitrary internal colors or preserve optical blending. If no compatible repeats exist, it cannot reduce height by nesting.

Refresh comparison shows the resulting maximum height and estimated layer count. The flat view shows color regions; 3D preview shows shape at reduced resolution. Surface detail and Fine 0.25 mm spacing are available in this window. A border retains its clearance above the compact artwork. The last successful comparison settings are saved with the project; reopen the compact window after changing the main palette.

Export aligned color parts ZIP creates watertight STL material parts, a color manifest and instructions. Import ALL STLs together as ONE multipart object, keeping their shared coordinates. Assign materials by filename. Never arrange parts independently or drop them individually to the bed. Slice and print together using CFS/AMS or another suitable multicolor system. Several materials can occupy one layer, so the original global swap guide does not apply. This export does not yet create an automatically assigned native multipart 3MF.

This is Relief Studio's experimental compact relief workflow. Reduced height does not guarantee reduced print time or waste; verify in your slicer. Physical-print validation is pending. The TD development app remains separate.''',
'Add color from image': '''Use Detected image colors, then Add color from image in the filament assignment window.
Click the original image to sample a color. Adjust tolerance (0 is an exact RGB match; larger values include more shades) and click Preview selection. Magenta marks selected pixels, not the filament color. Choose all matching areas or just the connected area clicked, then assign a filament and Add color layer.

The new stage is appended above the artwork. Use the row arrows to change its order, Assign to change filament, or Remove and pick again to change the selection. If selections overlap, the higher artwork stage wins. The border remains separate. Adding stages beyond eight, including the border, asks Yes to proceed or No to cancel. The app allows sixteen artwork stages plus a border; your printer must support the colors or you must arrange manual swaps. Increase relief depth if another stage cannot fit.

Selections use the original image and are resized to the chosen print detail. Very small details can disappear at coarse spacing. Preview and STL/3MF/PNG exports share the selection. Use the native Creality CFS export for automatic filament assignments. Saved projects and Undo/Redo retain selections. Changing stage count, re-detecting, changing print mode, or reloading the original clears manual selections; Undo can restore them.''',
'Grayscale, color scales and black/white prints': '''Open the filament assignment window and choose Print mode.

Detected image colors keeps the original palette detection.
Grayscale bands maps brightness to 2–16 stages from black through gray to white.
Custom color scale uses chosen dark/light endpoint colors to generate 2–16 suggested filament colors. Click Assign to replace each suggested color with a filament you own. It is a brightness mapping, not optical mixing.

Black & white — two heights uses a solid backing and one raised region with the normal base/depth settings. It uses two filament stages, usually many physical layers.
Black & white — exactly two print layers uses the first-layer height for the backing and one regular layer above it. Base, relief depth and custom counts are overridden; a border cannot be added in this mode. This produces a thin test print, not the usual thick backing.

For black/white modes, pixels at or above the threshold become white; lower values become black. Brightness inversion and contrast apply before thresholding. At least some pixels must reach the second stage to make an exactly-two-layer print. Reordering rows changes which mapped region is above the other.

All modes use the same mapping in the flat preview, 3D color preview and STL/3MF/PNG exports. Choose Export Creality CFS 3MF for native filament changes. The main grayscale export is separate. Projects and Undo/Redo retain mode, threshold, scale endpoints and tone settings. Changing modes resets the palette/custom counts; Undo can restore the previous edits.

Grayscale bands need the assigned gray filaments unless you manually replace them. This app does not predict shades made by shining through or blending black and white filament.''',
'First Print Tutorial': '''Help > First Print Tutorial opens a separate walkthrough that stays open while you use the app. Back and Next move through the instructions without changing your project or claiming a step is complete.

The eight steps cover opening an image, print dimensions/backing, filament colors, printer/material profiles, preview/borders, saving the editable .relief file, exporting native Creality CFS 3MF, and checking the result in your slicer.

Action buttons open the relevant app controls or normal save/export dialogs. They do not operate the slicer. Save your work before loading the sample or a different image.

The tutorial appears on ordinary startup unless Don't show at startup is checked. It does not appear automatically when double-clicking a .relief project. Reopen it from Help at any time; uncheck the option to restore startup display.''',
'3D relief orbit view': '''Open View > 3D grayscale relief preview for the main heightmap. For filament colors and the border, use 3D color relief preview in the color assignment window.

Left-drag rotates the model. Right-drag pans it. The mouse wheel zooms. Top, Front, Side and Isometric select fixed orientations; Fit resets zoom and pan.

Height exaggeration enlarges the vertical dimension for inspection only. 1× shows actual proportions. The dimension readout always shows actual millimeters, even when the display is exaggerated. No view control changes exported geometry.

Click Refresh 3D preview after editing the image, palette, border or print settings. The color preview uses the color window's snapshot of dimensions. If that window is closed, open a new 3D preview from it to refresh.

The inspection mesh is reduced to roughly 100 samples on its longest edge. Fine details and narrow borders may look simplified; export retains the selected detail spacing. Directional lighting shades the faces. Filament colors approximate assignments, without transparency, optical blending or cast-shadow simulation. This software-rendered preview is an inspection aid, not a slicer preview.''',
'Undo, zoom and original image': '''Edit > Undo (Ctrl+Z) and Redo (Ctrl+Y) restore up to 20 recent settings changes. The color window also has Undo/Redo buttons. Brief typing sequences are grouped together. History is cleared when opening a different image or project and is not stored in .relief files. Exported files and appearance changes are not undone.

Both previews have +, − and Fit controls. Use the mouse wheel over the preview to zoom, drag to pan, or use the scrollbars. Zoom is relative to the fitted view; it changes only the display, not print size or exported detail.

File > Reload original image restores the source stored when you opened the image/project. It resets contrast, inversion, manual palette assignments and custom color counts while preserving dimensions, border and printer settings. Reload can be undone. It uses the embedded original, so it works if the disk image is moved. To load a newly edited disk image, use Open image again.

Bundled Creality profiles support a selection of 0.4 mm K1 CFS-C / K2 printers and PLA materials without a Creality Print installation. Choose the exact hardware you own. Use bundled profiles returns to the included selection; Locate Creality profiles folder lets you use other installed/downloaded profiles. A compatible slicer is still needed to slice the 3MF. Profile license and source information are included in bundled_profiles.''',
'Getting started': '''1. Open an image or load the sample.
2. Set width and height in millimeters. Use Fit height to image aspect ratio to avoid stretching.
3. Adjust the grayscale relief or open Color detection / filament assignments.
4. Save a .relief project to keep your image and settings.
5. Export, open in your slicer, inspect the sliced layers, then print.

This alpha release is under active development. Save your work explicitly; projects are not autosaved.''',
'Relief and image controls': '''Width / Height: finished print dimensions in millimeters.
Base thickness: solid backing beneath the raised image.
Relief depth: height difference between the darkest and lightest areas in grayscale mode.
Contrast: 1 keeps original contrast; higher values increase separation.
Invert heights: exchanges high and low brightness regions.
Detail spacing: smaller spacing captures finer details but produces larger meshes and slower exports.

The grayscale preview shows black at base thickness and white at base plus relief depth. It is a heightmap, not a prediction of printed filament blending.''',
'Colors and filament assignments': '''Choose up to 2–8 artwork colors. Changing the count regenerates the palette; Detect / reset palette resets manual edits.
Click a swatch to assign a filament color. Edit filament names and reorder rows from bottom to top. Source image regions stay attached to their rows.
Remove deletes a stage until the detection count changes or you reset the palette.

Color count means color stages, not physical print layers. A border adds a final stage, so five artwork colors plus a border can export six slots.
The color window takes a snapshot of the image and dimensions when opened. Grayscale contrast and inversion do not affect its color assignments.''',
'Layers and borders': '''Regular layer height and first layer height control the physical layer schedule.
Enable Use individual color layer counts to set each stage's thickness. The first stage includes the backing; later rows add layers. These counts override automatic relief depth.
Reset counts from relief depth restores calculated counts. Refresh preview and swap heights updates the displayed schedule; export reads current values.

Add raised border enables a frame inside the target width and height. Border width sets its width, Border color selects its filament, and Border height is the extra height above the artwork. Height rounds up to whole print layers.''',
'Export and slicer settings': '''STL: one solid mesh, without filament assignments or slicer settings.
Standard 3MF: relief geometry and available material information; not a native CFS printer project.
Export Creality CFS 3MF: a native project with printer/material profiles, filament stages, color changes and supported process overrides. Choose bundled profiles or profiles from an external Creality folder. No slicer project template is needed.
PNG: grayscale heightmap preview for reference or other tools.

Regular layer height, first layer height and sparse infill are passed through the native CFS export. Supports are disabled there. Open the result as a project in Creality Print and check process settings and color changes before slicing. Map filaments to your actual CFS trays.
Generic AMS/Bambu native export and optical filament transparency simulation are not currently implemented.''',
'Projects and Windows support': '''File > Save project stores the image, relief settings, color assignments, custom layers, border and selected profiles in a .relief file. Save project as creates another copy.
File > Open project restores it. With Windows file support registered, double-click a .relief file to open it.
File > Settings > Register / repair .relief file support enables that association for your Windows account. If another app is already the default, use Windows Open with > Choose another app > Always.

The image is embedded in the project, but installed Creality profiles are not. On another PC, select matching local profiles before CFS export. Your last printer selections and appearance are saved in preferences.json beside the app.''',
'Appearance and troubleshooting': '''Use View > Dark mode to switch between dark and light appearance. Your choice is remembered for the next launch. File > Settings also provides this toggle.
Image previews and filament swatches keep their original colors. Native Windows file dialogs and title bars follow Windows settings.

If the color window is too tall, use its scrollbars. If export has an extra color, check whether the border is enabled. If CFS profiles are unavailable, choose Use bundled profiles or select an external profiles directory.
Keep a portable EXE with its _internal folder. The installer bundles Python and libraries; users do not need to install them separately.'''
}

def show_help(parent):
    window=tk.Toplevel(parent)
    window.title('Relief Studio help — '+VERSION)
    window.geometry('780x600')
    window.minsize(540,380)
    panel=ttk.Frame(window,padding=16)
    panel.pack(fill='both',expand=True)
    ttk.Label(panel,text='Feature guide',font=('Segoe UI',18,'bold')).pack(anchor='w')
    topic=tk.StringVar(value=next(iter(TOPICS)))
    chooser=ttk.Combobox(panel,textvariable=topic,values=list(TOPICS),state='readonly')
    chooser.pack(fill='x',pady=12)
    body=ttk.Frame(panel);body.pack(fill='both',expand=True)
    text=tk.Text(body,wrap='word',font=('Segoe UI',11),padx=12,pady=12,borderwidth=0)
    scroll=ttk.Scrollbar(body,command=text.yview)
    scroll.pack(side='right',fill='y');text.pack(fill='both',expand=True)
    text.configure(yscrollcommand=scroll.set)
    def update(event=None):
        text.configure(state='normal');text.delete('1.0','end')
        text.insert('1.0',TOPICS[topic.get()]);text.configure(state='disabled');text.yview_moveto(0)
    chooser.bind('<<ComboboxSelected>>',update);update()
    ttk.Button(panel,text='Close',command=window.destroy).pack(anchor='e',pady=(12,0))
    return window
