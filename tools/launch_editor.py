"""Find a local Python with Tk even when the Windows py registry is stale."""
import os
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    current = Path(sys.executable)
    candidates = [current]
    candidates.extend(sorted(current.parent.parent.glob('python*/python.exe'), reverse=True))
    local = Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs' / 'Python'
    candidates.extend(sorted(local.glob('Python*/python.exe'), reverse=True))
    seen = set()
    for exe in candidates:
        if exe in seen or not exe.is_file():
            continue
        seen.add(exe)
        try:
            probe = subprocess.run([str(exe), '-c', 'import tkinter'],
                                   capture_output=True, timeout=10,
                                   creationflags=0x08000000 if os.name == 'nt' else 0)
            if probe.returncode:
                continue
            windowed = exe.with_name('pythonw.exe')
            subprocess.Popen([str(windowed if windowed.exists() else exe),
                              str(root / 'tools' / 'editor_gui.pyw')], cwd=str(root),
                             creationflags=0x08000000 if os.name == 'nt' else 0)
            return 0
        except (OSError, subprocess.TimeoutExpired):
            continue
    print('No Python with tkinter found. Install Python with the Tcl/Tk component.')
    return 1


if __name__ == '__main__':
    sys.exit(main())
