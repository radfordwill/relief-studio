import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

class ZoomPreview(ttk.Frame):
    """Fit-relative zoom, scrollbars and drag panning; export data is untouched."""
    def __init__(self,parent,height=400,on_pick=None):
        super().__init__(parent)
        self.source=None;self.zoom=1.;self.aspect=1.;self.pending=None
        self.on_pick=on_pick;self.press=None;self.dragged=False
        bar=ttk.Frame(self);bar.pack(fill='x')
        for label,command in [('−',lambda:self.change(.8)),('+',lambda:self.change(1.25)),('Fit',self.fit)]:
            ttk.Button(bar,text=label,width=5,command=command).pack(side='left')
        self.caption=tk.StringVar(value='100% of fit • Wheel: zoom • Drag: pan')
        ttk.Label(bar,textvariable=self.caption).pack(side='left',padx=8)
        area=ttk.Frame(self);area.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(area,width=400,height=height,highlightthickness=0)
        vertical=ttk.Scrollbar(area,orient='vertical',command=self.canvas.yview)
        horizontal=ttk.Scrollbar(self,orient='horizontal',command=self.canvas.xview)
        vertical.pack(side='right',fill='y');self.canvas.pack(fill='both',expand=True);horizontal.pack(fill='x')
        self.canvas.configure(xscrollcommand=horizontal.set,yscrollcommand=vertical.set)
        self.canvas.bind('<Configure>',self.schedule)
        self.canvas.bind('<MouseWheel>',self.wheel)
        self.canvas.bind('<ButtonPress-1>',self.pan_start)
        self.canvas.bind('<B1-Motion>',self.pan_move)
        self.canvas.bind('<ButtonRelease-1>',self.release)
    def pan_start(self,event):
        self.press=(event.x,event.y);self.dragged=False
        self.canvas.configure(cursor='fleur')
        self.canvas.scan_mark(event.x,event.y)
        return 'break'
    def pan_move(self,event):
        if self.press and max(abs(event.x-self.press[0]),abs(event.y-self.press[1]))>3:self.dragged=True
        self.canvas.scan_dragto(event.x,event.y,gain=1)
        return 'break'
    def release(self,event):
        self.canvas.configure(cursor='')
        if self.on_pick and self.press and not self.dragged and self.source is not None:
            w,h=self.photo.width(),self.photo.height()
            x=self.canvas.canvasx(event.x)+w/2;y=self.canvas.canvasy(event.y)+h/2
            if 0<=x<w and 0<=y<h:self.on_pick((x/max(1,w-1),y/max(1,h-1)))
        self.press=None
    def set_image(self,image,aspect=None):
        self.source=image
        self.aspect=aspect or image.width/image.height
        self.render()
    def schedule(self,event=None):
        if self.pending:self.after_cancel(self.pending)
        self.pending=self.after(80,self.render)
    def wheel(self,event):
        self.change(1.25 if event.delta>0 else .8)
        return 'break'
    def change(self,factor):
        self.zoom=max(.25,min(8.,self.zoom*factor));self.render()
    def fit(self):
        self.zoom=1.;self.render(center=True)
    def render(self,center=False):
        self.pending=None
        if self.source is None:return
        w=max(20,self.canvas.winfo_width());h=max(20,self.canvas.winfo_height())
        fit=min(w-16,(h-16)*self.aspect)
        width=max(1,round(fit*self.zoom));height=max(1,round(width/self.aspect))
        # Bound display allocations even with extreme print aspect ratios/windows.
        scale=min(1.,4096/max(width,height))
        width=max(1,round(width*scale));height=max(1,round(height*scale))
        fresh=not self.canvas.find_all()
        old_x=sum(self.canvas.xview())/2;old_y=sum(self.canvas.yview())/2
        self.photo=ImageTk.PhotoImage(self.source.resize((width,height),Image.Resampling.NEAREST))
        self.canvas.delete('all');self.canvas.create_image(0,0,anchor='center',image=self.photo)
        # Leave workspace around the artwork so drag works even at Fit or below.
        rw=max(w,width)+2*w;rh=max(h,height)+2*h
        self.canvas.configure(scrollregion=(-rw/2,-rh/2,rw/2,rh/2))
        self.canvas.xview_moveto((.5 if center or fresh else old_x)-w/(2*rw))
        self.canvas.yview_moveto((.5 if center or fresh else old_y)-h/(2*rh))
        self.caption.set(f'{self.zoom*100:.0f}% of fit • Wheel: zoom • Drag: pan')
