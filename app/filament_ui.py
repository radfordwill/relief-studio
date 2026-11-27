import tkinter as tk
from tkinter import ttk,messagebox,colorchooser,filedialog
from filament_library import load_library,save_library,is_personal,duplicate_record
from filament_records import validate_filament,normalize_hex,td_label

class FilamentLibrary:
    def __init__(self,parent,assign=None):
        self.root=tk.Toplevel(parent);self.root.title('Filament library')
        self.root.geometry('660x650');self.root.minsize(500,520)
        self.assign=assign
        try:self.records=load_library()
        except (OSError,ValueError) as error:
            messagebox.showerror('Library',str(error),parent=self.root);self.root.destroy();return
        from ui_helpers import ScrollPage
        footer=ttk.Frame(self.root,padding=8);footer.pack(side='bottom',fill='x')
        transfer=ttk.Frame(footer);transfer.pack(fill='x',pady=4)
        ttk.Button(transfer,text='Export personal library…',command=self.export_library).pack(side='left',fill='x',expand=True)
        ttk.Button(transfer,text='Import library…',command=self.import_library).pack(side='left',fill='x',expand=True)
        if assign:ttk.Button(footer,text='Use these values for this stage',command=self.use).pack(fill='x',pady=3)
        ttk.Button(footer,text='Close',command=self.root.destroy).pack(fill='x')
        self.page=ScrollPage(self.root);frame=ttk.Frame(self.page.body,padding=12);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='Published or measured TD (mm). Record the exact product and source.').pack(anchor='w')
        ttk.Label(frame,text='Search brand, color name, material or product').pack(anchor='w',pady=(6,0))
        self.search=tk.StringVar(self.root,value='')
        ttk.Entry(frame,textvariable=self.search).pack(fill='x')
        self.search.trace_add('write',lambda *args:self.refresh())
        self.result_count=ttk.Label(frame);self.result_count.pack(anchor='w')
        box=ttk.Frame(frame);box.pack(fill='x',pady=8)
        self.listbox=tk.Listbox(box,height=6,exportselection=False)
        scroll=ttk.Scrollbar(box,command=self.listbox.yview);scroll.pack(side='right',fill='y')
        self.listbox.configure(yscrollcommand=scroll.set);self.listbox.pack(fill='x',expand=True)
        self.listbox.bind('<<ListboxSelect>>',self.select)
        self.listbox.bind('<MouseWheel>',self.list_wheel)
        self.fields={}
        for key,label in [('brand','Brand'),('product','Filament line (for example Hyper PLA or PLA Matte)'),('material','Material'),('name','Color name'),('color','Color hex (#RRGGBB)'),('td','Transmission distance (mm; blank if unknown)'),('source','Published source URL or measurement notes')]:
            ttk.Label(frame,text=label).pack(anchor='w')
            var=tk.StringVar(self.root);self.fields[key]=var
            ttk.Entry(frame,textvariable=var).pack(fill='x')
        ttk.Button(frame,text='Choose displayed filament color…',command=self.pick_color).pack(fill='x',pady=4)
        self.swatch=tk.Label(frame,text='Hex preview',height=2);self.swatch.pack(fill='x')
        self.fields['color'].trace_add('write',lambda *_:self.update_swatch())
        bar=ttk.Frame(frame);bar.pack(fill='x',pady=8)
        ttk.Button(frame,text='Duplicate filament',command=self.duplicate).pack(fill='x',pady=3)
        for title,command in [('New',self.new),('★ Save to personal library',self.save),('Remove star',self.unstar)]:
            ttk.Button(bar,text=title,command=command).pack(side='left',padx=3)
        ttk.Label(frame,text='Project assignments are saved copies. Editing the library does not change existing projects.\nTD is stored for future color simulation; it does not alter this preview or printer temperatures.',wraplength=580).pack(pady=8)
        self.refresh();self.new()

    def list_wheel(self,event):
        self.listbox.yview_scroll(-max(1,abs(int(event.delta/120)))*(1 if event.delta>0 else -1),'units')
        return 'break'

    def duplicate(self):
        try:
            copy=duplicate_record(self.record(),self.records)
            records=[*self.records,copy]
            save_library(records)
            self.records=records;self.index=len(records)-1
            self.search.set('');self.refresh()
            position=self.visible_indices.index(self.index)
            self.listbox.selection_set(position);self.listbox.see(position);self.select()
        except (OSError,ValueError) as error:messagebox.showerror('Duplicate filament',str(error),parent=self.root)

    def refresh(self):
        self.listbox.delete(0,'end')
        terms=self.search.get().casefold().split()
        self.visible_indices=[]
        for i in sorted(range(len(self.records)),key=lambda i:(not is_personal(self.records[i]),self.records[i]['brand'].casefold(),self.records[i]['name'].casefold())):
            r=self.records[i]
            text=' '.join(r[k] for k in ('brand','product','material','name','color')).casefold()
            if not all(term in text for term in terms):continue
            self.visible_indices.append(i)
            self.listbox.insert('end',f"{'★ ' if is_personal(r) else ''}{r['brand']} · {r['product']} · {r['name']} · {td_label(r)}")
        self.result_count.config(text=f'{len(self.visible_indices)} shown / {len(self.records)} filaments')

    def new(self):
        import uuid
        self.new_id=str(uuid.uuid4())
        self.index=None;self.listbox.selection_clear(0,'end')
        for k,v in self.fields.items():v.set({'material':'PLA','color':'#ffffff'}.get(k,''))

    def select(self,event=None):
        selected=self.listbox.curselection()
        if selected:
            self.index=self.visible_indices[selected[0]]
            for k,v in self.fields.items():v.set('' if self.records[self.index].get(k) is None else str(self.records[self.index][k]))

    def record(self):
        record=dict(self.records[self.index]) if self.index is not None else {}
        record.update({k:v.get().strip() for k,v in self.fields.items()})
        record['color']=normalize_hex(record['color'])
        if not record.get('catalog_id') and not record.get('record_id'):
            import uuid
            record['record_id']=self.new_id
        try:record['td']=float(record['td']) if record['td'] else None
        except ValueError:raise ValueError('Enter TD as a number in mm.')
        return validate_filament(record)

    def export_library(self):
        from filament_library import export_personal
        path=filedialog.asksaveasfilename(parent=self.root,title='Export saved personal filaments',defaultextension='.json',initialfile='ReliefStudio-personal-filaments.json',filetypes=[('Filament library','*.json')])
        if not path:return
        try:
            count=export_personal(path)
            messagebox.showinfo('Library exported',f'Exported {count} saved personal filaments, including names, hex colors and TD values. Save any form edits before exporting.',parent=self.root)
        except (OSError,ValueError) as error:messagebox.showerror('Export library',str(error),parent=self.root)

    def import_library(self):
        from filament_library import import_personal
        path=filedialog.askopenfilename(parent=self.root,title='Import a Relief Studio personal library',filetypes=[('Filament library','*.json')])
        if not path:return
        try:
            added,skipped=import_personal(path)
            self.records=load_library();self.index=None;self.search.set('');self.refresh()
            messagebox.showinfo('Library imported',f'Imported {added} personal filaments. Kept {skipped} existing personal entries unchanged. An existing library is backed up before changes.',parent=self.root)
        except (OSError,ValueError) as error:messagebox.showerror('Import library',str(error),parent=self.root)

    def save(self):
        try:
            record=self.record();records=list(self.records)
            record['personal']=True
            if self.index is None:records.append(record);index=len(records)-1
            else:index=self.index;records[index]=record
            save_library(records);self.records=records;self.index=index
            self.refresh()
            if index in self.visible_indices:self.listbox.selection_set(self.visible_indices.index(index))
        except (OSError,ValueError) as error:messagebox.showerror('Filament',str(error),parent=self.root)

    def unstar(self):
        if self.index is None:return
        try:
            records=list(self.records);records[self.index]=dict(records[self.index],personal=False)
            save_library(records);self.records=records;self.refresh()
        except (OSError,ValueError) as error:messagebox.showerror('Filament',str(error),parent=self.root)

    def use(self):
        try:self.assign(dict(self.record()));self.root.destroy()
        except ValueError as error:messagebox.showerror('Filament',str(error),parent=self.root)

    def pick_color(self):
        color=colorchooser.askcolor(parent=self.root)[1]
        if color:self.fields['color'].set(color)

    def update_swatch(self):
        try:
            color=normalize_hex(self.fields['color'].get())
            self.swatch.config(bg=color,text=color,fg='black' if sum(int(color[i:i+2],16) for i in (1,3,5))>380 else 'white')
        except ValueError:self.swatch.config(text='Enter six hex digits')
