"""Run the Windows UI against the Mac's currently connected Bose headset."""

import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import subprocess
import sys
import tempfile
import time

from relay import publish

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "python"), str(ROOT / "macos")]
from IOBluetooth import IOBluetoothDevice
from bridge import BridgeSession
from pybmap.catalog import lookup_device


def connected():
    targets = []
    for device in IOBluetoothDevice.pairedDevices() or []:
        entry = lookup_device(device.productID())
        if entry and entry.config and device.isConnected():
            targets.append((str(device.getAddressString()), entry.config))
    if not targets:
        # IOBluetooth can return stale pairing records on Apple silicon.
        report = subprocess.check_output(
            ["/usr/sbin/system_profiler", "SPBluetoothDataType", "-json"], timeout=10)
        for controller in json.loads(report)["SPBluetoothDataType"]:
            for item in controller.get("device_connected", []):
                for info in item.values():
                    if info.get("device_vendorID", "").lower() not in ("0x009e", "0x05a7"):
                        continue
                    entry = lookup_device(int(info.get("device_productID", "0"), 16))
                    if entry and entry.config:
                        targets.append((info["device_address"].replace(":", "-"), entry.config))
    if len(targets) != 1:
        raise ValueError("Connect exactly one supported Bose headset in macOS, then retry.")
    return targets[0]


def serve(folder, guest):
    session = BridgeSession()
    request = folder / "request.json"
    previous = None
    try:
        while guest.poll() is None:
            if not request.exists():
                time.sleep(0.1)
                continue
            with os.fdopen(os.open(request, os.O_RDONLY | os.O_NOFOLLOW), "rb") as file:
                data = json.loads(file.read(4096))
            request.unlink()
            key = data["id"]
            if not re.fullmatch("[a-f0-9]{32}", key):
                raise ValueError("Invalid request ID")
            try:
                address, model = connected()
                control = data.get("control")
                if control and (not previous or session.address != address):
                    raise ValueError("Headphones changed. Refresh before updating settings.")
                result = session.request(dict(address=address, deviceType=model,
                                              control=control, value=data.get("value"),
                                              previous=previous))
                previous = result["snapshot"]
                print("Read", previous["model"], "via Mac Bluetooth" if not control else "after update",
                      flush=True)
            except Exception as error:
                previous = None
                session.close()
                result = {"error": str(error)}
                print(str(error), flush=True)
            publish(folder / (key + ".json"), result)
        return guest.returncode
    finally:
        session.close()


def main():
    vm = sys.argv[1] if len(sys.argv) > 1 else "Windows 11 local"
    with tempfile.TemporaryDirectory(prefix="vm-", dir=ROOT / "dist") as temp:
        folder = Path(temp)
        exe = folder / "BoseControl-arm64.exe"
        shutil.copyfile(ROOT / "dist" / exe.name, exe)
        shared = PureWindowsPath(r"\\Mac\Home") / exe.relative_to(Path.home())
        print(f"Starting Bose Control in {vm}. Close the Windows app to stop sharing.", flush=True)
        # prlctl can detach a GUI process. Keep a console parent until it exits.
        path = str(shared).replace("'", "''")
        script = (f"$app = Start-Process -FilePath '{path}' -ArgumentList '--parallels' "
                  "-Wait -PassThru -ErrorAction Stop; exit $app.ExitCode")
        with subprocess.Popen(["/usr/local/bin/prlctl", "exec", vm, "--current-user",
                               "powershell.exe", "-NoProfile", "-Command", script]) as guest:
            return serve(folder, guest)


if __name__ == "__main__":
    sys.exit(main())
