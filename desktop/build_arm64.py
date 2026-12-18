"""Package on Windows ARM64 with native CPython, Tk and PyInstaller."""

from pathlib import Path
import platform
import subprocess
import sys
import tkinter

from build import ROOT, DIST, windows_icon, icons


if __name__ == "__main__":
    if sys.platform != "win32" or platform.machine().lower() not in ("arm64", "aarch64"):
        raise SystemExit("Use ARM64 Python on Windows ARM64")
    tkinter.Tcl()  # Check the Tcl runtime before PyInstaller can silently omit it.
    work = ROOT / "build"
    work.mkdir(exist_ok=True)
    icon = windows_icon(work)
    png = work / "bosecontrol.png"
    png.write_bytes(icons()[256])
    extra = []
    license_file = work / "clangarm64/share/licenses/zlib/LICENSE"
    if license_file.exists():
        extra = ["--add-data", f"{license_file}:licenses/zlib"]
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
        "--windowed", "--name", "BoseControl-arm64", "--paths", "python",
        "--paths", "macos", "--paths", "desktop", "--add-data", f"{png}:.",
        "--add-data", f"{ROOT / 'desktop/headphones.png'}:.",
        "--add-data", f"{ROOT / 'LICENSE'}:.", *extra, "--icon", str(icon),
        "--specpath", str(work), "--workpath", str(work / "arm-pyinstaller"),
        "--distpath", str(DIST), "desktop/app.py",
    ], cwd=ROOT, check=True)
