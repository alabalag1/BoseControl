"""Enumerate paired classic Bluetooth devices using Windows Bluetooth APIs."""

import ctypes as c
import re


class Search(c.Structure):
    _fields_ = [
        ("size", c.c_uint32), ("authenticated", c.c_int32),
        ("remembered", c.c_int32), ("unknown", c.c_int32),
        ("connected", c.c_int32), ("inquiry", c.c_int32),
        ("timeout", c.c_ubyte), ("radio", c.c_void_p),
    ]


class Device(c.Structure):
    _fields_ = [
        ("size", c.c_uint32), ("address", c.c_uint64),
        ("device_class", c.c_uint32), ("connected", c.c_int32),
        ("remembered", c.c_int32), ("authenticated", c.c_int32),
        ("last_seen", c.c_uint16 * 8), ("last_used", c.c_uint16 * 8),
        ("name", c.c_wchar * 248),
    ]


def paired_devices():
    api = c.WinDLL("BluetoothAPIs.dll", use_last_error=True)
    first = api.BluetoothFindFirstDevice
    first.argtypes = [c.POINTER(Search), c.POINTER(Device)]
    first.restype = c.c_void_p
    advance = api.BluetoothFindNextDevice
    advance.argtypes = [c.c_void_p, c.POINTER(Device)]
    close = api.BluetoothFindDeviceClose
    close.argtypes = [c.c_void_p]

    search = Search(c.sizeof(Search), 1, 1, 0, 1)
    device = Device(c.sizeof(Device))
    handle = first(c.byref(search), c.byref(device))
    if not handle:
        error = c.get_last_error()
        if error == 259:  # ERROR_NO_MORE_ITEMS
            return []
        raise c.WinError(error)
    devices = []
    try:
        while True:
            address = device.address.to_bytes(8, "big")[-6:].hex(":").upper()
            devices.append((address, device.name, bool(device.connected)))
            if not advance(handle, c.byref(device)):
                break
    finally:
        close(handle)
    return sorted(devices, key=lambda item: not item[2])


def find_bmap_device():
    # Windows does not supply a product ID here. Renamed headphones can
    # still be selected explicitly by address and model in the desktop app.
    for address, name, _ in paired_devices():
        name = re.sub(r"[^a-z0-9]", "", name.lower()).replace("quietcomfort", "qc")
        if "qc35" in name:
            return address, "qc35"
        if re.search(r"qcultra(headphones)?(2|ii)", name):
            return address, "qc_ultra2"
    return None, None
