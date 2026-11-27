import tkinter as tk
from tkinter import ttk

class SingleStepSpinbox(ttk.Spinbox):
    """One arrow step per press, without ttk's held-button repeat timer."""
    def __init__(self,parent,**kwargs):
        super().__init__(parent,**kwargs)
        self.bind('<ButtonPress-1>',self.arrow_press)
        self.bind('<Double-Button-1>',self.arrow_press)

    def arrow_press(self,event):
        element=self.identify(event.x,event.y)
        if element.endswith(('uparrow','rightarrow')):
            direction='<<Increment>>'
        elif element.endswith(('downarrow','leftarrow')):
            direction='<<Decrement>>'
        elif element.endswith('spinbutton'):
            direction='<<Increment>>' if event.y*2<self.winfo_height() else '<<Decrement>>'
        else:
            return
        if not self.instate(['disabled']):
            self.focus_set()
            self.event_generate(direction)
        return 'break'

class ScrollPage(ttk.Frame):
    """A whole-window page with scoped mouse wheel and both scrollbars."""
    def __init__(self,parent):
        super().__init__(parent)
        self.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(self,highlightthickness=0)
        vertical=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
        horizontal=ttk.Scrollbar(self,orient='horizontal',command=self.canvas.xview)
        vertical.pack(side='right',fill='y')
        horizontal.pack(side='bottom',fill='x')
        self.canvas.pack(fill='both',expand=True)
        self.canvas.configure(yscrollcommand=vertical.set,xscrollcommand=horizontal.set)
        self.body=ttk.Frame(self.canvas)
        self.item=self.canvas.create_window(0,0,anchor='nw',window=self.body)
        self.body.bind('<Configure>',self.resize)
        self.canvas.bind('<Configure>',self.resize)
        parent.bind('<MouseWheel>',self.wheel,add='+')

    def resize(self,event=None):
        self.canvas.itemconfigure(self.item,width=max(self.body.winfo_reqwidth(),self.canvas.winfo_width()))
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))

    def wheel(self,event):
        # Route by the pointer, not keyboard focus (notably in grabbed dialogs).
        widget=self.winfo_containing(event.x_root,event.y_root)
        if widget is None:return
        if widget.winfo_toplevel()!=self.winfo_toplevel():return
        if widget.winfo_class() in ('Listbox','Text'):
            widget.yview_scroll(-1 if event.delta>0 else 1,'units')
            return 'break'
        # Leave dropdowns and spinboxes their own mouse-wheel behavior.
        if widget.winfo_class() in ('TCombobox','TSpinbox'): return
        if self.body.winfo_reqheight()>self.canvas.winfo_height():
            self.canvas.yview_scroll(-max(1,abs(int(event.delta/120)))*(1 if event.delta>0 else -1),'units')
            return 'break'
