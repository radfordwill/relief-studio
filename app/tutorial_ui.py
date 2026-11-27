"""Nonmodal first-project walkthrough. Navigation never edits or exports work."""
import tkinter as tk
from tkinter import ttk, messagebox
from preferences import read_preferences, write_preferences

STEPS = [
    ('Open your image',
     'Choose a PNG, JPG or other supported image. Bold shapes and a small number of colors make a useful first test.\n\nUse Open image below, or Load sample to practice. Loading another image replaces your current work, so save an existing project first.\n\nThis tutorial stays open while you work. Back and Next only change the instructions; they do not perform or verify a step.',
     [('Open image…','open'),('Load sample','sample')]),
    ('Set the print size and backing',
     'In the main window, set Width in millimeters, then use Fit height to image aspect ratio. Check that both dimensions fit your printer bed.\n\nBase thickness is the solid backing. Relief depth is the raised detail above it. You can leave their defaults for a first experiment, then inspect the resulting thickness.\n\nDetail spacing controls mesh density: smaller values preserve finer detail but increase file size and export time.\n\nFor this walkthrough, set dimensions before first opening the color window: it takes a snapshot of these settings. An existing color window or saved color project keeps its own dimensions; changing main-window dimensions does not update that snapshot.',
     [('Show size controls','main')]),
    ('Detect colors and assign filaments',
     'Open Color detection / filament assignments. Choose the number of artwork colors you want. Detection updates when the count changes.\n\nClick Assign beside each row to match an actual filament color, and name it for easy identification. Arrange rows from bottom to top using the arrows.\n\nFor this first project, leave Use individual color layer counts unchecked. The app calculates the layer bands.\n\nThese colors approximate opaque filament; they do not predict translucency. Grayscale contrast/inversion affect grayscale exports, not the color relief.',
     [('Open filament assignments','colors')]),
    ('Select printer, material and layers',
     'In the color window, find Creality CFS project export. Use bundled profiles, then select your exact printer and nozzle/hardware configuration and a compatible material. Do not choose a different printer just to enable export.\n\nThe bundled set contains selected 0.4 mm profiles and PLA materials. Locate an external Creality profiles folder if yours is absent.\n\nSet regular layer height, first layer height and sparse infill in the color window. Choose values supported by your printer/profile; 0.08 mm is not supported by every profile. Export reports unsupported heights.\n\nA slicer installation is not needed to select bundled profiles or export the project. You still need a compatible slicer before printing.',
     [('Show printer and layer controls','colors')]),
    ('Check the preview and optional border',
     'Optionally enable Add raised border, then choose its width, color and height above the artwork. The border sits inside the print dimensions and adds a final color stage. Five artwork colors plus a border may therefore export six filament slots.\n\nClick Refresh preview and swap heights to check the color order and heights. Use 3D color relief preview below to inspect the backing and border. Left-drag orbits, right-drag pans, and the wheel zooms.\n\nThe 3D inspection mesh is simplified. Height exaggeration affects only its display. Refresh the 3D view after edits; export retains your selected detail spacing.',
     [('Show color controls','colors'),('3D color relief preview…','orbit')]),
    ('Save the editable project',
     'Use Save project below to store an editable .relief file. It contains the original image and your relief, color, border and profile selections.\n\nKeep this file for future edits. It is different from the printable 3MF you will export next. Projects are not autosaved; save again after later changes.\n\nLook for the saved-project message in the main window. Canceling the save dialog does not save a file. On another computer, you may need to select matching local printer profiles.',
     [('Save project…','project')]),
    ('Export the slicer project',
     'Use Export Creality CFS 3MF below. Choose a filename ending in .3mf, then wait for the color window to report Saved. Resolve any settings error and retry before continuing.\n\nThis is the native CFS export with printer profiles, filament stages, tool changes and supported process settings. The main window’s standard Export 3MF does not provide the same native CFS setup.\n\nYou now have two useful files: the editable .relief project and the .3mf project for the slicer. Clicking Next here does not mean an export succeeded.',
     [('Export Creality CFS 3MF…','export')]),
    ('Open in the slicer and inspect',
     'Open the exported .3mf in Creality Print as a project, keeping its project settings. This app does not launch or operate the slicer for you.\n\nBefore printing:\n\n• Confirm the selected printer, nozzle and bed dimensions.\n• Check regular/first layer height and sparse infill.\n• Slice and inspect the layer preview, including backing, border and color-change heights.\n• Map the project filament slots to the actual CFS trays you loaded.\n\nSave/send the sliced print using your normal printer workflow. The exported 3MF is not itself the final printer instructions.\n\nYou can reopen this walkthrough any time from Help > First Print Tutorial.',
     [('Open feature guide','help')]),
]

def save_startup_choice(disabled, path=None):
    data=read_preferences() if path is None else read_preferences(path)
    data['tutorial_startup']=not disabled
    if path is None:write_preferences(data)
    else:write_preferences(data,path)

