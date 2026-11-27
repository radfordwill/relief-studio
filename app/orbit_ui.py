"""Small software-rendered inspection mesh; never modifies export geometry."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageColor, ImageTk
from relief import dimensions, make_mesh

def preview_mesh(image, settings, color_snapshot=None, resolution=200):
    options=dict(settings)
    if resolution not in (100,200,400):raise ValueError('Unsupported preview resolution.')
    options['pitch']=max(options['pitch'],max(options['width'],options['height'])/resolution)
    colors=None
    if color_snapshot is not None:
        from colors import bordered_labels
        _,_,heights,palette,filaments,_,extra=color_snapshot
        ids=bordered_labels(image,palette,dimensions(options['width'],options['height'],options['pitch']),
                            options['width'],options['height'],extra['border'],extra.get('mapping'))
        from surface import color_surface
        vertices,faces,_=make_mesh(image,**options,heights=color_surface(image,ids,options,color_snapshot))
        stage=np.searchsorted(heights[:-1]+1e-9,vertices[faces,2].mean(axis=1))
        colors=np.array([ImageColor.getrgb(c) for c in filaments],dtype=np.uint8)[stage]
    else:
        vertices,faces,_=make_mesh(image,**options)
    if colors is None:colors=np.tile([180,193,207],(len(faces),1))
    return vertices,faces,colors

def render_model(vertices,faces,colors,size,yaw=35,elevation=35,zoom=1,pan=(0,0),exaggeration=1,side_light=False):
    width,height=size
    points=vertices.copy()
    points[:,2]*=exaggeration
    points-=(points.min(axis=0)+points.max(axis=0))/2
    yaw,elevation=math.radians(yaw),math.radians(elevation)
    right=np.array([math.cos(yaw),math.sin(yaw),0])
    up=np.array([-math.sin(yaw)*math.sin(elevation),math.cos(yaw)*math.sin(elevation),math.cos(elevation)])
    toward=np.cross(right,up)
    projected=np.column_stack((points@right,points@up,points@toward))
    # Use a stable bounding sphere so rotating does not make the object pulse in size.
    extent=max(float(np.linalg.norm(np.ptp(points,axis=0))),1e-9)
    scale=.85*min(width,height)/extent*zoom
    screen=np.column_stack((width/2+projected[:,0]*scale+pan[0],height/2-projected[:,1]*scale+pan[1]))
    tri=points[faces]
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    lengths=np.linalg.norm(normals,axis=1)
    normals/=np.maximum(lengths[:,None],1e-12)
    visible=np.flatnonzero(normals@toward>1e-8)
    depth=projected[faces,2].mean(axis=1)
    visible=visible[np.argsort(depth[visible],kind='stable')]
    light=(toward*.2+up*.25-right) if side_light else (toward*.8+up*.6-right*.35);light/=np.linalg.norm(light)
    shade=.3+.7*np.maximum(0,normals@light)
    shaded=np.uint8(np.clip(colors*shade[:,None],0,255))
    result=Image.new('RGB',size,'#202831');draw=ImageDraw.Draw(result)
    for index in visible:
        poly=screen[faces[index]]
        if poly[:,0].max()<0 or poly[:,1].max()<0 or poly[:,0].min()>width or poly[:,1].min()>height:continue
        draw.polygon([tuple(p) for p in poly],fill=tuple(shaded[index]))
    return result

class OrbitWindow:
    def __init__(self,app,color_window=None,model_provider=None):
        import tkinter as tk
        from tkinter import ttk,messagebox
        self.app=app;self.color_window=color_window;self.model=None;self.pending=None
        self.model_provider=model_provider
        self.yaw=35;self.elevation=35;self.zoom=1.;self.pan=[0.,0.];self.drag=None
        self.root=tk.Toplevel(app.root)
        self.root.title('3D relief preview — '+('filament colors' if color_window else 'grayscale relief'))
        self.root.geometry('920x700');self.root.minsize(640,480)
        toolbar=ttk.Frame(self.root,padding=10);toolbar.pack(fill='x')
        ttk.Button(toolbar,text='Refresh 3D preview',command=self.refresh).pack(side='left',padx=3)
        for name in ('Top','Front','Side','Isometric'):
            ttk.Button(toolbar,text=name,command=lambda n=name:self.preset(n)).pack(side='left',padx=3)
        ttk.Button(toolbar,text='Fit',command=self.fit).pack(side='left',padx=3)
        options=ttk.Frame(self.root,padding=(10,0));options.pack(fill='x')
        ttk.Label(options,text='Height exaggeration (preview only):').pack(side='left')
        self.exaggeration=tk.StringVar(value='1')
        chooser=ttk.Combobox(options,textvariable=self.exaggeration,values=['1','2','5','10','20'],width=5,state='readonly')
        chooser.pack(side='left',padx=8);chooser.bind('<<ComboboxSelected>>',self.schedule)
        ttk.Label(options,text='Detail:').pack(side='left')
        self.quality=tk.StringVar(value='Detailed')
        quality=ttk.Combobox(options,textvariable=self.quality,values=['Fast','Detailed','Fine'],width=10,state='readonly')
        quality.pack(side='left',padx=8);quality.bind('<<ComboboxSelected>>',lambda event:self.refresh())
        self.side_light=tk.BooleanVar(value=False)
        ttk.Checkbutton(options,text='Side lighting',variable=self.side_light,command=self.schedule).pack(side='left',padx=8)
        self.canvas=tk.Canvas(self.root,background='#202831',highlightthickness=0)
        self.canvas.pack(fill='both',expand=True,padx=10,pady=10)
        self.status=tk.StringVar()
        ttk.Label(self.root,textvariable=self.status,wraplength=850).pack(fill='x',padx=10)
        ttk.Label(self.root,text='Left-drag: orbit  •  Right-drag: pan  •  Wheel: zoom  •  Refresh after editing settings',padding=10).pack()
        self.canvas.bind('<Configure>',self.schedule)
        self.canvas.bind('<ButtonPress-1>',lambda e:self.start(e,'orbit'))
        self.canvas.bind('<ButtonPress-3>',lambda e:self.start(e,'pan'))
        self.canvas.bind('<B1-Motion>',self.motion);self.canvas.bind('<B3-Motion>',self.motion)
        self.canvas.bind('<ButtonRelease-1>',self.release);self.canvas.bind('<ButtonRelease-3>',self.release)
        self.canvas.bind('<MouseWheel>',self.wheel)
        self.root.protocol('WM_DELETE_WINDOW',self.close)
        self.refresh()
    def refresh(self):
        from tkinter import messagebox
        try:
            resolution={'Fast':100,'Detailed':200,'Fine':400}[self.quality.get()]
            self.fast_model=None
            if self.model_provider is not None:
                model=self.model_provider()
            elif self.color_window is not None:
                if not self.color_window.root.winfo_exists():
                    raise ValueError('Reopen 3D preview from the color assignment window to refresh this view.')
                window=self.color_window
                snapshot=window.snapshot()
                model=preview_mesh(window.image,window.settings,snapshot,resolution)
                self.fast_model=preview_mesh(window.image,window.settings,snapshot,100) if resolution>100 else model
            else:
                if self.app.image is None:raise ValueError('Open an image first.')
                model=preview_mesh(self.app.image,self.app.settings(),resolution=resolution)
                self.fast_model=preview_mesh(self.app.image,self.app.settings(),resolution=100) if resolution>100 else model
            self.model=model
            vertices,faces,_=model
            self.description=f'{self.quality.get()} inspection mesh: {len(faces):,} triangles. Actual size: {np.ptp(vertices[:,0]):.2f} × {np.ptp(vertices[:,1]):.2f} × {vertices[:,2].max():.2f} mm.'
            self.schedule()
        except Exception as error:
            messagebox.showerror('3D preview',str(error),parent=self.root)
    def preset(self,name):
        self.yaw,self.elevation={'Top':(0,90),'Front':(0,0),'Side':(90,0),'Isometric':(35,35)}[name]
        self.fit()
    def fit(self):
        self.zoom=1.;self.pan=[0.,0.];self.schedule()
    def start(self,event,mode):self.drag=(event.x,event.y,mode)
    def release(self,event=None):
        self.drag=None;self.schedule()
    def motion(self,event):
        if self.drag is None:return
        x,y,mode=self.drag;dx,dy=event.x-x,event.y-y
        if mode=='orbit':
            self.yaw=(self.yaw-dx*.6)%360
            self.elevation=max(-90,min(90,self.elevation+dy*.6))
        else:self.pan[0]+=dx;self.pan[1]+=dy
        self.drag=(event.x,event.y,mode);self.schedule()
    def wheel(self,event):
        self.zoom=max(.2,min(12,self.zoom*(1.2 if event.delta>0 else 1/1.2)))
        self.schedule();return 'break'
    def schedule(self,event=None):
        if self.pending is None:self.pending=self.root.after(25,self.render)
    def render(self):
        self.pending=None
        if self.model is None:return
        width=max(20,self.canvas.winfo_width());height=max(20,self.canvas.winfo_height())
        model=self.fast_model if self.drag and self.fast_model is not None else self.model
        pic=render_model(*model,(width,height),self.yaw,self.elevation,self.zoom,self.pan,float(self.exaggeration.get()),self.side_light.get())
        self.photo=ImageTk.PhotoImage(pic)
        self.canvas.delete('all');self.canvas.create_image(0,0,anchor='nw',image=self.photo)
        self.status.set(self.description+f' Height display: {self.exaggeration.get()}×. Export dimensions are unchanged. Colors approximate assignments, not translucency.')
    def close(self):
        if self.pending:self.root.after_cancel(self.pending)
        self.root.destroy()
