#!/bin/bash
# Build a self-contained Bose Control.app: the Swift UI plus a private Python
# runtime with PyObjC and pybmap in Contents/Resources/python. Unlike
# build.sh, the result does not depend on this checkout or its virtualenv.
#
# Output: dist/standalone/BoseControl.app and dist/BoseControl-macOS-<arch>.zip
# Requires: Xcode command line tools and uv.
set -euo pipefail

cd "$(dirname "$0")/.."
repo="$PWD"
arch="$(uname -m)"
case "$arch" in
    arm64) runtime_arch=aarch64 ;;
    x86_64) runtime_arch=x86_64 ;;
    *) echo "Unsupported architecture: $arch" >&2; exit 1 ;;
esac

# Match the interpreter and PyObjC versions the app was tested with.
python_version="${BOSECONTROL_PYTHON_VERSION:-3.14.6}"
pyobjc_version="${BOSECONTROL_PYOBJC_VERSION:-12.2.1}"
runtime_name="cpython-$python_version-macos-$runtime_arch-none"
runtime="$repo/build/runtimes/$runtime_name"
minor="${python_version%.*}"

if [[ ! -x "$runtime/bin/python$minor" ]]; then
    uv python install --no-bin --install-dir "$repo/build/runtimes" "$runtime_name"
fi

mkdir -p dist build/swift-module-cache
staging="$(mktemp -d "$repo/dist/.bose-control-standalone.XXXXXX")"
trap 'rm -rf "$staging"' EXIT
app="$staging/BoseControl.app"
contents="$app/Contents"
resources="$contents/Resources"
mkdir -p "$contents/MacOS" "$resources"

xcrun swiftc -parse-as-library -O -target "$arch-apple-macosx14.0" \
    -module-cache-path "$repo/build/swift-module-cache" \
    macos/Headphones.swift macos/USBAudio.swift macos/BoseControl.swift \
    -o "$contents/MacOS/BoseControl"

# Copy the runtime without what a headless helper never uses.
rsync -a \
    --exclude 'include/' --exclude 'share/' --exclude 'lib/pkgconfig/' \
    --exclude 'lib/tcl*' --exclude 'lib/tk*' --exclude 'lib/libtcl*' --exclude 'lib/libtk*' --exclude 'lib/itcl*' --exclude 'lib/thread*' \
    --exclude "lib/python$minor/test/" --exclude "lib/python$minor/idlelib/" \
    --exclude "lib/python$minor/tkinter/" --exclude "lib/python$minor/turtledemo/" \
    --exclude "lib/python$minor/ensurepip/" --exclude "lib/python$minor/lib2to3/" \
    --exclude "lib/python$minor/config-$minor-darwin/" \
    --exclude "lib/python$minor/lib-dynload/_tkinter*" \
    --exclude "lib/python$minor/venv/" --exclude 'lib/libpython*' \
    --exclude "lib/python$minor/site-packages/*" \
    --exclude '__pycache__/' --exclude 'bin/*' \
    "$runtime/" "$resources/python/"
mkdir -p "$resources/python/bin"
cp "$runtime/bin/python$minor" "$resources/python/bin/"
python="$resources/python/bin/python$minor"
# The interpreter links Python statically, so libpython is not shipped.
if otool -L "$python" | grep -q libpython; then
    echo "The runtime's interpreter needs libpython; keep it in the bundle." >&2
    exit 1
fi
# uv records its install directory in the build-time sysconfig data. The
# helper never builds extensions; keep the build machine's paths out.
sed -i '' "s|$runtime|/install|g" "$resources/python/lib/python$minor/"_sysconfigdata_*.py

# PyObjC wheels only: nothing is compiled on the build machine.
UV_PYTHON_DOWNLOADS=never uv pip install --quiet --python "$python" \
    --break-system-packages --only-binary :all: --no-cache \
    "pyobjc-core==$pyobjc_version" \
    "pyobjc-framework-Cocoa==$pyobjc_version" \
    "pyobjc-framework-IOBluetooth==$pyobjc_version"
rm -rf "$resources/python/bin/"[!p]* 2>/dev/null || true

cp macos/Info.plist "$contents/Info.plist"
plutil -insert BoseControlPython -string "python/bin/python$minor" "$contents/Info.plist"
version="$(sed -n 's/^version = "\(.*\)"/\1/p' python/pyproject.toml)"
plutil -replace CFBundleShortVersionString -string "$version" "$contents/Info.plist"
cp macos/AppIcon.icns macos/bridge.py LICENSE "$resources/"
rsync -a --exclude '__pycache__/' --exclude '*.pyc' --exclude 'cli.py' \
    python/pybmap/ "$resources/pybmap/"
find "$app" -name '__pycache__' -type d -prune -exec rm -rf {} +

# The helper must start from the bundle alone, with the flags the app uses.
"$python" -B -E -s "$resources/bridge.py" '{"check":true}' |
    "$python" -B -E -s -c 'import json, sys; sys.exit(0 if json.load(sys.stdin).get("ready") else 1)'

# Ad-hoc sign nested code first, then the bundle. A Developer ID and
# notarization are needed to open a downloaded copy without a warning.
find "$resources/python" -type f \( -name '*.so' -o -name '*.dylib' -o -perm -u+x \) -print0 |
    while IFS= read -r -d '' file; do
        if file -b "$file" | grep -q 'Mach-O'; then
            codesign --force --sign - "$file"
        fi
    done
codesign --force --sign - "$app"
codesign --verify --strict --deep "$app"

output="$repo/dist/standalone/BoseControl.app"
rm -rf "$output"
mkdir -p "$(dirname "$output")"
mv "$app" "$output"
zip="$repo/dist/BoseControl-macOS-$arch.zip"
rm -f "$zip"
ditto -c -k --keepParent "$output" "$zip"
echo "$output"
echo "$zip"