class TutorialWindow:
    def __init__(self,app,steps=None,title='First Print Tutorial',startup=True):
        self.app=app;self.index=0
        self.steps=STEPS if steps is None else steps
        self.root=tk.Toplevel(app.root)
        self.root.title(title+' — Relief Studio')
        self.root.geometry('540x650');self.root.minsize(420,450)
        panel=ttk.Frame(self.root,padding=16);panel.pack(fill='both',expand=True)
        panel.columnconfigure(0,weight=1)
        panel.rowconfigure(1,weight=1)
        self.heading=ttk.Label(panel,font=('Segoe UI',15,'bold'),wraplength=470)
        self.heading.grid(row=0,column=0,sticky='ew',pady=(0,12))
        area=ttk.Frame(panel);area.grid(row=1,column=0,sticky='nsew')
        self.text=tk.Text(area,wrap='word',font=('Segoe UI',11),height=1,width=1,
                          padx=10,pady=10,borderwidth=0)
        scroll=ttk.Scrollbar(area,command=self.text.yview)
        scroll.pack(side='right',fill='y');self.text.pack(fill='both',expand=True)
        self.text.configure(yscrollcommand=scroll.set)
        self.actions=ttk.Frame(panel);self.actions.grid(row=2,column=0,sticky='ew',pady=12)
        self.disabled=tk.BooleanVar(value=read_preferences().get('tutorial_startup',True) is False)
        self.startup_option=ttk.Checkbutton(panel,text="Don't show at startup",variable=self.disabled,command=self.remember)
        self.startup_option.grid(row=3,column=0,sticky='w')
        if not startup:self.startup_option.grid_remove()
        self.nav=ttk.Frame(panel);self.nav.grid(row=4,column=0,sticky='ew',pady=(12,0))
        for column in range(3):self.nav.columnconfigure(column,weight=1,uniform='navigation')
        self.back=ttk.Button(self.nav,text='Back',width=8,command=lambda:self.move(-1))
        self.back.grid(row=0,column=0,sticky='ew')
        self.close_button=ttk.Button(self.nav,text='Close',width=8,command=self.root.destroy)
        self.close_button.grid(row=0,column=1,sticky='ew',padx=8)
        self.next=ttk.Button(self.nav,text='Next',width=8,command=lambda:self.move(1))
        self.next.grid(row=0,column=2,sticky='ew')
        self.root.bind('<Configure>',self.resize,add='+')
        self.show()
    def resize(self,event):
        if event.widget==self.root:self.heading.configure(wraplength=max(200,event.width-40))
    def remember(self):
        try:save_startup_choice(self.disabled.get())
        except OSError as error:messagebox.showerror('Tutorial preference',str(error),parent=self.root)
    def move(self,delta):
        if delta>0 and self.index==len(self.steps)-1:
            self.root.destroy();return
        self.index=max(0,min(len(self.steps)-1,self.index+delta));self.show()
    def show(self):
        title,body,actions=self.steps[self.index]
        self.heading.configure(text=f'Step {self.index+1} of {len(self.steps)}: {title}')
        self.text.configure(state='normal');self.text.delete('1.0','end');self.text.insert('1.0',body)
        self.text.configure(state='disabled');self.text.yview_moveto(0)
        for child in self.actions.winfo_children():child.destroy()
        for label,action in actions:
            ttk.Button(self.actions,text=label,command=lambda key=action:self.perform(key)).pack(fill='x',pady=3)
        self.back.configure(state='disabled' if self.index==0 else 'normal')
        self.next.configure(text='Finish' if self.index==len(self.steps)-1 else 'Next')
        # Reserve room for controls at larger Windows font scales. Only the
        # scrollable instruction row expands or shrinks with the window.
        self.root.update_idletasks()
        width=max(420,self.nav.winfo_reqwidth()+32,self.actions.winfo_reqwidth()+32,
                  self.startup_option.winfo_reqwidth()+32)
        height=max(450,self.heading.winfo_reqheight()+self.actions.winfo_reqheight()+
                   self.nav.winfo_reqheight()+self.startup_option.winfo_reqheight()+150)
        self.root.minsize(width,height)
    def perform(self,action):
        app=self.app
        if action=='help':app.help();return
        if action=='library':app.filament_library();return
        if action=='new':app.new_relief();return
        if app.busy or (app.active_color() and app.active_color().busy):
            messagebox.showinfo('Export in progress','Wait for the export to finish.',parent=self.root);return
        if action in ('open','sample'):
            if app.image is not None and not messagebox.askyesno('Replace current image?',
                    'Opening another image replaces your current work. Save it first if needed. Continue?',parent=self.root):return
            (app.open if action=='open' else app.sample)();return
        if action=='main':app.root.lift();return
        if app.image is None:
            messagebox.showinfo('Open an image','Complete Step 1 by opening an image or loading the sample.',parent=self.root);return
        if action=='project':app.save_project();return
        app.colors()
        window=app.active_color()
        if window is None:return
        if action=='colors':window.root.lift()
        elif action=='orbit':app.orbit(window)
        elif action=='export':window.save('.3mf',native=True)
