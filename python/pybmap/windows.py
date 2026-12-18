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


# Words that vary between a product's catalog name and its Bluetooth name.
_ALIASES = {"quietcomfort": "qc", "ii": "2", "2nd": "2", "noise": "nc"}
_DROP = {"bose", "gen", "headphones", "headphone", "hp", "cancelling", "canceling"}


def normalize_name(name):
    """Reduce a product or Bluetooth name to a comparable key.

    "Bose QC Ultra Headphones (2nd Gen)" and "QuietComfort Ultra
    Headphones II" both become "qcultra2"; "Bose NC 700 HP" and "Noise
    Cancelling Headphones 700" both become "nc700".
    """
    words = re.findall(r"[a-z0-9]+", name.lower())
    return "".join(_ALIASES.get(w, w) for w in words if w not in _DROP)


def _catalog_keys():
    """Normalized catalog name -> library config (None if unsupported)."""
    from .catalog import CATALOG
    keys = {}
    for entry in CATALOG.values():
        if entry.category in ("headphones", "earbuds"):
            keys.setdefault(normalize_name(entry.name), entry.config)
    return keys


def match_name(name):
    """Library config for a paired device name, or None.

    Windows reports no product ID here, so the name is matched against
    the catalog: exactly first, then by the longest catalog name it
    contains (for renamed devices such as "Alex's QC45"). Unsupported
    catalog products take part in the match, so "QC Ultra Earbuds"
    (first generation) never maps to the second generation's config.
    """
    key = normalize_name(name)
    keys = _catalog_keys()
    if key in keys:
        return keys[key]
    found = [k for k in keys if len(k) >= 4 and k in key]
    return keys[max(found, key=len)] if found else None


def find_bmap_device():
    # Renamed headphones can still be selected explicitly by address and
    # model in the desktop app.
    for address, name, _ in paired_devices():
        model = match_name(name)
        if model:
            return address, model
    return None, None
