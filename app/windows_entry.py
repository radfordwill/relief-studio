"""Windows application entry point and build smoke test."""
import sys
import traceback
from pathlib import Path

if __name__=='__main__':
    try:
        # Explicitly initialize Tcl's executable/encoding path before creating
        # the first interpreter with this embedded Windows Python runtime.
        import ctypes
        import os
        import importlib.util
        saved={key:os.environ.pop(key,None) for key in ('TCL_LIBRARY','TK_LIBRARY')}
        dll=Path(sys._MEIPASS)/'tcl86t.dll' if getattr(sys,'frozen',False) else Path(importlib.util.find_spec('_tkinter').origin).with_name('tcl86t.dll')
        tcl=ctypes.CDLL(str(dll))
        tcl.Tcl_FindExecutable.argtypes=[ctypes.c_char_p]
        tcl.Tcl_FindExecutable(sys.executable.encode('utf-8'))
        for key,value in saved.items():
            if value is not None: os.environ[key]=value
        import tkinter as tk
        from app import App
        root=tk.Tk()
        app=App(root,startup_tutorial=len(sys.argv)==1)
        if '--smoke-test' in sys.argv:
            root.withdraw()
            assert not hasattr(app, 'license'), 'Community edition must not initialize activation.'
            app.sample()
            app.shape_button.invoke();root.update()
            shape_windows=[w for w in root.winfo_children() if isinstance(w,tk.Toplevel) and w.title()=='Relief shape / image framing']
            assert len(shape_windows)==1, 'Shape button did not open its dialog in the packaged app.'
            shape_windows[0].destroy()
            app.colors();root.update();assert app.active_color() is not None
            Path('smoke-test.txt').write_text('PASS: community startup without activation, shape dialog and color preview.')
            root.destroy()

        else:
            if len(sys.argv) > 1:
                root.after_idle(lambda: app.open_project(sys.argv[1]))
            root.mainloop()
    except Exception:
        destination=Path('smoke-test.txt') if '--smoke-test' in sys.argv else Path(sys.executable).with_name('startup-error.txt')
        destination.write_text(traceback.format_exc())
        if '--smoke-test' in sys.argv:
            sys.exit(1)
        raise
