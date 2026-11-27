"""Flash Studio export configuration dialog."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from flash_profiles import FlashProfiles,find_profiles,TARGET
from preferences import read_preferences,write_preferences

def choose_settings(parent,count,layer,first):
    if count>4:raise ValueError('Creator 5 Pro has four toolheads. Reduce to four unique filament colors, including the border, or reuse an existing filament.')
    prefs=read_preferences();result=[];profiles=[]
    win=tk.Toplevel(parent);win.title('Flash Studio — Creator 5 Pro');win.transient(parent)
    box=ttk.Frame(win,padding=18);box.pack(fill='both',expand=True)
    ttk.Label(box,text='Experimental Flash Studio export · up to four filaments\nOpen the exported project and verify the sliced toolhead sequence.',wraplength=520).pack(anchor='w',pady=6)
    printer=tk.StringVar();material=tk.StringVar();status=tk.StringVar()
    ttk.Label(box,text='Printer / nozzle').pack(anchor='w')
    printers=ttk.Combobox(box,textvariable=printer,state='readonly',width=58);printers.pack(fill='x')
    ttk.Label(box,text='Material profile for all colors').pack(anchor='w',pady=(12,0))
    materials=ttk.Combobox(box,textvariable=material,state='readonly',width=58);materials.pack(fill='x')
    def refresh(*args):
        values=profiles[0].materials(printer.get());materials['values']=values
        preferred=prefs.get('flash_material','Flashforge PLA Basic @FF C5P')
        material.set(preferred if preferred in values else (values[0] if values else ''))
    def load(path):
        try:
            p=FlashProfiles(path);values=p.printers()
            if not values:raise ValueError('No Creator 5 Pro presets found. Select Flash Studio resources/profiles/Flashforge.')
            profiles[:]=[p];printers['values']=values
            preferred=prefs.get('flash_printer','Flashforge Creator 5 Pro 0.4 nozzle')
            printer.set(preferred if preferred in values else values[0]);refresh()
            status.set(str(path))
        except Exception as exc:messagebox.showerror('Flash Studio profiles',str(exc),parent=win)
    def locate():
        path=filedialog.askdirectory(parent=win,title='Select Flash Studio resources/profiles/Flashforge')
        if path:load(path)
    printers.bind('<<ComboboxSelected>>',refresh)
    ttk.Button(box,text='Locate installed Flash Studio profiles…',command=locate).pack(fill='x',pady=10)
    ttk.Label(box,textvariable=status,wraplength=520).pack(anchor='w')
    def accept():
        try:
            if not profiles:raise ValueError('Install Flash Studio, then locate its profiles folder.')
            settings=profiles[0].settings(printer.get(),material.get(),count,layer,first)
            saved=read_preferences();saved.update(flash_profiles_path=str(profiles[0].root),flash_printer=printer.get(),flash_material=material.get());write_preferences(saved)
            result.append(settings);win.destroy()
        except Exception as exc:messagebox.showerror('Flash Studio export',str(exc),parent=win)
    row=ttk.Frame(box);row.pack(fill='x',pady=(16,0))
    ttk.Button(row,text='Cancel',command=win.destroy).pack(side='left')
    ttk.Button(row,text='Continue to save…',command=accept).pack(side='right')
    path=prefs.get('flash_profiles_path') or find_profiles()
    if path and Path(path).is_dir():load(path)
    else:status.set('Flash Studio is required for its official printer and material presets.')
    win.grab_set();parent.wait_window(win)
    return result[0] if result else None
