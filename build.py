"""Build a self-contained dist folder using PyInstaller 6.22.3."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

base = Path(__file__).resolve().parent
dest = base / 'dist'
if os.path.lexists(dest):
    raise FileExistsError('Preserve the existing dist folder. Build in a fresh source directory.')

with tempfile.TemporaryDirectory(dir=base) as temp:
    subprocess.run([
        sys.executable, '-B', '-m', 'PyInstaller', '--onedir',
        '--workpath', str(Path(temp) / 'build'), '--specpath', temp, '--distpath', temp,
        '--name', 'RepoCheck', '--add-data', f'{base / "src/assessment.json"}:.',
        '--add-data', f'{base / "src/catalogue-v0.5.md"}:.', str(base / 'src/main.py')
    ], cwd=base, check=True)
    bundle = Path(temp) / 'RepoCheck'
    for guide in ('README.md', 'START HERE.txt'):
        shutil.copyfile(base / guide, bundle / guide)
    bundle.rename(dest)
