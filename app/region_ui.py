"""Pick a source color and review its selected pixels before adding a stage."""
import tkinter as tk
from tkinter import ttk,colorchooser,messagebox
import numpy as np
from PIL import Image,ImageTk
from region_color import selection_mask
from filament_records import filament_label

class RegionPicker:
    def __init__(self,owner):
        self.owner=owner
        self.root=tk.Toplevel(owner.root);self.root.title('Add color from image')
        self.root.transient(owner.root)
        self.root.geometry('1000x720');self.root.minsize(820,560)
        self.point=None;self.filament='#ffff00';self.assigned=False
        self.tolerance=tk.StringVar(self.root,value='35')
        self.scope=tk.StringVar(self.root,value='all')
        from ui_helpers import ScrollPage
        side=ttk.Frame(self.root,width=390);side.pack(side='right',fill='y');side.pack_propagate(False)
        page=ScrollPage(side);frame=ttk.Frame(page.body,padding=12);frame.pack(fill='both',expand=True)
        self.root.bind('<MouseWheel>',page.wheel,add='+')
        image_area=ttk.Frame(self.root,padding=12);image_area.pack(side='left',fill='both',expand=True)
        ttk.Label(image_area,text='Click to select • Drag to pan • Magenta marks selected pixels',wraplength=450).pack(fill='x')
        self.small=owner.image.convert('RGB').copy()
        from preview_ui import ZoomPreview
        self.viewer=ZoomPreview(image_area,on_pick=self.pick_point)
        self.viewer.pack(fill='both',expand=True,pady=8)
        self.canvas=self.viewer.canvas
        self.show(self.small)
        controls=ttk.Frame(frame);controls.pack(fill='x')
        ttk.Label(controls,text='Tolerance (0–255)').pack(side='left')
        ttk.Spinbox(controls,from_=0,to=255,textvariable=self.tolerance,width=6).pack(side='left')
        ttk.Radiobutton(frame,text='All matching areas',variable=self.scope,value='all',command=self.refresh).pack(anchor='w')
        ttk.Radiobutton(frame,text='Only the connected area I clicked',variable=self.scope,value='connected',command=self.refresh).pack(anchor='w')
        ttk.Button(frame,text='Preview selection',command=self.refresh).pack(fill='x')
        self.color_button=tk.Button(frame,text='Assign filament: '+self.filament,bg=self.filament,command=self.choose)
        self.color_button.pack(fill='x',pady=4)
        self.filament_note=ttk.Label(frame,text=filament_label(self.filament),wraplength=460)
        self.filament_note.pack(fill='x')
        self.auto_match=tk.BooleanVar(self.root,value=True)
        self.personal_match=tk.BooleanVar(self.root,value=False)
        ttk.Checkbutton(frame,text='Automatically match sampled color',variable=self.auto_match,command=self.match_sample).pack(anchor='w')
        ttk.Checkbutton(frame,text='Use starred personal filaments for automatic matching',variable=self.personal_match,command=lambda:(self.auto_match.set(True),self.match_sample())).pack(anchor='w')
        self.status=ttk.Label(frame,text='Choose an area to begin.');self.status.pack()
        bar=ttk.Frame(frame);bar.pack(fill='x',pady=6)
        ttk.Button(bar,text='Cancel',command=self.root.destroy).pack(side='left')
        ttk.Button(bar,text='Apply color',command=self.apply).pack(side='right')
        ttk.Label(frame,text='Matching colors can join an existing height stage.\nChanges in height require confirmation. New colors add a top stage.\nRe-detecting colors or changing print mode clears manual selections.').pack()

    def show(self,image):
        from shapes import cut_preview
        s=self.owner.settings
        self.viewer.set_image(cut_preview(image,s["width"],s["height"],s.get("shape")))

    def selection(self):
        if self.point is None: raise ValueError('Click a color in the original image first.')
        return dict(point=self.point,tolerance=float(self.tolerance.get()),scope=self.scope.get())

    def pick(self,event):
        self.pick_point((event.x/max(1,self.small.width-1),event.y/max(1,self.small.height-1)))

    def pick_point(self,point):
        from shapes import contains
        s=self.owner.settings
        if not contains(point[0]*s["width"],point[1]*s["height"],s["width"],s["height"],s.get("shape")):return
        self.point=[min(1,max(0,value)) for value in point]
        x=round(self.point[0]*(self.owner.image.width-1));y=round(self.point[1]*(self.owner.image.height-1))
        self.source=self.owner.image.convert('RGB').getpixel((x,y))
        if self.auto_match.get():self.match_sample()
        elif not self.assigned:self.filament='#%02x%02x%02x'%self.source
        if not self.auto_match.get():
            self.color_button.config(text='Assign filament: '+self.filament,bg=self.filament)
            self.filament_note.config(text=filament_label(self.filament))
        self.refresh()

    def refresh(self):
        try:
            mask=selection_mask(self.owner.image,self.selection())
            smallmask=np.asarray(Image.fromarray(mask).resize(self.small.size,Image.Resampling.NEAREST))
            picture=np.array(self.small);picture[smallmask]=[255,0,255]
            self.show(Image.fromarray(picture))
            self.status.config(text=f'{mask.mean():.2%} of original pixels selected.')
        except ValueError as error:self.status.config(text=str(error))

    def choose(self):
        from print_palette import choose_print_color
        color=choose_print_color(self.root,self.owner.rows,self.filament,'Paint: use a print color',target=getattr(self,'source',self.filament))
        if color:
            self.assigned=True
            self.auto_match.set(False)
            self.filament=color;self.color_button.config(text='Assign filament: '+color,bg=color)
            self.filament_note.config(text=filament_label(color))

    def match_sample(self):
        if self.point is None or not self.auto_match.get():return
        from print_palette import closest_color
        color=closest_color(self.owner.rows,self.source)
        note=None
        if self.personal_match.get():
            from filament_library import load_library,personal_suggestions
            from filament_records import FilamentColor
            try:
                records=personal_suggestions(load_library(),self.source,limit=1)
                if records:color=FilamentColor(records[0]['color'],records[0])
                else:note='No starred filaments yet; using the closest assigned color.'
            except (OSError,ValueError) as error:
                self.filament_note.config(text=str(error));return
        if color:
            self.filament=color;self.assigned=True
            self.color_button.config(text=('Closest personal filament: ' if self.personal_match.get() and not note else 'Closest assigned filament: ')+color,bg=color)
            self.filament_note.config(text=note or filament_label(color))

    def apply(self):
        try:
            selection=self.selection()
            selection_mask(self.owner.image,selection)
            if self.owner.add_region(selection,self.source,self.filament):self.root.destroy()
        except ValueError as error:messagebox.showerror('Color selection',str(error),parent=self.root)
