from filament_records import FilamentColor,same_filament,filament_label,assignment_label
import threading
import queue
from pathlib import Path
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox
import numpy as np
from PIL import Image, ImageTk, ImageColor
from colors import detect, labels, bands, guide, bordered_labels, border_layers, custom_bands
from relief import dimensions, make_mesh, export

class ColorWindow:
    def __init__(self, app):
        self.app = app
        self.image = app.image.copy()
        self.color_metric = "oklab-v2"
        self.palette_style=tk.StringVar(value="Preserve vivid accents")
        self.outline_strength=tk.StringVar(value="0.5")
        self.settings = app.settings()
        self.frame_source()
        self.root = tk.Toplevel(app.root)
        self.root.title('Color relief — palette and filament assignments')
        self.root.geometry('1000x740')
        self.root.minsize(620,420)
        from ui_helpers import ScrollPage
        self.page=ScrollPage(self.root)
        self.busy = False
        self.events = queue.Queue()
        self.rows = []
        self.surface_detail=tk.StringVar(value='0')
        self.sculpt_enabled=tk.BooleanVar(value=False)
        self.sculpt_depth=tk.StringVar(value='0.5')
        self.sculpt_smooth=tk.StringVar(value='1.0')
        self.compact_options={}
        from preferences import read_preferences
        self.preferences=read_preferences()
        self.applied_count=None
        self.applied_mode=None
        left = ttk.Frame(self.page.body,padding=12)
        left.pack(side='left',fill='y')
        ttk.Label(left,text='Color relief',font=('Segoe UI',18,'bold')).pack(anchor='w')
        ttk.Button(left,text='Save project…',command=app.save_project).pack(fill='x',pady=4)
        ttk.Button(left,text='3D color relief preview…',command=lambda:app.orbit(self)).pack(fill='x',pady=4)
        ttk.Button(left,text='Compact color relief / nesting…',command=self.compact_relief).pack(fill='x',pady=4)
        ttk.Label(left,text='Surface detail within color bands (0–1)').pack(anchor='w')
        self.detail_box=ttk.Spinbox(left,from_=0,to=1,increment=.1,textvariable=self.surface_detail,width=8)
        self.detail_box.pack(anchor='w')
        self.sculpt_toggle=ttk.Checkbutton(left,text='Sculpted shading within color stages',variable=self.sculpt_enabled,command=self.preview)
        self.sculpt_toggle.pack(anchor='w',pady=(8,0))
        self.sculpt_boxes=[]
        for title,var,maximum in [('Sculpt depth (mm)',self.sculpt_depth,20),('Contour smoothing (mm)',self.sculpt_smooth,10)]:
            ttk.Label(left,text=title).pack(anchor='w')
            control=ttk.Spinbox(left,from_=0,to=maximum,increment=.1,textvariable=var,width=8,command=self.preview)
            control.pack(anchor='w');control.bind('<FocusOut>',lambda event:self.preview());control.bind('<Return>',lambda event:self.preview())
            self.sculpt_boxes.append(control)
        ttk.Label(left,text='Uses image shading, not inferred anatomy. Depth is limited by each color stage. Add stage layers for deeper contours. Backing and border stay solid. Refresh the 3D preview to inspect.',wraplength=300).pack(anchor='w',pady=5)

        editbar=ttk.Frame(left);editbar.pack(fill='x')
        ttk.Button(editbar,text='Undo',command=app.undo).pack(side='left',expand=True,fill='x')
        ttk.Button(editbar,text='Redo',command=app.redo).pack(side='left',expand=True,fill='x')
        ttk.Button(left,text='Reload original image',command=app.reload_original).pack(fill='x',pady=4)
        ttk.Label(left,text='Uses a snapshot of your image and print dimensions.').pack(anchor='w',pady=8)
        from print_modes import MODES
        self.mode=tk.StringVar(value=next(iter(MODES)))
        ttk.Label(left,text='Print mode').pack(anchor='w')
        self.mode_box=ttk.Combobox(left,textvariable=self.mode,values=list(MODES),state='readonly',width=40)
        self.mode_box.pack(fill='x');self.mode_box.bind('<<ComboboxSelected>>',self.mode_changed)
        self.threshold=tk.StringVar(value='128')
        self.tone_contrast=tk.StringVar(value=str(self.settings['contrast']))
        self.tone_invert=tk.BooleanVar(value=self.settings.get('invert',False))
        self.scale_start='#000000';self.scale_end='#ffffff'
        ttk.Label(left,text='B/W threshold (0–255); pixels ≥ threshold become white').pack(anchor='w')
        self.threshold_box=ttk.Spinbox(left,from_=0,to=255,textvariable=self.threshold,width=8)
        self.threshold_box.pack(anchor='w')
        ttk.Label(left,text='Brightness modes: contrast (0–10)').pack(anchor='w')
        self.contrast_box=ttk.Entry(left,textvariable=self.tone_contrast)
        self.contrast_box.pack(fill='x')
        self.invert_box=ttk.Checkbutton(left,text='Invert brightness',variable=self.tone_invert,command=self.preview)
        self.invert_box.pack(anchor='w')
        self.scale_button=ttk.Button(left,text='Choose color-scale endpoints…',command=self.choose_scale)
        self.scale_button.pack(fill='x',pady=3)
        self.mode_note=ttk.Label(left,wraplength=420)
        self.mode_note.pack(fill='x',pady=4)
        self.count = tk.StringVar(value='6')
        ttk.Button(left,text='Filament library: add / edit…',command=self.open_library).pack(fill='x',pady=4)
        ttk.Button(left,text='Add color from image…',command=self.pick_region).pack(fill='x',pady=4)
        ttk.Button(left,text='Raise connected color area…',command=self.raise_connected).pack(fill='x',pady=4)
        ttk.Label(left,text='Artwork stages (2–16; warning above 8 including border)').pack(anchor='w')
        from ui_helpers import SingleStepSpinbox
        self.count_box=SingleStepSpinbox(left,from_=2,to=16,increment=1,textvariable=self.count,width=8)
        self.count_box.pack(anchor='w')
        ttk.Label(left,text='Automatic palette style').pack(anchor='w')
        self.palette_style_box=ttk.Combobox(left,textvariable=self.palette_style,
            values=('Balanced shading','Preserve vivid accents'),state='readonly')
        self.palette_style_box.pack(fill='x')
        self.palette_style_box.bind('<<ComboboxSelected>>',lambda event:self.detect())
        ttk.Label(left,text='Changing style redetects colors and resets assignments.',wraplength=420).pack(anchor='w')
        ttk.Button(left,text='Detect / reset palette',command=self.detect).pack(fill='x',pady=6)
        ttk.Label(left,text='Preserve dark outlines (0 = off, 1 = stronger)').pack(anchor='w')
        self.outline_box=ttk.Spinbox(left,from_=0,to=1,increment=.1,textvariable=self.outline_strength,
            command=self.preview,width=8)
        self.outline_box.pack(anchor='w')
        self.outline_box.bind('<Return>',lambda event:self.preview())
        self.outline_box.bind('<FocusOut>',lambda event:self.preview())
        ttk.Label(left,text='Uses an existing dark stage; stronger settings can emphasize texture.',wraplength=420).pack(anchor='w')
        self.first_layer=tk.StringVar(value='0.20')
        ttk.Label(left,text='First layer height (mm) — bottom layer').pack(anchor='w',pady=(6,0))
        self.first_layer_box=ttk.Combobox(left,textvariable=self.first_layer,
            values=('0.12','0.16','0.20','0.24','0.28'),state='normal')
        self.first_layer_box.pack(fill='x')
        self.layer = tk.StringVar(value='0.08')
        ttk.Label(left,text='Regular layer height (mm) — subsequent layers').pack(anchor='w',pady=(6,0))
        self.layer_box=ttk.Combobox(left,textvariable=self.layer,
            values=('0.04','0.08','0.12','0.16','0.20'),state='normal')
        self.layer_box.pack(fill='x')
        ttk.Label(left,text='Choose a value or type your own. Defaults: first 0.20 mm; regular 0.08 mm.',
            wraplength=420).pack(anchor='w',pady=(3,0))
        self.infill=tk.StringVar(value='100')
        for title,value in [('Sparse infill (%) — CFS export',self.infill)]:
            ttk.Label(left,text=title).pack(anchor='w',pady=(6,0))
            ttk.Entry(left,textvariable=value).pack(fill='x')
        self.border_enabled=tk.BooleanVar(value=False)
        self.border_width=tk.StringVar(value='2.5')
        self.border_height=tk.StringVar(value='0.08')
        self.border_color=FilamentColor('#ffffff')
        self.border_combined=False
        self.border_toggle=ttk.Checkbutton(left,text='Add border',variable=self.border_enabled,command=self.border_changed)
        self.border_toggle.pack(anchor='w',pady=(10,0))
        ttk.Label(left,text='Border width (mm), inside print size').pack(anchor='w')
        ttk.Entry(left,textvariable=self.border_width).pack(fill='x')
        ttk.Label(left,text='Border height above artwork (mm)').pack(anchor='w')
        ttk.Entry(left,textvariable=self.border_height).pack(fill='x')
        self.border_button=tk.Button(left,text='Border color',bg=self.border_color,command=self.pick_border)
        self.border_button.pack(fill='x',pady=4)
        self.border_note=ttk.Label(left,text=filament_label(self.border_color),wraplength=390)
        self.border_note.pack(fill='x')
        ttk.Label(left,text='Separate borders add a raised stage. Combined borders use an artwork stage height.').pack(anchor='w')

        ttk.Label(left,text='Order: bottom → top. Click swatch to assign filament.\nSource colors stay attached when you reorder.').pack(anchor='w',pady=8)
        self.table = ttk.Frame(left)
        self.custom_layers=tk.BooleanVar(value=False)
        self.custom_toggle=ttk.Checkbutton(left,text='Use individual color layer counts',variable=self.custom_layers,command=self.preview)
        self.custom_toggle.pack(anchor='w')
        ttk.Label(left,text='Layers column: first color includes backing.\nCustom counts override the automatic relief depth.').pack(anchor='w')
        self.reset_count_button=ttk.Button(left,text='Reset counts from relief depth',command=self.reset_layers)
        self.reset_count_button.pack(fill='x')
        self.table.pack(fill='x')
        ttk.Button(left,text='Refresh preview and swap heights',command=self.preview).pack(fill='x',pady=10)
        self.buttons = []
        for title,ext in [('Export color relief STL…','.stl'),('Export color relief 3MF…','.3mf'),('Export color preview PNG…','.png'),('Export swap guide…','.txt')]:
            button = ttk.Button(left,text=title,command=lambda e=ext:self.save(e))
            button.pack(fill='x',pady=3)
            self.buttons.append(button)
        right = ttk.Frame(self.page.body,padding=12)
        right.pack(fill='both',expand=True)
        ttk.Label(right,text='Approximate top color',font=('Segoe UI',16,'bold')).pack()
        from preview_ui import ZoomPreview
        self.viewer=ZoomPreview(right,height=400)
        self.viewer.pack(fill='both',expand=True)
        self.status = tk.StringVar()
        ttk.Label(right,textvariable=self.status,wraplength=440).pack(fill='x')
        native = ttk.LabelFrame(right,text='Creality CFS project export',padding=8)
        native.pack(fill='x',pady=8)
        self.profiles = None
        self.printer = tk.StringVar()
        self.material = tk.StringVar()
        ttk.Label(native,text='Creality CFS printer').pack(anchor='w')
        self.printer_box = ttk.Combobox(native,textvariable=self.printer,state='readonly')
        self.printer_box.pack(fill='x')
        self.printer_box.bind('<<ComboboxSelected>>',self.update_materials)
        ttk.Label(native,text='Material profile for all colors').pack(anchor='w')
        self.material_box = ttk.Combobox(native,textvariable=self.material,state='readonly')
        self.material_box.pack(fill='x')
        ttk.Button(native,text='Locate Creality profiles folder…',command=self.choose_profiles).pack(fill='x',pady=4)
        ttk.Button(native,text='Use bundled profiles',command=self.use_bundled).pack(fill='x',pady=4)
        self.profile_label = ttk.Label(native,text='',wraplength=400)
        self.profile_label.pack(fill='x')
        from creality_profiles import find_profiles
        saved_location=self.preferences.get('profiles_path','')
        location = Path(saved_location) if saved_location and Path(saved_location).is_dir() else find_profiles()
        if location: self.load_profiles(location)
        else: self.profile_label.config(text='Bundled profiles missing. Locate a Creality profiles folder.')
        button = ttk.Button(native,text='Export Creality CFS 3MF…',command=lambda:self.save('.3mf',native=True))
        button.pack(fill='x',pady=4)
        self.buttons.append(button)
        button=ttk.Button(right,text='Export Flash Studio 3MF — Creator 5 Pro…',command=lambda:self.save('.3mf',native='flash'))
        button.pack(fill='x',pady=6)
        self.buttons.append(button)
        ttk.Label(right,text='Opaque-color approximation. Sloped boundaries and filament translucency can change printed colors.',wraplength=440).pack(pady=10)
        self.root.protocol('WM_DELETE_WINDOW',self.close)
        self.root.after(100,self.poll)
        self.detect()
        self.count.trace_add('write',self.count_changed)
        self.material_box.bind('<<ComboboxSelected>>',self.remember)
        self.threshold.trace_add('write',self.tone_changed)
        self.tone_contrast.trace_add('write',self.tone_changed)
        self.update_mode_controls()

    def mode_id(self):
        from print_modes import MODES
        return MODES[self.mode.get()]

    def frame_source(self):
        from shapes import frame_image
        s=self.settings
        # Keep full source detail while placing all editing tools in the same
        # framed coordinate system used by exports and region painting.
        longest=max(self.app.image.size)
        size=(max(3,round(longest*s["width"]/max(s["width"],s["height"]))),max(3,round(longest*s["height"]/max(s["width"],s["height"])))) if s.get("shape") else self.app.image.size
        self.image=frame_image(self.app.image,size,s['width'],s['height'],s.get('shape'))

    def update_mode_controls(self):
        mode=self.mode_id()
        self.count_box.configure(state='disabled' if mode in ('binary','two_layers') else 'normal')
        self.threshold_box.configure(state='normal' if mode in ('binary','two_layers') else 'disabled')
        for control in (self.contrast_box,self.invert_box):
            control.configure(state='disabled' if mode=='detected' else 'normal')
        self.palette_style_box.configure(state='readonly' if mode=='detected' else 'disabled')
        self.outline_box.configure(state='normal' if mode=='detected' else 'disabled')
        self.scale_button.configure(state='normal' if mode=='scale' else 'disabled')
        for control in (self.border_toggle,self.custom_toggle,self.reset_count_button):
            control.configure(state='disabled' if mode=='two_layers' else 'normal')
        self.mode_note.configure(text=('Exactly 2 physical layers: first layer is the backing, second carries the raised region. Base/depth and custom counts are overridden. Border must be off.' if mode=='two_layers' else
            'Two height levels with normal backing thickness. Threshold and inversion control which regions are raised.' if mode=='binary' else
            'Brightness maps to ordered filament stages. Assign real filaments to each row; no optical blending is simulated.' if mode!='detected' else
            'Detects source image colors. Brightness controls do not affect this mode.'))
        self.refresh_access()

    def refresh_access(self):
        enabled=self.mode_id()!='two_layers'
        for widget in (self.detail_box,self.custom_toggle,self.reset_count_button,self.sculpt_toggle,*self.sculpt_boxes):
            widget.configure(state='normal' if enabled else 'disabled')

    def mode_changed(self,event=None):
        mode=self.mode_id()
        self.restoring=True
        if mode in ('binary','two_layers'):self.count.set('2')
        self.custom_layers.set(False)
        if mode=='two_layers':self.border_enabled.set(False)
        self.restoring=False
        self.applied_mode=None
        self.update_mode_controls();self.detect()

    def tone_changed(self,*args):
        if not getattr(self,'restoring',False):self.preview()

    def choose_scale(self):
        start=colorchooser.askcolor(self.scale_start,parent=self.root,title='Dark-end filament color')[1]
        if not start:return
        end=colorchooser.askcolor(self.scale_end,parent=self.root,title='Light-end filament color')[1]
        if not end:return
        self.scale_start,self.scale_end=start,end
        self.detect()

    def pick_border(self):
        from print_palette import choose_print_color
        color=choose_print_color(self.root,self.rows,self.border_color,'Border: use a print color')
        if color:
            matches=[i for i,r in enumerate(self.rows) if same_filament(r['color'],color)]
            combined=False
            if matches:
                target=matches[-1]
                combined=messagebox.askyesno('Combine border with artwork stage?',
                    f'The border color matches artwork stage {target+1}. A raised border has a different height.\n\n'
                    f'Yes: combine the border into stage {target+1}. The border will use that artwork stage height instead of its raised-border height.\n\n'
                    'No: keep the raised border as a separate height stage, sharing the same filament slot.',parent=self.root)
            self.app.checkpoint()
            self.border_combined=combined
            self.border_color=color
            self.border_note.config(text=filament_label(color))
            self.border_button.config(bg=color)
            self.preview()

    def close(self):
        if self.busy:
            messagebox.showinfo('Export running','Wait for the export to finish.',parent=self.root)
        else:
            try:
                self.app.saved_color_state=self.project_state()
            except ValueError as e:
                messagebox.showerror('Invalid settings',str(e),parent=self.root)
                return
            self.remember()
            self.root.destroy()

    def project_state(self):
        self.snapshot()
        state=self.edit_state()
        state['count']=int(state['count'])
        return state

    def edit_state(self):
        return dict(settings=dict(self.settings),count=self.count.get(),applied_count=self.applied_count,
            sculpt_enabled=self.sculpt_enabled.get(),sculpt_depth=self.sculpt_depth.get(),sculpt_smooth=self.sculpt_smooth.get(),
            surface_detail=self.surface_detail.get(),compact_options=self.compact_options,color_metric=getattr(self,"color_metric","rgb"),
            palette_style=self.palette_style.get(),outline_strength=self.outline_strength.get(),
            mode=self.mode_id(),threshold=self.threshold.get(),tone_contrast=self.tone_contrast.get(),
            tone_invert=self.tone_invert.get(),scale_start=self.scale_start,scale_end=self.scale_end,
            rows=[dict(source=[int(c) for c in r['source']],color=str(r['color']),filament=getattr(r['color'],'filament',None),name=r['name'].get(),layers=r['layers'].get(),paint=r.get('paint',[]),**({'sources':r['sources']} if 'sources' in r else {}),**({'selection':r['selection']} if 'selection' in r else {})) for r in self.rows],
            custom_layers=self.custom_layers.get(),layer=self.layer.get(),first_layer=self.first_layer.get(),
            infill=self.infill.get(),border_enabled=self.border_enabled.get(),border_width=self.border_width.get(),
            border_height=self.border_height.get(),border_color=str(self.border_color),border_filament=getattr(self.border_color,'filament',None),border_combined=self.border_combined,
            printer=self.printer.get(),material=self.material.get(),
            profiles_path=self.profile_location())

    def profile_location(self):
        from creality_profiles import bundled_profiles
        if self.profiles is None:return ''
        return '@bundled' if self.profiles.root.resolve()==bundled_profiles().resolve() else str(self.profiles.root)

    def restore_project(self,state):
        self.settings=dict(state['settings'])
        self.frame_source()
        self.color_metric=state.get('color_metric','rgb')
        self.palette_style.set(state.get('palette_style','Balanced shading'))
        self.outline_strength.set(state.get('outline_strength','0'))
        self.surface_detail.set(state.get('surface_detail','0'))
        self.sculpt_enabled.set(state.get('sculpt_enabled',False))
        self.sculpt_depth.set(state.get('sculpt_depth','0.5'))
        self.sculpt_smooth.set(state.get('sculpt_smooth','1.0'))
        self.compact_options=state.get('compact_options',{})
        # Suppress count-triggered redetection while restoring an edited palette.
        self.applied_count=state.get('applied_count',int(state['count']) if str(state['count']).isdigit() else 6)
        self.restoring=True
        from print_modes import MODES
        mode=state.get('mode','detected')
        self.mode.set(next(label for label,value in MODES.items() if value==mode))
        self.applied_mode=mode
        self.threshold.set(state.get('threshold','128'))
        self.tone_contrast.set(state.get('tone_contrast','1'))
        self.tone_invert.set(state.get('tone_invert',False))
        self.scale_start=state.get('scale_start','#000000');self.scale_end=state.get('scale_end','#ffffff')
        self.count.set(str(state['count']))
        for field in ('layer','first_layer','infill','border_enabled','border_width','border_height','custom_layers'):
            getattr(self,field).set(state[field])
        self.border_color=FilamentColor(state['border_color'],state.get('border_filament'))
        self.border_combined=state.get('border_combined',False)
        self.border_button.config(bg=self.border_color)
        self.border_note.config(text=filament_label(self.border_color))
        self.rows=[dict(source=tuple(r['source']),color=FilamentColor(r['color'],r.get('filament')),name=tk.StringVar(value=r['name']),layers=tk.StringVar(value=r['layers']),paint=r.get('paint',[]),**({'sources':r['sources']} if 'sources' in r else {}),**({'selection':r['selection']} if 'selection' in r else {})) for r in state['rows']]
        self.preferences.update(printer=state['printer'],material=state['material'])
        location=state.get('profiles_path','')
        if location=='@bundled':
            from creality_profiles import bundled_profiles
            self.load_profiles(bundled_profiles())
        elif location and Path(location).is_dir(): self.load_profiles(location)
        elif self.profiles: self.load_profiles(self.profiles.root)
        # Preserve project selections even if those profiles aren't installed.
        self.printer.set(state['printer']);self.material.set(state['material'])
        self.draw_rows()
        self.restoring=False
        self.update_mode_controls()
        self.preview()

    def reset_layers(self):
        try:
            ends,_=bands(len(self.rows),self.settings['base'],self.settings['depth'],float(self.layer.get()),float(self.first_layer.get()))
            for row,count in zip(self.rows,np.diff(np.r_[0,ends])): row['layers'].set(str(int(count)))
            self.preview()
        except ValueError as e: messagebox.showerror('Layer counts',str(e),parent=self.root)

    def remember(self,*args):
        from preferences import read_preferences, write_preferences
        self.preferences=read_preferences()
        if self.profiles is not None:
            self.preferences.update(profiles_path=self.profile_location(),printer=self.printer.get(),material=self.material.get())
        try:
            write_preferences(self.preferences)
        except OSError as e:
            self.profile_label.config(text=f'Could not save preferences: {e}')

    def sync_palette(self,reset=False):
        mode=self.mode_id()
        count=2 if mode in ('binary','two_layers') else int(self.count.get())
        if not 2<=count<=16: raise ValueError('Choose 2 to 16 artwork colors.')
        if reset or count!=self.applied_count or mode!=self.applied_mode:
            previous={tuple(r['source']):r for r in self.rows if 'selection' not in r} if not reset and mode==self.applied_mode else {}
            if mode=='detected':
                style="vivid" if self.palette_style.get()=="Preserve vivid accents" else "balanced"
                from shapes import detection_image
                palette=detect(detection_image(self.image,self.settings),count,style)
                self.color_metric="oklab-v2" if style=="vivid" else "oklab-v1"
                filaments=['#%02x%02x%02x'%c for c in palette]
            else:
                from print_modes import mode_palette
                palette,filaments=mode_palette(mode,count,self.scale_start,self.scale_end)
            self.rows=[previous.get(tuple(c)) or {'source':c,'color':filaments[i],'name':tk.StringVar(value=f'Filament {i+1}')} for i,c in enumerate(palette)]
            self.applied_count=count
            self.applied_mode=mode
            self.draw_rows()

    def count_changed(self,*args):
        if getattr(self,'restoring',False):return
        try:
            count=int(self.count.get())
            if 2<=count<=16 and count>(self.applied_count or 0) and not self.confirm_stages(count+int(self.border_enabled.get())):
                self.restoring=True
                self.count.set(str(self.applied_count or 6))
                self.restoring=False
                return
        except ValueError:pass
        # Handle arrows and typed values, and never export the previous palette.
        self.preview()

    def confirm_stages(self,total):
        return total<=8 or messagebox.askyesno('More than eight colors',
            f'This change would use {total} color stages, including the border.\n\n'
            'That exceeds eight filament slots. Your printer setup must support the additional colors or you must arrange manual swaps.\n\n'
            'Yes: proceed with the additional stage(s).\nNo: cancel this change and keep the previous palette.',parent=self.root)

    def border_changed(self):
        from print_palette import filament_slots
        if self.border_enabled.get() and not self.confirm_stages(len(filament_slots([r['color'] for r in self.rows]+[self.border_color])[0])):
            self.border_enabled.set(False)
        self.preview()

    def detect(self):
        try:
            self.sync_palette(reset=True)
            self.preview()
        except Exception as e:
            messagebox.showerror('Palette',str(e),parent=self.root)

    def draw_rows(self):
        for child in self.table.winfo_children(): child.destroy()
        try:
            ends,_=bands(len(self.rows),self.settings['base'],self.settings['depth'],float(self.layer.get()),float(self.first_layer.get()))
            counts=np.diff(np.r_[0,ends])
        except ValueError:
            counts=[1]*len(self.rows)
        for i,row in enumerate(self.rows):
            if 'layers' not in row: row['layers']=tk.StringVar(value=str(int(counts[i])))
            if self.mode_id()=='two_layers':row['layers'].set('1')
            ttk.Label(self.table,text=str(i+1)).grid(row=i,column=0)
            tk.Label(self.table,bg='#%02x%02x%02x'%row['source'],width=3).grid(row=i,column=1,padx=3)
            tk.Button(self.table,bg=row['color'],text=assignment_label(row['color']),wraplength=150,fg='black' if sum(int(row['color'][n:n+2],16) for n in (1,3,5))>380 else 'white',command=lambda n=i:self.assign(n)).grid(row=i,column=2,padx=3)
            ttk.Entry(self.table,textvariable=row['name'],width=15).grid(row=i,column=3)
            ttk.Button(self.table,text='↑',width=2,command=lambda n=i:self.move(n,-1)).grid(row=i,column=4)
            ttk.Button(self.table,text='↓',width=2,command=lambda n=i:self.move(n,1)).grid(row=i,column=5)
            ttk.Button(self.table,text='Remove',command=lambda n=i:self.remove(n),
                       state='disabled' if self.mode_id() in ('binary','two_layers') else 'normal').grid(row=i,column=6)
            ttk.Label(self.table,text='Layers').grid(row=i,column=7)
            ttk.Spinbox(self.table,from_=1,to=10000,width=6,textvariable=row['layers'],
                        state='disabled' if self.mode_id()=='two_layers' else 'normal').grid(row=i,column=8)

    def remove(self,i):
        if 'selection' not in self.rows[i] and sum('selection' not in r for r in self.rows)==1:
            messagebox.showinfo('Keep a base color','Keep at least one automatically assigned color.',parent=self.root);return
        if self.mode_id() in ('binary','two_layers'):
            messagebox.showinfo('Two-stage mode','Both stages are required in this mode.',parent=self.root);return
        if len(self.rows) <= 1:
            return
        self.rows.pop(i)
        self.draw_rows()
        self.preview()

    def assign(self,i):
        from print_palette import choose_print_color
        color = choose_print_color(self.root,self.rows,self.rows[i]['color'])
        if color:
            matches=[j for j,r in enumerate(self.rows) if j!=i and same_filament(r['color'],color)]
            if matches and self.mode_id()=='detected':
                target=min(matches,key=lambda j:abs(j-i))
                snapshot=self.snapshot()
                if messagebox.askyesno('Combine artwork stages?',
                    f'Stage {i+1} and stage {target+1} use the same filament but have different heights.\n\n'
                    f'Yes: move stage {i+1} regions to stage {target+1} at {snapshot[2][target]:.3f} mm and remove the duplicate row. Other surviving stage peaks are preserved using individual layer counts.\n\n'
                    'No: keep separate height stages sharing one filament slot.',parent=self.root):
                    from region_color import merge_rows
                    state=self.edit_state()
                    state['rows']=merge_rows(state['rows'],i,target,np.diff(np.r_[0,snapshot[1][:len(self.rows)]]))
                    state['count']=str(max(2,len(state['rows'])));state['applied_count']=int(state['count'])
                    state['custom_layers']=True;state['compact_options']={}
                    self.app.checkpoint();self.restore_project(state);self.preview()
                    return
            self.app.checkpoint()
            self.rows[i]['color'] = color
            if getattr(color,'filament',None):self.rows[i]['name'].set(color.filament['name'])
            self.draw_rows()
            self.preview()

    def pick_region(self):
        if self.mode_id()!='detected':
            messagebox.showinfo('Select detected image colors','Choose Detected image colors to add a source-color region.',parent=self.root);return
        from region_ui import RegionPicker
        return RegionPicker(self)

    def open_library(self):
        from filament_ui import FilamentLibrary
        return FilamentLibrary(self.root)

    def raise_connected(self):
        if self.mode_id()!='detected':
            messagebox.showinfo('Detected colors required','Choose Detected image colors to raise a connected color area.',parent=self.root);return
        try:
            from connected_height_ui import ConnectedHeightWindow
            return ConnectedHeightWindow(self)
        except ValueError as error:messagebox.showerror('Raise connected area',str(error),parent=self.root)

    def compact_relief(self):
        try:
            from nesting_ui import NestingWindow
            return NestingWindow(self)
        except Exception as error:messagebox.showerror('Compact relief',str(error),parent=self.root)

    def add_region(self,selection,source,filament):
        from region_color import validate_selection
        validate_selection(selection)
        if self.mode_id()=='detected':
            matches=[i for i,r in enumerate(self.rows) if same_filament(r['color'],filament)]
            if matches:
                from colors import labels
                from region_color import selection_mask
                snapshot=self.snapshot()
                ids=labels(self.image,snapshot[3],self.image.size,snapshot[6]['mapping'])
                mask=selection_mask(self.image,selection)
                # Prefer the matching stage already covering most of this area.
                target=max(matches,key=lambda i:(int(np.count_nonzero(ids[mask]==i)),i))
                compatible=bool(np.all(ids[mask]==target))
                combine=compatible or messagebox.askyesno('Combine with existing color stage?',
                    f'This color already exists in artwork stage {target+1}. The selected area currently uses different height stages.\n\n'
                    f'Yes: combine into stage {target+1} at {snapshot[2][target]:.3f} mm. This can raise or lower the selected details; no new stage is added.\n\n'
                    'No: add a separate height stage while sharing the same filament slot.',parent=self.root)
                if combine:
                    self.app.checkpoint()
                    order=1+max((e['order'] for r in self.rows for e in r.get('paint',[])),default=-1)
                    self.rows[target]['paint']=self.rows[target].get('paint',[])+[dict(selection=selection,order=order)]
                    self.preview()
                    return True
        if self.mode_id()!='detected' or len(self.rows)>=16:
            raise ValueError('Use Detected image colors with fewer than sixteen artwork stages.')
        if not self.custom_layers.get():
            bands(len(self.rows)+1,self.settings['base'],self.settings['depth'],float(self.layer.get()),float(self.first_layer.get()))
        from print_palette import filament_slots
        colors=[r['color'] for r in self.rows]+[filament]
        if self.border_enabled.get():colors.append(self.border_color)
        if not self.confirm_stages(len(filament_slots(colors)[0])):return False
        self.app.checkpoint()
        self.rows.append(dict(source=tuple(source),color=filament,name=tk.StringVar(value='Picked color'),layers=tk.StringVar(value='1'),selection=selection))
        self.applied_count=max(2,len(self.rows))
        self.restoring=True
        self.count.set(str(self.applied_count))
        self.restoring=False
        self.draw_rows();self.preview()
        return True

    def move(self,i,delta):
        j = i+delta
        if 0 <= j < len(self.rows):
            self.rows[i],self.rows[j] = self.rows[j],self.rows[i]
            self.draw_rows()
            self.preview()

    def snapshot(self):
        self.sync_palette()
        import math
        layer=float(self.layer.get())
        first=float(self.first_layer.get())
        infill=float(self.infill.get())
        if not math.isfinite(infill) or not 0<=infill<=100:
            raise ValueError('Sparse infill must be between 0 and 100%.')
        border=float(self.border_width.get()) if self.border_enabled.get() else 0.
        if self.border_enabled.get() and border<=0:
            raise ValueError('Enabled border width must be greater than zero.')
        if not math.isfinite(border) or border<0 or 2*border>=min(self.settings['width'],self.settings['height']):
            raise ValueError('Border must be less than half the shorter print dimension.')
        outline=float(self.outline_strength.get())
        if not math.isfinite(outline) or not 0<=outline<=1:raise ValueError('Outline strength must be between 0 and 1.')
        if border and self.settings.get('shape',{}).get('kind','Rectangle')!='Rectangle' and border<self.settings['pitch']:
            raise ValueError('For shaped reliefs, border width must be at least the detail spacing.')
        mapping=dict(shape=self.settings.get('shape'),framed=True,outline_strength=outline,color_metric=getattr(self,'color_metric','rgb'),mode=self.mode_id(),threshold=self.threshold.get(),contrast=self.tone_contrast.get(),invert=self.tone_invert.get())
        mapping['selections']={str(i):r['selection'] for i,r in enumerate(self.rows) if 'selection' in r}
        mapping['paint']=[dict(entry,stage=i) for i,r in enumerate(self.rows) for entry in r.get('paint',[])]
        mapping['sources']={str(i):r['sources'] for i,r in enumerate(self.rows) if 'sources' in r}
        from print_modes import validate_mapping,two_layer_schedule
        validate_mapping(mapping)
        if self.mode_id()=='two_layers':
            if border:raise ValueError('Turn off the border for exactly two physical print layers.')
            ends,heights=two_layer_schedule(layer,first)
        elif self.custom_layers.get():
            ends,heights=custom_bands([float(r['layers'].get()) for r in self.rows],self.settings['base'],layer,first)
        else:
            ends,heights=bands(len(self.rows),self.settings['base'],self.settings['depth'],layer,first)
        palette=[r['source'] for r in self.rows]
        filaments=[r['color'] for r in self.rows]
        names=[r['name'].get().strip() or f'Filament {i+1}' for i,r in enumerate(self.rows)]
        if border:
            matches=[i for i,c in enumerate(filaments) if same_filament(c,self.border_color)]
            if self.border_combined and matches:
                mapping['border_stage']=matches[-1]
            else:
                extra=border_layers(float(self.border_height.get()),layer)
                ends=np.append(ends,ends[-1]+extra)
                heights=np.append(heights,heights[-1]+extra*layer)
                filaments.append(self.border_color)
                names.append('Border')
        detail=float(self.surface_detail.get())
        if not math.isfinite(detail) or not 0<=detail<=1:raise ValueError('Surface detail must be 0 to 1.')
        options=dict(first=first,infill=infill,border=border,mapping=mapping,surface_detail=detail,border_merged='border_stage' in mapping)
        options.update(sculpt_enabled=self.sculpt_enabled.get() and self.mode_id()!='two_layers',sculpt_depth=self.sculpt_depth.get(),sculpt_smooth=self.sculpt_smooth.get())
        from surface import sculpt_options
        sculpt_options(options)
        return layer,ends,heights,palette,filaments,names,options

    def preview(self):
        try:
            layer,ends,heights,palette,filaments,names,options = self.snapshot()
            s = self.settings
            size = dimensions(s['width'],s['height'],s['pitch'])
            ids = bordered_labels(self.image,palette,size,s['width'],s['height'],options['border'],options['mapping'])
            pic = Image.fromarray(np.array([ImageColor.getrgb(c) for c in filaments],dtype=np.uint8)[ids])
            from shapes import cut_preview
            self.viewer.set_image(cut_preview(pic,s['width'],s['height'],s.get('shape')),s['width']/s['height'])
            from print_palette import filament_slots
            border_text=f'Border combined with stage {options["mapping"]["border_stage"]+1}.' if options['border_merged'] else ('Separate raised border.' if options['border'] else 'No border.')
            self.status.set(f'{len(filaments)} height stages; {len(filament_slots(filaments)[0])} unique filament slots. {border_text}\nSurface heights: '+', '.join(f'{h:.3f}' for h in heights)+' mm.\n'+
                            'Swap before layers: '+', '.join(str(int(n)+1) for n in ends[:-1])+f'. Total physical layers: {int(ends[-1])}.\n'+
                            ('Two-layer mode overrides base/depth and custom counts.' if self.mode_id()=='two_layers' else 'Base rounds up to a layer; relief rounds down to whole layers.'))
        except Exception as e:
            self.status.set(str(e))
        self.app.queue_history()

    def use_bundled(self):
        from creality_profiles import bundled_profiles
        self.load_profiles(bundled_profiles());self.remember()

    def load_profiles(self,path):
        try:
            from creality_profiles import Profiles
            self.profiles = Profiles(path)
            printers = self.profiles.printers()
            self.printer_box.config(values=printers)
            self.printer.set('')
            self.material.set('')
            saved=self.preferences.get('printer','')
            if saved in printers:
                self.printer.set(saved)
                options=self.profiles.materials(saved)
                self.material_box.config(values=options)
                material=self.preferences.get('material','')
                if material in options: self.material.set(material)
            from creality_profiles import bundled_profiles
            source='Bundled profiles' if self.profiles.root.resolve()==bundled_profiles().resolve() else 'External profiles'
            self.profile_label.config(text=f'{source}: {len(printers)} CFS printer profiles. Select your exact printer/hardware and material.')
        except Exception as e:
            self.profiles = None
            self.profile_label.config(text=str(e))

    def choose_profiles(self):
        path = filedialog.askdirectory(parent=self.root,title='Select resources/profiles/Creality')
        if path:
            self.load_profiles(path)
            self.remember()

    def update_materials(self,*args):
        options = self.profiles.materials(self.printer.get())
        self.material_box.config(values=options)
        self.material.set('')
        self.remember()

    def save(self,extension,native=False):
        if self.busy: return
        self.remember()
        try:
            snapshot = self.snapshot()
            profile_settings = None
            target='Creality Print / CFS'
            if native=='flash':
                from flash_ui import choose_settings,TARGET
                from print_palette import filament_slots
                profile_settings=choose_settings(self.root,len(filament_slots(snapshot[4])[0]),snapshot[0],snapshot[6]['first'])
                if profile_settings is None:return
                profile_settings['_relief_infill']=snapshot[6]['infill']
                target=TARGET
            elif native:
                if self.profiles is None:
                    raise ValueError('Creality Print profiles were not found.')
                from print_palette import filament_slots
                profile_settings = self.profiles.settings(self.printer.get(),self.material.get(),len(filament_slots(snapshot[4])[0]),snapshot[0])
                options=snapshot[6]
                profile_settings.update(_relief_first_layer=options['first'],_relief_infill=options['infill'])
        except Exception as e:
            messagebox.showerror('Settings',str(e),parent=self.root)
            return
        path = filedialog.asksaveasfilename(parent=self.root,defaultextension=extension,filetypes=[(extension[1:].upper(),'*'+extension)])
        if not path: return
        if Path(path).suffix.lower() != extension:
            messagebox.showerror('Filename',f'Use a {extension} filename.',parent=self.root)
            return
        self.busy = True
        for b in self.buttons: b.state(['disabled'])
        self.status.set('Generating color relief…')
        def run():
            try:
                layer,ends,heights,palette,filaments,names,options = snapshot
                s = self.settings
                if extension == '.txt':
                    Path(path).write_text(guide(names,filaments,ends,layer,options['first']),encoding='utf-8')
                else:
                    ids = bordered_labels(self.image,palette,dimensions(s['width'],s['height'],s['pitch']),s['width'],s['height'],options['border'],options['mapping'])
                    if extension == '.png':
                        __import__('shapes').cut_preview(Image.fromarray(np.array([ImageColor.getrgb(c) for c in filaments],dtype=np.uint8)[ids]),s['width'],s['height'],s.get('shape')).save(path)
                    else:
                        from surface import color_surface
                        vertices,faces,_ = make_mesh(self.image,**s,heights=color_surface(self.image,ids,s,snapshot))
                        if native:
                            from native_3mf import export_native
                            export_native(path,vertices,faces,None,target,filaments,names,ends,layer,profile_settings=profile_settings)
                        else:
                            export(path,vertices,faces,color_plan={'colors':filaments,'names':names,'heights':heights.tolist()})
                note = ('Native tool changes included. Open as a project, slice and verify the color sequence, then map filaments to AMS/CFS trays. Import/print verification is still required.' if native else 'Standard material colors only. Export the swap guide and add layer changes manually.')
                if native=='flash':note='Experimental Flash Studio project saved. Open as a project, slice, and verify toolheads 1–4 and their loaded filaments before printing.'
                self.events.put((True,f'Saved {path}\n{note}'))
            except Exception as e:
                self.events.put((False,str(e)))
        threading.Thread(target=run,daemon=True).start()

    def poll(self):
        try:
            ok,text = self.events.get_nowait()
            self.busy = False
            for b in self.buttons: b.state(['!disabled'])
            self.status.set(text)
            if not ok: messagebox.showerror('Export',text,parent=self.root)
        except queue.Empty: pass
        self.root.after(100,self.poll)
