#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
test_dir="$(mktemp -d "${TMPDIR:-/tmp}/bosectl-client.XXXXXX")"
trap 'rm -rf "$test_dir"' EXIT
contents="$test_dir/Test.app/Contents"
mkdir -p "$contents/MacOS" "$contents/Resources"
cp macos/Info.plist "$contents/Info.plist"
plutil -replace CFBundleExecutable -string Test "$contents/Info.plist"
python="${BOSECTL_PYTHON:-$PWD/python/.venv/bin/python}"
plutil -insert BoseControlPython -string "$python" "$contents/Info.plist"
cat > "$contents/Resources/bridge.py" <<'PY'
import json
import os
import sys
import time
count = 0
for line in sys.stdin:
    request = json.loads(line)
    control = request.get('control')
    if control == 'crash':
        os._exit(1)
    if control == 'hang':
        time.sleep(10)
    if control == 'malformed':
        print('not json', flush=True)
        continue
    count += 1
    print(json.dumps({'snapshot': {'model': 'Test', 'battery': count, 'unavailable': []}}), flush=True)
PY
xcrun swiftc -parse-as-library -module-cache-path "$test_dir/cache" \
    macos/Headphones.swift macos/test_client.swift -o "$contents/MacOS/Test"
echo "Absolute helper Python (development build):"
"$contents/MacOS/Test"

# The standalone build names its bundled runtime relative to Resources.
mkdir -p "$contents/Resources/python/bin"
ln -s "$python" "$contents/Resources/python/bin/python3"
plutil -replace BoseControlPython -string python/bin/python3 "$contents/Info.plist"
echo "Bundled helper Python (standalone build):"
"$contents/MacOS/Test"
