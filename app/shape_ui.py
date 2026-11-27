"""Shape and framing editor; edits are applied together and can be undone."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
from shapes import KINDS,validate_shape,frame_image,cut_preview

def show(app):
    if app.image is None:messagebox.showinfo('Open an image','Open an image first.',parent=app.root);return
    if app.busy or (app.active_color() and app.active_color().busy):return
    current=app.settings();shape=current.get('shape',{})
    win=tk.Toplevel(app.root);win.title('Relief shape / image framing');win.geometry('780x670');win.transient(app.root);win.grab_set()
    panel=ttk.Frame(win,padding=12);panel.pack(side='left',fill='y')
    kind=tk.StringVar(value=shape.get('kind','Rectangle'))
    ttk.Label(panel,text='Print outline').pack(anchor='w')
    ttk.Combobox(panel,textvariable=kind,values=KINDS,state='readonly',width=23).pack(fill='x')
    values={}
    for key,label,value in [('width','Width / circle diameter (mm)',current['width']),('height','Height (mm)',current['height']),('radius','Rounded corner radius (mm)',shape.get('radius',10)),('zoom','Image zoom (1–8)',shape.get('zoom',1)),('x','Move image left / right (-1 to 1)',shape.get('x',0)),('y','Move image up / down (-1 to 1)',shape.get('y',0))]:
        ttk.Label(panel,text=label).pack(anchor='w',pady=(10,0));values[key]=tk.StringVar(value=str(value))
        ttk.Entry(panel,textvariable=values[key],width=25).pack(fill='x')
    ttk.Label(panel,text='Circle uses width as diameter.\nOther shapes use width and height.\nZoom crops without stretching.\nPositive offsets move right / down.\nOval borders use an inset oval.',wraplength=230).pack(pady=12)
    canvas=tk.Canvas(win,bg='#666666',highlightthickness=0);canvas.pack(fill='both',expand=True,padx=10,pady=10)
    status=tk.StringVar();ttk.Label(panel,textvariable=status,wraplength=230).pack(fill='x')
    def read():
        v={k:float(x.get()) for k,x in values.items()};w=v.pop('width');h=v.pop('height')
        if kind.get()=='Circle':h=w
        if w<=0 or h<=0:raise ValueError('Use positive print dimensions.')
        v['kind']=kind.get();validate_shape(v,w,h)
        from relief import dimensions
        dimensions(w,h,current['pitch'])
        return w,h,v
    def preview(*args):
        try:
            w,h,s=read();scale=min(430/w,570/h);size=(max(3,round(w*scale)),max(3,round(h*scale)))
            pic=cut_preview(frame_image(app.image,size,w,h,s),w,h,s)
            win.photo=ImageTk.PhotoImage(pic);canvas.delete('all');canvas.create_image(10,10,image=win.photo,anchor='nw');status.set(f'{w:g} × {h:g} mm')
        except (ValueError,OverflowError) as e:status.set(str(e))
    def apply():
        try:w,h,s=read()
        except (ValueError,OverflowError) as e:messagebox.showerror('Shape',str(e),parent=win);return
        # Reframing changes normalized painted regions, so require a deliberate
        # reset instead of silently moving previous paint onto different pixels.
        if app.active_color() or app.saved_color_state:
            if not messagebox.askyesno('Reset color assignments?','Changing the shape or image framing resets the current color assignments and painted areas. Save a project copy first if needed. Continue?',parent=win):return
        app.checkpoint()
        if app.active_color():app.active_color().root.destroy()
        app.saved_color_state=None;app.shape=s
        app.values['width'].set(str(w));app.values['height'].set(str(h));app.preview();app.checkpoint();win.destroy()
    ttk.Button(panel,text='Apply shape and framing',command=apply).pack(fill='x',pady=5)
    ttk.Button(panel,text='Cancel',command=win.destroy).pack(fill='x')
    for value in list(values.values())+[kind]:value.trace_add('write',preview)
    preview()
    return win
