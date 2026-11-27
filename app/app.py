import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageTk, ImageDraw
from relief import open_image, heightmap, dimensions, make_mesh, export
from version import VERSION

class App:
    def __init__(self, root, startup_tutorial=True):
        self.root = root
        self.app_icon = ImageTk.PhotoImage(Image.open(Path(__file__).resolve().parent/'assets/relief-studio.png').resize((256,256),Image.Resampling.LANCZOS),master=root)
        root.iconphoto(True,self.app_icon)
        root.title('Relief Studio '+VERSION+' — Image to printable relief')
        from appearance import Appearance
        from preferences import read_preferences
        self.appearance=Appearance(root)
        self.dark_mode=tk.BooleanVar(value=read_preferences().get('appearance')=='dark')
        root.geometry('1050x760')
        root.minsize(820,650)
        menu=tk.Menu(root)
        file_menu=tk.Menu(menu,tearoff=False)
        file_menu.add_command(label='New relief…',accelerator='Ctrl+N',command=self.new_relief)
        file_menu.add_command(label='Open image…',command=self.open)
        file_menu.add_command(label='Import existing relief (STL / 3MF)…',command=self.import_mesh)
        file_menu.add_command(label='Reload original image',command=self.reload_original)
        file_menu.add_command(label='Open project…',command=self.open_project)
        self.recent_menu=tk.Menu(file_menu,tearoff=False,postcommand=self.refresh_recent)
        file_menu.add_cascade(label='Recent projects',menu=self.recent_menu)
        file_menu.add_command(label='Save project',command=self.save_project)
        file_menu.add_command(label='Save project as…',command=lambda:self.save_project(save_as=True))
        file_menu.add_separator()
        file_menu.add_command(label='Settings…',command=self.preferences)
        file_menu.add_command(label='Filament library…',command=self.filament_library)
        file_menu.add_command(label='Exit',command=self.close)
        menu.add_cascade(label='File',menu=file_menu)
        self.edit_menu=tk.Menu(menu,tearoff=False)
        self.edit_menu.add_command(label='Undo',accelerator='Ctrl+Z',command=self.undo)
        self.edit_menu.add_command(label='Redo',accelerator='Ctrl+Y',command=self.redo)
        menu.add_cascade(label='Edit',menu=self.edit_menu)
        view_menu=tk.Menu(menu,tearoff=False)
        view_menu.add_command(label='3D grayscale relief preview…',command=self.orbit)
        view_menu.add_checkbutton(label='Dark mode',variable=self.dark_mode,command=self.change_appearance)
        menu.add_cascade(label='View',menu=view_menu)
        help_menu=tk.Menu(menu,tearoff=False)
        help_menu.add_command(label='First Print Tutorial',command=self.tutorial)
        help_menu.add_command(label='Advanced Relief Tutorial',command=self.advanced_tutorial)
        help_menu.add_command(label='Feature guide',command=self.help)
        from updates import open_update_page
        help_menu.add_command(label='Check for updates',command=lambda:open_update_page(VERSION))
        help_menu.add_command(label='About Relief Studio',command=self.about)
        menu.add_cascade(label='Help',menu=help_menu)
        root.config(menu=menu)
        self.image = None
        self.original_image=None
        from history import History
        self.history=History(20)
        self.restoring=False
        self.history_pending=None
        self.project_path=None
        self.saved_color_state=None
        self.busy = False
        self.events = queue.Queue()
        self.pending = None
        self.values = {}
        self.shape = {}
        from ui_helpers import ScrollPage
        sidebar=ttk.Frame(root,width=330);sidebar.pack(side='left',fill='y');sidebar.pack_propagate(False)
        page=ScrollPage(sidebar);root.bind('<MouseWheel>',page.wheel,add='+')
        controls = ttk.Frame(page.body,padding=18)
        controls.pack(fill='x')
        ttk.Label(controls,text='Relief Studio',font=('Segoe UI',20,'bold')).pack(anchor='w')
        ttk.Label(controls,text='Community edition — all features included').pack(fill='x',pady=(0,8))
        image_actions=ttk.Frame(controls);image_actions.pack(fill='x')
        ttk.Button(image_actions,text='New relief…',command=self.new_relief).pack(side='left',fill='x',expand=True)
        ttk.Button(image_actions,text='Open image…',command=self.open).pack(side='left',fill='x',expand=True)
        ttk.Button(controls,text='Import existing relief (STL / 3MF)…',command=self.import_mesh).pack(fill='x',pady=3)
        ttk.Button(controls,text='Load sample',command=self.sample).pack(fill='x',pady=5)
        ttk.Button(controls,text='Filament library / personal colors…',command=self.filament_library).pack(fill='x',pady=3)
        ttk.Button(controls,text='Color detection / filament assignments…',command=self.colors).pack(fill='x')
        self.filename = ttk.Label(controls,text='No image selected',wraplength=240)
        self.filename.pack(anchor='w',pady=8)
        for key,label,default in [('width','Width (mm)',168),('height','Height (mm)',250),('depth','Relief depth (mm)',1.76),('base','Base thickness (mm)',.64),('contrast','Contrast (1 = original)',1),('pitch','Detail spacing (mm)',.25)]:
            ttk.Label(controls,text=label).pack(anchor='w',pady=(9,0))
            value = tk.StringVar(value=str(default))
            self.values[key] = value
            ttk.Entry(controls,textvariable=value).pack(fill='x')
            value.trace_add('write',self.schedule)
        self.invert = tk.BooleanVar()
        ttk.Checkbutton(controls,text='Invert heights',variable=self.invert,command=self.schedule).pack(anchor='w',pady=10)
        self.shape_button=ttk.Button(controls,text='Shape / image framing…',command=self.shape_framing)
        self.shape_button.pack(fill='x',pady=3)
        ttk.Button(controls,text='Fit height to image aspect ratio',command=self.fit).pack(fill='x')
        self.export_buttons = []
        for text,command in [('Export STL…',lambda:self.save('.stl')),('Export 3MF…',lambda:self.save('.3mf')),('Export heightmap PNG…',self.png)]:
            button = ttk.Button(controls,text=text,command=command)
            button.pack(fill='x',pady=(10,0))
            self.export_buttons.append(button)
        right = ttk.Frame(root,padding=18)
        right.pack(side='right',fill='both',expand=True)
        ttk.Label(right,text='Heightmap preview',font=('Segoe UI',16,'bold')).pack(anchor='w')
        ttk.Label(right,text='Black = base thickness • White = base + relief depth').pack(anchor='w',pady=6)
        from preview_ui import ZoomPreview
        self.viewer=ZoomPreview(right)
        self.viewer.pack(fill='both',expand=True)
        self.canvas=self.viewer.canvas
        self.status = tk.StringVar(value='Open an image or load the sample to begin.')
        ttk.Label(right,textvariable=self.status,wraplength=530).pack(fill='x',pady=12)
        ttk.Label(right,text='Brightness-based relief. Set filament changes in your slicer.',wraplength=530).pack(anchor='w')
        root.after(100,self.poll)
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.change_appearance(save=False)
        root.bind_all('<Control-z>',self.undo)
        root.bind_all('<Control-n>',self.new_relief)
        root.bind_all('<Control-y>',self.redo)
        root.bind_all('<Control-Shift-Z>',self.redo)
        for event in ('<KeyRelease>','<ButtonRelease-1>','<<ComboboxSelected>>'):
            root.bind_all(event,self.queue_history,add='+')
        self.reset_history()
        if startup_tutorial and read_preferences().get('tutorial_startup',True):
            root.after_idle(self.tutorial)

    def tutorial(self):
        existing=getattr(self,'tutorial_window',None)
        if existing is not None and existing.root.winfo_exists():
            existing.root.lift();return existing
        from tutorial_ui import TutorialWindow
        self.tutorial_window=TutorialWindow(self)
        return self.tutorial_window

    def advanced_tutorial(self):
        existing=getattr(self,'advanced_window',None)
        if existing is not None and existing.root.winfo_exists():existing.root.lift();return existing
        from tutorial_ui import TutorialWindow
        from advanced_tutorial import ADVANCED_STEPS
        self.advanced_window=TutorialWindow(self,steps=ADVANCED_STEPS,title='Advanced Relief Tutorial',startup=False)
        return self.advanced_window

    def new_relief(self,event=None):
        if self.busy or (self.active_color() and self.active_color().busy):
            messagebox.showinfo('Export in progress','Wait for the export to finish.',parent=self.root);return 'break'
        if self.image is not None:
            choice=messagebox.askyesnocancel('New relief','Save the current relief before starting a new one?\nYes: save first. No: discard current work. Cancel: keep working.',parent=self.root)
            if choice is None or (choice and not self.save_project()):return 'break'
        if self.active_color():self.active_color().root.destroy()
        self.saved_color_state=None;self.project_path=None;self.image=None;self.original_image=None;self.shape={}
        self.restoring=True
        try:
            for key,value in dict(width=168,height=250,depth=1.76,base=.64,contrast=1,pitch=.25).items():self.values[key].set(str(value))
            self.invert.set(False)
        finally:self.restoring=False
        if self.pending:self.root.after_cancel(self.pending);self.pending=None
        self.viewer.source=None;self.viewer.zoom=1.;self.viewer.canvas.delete('all')
        self.viewer.canvas.configure(scrollregion=(0,0,0,0))
        self.filename.config(text='No image selected')
        self.status.set('New relief ready. Open an image or load the sample to begin.')
        self.reset_history()
        return 'break'

    def edit_state(self):
        window=self.active_color()
        from copy import deepcopy
        color=window.edit_state() if window else deepcopy(self.saved_color_state)
        if color is not None:
            color['count']=str(color['count'])
            color.setdefault('applied_count',int(color['count']) if color['count'].isdigit() else 6)
        return dict(values={key:value.get() for key,value in self.values.items()},
                    invert=self.invert.get(),color=color,shape=dict(self.shape))

    def queue_history(self,event=None):
        if self.restoring or self.image is None:return
        if self.history_pending:self.root.after_cancel(self.history_pending)
        self.history_pending=self.root.after(350,self.checkpoint)

    def checkpoint(self):
        if self.history_pending:self.root.after_cancel(self.history_pending)
        self.history_pending=None
        if not self.restoring and self.image is not None:self.history.record(self.edit_state())
        self.update_undo_menu()

    def reset_history(self):
        if self.history_pending:self.root.after_cancel(self.history_pending)
        self.history_pending=None
        self.history.reset(self.edit_state());self.update_undo_menu()

    def update_undo_menu(self):
        self.edit_menu.entryconfig(0,state='normal' if self.history.past else 'disabled')
        self.edit_menu.entryconfig(1,state='normal' if self.history.future else 'disabled')

    def restore_edit(self,state):
        self.restoring=True
        try:
            for key,value in state['values'].items():self.values[key].set(value)
            self.invert.set(state['invert'])
            self.shape=dict(state.get('shape',{}))
            self.saved_color_state=state['color']
            if state['color'] is None:
                if self.active_color():self.active_color().root.destroy()
            else:
                if not self.active_color():self.colors()
                if self.active_color():self.active_color().restore_project(state['color'])
            self.schedule()
        finally:self.restoring=False
        self.update_undo_menu()

    def undo(self,event=None):
        if self.busy or (self.active_color() and self.active_color().busy):return 'break'
        self.checkpoint()
        state=self.history.undo()
        if state is not None:self.restore_edit(state)
        return 'break'

    def redo(self,event=None):
        if self.busy or (self.active_color() and self.active_color().busy):return 'break'
        self.checkpoint()
        state=self.history.redo()
        if state is not None:self.restore_edit(state)
        return 'break'

    def reload_original(self):
        if self.original_image is None:return
        if self.busy or (self.active_color() and self.active_color().busy):return
        self.checkpoint()
        self.image=self.original_image.copy()
        self.values['contrast'].set('1');self.invert.set(False)
        if not self.active_color() and self.saved_color_state:self.colors()
        if self.active_color():
            self.active_color().image=self.image.copy()
            self.active_color().tone_contrast.set('1')
            self.active_color().threshold.set('128')
            self.active_color().tone_invert.set(False)
            self.active_color().custom_layers.set(False)
            self.active_color().detect()
            self.active_color().viewer.fit()
        else:self.saved_color_state=None
        self.viewer.fit();self.schedule();self.checkpoint()
        self.status.set('Original stored image restored; contrast, inversion and palette edits reset. Undo is available.')

    def help(self):
        from help_ui import show_help
        return show_help(self.root)

    def filament_library(self):
        from filament_ui import FilamentLibrary
        return FilamentLibrary(self.root)

    def orbit(self,color_window=None):
        if self.image is None:
            messagebox.showinfo('3D preview','Open an image first.');return
        from orbit_ui import OrbitWindow
        return OrbitWindow(self,color_window)

    def change_appearance(self,save=True):
        mode='dark' if self.dark_mode.get() else 'light'
        self.appearance.apply(mode)
        if save:
            from preferences import read_preferences,write_preferences
            try:
                data=read_preferences();data['appearance']=mode;write_preferences(data)
            except OSError as error:
                messagebox.showerror('Save appearance',str(error),parent=self.root)

    def about(self):
        existing=getattr(self,'about_window',None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            return existing
        window=tk.Toplevel(self.root)
        self.about_window=window
        window.title('About Relief Studio')
        window.transient(self.root)
        window.resizable(False,False)
        frame=ttk.Frame(window,padding=20)
        frame.pack(fill='both',expand=True)
        ttk.Label(frame,image=self.app_icon).pack(pady=(0,12))
        ttk.Label(frame,text='Relief Studio '+VERSION,font=('Segoe UI',16,'bold')).pack()
        ttk.Label(frame,text='Community edition — GNU GPLv3.\nAlpha — under active development.\n\nCredit: Will Radford\nradford.will@gmail.com\n\nInspired by Whitney Collins.\n\nImage-to-relief printing with Creality CFS export.',justify='center').pack(pady=12)
        ttk.Button(frame,text='Close',command=window.destroy).pack()
        window.bind('<Escape>',lambda event:window.destroy())
        return window

    def preferences(self):
        from windows_integration import show_settings
        show_settings(self.root,self)

    def active_color(self):
        window=getattr(self,'color_window',None)
        return window if window is not None and window.root.winfo_exists() else None

    def remember_project(self,path):
        from recent_projects import remember
        try:remember(path)
        except OSError:self.status.set('Project opened/saved; recent list could not be stored.')

    def refresh_recent(self):
        from recent_projects import read_recent,clear
        self.recent_menu.delete(0,'end')
        paths=read_recent()
        for path in paths:
            label=Path(path).name+' — '+str(Path(path).parent)
            self.recent_menu.add_command(label=label,command=lambda p=path:self.open_recent(p))
        if paths:
            self.recent_menu.add_separator()
            self.recent_menu.add_command(label='Clear recent list',command=self.clear_recent)
        else:self.recent_menu.add_command(label='No recent projects',state='disabled')

    def clear_recent(self):
        from recent_projects import clear
        try:clear()
        except OSError as error:messagebox.showerror('Recent projects',str(error),parent=self.root)

    def open_recent(self,path):
        if self.busy or (self.active_color() and self.active_color().busy):return
        if not Path(path).is_file():
            if messagebox.askyesno('Project not found','This project was moved or deleted. Remove it from the recent list?',parent=self.root):
                from recent_projects import forget
                try:forget(path)
                except OSError as error:messagebox.showerror('Recent projects',str(error),parent=self.root)
            return
        if self.image is not None:
            choice=messagebox.askyesnocancel('Open recent project','Save the current relief before opening another project?',parent=self.root)
            if choice is None or (choice and not self.save_project()):return
        self.open_project(path)

    def save_project(self,save_as=False):
        if self.image is None:
            messagebox.showinfo('Project','Open an image first.');return
        try:
            from project import save_project
            window=self.active_color()
            color=window.project_state() if window else self.saved_color_state
            data=dict(version=1,settings=self.settings(),color=color)
            path=self.project_path if not save_as else None
            if not path: path=filedialog.asksaveasfilename(defaultextension='.relief',filetypes=[('Relief Studio project','*.relief')])
            if not path:return
            save_project(path,self.image,data)
            self.project_path=path
            self.remember_project(path)
            self.status.set(f'Saved complete project: {path}')
            return True
        except Exception as e: messagebox.showerror('Save project',str(e))

    def open_project(self, path=None):
        if self.busy or (self.active_color() and self.active_color().busy):
            messagebox.showinfo('Export in progress','Wait for the export to finish.');return
        if path is None:
            path=filedialog.askopenfilename(filetypes=[('Relief Studio project','*.relief')])
        if not path:return
        try:
            from project import load_project
            image,data=load_project(path)
            if self.active_color():self.active_color().root.destroy()
            self.image=image
            self.original_image=image.copy()
            self.project_path=path
            self.saved_color_state=data.get('color')
            self.shape=dict(data['settings'].get('shape',{}))
            for key,value in self.values.items():value.set(str(data['settings'][key]))
            self.invert.set(data['settings'].get('invert',False))
            self.filename.config(text=Path(path).name)
            self.schedule()
            if self.saved_color_state:self.colors()
            self.viewer.fit();self.reset_history()
            self.remember_project(path)
        except Exception as e:messagebox.showerror('Open project',str(e))

    def colors(self):
        if self.image is None:
            messagebox.showinfo('Open an image','Open an image first.')
            return
        try:
            from color_ui import ColorWindow
            self.settings()
            if hasattr(self,'color_window') and self.color_window.root.winfo_exists():
                self.color_window.root.lift()
                return
            self.color_window = ColorWindow(self)
            if self.saved_color_state:self.color_window.restore_project(self.saved_color_state)
            self.queue_history()
        except Exception as e:
            messagebox.showerror('Color relief',str(e))

    def close(self):
        if hasattr(self,'color_window') and self.color_window.root.winfo_exists() and self.color_window.busy:
            messagebox.showinfo('Export in progress','Please wait for the color export to finish.')
            return
        if self.busy:
            messagebox.showinfo('Export in progress','Please wait for the current export to finish.')
        else:
            self.root.destroy()

    def schedule(self,*args):
        if self.pending:
            self.root.after_cancel(self.pending)
        self.pending = self.root.after(180,self.preview)

    def shape_framing(self):
        try:
            from shape_ui import show
            return show(self)
        except Exception as error:
            messagebox.showerror('Shape / image framing',str(error),parent=self.root)

    def settings(self):
        try:
            values = {key:float(value.get()) for key,value in self.values.items()}
            dimensions(values['width'],values['height'],values['pitch'])
            import math
            if not all(math.isfinite(v) for v in values.values()) or values['base'] <= 0 or values['depth'] < 0 or not 0 <= values['contrast'] <= 10:
                raise ValueError('Use base > 0, depth ≥ 0 and contrast between 0 and 10.')
            from shapes import validate_shape
            validate_shape(self.shape,values["width"],values["height"])
            return dict(values,invert=self.invert.get(),shape=dict(self.shape))
        except ValueError as e:
            raise ValueError(f'Check the settings: {e}') from e

    def import_mesh(self):
        if self.busy or (self.active_color() and self.active_color().busy):return
        existing=getattr(self,'mesh_import_window',None)
        if existing is not None and existing.root.winfo_exists():existing.root.lift();return
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('Relief meshes','*.stl *.3mf')])
        if path:
            from mesh_import_ui import MeshImportWindow
            self.mesh_import_window=MeshImportWindow(self,path)

    def open(self):
        if self.busy or (self.active_color() and self.active_color().busy):
            messagebox.showinfo('Export in progress','Wait for the export to finish.');return
        path = filedialog.askopenfilename(filetypes=[('Images','*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.heic *.heif *.hif'),('All files','*.*')])
        if path:
            try:
                image = open_image(path)
                if self.active_color():self.active_color().root.destroy()
                self.saved_color_state=None;self.project_path=None
                self.image = image
                self.original_image=image.copy()
                self.filename.config(text=Path(path).name)
                self.schedule()
                self.viewer.fit();self.reset_history()
            except Exception as e:
                messagebox.showerror('Could not open image',str(e))

    def sample(self):
        if self.busy or (self.active_color() and self.active_color().busy):
            messagebox.showinfo('Export in progress','Wait for the export to finish.');return
        if self.active_color():self.active_color().root.destroy()
        self.saved_color_state=None;self.project_path=None
        self.image = Image.linear_gradient('L').resize((400,600)).convert('RGB')
        draw = ImageDraw.Draw(self.image)
        draw.rectangle((30,30,370,570),outline='white',width=12)
        draw.ellipse((70,160,330,420),fill='#aaaaaa',outline='black',width=15)
        draw.text((140,280),'RELIEF',fill='white',stroke_width=1)
        self.original_image=self.image.copy()
        self.filename.config(text='Built-in sample')
        self.schedule()
        self.viewer.fit();self.reset_history()

    def fit(self):
        if self.image is not None:
            try:
                self.values['height'].set(f'{float(self.values["width"].get())*self.image.height/self.image.width:.3f}')
            except ValueError:
                messagebox.showerror('Invalid width','Enter a valid width first.')

    def preview(self):
        self.pending = None
        if self.image is None:
            return
        try:
            settings = self.settings()
            scale=min(1.,2048/max(self.image.size))
            size=tuple(max(1,round(n*scale)) for n in self.image.size)
            from shapes import frame_image,cut_preview
            size=(max(3,round(800*settings['width']/max(settings['width'],settings['height']))),max(3,round(800*settings['height']/max(settings['width'],settings['height']))))
            pic=heightmap(frame_image(self.image,size,settings['width'],settings['height'],settings.get('shape')),settings['contrast'],settings['invert'])
            pic=cut_preview(pic,settings['width'],settings['height'],settings.get('shape'))
            self.viewer.set_image(pic,settings['width']/settings['height'])
            nx,ny = dimensions(settings['width'],settings['height'],settings['pitch'])
            if not self.busy:
                self.status.set(f'{nx} × {ny} surface samples. Maximum possible thickness: {settings["base"]+settings["depth"]:.3f} mm. Smaller detail spacing preserves more detail but uses more memory.')
        except ValueError as e:
            if not self.busy:
                self.status.set(str(e))

    def png(self):
        if self.image is None:
            messagebox.showinfo('Open an image','Open an image first.')
            return
        try:
            s = self.settings()
            path = filedialog.asksaveasfilename(defaultextension='.png',filetypes=[('PNG heightmap','*.png')])
            if path:
                from shapes import frame_image,cut_preview
                pic=heightmap(frame_image(self.image,dimensions(s['width'],s['height'],s['pitch']),s['width'],s['height'],s.get('shape')),s['contrast'],s['invert'])
                cut_preview(pic,s['width'],s['height'],s.get('shape')).save(path,format='PNG')
                self.status.set(f'Saved heightmap: {path}')
        except Exception as e:
            messagebox.showerror('Could not export PNG',str(e))

    def save(self,extension):
        if self.image is None:
            messagebox.showinfo('Open an image','Open an image first.')
            return
        if self.busy:
            return
        try:
            settings = self.settings()
        except ValueError as e:
            messagebox.showerror('Invalid settings',str(e))
            return
        path = filedialog.asksaveasfilename(defaultextension=extension,filetypes=[(extension[1:].upper(),'*'+extension)])
        if not path:
            return
        source = self.image.copy()
        self.busy = True
        for button in self.export_buttons:
            button.state(['disabled'])
        self.status.set('Building and checking the solid mesh…')
        def run():
            try:
                vertices,faces,_ = make_mesh(source,**settings)
                export(path,vertices,faces)
                self.events.put((True,f'Saved {path}\n{len(faces):,} triangles; closed mesh and winding checks passed.'))
            except Exception as e:
                self.events.put((False,str(e)))
        threading.Thread(target=run,daemon=True).start()

    def poll(self):
        try:
            ok,text = self.events.get_nowait()
            self.busy = False
            for button in self.export_buttons:
                button.state(['!disabled'])
            self.status.set(text)
            if not ok:
                messagebox.showerror('Export failed',text)
        except queue.Empty:
            pass
        self.root.after(100,self.poll)

if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
