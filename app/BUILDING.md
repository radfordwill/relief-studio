# Building Relief Studio Community

Use Windows 11 x64, Python 3.12 x64 with Tcl/Tk, and Inno Setup 6 or 7 from its
official vendor. No activation credentials, issuer, license database, or signing
key are needed to run or build the community application.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-build.txt
.venv\Scripts\python -m unittest discover -q
.venv\Scripts\python build_release.py --iscc "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
```

The workflow runs tests, bundles with PyInstaller, runs the packaged startup smoke
test, collects notices and creates the portable ZIP and installer in release.
GUI tests need a usable Windows desktop session. Keep assets, filament_catalog.json
and bundled_profiles in the source tree.

Candidate validation environment: Python 3.12.10, NumPy 2.5.4, Pillow 13.0.0,
pillow-heif 1.8.0, PyInstaller 6.22.2. The Pillow bound includes tested 13.x.

The installer preserves the existing AppId, install directory, project ProgID,
preferences and personal library paths for upgrades. Its visible name is Relief
Studio Community. File associations remain an explicit installer option.

Before release, validate a clean-account installation and upgrade: open older
projects, edit/export without activation, preserve personal filament data, verify
file associations, and uninstall. Automated tests do not replace upgrade or
physical-print checks.

Distribute complete corresponding source for the exact binary and dependencies'
required notices/source or offers. Preserve separate AGPLv3 profile terms.
Code signing establishes publisher identity independently of feature licensing.
Never include private signing credentials in the source or build archive.
