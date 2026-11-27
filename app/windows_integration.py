"""Per-user Windows file registration; never modifies protected UserChoice."""
import sys
from pathlib import Path

PROG_ID = 'ReliefStudio.Live.Project'

def open_command(executable):
    return f'"{Path(executable).resolve()}" "%1"'

def register_projects(executable=None, registry=None, notify=True):
    if executable is None:
        if not getattr(sys, 'frozen', False):
            raise RuntimeError('Use the installed or packaged ReliefStudio.exe to register project files.')
        executable = sys.executable
    if registry is None:
        import winreg as registry
    prefix = 'Software\\Classes\\'
    entries = [
        (PROG_ID, '', 'Relief Studio project'),
        (PROG_ID + '\\DefaultIcon', '', f'"{Path(executable).resolve()}",0'),
        (PROG_ID + '\\shell\\open\\command', '', open_command(executable)),
        ('.relief\\OpenWithProgids', PROG_ID, ''),
    ]
    for key, name, value in entries:
        with registry.CreateKey(registry.HKEY_CURRENT_USER, prefix + key) as handle:
            registry.SetValueEx(handle, name, 0, registry.REG_SZ, value)
    # Preserve a different existing default. Windows may also have a UserChoice.
    with registry.CreateKey(registry.HKEY_CURRENT_USER, prefix + '.relief') as handle:
        try:
            current = registry.QueryValueEx(handle, '')[0]
        except FileNotFoundError:
            current = ''
        if not current:
            registry.SetValueEx(handle, '', 0, registry.REG_SZ, PROG_ID)
    if notify:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)

def show_settings(parent, app=None):
    import os
    import tkinter as tk
    from tkinter import ttk, messagebox
    window = tk.Toplevel(parent)
    window.title('Settings')
    window.transient(parent)
    panel = ttk.Frame(window, padding=22)
    panel.pack(fill='both', expand=True)
    if app is not None:
        ttk.Label(panel,text='Appearance',font=('Segoe UI',14,'bold')).pack(anchor='w')
        ttk.Checkbutton(panel,text='Dark mode',variable=app.dark_mode,command=app.change_appearance).pack(anchor='w',pady=(8,16))
    ttk.Label(panel, text='Windows project files', font=('Segoe UI', 14, 'bold')).pack(anchor='w')
    ttk.Label(panel, text='Register .relief files to open saved projects in Relief Studio.\nThis applies to your Windows account.', wraplength=460).pack(anchor='w', pady=12)
    def register():
        try:
            register_projects()
            messagebox.showinfo('Project files registered', 'Relief Studio is now available for .relief files.\n\nIf Windows still opens another app, right-click a .relief file, select Open with → Choose another app, select Relief Studio and choose Always.', parent=window)
        except Exception as error:
            messagebox.showerror('Windows file support', str(error), parent=window)
    def defaults():
        try:
            os.startfile('ms-settings:defaultapps')
        except OSError as error:
            messagebox.showerror('Windows settings', str(error), parent=window)
    ttk.Button(panel, text='Register / repair .relief file support', command=register).pack(fill='x', pady=4)
    ttk.Button(panel, text='Open Windows default apps', command=defaults).pack(fill='x', pady=4)
    ttk.Button(panel, text='Close', command=window.destroy).pack(anchor='e', pady=(16,0))
