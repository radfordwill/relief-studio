"""Build portable Windows app and installer with a standard Python installation."""
import argparse
import shutil
import subprocess
import sys
from version import VERSION
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--iscc', help='Path to Inno Setup ISCC.exe')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(root), '-q'], check=True)
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
        '--onedir', '--windowed', '--name', 'ReliefStudio',
        '--icon', str(root/'assets/relief-studio.ico'),
        '--add-data', str(root/'assets')+';assets',
        '--add-data', str(root/'filament_catalog.json')+';.',
        '--distpath', str(root/'dist'), '--workpath', str(root/'build'),
        '--specpath', str(root/'build'), str(root/'windows_entry.py')], check=True)
    shutil.copytree(root/'bundled_profiles',root/'dist/ReliefStudio/_internal/bundled_profiles',dirs_exist_ok=True)
    app = root/'dist/ReliefStudio'
    subprocess.run([str(app/'ReliefStudio.exe'), '--smoke-test'], cwd=root/'build', check=True, timeout=60)
    shutil.copy(root/'README.md', app/'USER GUIDE.md')
    for name in ('FEATURES.md','CHANGELOG.md','LICENSE','THIRD_PARTY_NOTICES.md'):
        shutil.copy(root/name,app/name)
    import importlib.metadata
    licenses = app/'THIRD-PARTY-LICENSES'
    licenses.mkdir(exist_ok=True)
    for name in ['numpy', 'Pillow', 'pillow-heif', 'pyinstaller']:
        distribution = importlib.metadata.distribution(name)
        for file in distribution.files or []:
            if '.dist-info' in str(file) and any(word in file.name.lower() for word in ('license','copying','notice')):
                path = Path(distribution.locate_file(file))
                if path.is_file(): shutil.copy(path, licenses/(name+'-'+file.name))
    for label, path in [('Python', Path(sys.base_prefix)/'LICENSE.txt'),
                        ('Tcl', Path(sys.base_prefix)/'tcl/tcl8.6/license.terms'),
                        ('Tk', Path(sys.base_prefix)/'tcl/tk8.6/license.terms')]:
        if path.exists(): shutil.copy(path, licenses/(label+'.txt'))
    release = root/'release'
    release.mkdir(exist_ok=True)
    shutil.make_archive(str(release/f'ReliefStudio-{VERSION}-Windows11-x64'), 'zip', root/'dist', 'ReliefStudio')
    compiler = args.iscc or shutil.which('ISCC.exe')
    if not compiler:
        import os
        for base in [os.environ.get('ProgramFiles(x86)', ''), os.environ.get('ProgramFiles', ''),
                     str(Path(os.environ.get('LOCALAPPDATA', ''))/'Programs')]:
            matches = list(Path(base).glob('Inno Setup */ISCC.exe')) if base else []
            if matches:
                compiler = str(matches[0]); break
    if not compiler:
        raise SystemExit('Install Inno Setup 6 or 7, then rerun with --iscc "path/to/ISCC.exe".')
    subprocess.run([compiler, '/DAppVersion='+VERSION, str(root/'installer/ReliefStudio.iss')], check=True)
    print('Release files:', release)

if __name__ == '__main__':
    main()
