import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import threading,queue
import numpy as np
from PIL import Image,ImageColor
from nesting import suggestions,plan,export_parts

class NestingWindow:
    def __init__(self,owner):
        self.owner=owner;self.image=owner.image.copy();self.settings=dict(owner.settings)
        self.snapshot=owner.snapshot();self.events=queue.Queue();self.busy=False
        self.root=tk.Toplevel(owner.root);self.root.title('Compact color relief — experimental')
        self.root.geometry('850x780')
        from ui_helpers import ScrollPage
        page=ScrollPage(self.root);frame=ttk.Frame(page.body,padding=14);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Compact color relief',font=('Segoe UI',17,'bold')).pack(anchor='w')
        ttk.Label(frame,text='Snapshot of your current palette. Nest compatible returns to the first filament color.\nExports aligned material STLs for one multipart print; CFS/AMS slicing is required.').pack(anchor='w')
        choices=self.snapshot[4][:-1] if self.snapshot[6]['border'] and not self.snapshot[6].get('border_merged') else self.snapshot[4]
        saved=owner.compact_options
        self.choices={i:tk.BooleanVar(self.root,value=i in saved.get('anchors',suggestions(choices))) for i in suggestions(choices)}
        if not self.choices:
            ttk.Label(frame,text='No nesting available: the first filament color must appear again with matching brightness direction.\nExample: Black → Green → White → Black → Blue → White. A palette with each color only once cannot nest.\nSurface detail is still available.',wraplength=760).pack(anchor='w',pady=6)
        for i,var in self.choices.items():
            ttk.Checkbutton(frame,text=f'Lower the run beginning at stage {i+1}: {self.snapshot[5][i]}',variable=var,command=self.preview).pack(anchor='w')
        ttk.Button(frame,text='Select all suggested returns',command=self.suggest).pack(anchor='w')
        self.texture=tk.StringVar(self.root,value=str(saved.get('texture',self.snapshot[6].get('surface_detail',0))))
        ttk.Label(frame,text='Surface detail (0 = flat stages, 1 = full brightness detail within each stage)').pack(anchor='w',pady=(8,0))
        ttk.Spinbox(frame,from_=0,to=1,increment=.1,textvariable=self.texture,width=8).pack(anchor='w')
        self.pitch=tk.StringVar(self.root,value=str(saved.get('pitch',self.settings['pitch'])))
        row=ttk.Frame(frame);row.pack(fill='x')
        ttk.Label(row,text='Detail spacing (mm)').pack(side='left')
        ttk.Entry(row,textvariable=self.pitch,width=8).pack(side='left',padx=5)
        ttk.Button(row,text='Fine 0.25 mm',command=lambda:self.pitch.set('0.25')).pack(side='left')
        ttk.Button(frame,text='Refresh comparison',command=self.preview).pack(anchor='w',pady=6)
        from preview_ui import ZoomPreview
        self.viewer=ZoomPreview(frame,height=260);self.viewer.pack(fill='both',expand=True)
        self.status=ttk.Label(frame,wraplength=760);self.status.pack(fill='x',pady=8)
        ttk.Button(frame,text='3D compact preview…',command=self.orbit).pack(fill='x',pady=3)
        self.export_button=ttk.Button(frame,text='Export aligned color parts ZIP…',command=self.export)
        self.export_button.pack(fill='x',pady=3)
        ttk.Label(frame,text='Experimental opaque-color nesting; filament translucency is not simulated.\nMultiple materials may share a layer. Existing height-only swap instructions do not apply.\nThese changes apply only to this window’s aligned color parts export.',wraplength=760).pack(anchor='w',pady=8)
        self.root.protocol('WM_DELETE_WINDOW',self.close)
        self.root.after(100,self.poll);self.preview()

    def inputs(self):
        settings=dict(self.settings,pitch=float(self.pitch.get()))
        anchors=[i for i,v in self.choices.items() if v.get()]
        texture=float(self.texture.get())
        if not np.isfinite(texture) or not 0<=texture<=1:raise ValueError('Surface detail must be 0 to 1.')
        return settings,anchors,texture

    def suggest(self):
        for v in self.choices.values():v.set(True)
        self.preview()

    def preview(self):
        try:
            settings,anchors,texture=self.inputs()
            ids,top,_=plan(self.image,settings,self.snapshot,anchors,texture)
            if self.owner.root.winfo_exists():
                self.owner.compact_options=dict(anchors=anchors,texture=texture,pitch=settings['pitch'])
                self.owner.app.queue_history()
            palette=np.array([ImageColor.getrgb(c) for c in self.snapshot[4]])
            self.viewer.set_image(Image.fromarray(palette[ids].astype(np.uint8)),settings['width']/settings['height'])
            old=float(self.snapshot[2][-1]);new=float(top.max())
            layers=1+round((new-self.snapshot[6]['first'])/self.snapshot[0])
            self.status.config(text=f'Original maximum {old:.2f} mm → compact maximum {new:.2f} mm. Reduction: {100*(old-new)/old:.1f}%. About {layers} physical layers.\nTop-color view shown; use 3D preview to inspect surface detail. Print time and waste must be checked in your slicer.')
        except Exception as error:self.status.config(text=str(error))

    def orbit(self):
        try:
            settings,anchors,texture=self.inputs()
            from orbit_ui import OrbitWindow
            from relief import make_mesh
            # Display-only reduced mesh with colors from source region ownership.
            preview=dict(settings,pitch=max(settings['pitch'],max(settings['width'],settings['height'])/160))
            ids,top,_=plan(self.image,preview,self.snapshot,anchors,texture)
            preview['pitch']=max(preview['width']/(top.shape[1]-1),preview['height']/(top.shape[0]-1))
            from relief import dimensions
            size=dimensions(preview['width'],preview['height'],preview['pitch'])
            resized=np.asarray(Image.fromarray(top.astype(np.float32)).resize(size,Image.Resampling.BILINEAR))
            v,f,_=make_mesh(self.image,**preview,heights=resized)
            labels=np.array(Image.fromarray(ids).resize(size,Image.Resampling.NEAREST))[::-1].ravel()
            stage=np.zeros(len(v),int);stage[:len(labels)]=labels
            colors=np.array([ImageColor.getrgb(c) for c in self.snapshot[4]])[stage[f[:,0]]]
            orbit=OrbitWindow(self.owner.app,model_provider=lambda:(v,f,colors))
            orbit.root.title('Compact relief — inspection preview')
            return orbit
        except Exception as error:messagebox.showerror('Compact preview',str(error),parent=self.root)

    def export(self):
        if self.busy:return
        try:
            settings,anchors,texture=self.inputs()
            from relief import dimensions
            dimensions(settings['width'],settings['height'],settings['pitch'])
        except Exception as error:messagebox.showerror('Settings',str(error),parent=self.root);return
        path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.zip',filetypes=[('Aligned material parts','*.zip')])
        if not path:return
        self.busy=True;self.export_button.state(['disabled']);self.status.config(text='Building and checking material parts…')
        def run():
            try:export_parts(path,self.image,settings,self.snapshot,anchors,texture);self.events.put(('ok',path))
            except Exception as error:self.events.put(('error',str(error)))
        threading.Thread(target=run,daemon=True).start()

    def poll(self):
        try:
            kind,text=self.events.get_nowait();self.busy=False;self.export_button.state(['!disabled'])
            self.status.config(text=('Saved aligned parts: ' if kind=='ok' else 'Export failed: ')+text)
        except queue.Empty:pass
        self.root.after(100,self.poll)

    def close(self):
        if self.busy:messagebox.showinfo('Export running','Wait for the export to finish.',parent=self.root)
        else:self.root.destroy()
