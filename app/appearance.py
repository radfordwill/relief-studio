"""Application-wide ttk colors, preserving artwork and filament swatches."""
import tkinter as tk
from tkinter import ttk

class Appearance:
    def __init__(self, root):
        self.root=root
        self.mode='light'
        self.style=ttk.Style(root)
        self.style.theme_use('clam')
        root.bind_all('<Map>', lambda event: self.paint(event.widget), add='+')

    def apply(self, mode):
        self.mode=mode if mode in ('light','dark') else 'light'
        dark=self.mode=='dark'
        self.bg='#22262e' if dark else '#f4f5f7'
        self.fg='#edf0f5' if dark else '#20242b'
        field='#303640' if dark else '#ffffff'
        active='#414c60' if dark else '#dce5f2'
        self.style.configure('.', background=self.bg, foreground=self.fg,
                             fieldbackground=field, troughcolor=self.bg)
        for name in ('TEntry','TSpinbox','TCombobox'):
            self.style.configure(name, fieldbackground=field, foreground=self.fg,
                                 insertcolor=self.fg)
            self.style.map(name, fieldbackground=[('readonly',field)],
                           foreground=[('disabled','#8993a3'),('readonly',self.fg)])
        for name in ('TButton','TCheckbutton','TRadiobutton'):
            self.style.map(name, background=[('active',active)],
                           foreground=[('disabled','#8993a3')])
        self.root.option_add('*TCombobox*Listbox.background',field)
        self.root.option_add('*TCombobox*Listbox.foreground',self.fg)
        self.walk(self.root)

    def walk(self, widget):
        self.paint(widget)
        for child in widget.winfo_children(): self.walk(child)

    def paint(self, widget):
        if not hasattr(self,'bg'): return
        try:
            if isinstance(widget,(tk.Tk,tk.Toplevel,tk.Frame,tk.Canvas)):
                widget.configure(background=self.bg)
            elif isinstance(widget,tk.Text):
                widget.configure(background=self.bg,foreground=self.fg,insertbackground=self.fg,
                                 selectbackground='#3568a8',selectforeground='#ffffff')
            elif isinstance(widget,tk.Menu):
                widget.configure(background=self.bg,foreground=self.fg,
                                 activebackground='#3568a8',activeforeground='#ffffff')
        except tk.TclError:
            pass
