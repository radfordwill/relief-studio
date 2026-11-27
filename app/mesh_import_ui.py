"""Review mesh conversion before replacing the working image."""
import queue
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from preview_ui import ZoomPreview
from mesh_import import read_mesh,analyze

class MeshImportWindow:
    def __init__(self,app,path):
        self.app=app;self.path=Path(path);self.result=None;self.original=None;self.busy=False;self.events=queue.Queue()
        self.root=tk.Toplevel(app.root);self.root.title('Import existing relief — review conversion');self.root.geometry('850x720')
        bar=ttk.Frame(self.root,padding=12);bar.pack(fill='x')
        ttk.Label(bar,text=self.path.name).pack(anchor='w')
        ttk.Label(bar,text='Rectangular, flat-backed solids only. Original file remains unchanged.').pack(anchor='w')
        controls=ttk.Frame(bar);controls.pack(fill='x',pady=8)
        self.up=tk.StringVar(value='Auto');self.pitch=tk.StringVar(value='0.25')
        ttk.Label(controls,text='Up direction').pack(side='left')
        ttk.Combobox(controls,textvariable=self.up,values=('Auto','+Z','-Z','+X','-X','+Y','-Y'),state='readonly',width=7).pack(side='left',padx=5)
        ttk.Label(controls,text='Detail spacing (mm)').pack(side='left')
        ttk.Entry(controls,textvariable=self.pitch,width=8).pack(side='left',padx=5)
        self.analyze_button=ttk.Button(controls,text='Analyze / refresh',command=self.start);self.analyze_button.pack(side='left')
        self.viewer=ZoomPreview(self.root);self.viewer.pack(fill='both',expand=True,padx=12)
        self.info=tk.StringVar(value='Analyzing…');ttk.Label(self.root,textvariable=self.info,wraplength=800).pack(fill='x',padx=12,pady=10)
        actions=ttk.Frame(self.root,padding=12);actions.pack(fill='x')
        self.copy_button=ttk.Button(actions,text='Save unchanged original copy…',command=self.copy_original);self.copy_button.pack(side='left')
        self.apply_button=ttk.Button(actions,text='Use heightmap as new relief',command=self.apply);self.apply_button.pack(side='right')
        self.root.after(100,self.poll);self.start()

    def start(self):
        if self.busy:return
        try:pitch=float(self.pitch.get())
        except ValueError:messagebox.showerror('Detail spacing','Enter a positive number.',parent=self.root);return
        up=self.up.get();self.busy=True;self.result=None
        for b in (self.analyze_button,self.apply_button,self.copy_button):b.state(['disabled'])
        self.info.set('Checking mesh and sampling surface…')
        def run():
            try:
                v,f,notes,data=read_mesh(self.path)
                result=analyze(v,f,pitch,up)
                self.events.put((result,notes,data,None))
            except Exception as e:self.events.put((None,None,None,str(e)))
        threading.Thread(target=run,daemon=True).start()

    def poll(self):
        try:
            result,notes,data,error=self.events.get_nowait();self.busy=False;self.analyze_button.state(['!disabled'])
            if error:self.info.set(error)
            else:
                self.result=result;self.original=data;self.reviewed=(self.pitch.get(),self.up.get())
                self.viewer.set_image(result['image'],result['width']/result['height'])
                levels=result['levels'];bands=', '.join(f'{z:.3f}' for z in levels[:16])
                self.info.set(f"Up: {result['up']} • {result['width']:.2f} × {result['height']:.2f} mm\n"
                    f"Estimated base: {result['base']:.3f} mm • Relief depth: {result['depth']:.3f} mm\n"
                    f"Significant surface heights (not filament stages): {bands or 'No broad plateaus'}{' …' if len(levels)>16 else ''}\n"
                    f"Conversion samples the surface and uses an 8-bit heightmap (height step {result['quantization']:.5f} mm). Sharp steps may soften. Borders remain part of the geometry; they are not separated.\n"+' '.join(notes))
                self.apply_button.state(['!disabled']);self.copy_button.state(['!disabled'])
        except queue.Empty:pass
        if self.root.winfo_exists():self.root.after(100,self.poll)

    def copy_original(self):
        if self.original is None:return
        path=filedialog.asksaveasfilename(parent=self.root,initialfile=self.path.stem+'-original'+self.path.suffix,defaultextension=self.path.suffix,filetypes=[('Original mesh','*'+self.path.suffix)])
        if path:
            try:Path(path).write_bytes(self.original)
            except OSError as e:messagebox.showerror('Save copy',str(e),parent=self.root)

    def apply(self):
        if self.result is None:return
        if self.app.busy or (self.app.active_color() and self.app.active_color().busy):
            messagebox.showinfo('Export in progress','Wait for the export to finish.',parent=self.root);return
        if self.reviewed!=(self.pitch.get(),self.up.get()):
            messagebox.showinfo('Refresh preview','Click Analyze / refresh before applying changed settings.',parent=self.root);return
        if not messagebox.askyesno('Convert existing relief','Use this sampled heightmap as a new editable relief? Geometry will be rebuilt when exported. Original colors and printer settings are not transferred. Your original file remains unchanged.',parent=self.root):return
        self.app.new_relief()
        if self.app.image is not None:return
        r=self.result;self.app.restoring=True
        try:
            self.app.image=r['image'].copy();self.app.original_image=r['image'].copy()
            for k in ('width','height','base','depth','pitch'):self.app.values[k].set(str(r[k]))
            self.app.values['contrast'].set('1');self.app.invert.set(False)
        finally:self.app.restoring=False
        self.app.filename.config(text=f'Imported heightmap: {self.path.name}')
        self.app.schedule();self.app.viewer.fit();self.app.reset_history()
        self.root.destroy()
