import tkinter as tk
from tkinter import ttk,messagebox
import numpy as np
from PIL import Image,ImageColor
from colors import labels
from relief import dimensions
from connected_height import connected_mask,encode_mask,stage_counts

class ConnectedHeightWindow:
    def __init__(self,owner):
        self.owner=owner;self.snapshot=owner.snapshot();self.before=owner.edit_state();self.mask=None
        self.root=tk.Toplevel(owner.root);self.root.title('Raise a connected color area');self.root.geometry('780x730')
        self.root.transient(owner.root)
        s=owner.settings;nx,ny=dimensions(s['width'],s['height'],s['pitch']);border=self.snapshot[6]['border']
        shaped=s.get("shape",{}).get("kind","Rectangle")!="Rectangle"
        if border and not shaped:
            nx=int(np.count_nonzero((np.linspace(0,s['width'],nx)>=border)&(np.linspace(0,s['width'],nx)<=s['width']-border)))
            ny=int(np.count_nonzero((np.linspace(0,s['height'],ny)>=border)&(np.linspace(0,s['height'],ny)<=s['height']-border)))
        if min(nx,ny)<2: self.root.destroy();raise ValueError('Border leaves too little artwork.')
        self.ids=labels(owner.image,self.snapshot[3],(nx,ny),self.snapshot[6]['mapping'])
        self.colors=self.snapshot[4][:len(owner.rows)]
        self.picture=Image.fromarray(np.array([ImageColor.getrgb(c) for c in self.colors],dtype=np.uint8)[self.ids])
        ttk.Label(self.root,text='Click a colored line or area. Connected pixels, including diagonal neighbors, are selected.\nWheel: zoom • Drag: pan • Highlight: magenta',padding=10).pack()
        controls=ttk.Frame(self.root,padding=10);controls.pack(side='bottom',fill='x')
        self.extra=tk.StringVar(self.root,value='1')
        ttk.Label(controls,text='Layers above the current highest artwork stage:').pack(anchor='w')
        ttk.Spinbox(controls,from_=1,to=10000,textvariable=self.extra,width=10,command=self.describe).pack(anchor='w')
        self.extra.trace_add('write',lambda *_:self.describe())
        self.status=tk.StringVar(self.root,value='Click an area to select it.')
        ttk.Label(controls,textvariable=self.status,wraplength=730).pack(fill='x',pady=5)
        ttk.Label(controls,text='Other artwork heights stay unchanged. A separate raised border follows the new artwork height.\nThis adds an independent stage using the existing filament slot. Inspect the 3D preview after applying.',wraplength=730).pack()
        ttk.Button(controls,text='Apply raised area',command=self.apply).pack(side='right',pady=6)
        ttk.Button(controls,text='Cancel',command=self.root.destroy).pack(side='left',pady=6)
        from preview_ui import ZoomPreview
        self.viewer=ZoomPreview(self.root,height=420,on_pick=self.pick);self.viewer.pack(fill='both',expand=True,padx=10)
        from shapes import cut_preview
        self.viewer.set_image(cut_preview(self.picture,s["width"],s["height"],s.get("shape")),s["width"]/s["height"] if shaped else (s["width"]-2*border)/(s["height"]-2*border))

    def pick(self,point):
        from shapes import contains,mask
        s=self.owner.settings
        if not contains(point[0]*s["width"],point[1]*s["height"],s["width"],s["height"],s.get("shape"),self.snapshot[6]["border"]):return
        self.mask,self.color=connected_mask(self.ids,self.colors,point)
        if s.get("shape",{}).get("kind","Rectangle")!="Rectangle":self.mask &= mask(self.picture.size,s["width"],s["height"],s["shape"],self.snapshot[6]["border"])
        picture=np.array(self.picture);picture[self.mask]=[255,0,255]
        self.viewer.set_image(Image.fromarray(picture),self.viewer.aspect);self.describe()

    def describe(self):
        if self.mask is None:return
        try:
            extra=int(self.extra.get());stage_counts(self.snapshot[1],len(self.owner.rows),extra)
            top=float(self.snapshot[2][len(self.owner.rows)-1])+extra*self.snapshot[0]
            self.status.set(f'Selected color {self.color}: {self.mask.sum():,} detail points. New top: {top:.3f} mm. Added stage: {extra} layers.')
        except ValueError:self.status.set('Enter a whole layer count from 1 to 10,000.')

    def apply(self):
        try:
            if self.mask is None:raise ValueError('Click a connected color area first.')
            if self.owner.edit_state()!=self.before:raise ValueError('The color settings changed. Reopen this window to select from the updated print.')
            counts=stage_counts(self.snapshot[1],len(self.owner.rows),int(self.extra.get()))
            state=self.owner.edit_state()
            if len(state['rows'])>=16:raise ValueError('The artwork already has 16 stages. Combine or remove a stage first.')
            for row,count in zip(state['rows'],counts):row['layers']=str(count)
            selection=encode_mask(self.mask)
            order=1+max((e['order'] for row in state['rows'] for e in row.get('paint',[])),default=-1)
            state['rows'].append(dict(source=list(ImageColor.getrgb(self.color)),color=str(self.color),filament=getattr(self.color,'filament',None),name='Raised connected area',layers=str(counts[-1]),selection=selection,paint=[dict(selection=selection,order=order)]))
            state['custom_layers']=True;state['count']=str(max(2,len(state['rows'])));state['applied_count']=int(state['count']);state['compact_options']={}
            self.owner.app.checkpoint();self.owner.restore_project(state);self.owner.preview();self.root.destroy()
        except ValueError as error:messagebox.showerror('Raise connected area',str(error),parent=self.root)
