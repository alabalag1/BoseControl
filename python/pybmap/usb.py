"""Read-only USB inventory for the Windows and Linux desktop client."""

import ctypes
from pathlib import Path
import re
import sys

from .catalog import BOSE_USB_VID, lookup_device


def _linux_products(root=Path("/sys/bus/usb/devices")):
    for device in root.iterdir():
        try:
            if int((device / "idVendor").read_text(), 16) == BOSE_USB_VID:
                yield int((device / "idProduct").read_text(), 16)
        except (OSError, ValueError):
            # Interface directories have no IDs. Devices can also disappear.
            continue


def _windows_products(ids):
    # Skip composite child interfaces (MI_XX), which repeat the parent PID.
    pattern = rf"USB\\VID_{BOSE_USB_VID:04X}&PID_([0-9A-F]{{4}})\\"
    for instance in ids:
        match = re.match(pattern, instance, re.IGNORECASE)
        if match:
            yield int(match[1], 16)


def _windows_ids():
    api = ctypes.WinDLL("cfgmgr32.dll")
    flags = 0x001 | 0x100  # CM_GETIDLIST_FILTER_ENUMERATOR | PRESENT
    for _ in range(3):
        length = ctypes.c_uint32()
        if api.CM_Get_Device_ID_List_SizeW(ctypes.byref(length), "USB", flags):
            break
        buf = ctypes.create_unicode_buffer(length.value)
        result = api.CM_Get_Device_ID_ListW("USB", buf, length, flags)
        if result == 0:
            return buf[:].split("\0")
        if result != 0x1A:  # CR_BUFFER_SMALL if devices changed during enumeration
            break
    raise OSError("USB device list unavailable")


def connected_usb():
    if sys.platform == "win32":
        products = _windows_products(_windows_ids())
    elif sys.platform.startswith("linux"):
        products = _linux_products()
    else:
        return []
    names = []
    for pid in products:
        entry = lookup_device(pid)
        if entry is None:
            names.append(f"Bose USB device ({pid:04X})")
        elif entry.category in ("headphones", "earbuds"):
            names.append(entry.name)
    return sorted(names)
