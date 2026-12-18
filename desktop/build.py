"""Cross-package x86-64 Windows and Linux desktop apps on macOS or Linux."""

from hashlib import sha256
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "build" / "runtimes"
DIST = ROOT / "dist"


def version():
    """The pybmap package version, so the app and library stay in step."""
    text = (ROOT / "python/pyproject.toml").read_text()
    return re.search(r'^version = "(\d+\.\d+\.\d+)"', text, re.M)[1]


def stage(app, target):
    version = f"cpython-3.13.14-{target}"
    runtime = CACHE / version
    if not runtime.is_dir():
        subprocess.run(["uv", "python", "install", "--no-bin", "--install-dir",
                        str(CACHE), version], check=True)
    app.mkdir(parents=True, exist_ok=True)
    (app / "bosecontrol.png").write_bytes(icons()[256])
    for file in ("LICENSE", "macos/bridge.py", "desktop/app.py", "desktop/relay.py",
                 "desktop/controls.py", "desktop/headphones.png"):
        (app / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / file, app / file)
    shutil.copytree(ROOT / "python/pybmap", app / "python/pybmap",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "cli.py"))
    shutil.copytree(runtime, app / "runtime", symlinks=True,
                    ignore=shutil.ignore_patterns("site-packages", "__pycache__", "python",
                                                 "Scripts", "include", "share", "pkgconfig"))


def icons():
    """Reuse the existing app icon's embedded PNGs at their original sizes."""
    data = (ROOT / "macos/AppIcon.icns").read_bytes()
    pos = 8
    images = {}
    while pos < len(data):
        size = struct.unpack_from(">I", data, pos + 4)[0]
        if size < 8 or pos + size > len(data):
            raise ValueError("Invalid ICNS chunk")
        png = data[pos + 8:pos + size]
        if png.startswith(b"\x89PNG"):
            images[struct.unpack_from(">I", png, 16)[0]] = png
        pos += size
    return images


def windows_icon(work):
    images = icons()
    sizes = [16, 32, 64, 128, 256]
    icon = work / "BoseControl.ico"
    with icon.open("wb") as out:
        out.write(struct.pack("<HHH", 0, 1, len(sizes)))
        offset = 6 + 16 * len(sizes)
        for size in sizes:
            length = len(images[size])
            out.write(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0,
                                  1, 32, length, offset))
            offset += length
        for size in sizes:
            out.write(images[size])
    return icon


def windows(work):
    app = work / "windows"
    stage(app, "windows-x86_64-none")
    icon = windows_icon(work)
    output = DIST / "BoseControl.exe"
    subprocess.run(["makensis", "-V2", f"-DOUTPUT={output}", f"-DICON={icon}",
                    f"-DVERSION={version()}",
                    f"-DPAYLOAD={app}", str(ROOT / "desktop/windows.nsi")], check=True)
    print(output)


def appimage_runtime():
    runtime = ROOT / "build/appimage/runtime-20251108"
    runtime.parent.mkdir(parents=True, exist_ok=True)
    if not runtime.exists():
        subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", str(runtime),
                        "https://github.com/AppImage/type2-runtime/releases/download/"
                        "20251108/runtime-x86_64"], check=True)
    data = runtime.read_bytes()
    if sha256(data).hexdigest() != "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d":
        raise ValueError(f"Incorrect AppImage runtime checksum: {runtime}")
    return data


def linux(work):
    app = work / "AppDir"
    stage(app, "linux-x86_64-gnu")
    shutil.copy2(ROOT / "desktop/BoseControl", app / "AppRun")
    shutil.copy2(ROOT / "desktop/BoseControl.desktop", app)
    (app / ".DirIcon").symlink_to("bosecontrol.png")
    binary = app / "usr/bin/BoseControl"
    binary.parent.mkdir(parents=True)
    binary.symlink_to("../../AppRun")
    fs = work / "app.squashfs"
    subprocess.run(["mksquashfs", str(app), str(fs), "-noappend", "-all-root",
                    "-no-xattrs", "-no-progress", "-comp", "gzip"], check=True)
    output = DIST / "BoseControl-x86_64.AppImage"
    runtime = appimage_runtime()
    with output.open("wb") as out, fs.open("rb") as src:
        out.write(runtime)
        shutil.copyfileobj(src, out)
    output.chmod(0o755)
    print(output)


if __name__ == "__main__":
    DIST.mkdir(exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as staging:
        windows(Path(staging))
        linux(Path(staging))
