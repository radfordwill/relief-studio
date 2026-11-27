"""Shared print colors and their one-based filament slots."""
from filament_records import filament_key,FilamentColor,filament_label,normalize_hex
def ranked_colors(rows,target):
    """Nearest assigned swatches by RGB distance; stable order for ties."""
    from PIL import ImageColor
    rgb=ImageColor.getrgb(target) if isinstance(target,str) else tuple(target)
    def distance(row):
        color=ImageColor.getrgb(row['color'])
        return sum((a-b)**2 for a,b in zip(rgb,color))
    seen=set();unique=[]
    for row in rows:
        key=filament_key(row['color'])
        if key not in seen:unique.append(row);seen.add(key)
    return sorted(unique,key=distance)

def closest_color(rows,target):
    ranked=ranked_colors(rows,target)
    return ranked[0]['color'] if ranked else None

def filament_slots(colors):
    palette=[];slots=[];lookup={}
    for color in colors:
        key=filament_key(color)
        if key not in lookup:
            palette.append(color);lookup[key]=len(palette)
        slots.append(lookup[key])
    return palette,slots

def choose_print_color(parent,rows,current,title='Choose print color',target=None):
    import tkinter as tk
    from tkinter import ttk,colorchooser
    from ui_helpers import ScrollPage
    window=tk.Toplevel(parent);window.title(title);window.transient(parent)
    window.geometry('580x590');result=[None]
    target=current if target is None else target
    ranked=ranked_colors(rows,target)
    ttk.Label(window,text='Existing print colors — closest match first',padding=10).pack()
    def select(color):result[0]=color;window.destroy()
    if ranked:
        ttk.Button(window,text='Use closest match: '+ranked[0]['color'],command=lambda:select(ranked[0]['color'])).pack(fill='x',padx=10)
    bottom=ttk.Frame(window,padding=10);bottom.pack(side='bottom',fill='x')
    ttk.Label(bottom,text='Custom hex color (clears known-filament / TD assignment)').pack(anchor='w')
    hex_value=tk.StringVar(window,value=str(current));hex_row=ttk.Frame(bottom);hex_row.pack(fill='x')
    ttk.Entry(hex_row,textvariable=hex_value,width=14).pack(side='left')
    swatch=tk.Label(hex_row,width=7,bg=current);swatch.pack(side='left',padx=6)
    def preview_hex(*_):
        try:swatch.config(bg=normalize_hex(hex_value.get()),text='')
        except ValueError:swatch.config(text='Invalid')
    hex_value.trace_add('write',preview_hex)
    def use_hex():
        from tkinter import messagebox
        try:select(normalize_hex(hex_value.get()))
        except ValueError as error:messagebox.showerror('Hex color',str(error),parent=window)
    ttk.Button(hex_row,text='Use hex',command=use_hex).pack(side='left')
    def library():
        from filament_ui import FilamentLibrary
        window.grab_release()
        child=FilamentLibrary(window,assign=lambda record:select(FilamentColor(record['color'],record)))
        if child.root.winfo_exists():child.root.grab_set()
        window.wait_window(child.root)
        if window.winfo_exists():window.grab_set();update_suggestions()
    ttk.Button(bottom,text='Known filaments: choose / add / edit…',command=library).pack(fill='x',pady=5)
    page=ScrollPage(window);page.pack(fill='both',expand=True)
    personal=ttk.LabelFrame(page.body,text='★ Suggestions from your personal library',padding=8)
    personal.pack(fill='x',padx=8,pady=6)
    td_value=tk.StringVar(window,value='')
    ttk.Label(personal,text='Optional preferred TD (mm): equal-color matches use the nearest value.').pack(anchor='w')
    ttk.Entry(personal,textvariable=td_value,width=10).pack(anchor='w')
    suggestions=ttk.Frame(personal);suggestions.pack(fill='x')
    def update_suggestions(*_):
        for child in suggestions.winfo_children():child.destroy()
        try:
            from filament_library import load_library,personal_suggestions
            td=float(td_value.get()) if td_value.get().strip() else None
            records=personal_suggestions(load_library(),target,td,3)
            if not records:ttk.Label(suggestions,text='Star filaments in the library to get personal suggestions.').pack(anchor='w')
            for index,record in enumerate(records):
                color=FilamentColor(record['color'],record)
                ttk.Button(suggestions,text=('Use closest personal match: ' if index==0 else '')+'★ '+filament_label(color)+' · '+color,command=lambda c=color:select(c)).pack(fill='x',pady=2)
        except (ValueError,OSError) as error:ttk.Label(suggestions,text=str(error),wraplength=480).pack()
    td_value.trace_add('write',update_suggestions);update_suggestions()
    ttk.Label(personal,text='Ranked by digital color proximity. TD is a tie-breaker, not a prediction of the printed result.',wraplength=470).pack(anchor='w')
    seen=set()
    for i,row in enumerate(ranked):
        color=row['color']
        if filament_key(color) in seen:continue
        seen.add(filament_key(color))
        line=ttk.Frame(page.body);line.pack(fill='x',padx=10,pady=3)
        tk.Label(line,bg=color,width=4).pack(side='left')
        name=row['name'].get()
        ttk.Button(line,text=f'{name or "Filament"} — {color}',command=lambda c=color:select(c)).pack(side='left',fill='x',expand=True)
        ttk.Label(page.body,text=filament_label(color)).pack(anchor='w',padx=10)
    def custom():
        color=colorchooser.askcolor(current,parent=window,title='Custom filament color')[1]
        if color:select(color)
    ttk.Button(bottom,text='Choose a new color…',command=custom).pack(fill='x',pady=5)
    ttk.Button(bottom,text='Cancel',command=window.destroy).pack(pady=5)
    window.grab_set();parent.wait_window(window)
    return result[0]
