"""JSON interface from the macOS app to the existing Python Bluetooth backend."""

import json
import sys

import pybmap
from pybmap.devices import get_device


def read_device(device, *, fields=None, previous=None):
    snapshot = dict(previous or {}, model=device.device_info["name"])
    unavailable = list(snapshot.get("unavailable", []))
    snapshot["unavailable"] = unavailable

    def read(key, label, getter):
        if fields is not None and key not in fields:
            return
        if label in unavailable:
            unavailable.remove(label)
        try:
            value = getter()
            if value is not None:
                snapshot[key] = value
                return
        except pybmap.BmapError:
            pass
        snapshot[key] = None
        unavailable.append(label)

    read("battery", "Battery", device.battery)

    features = {
        "product_name": ("name", "Device name", "name"),
        "firmware": ("firmware", "Firmware version", "firmware"),
        "anr": ("anr", "Noise cancellation", "anr"),
        "sidetone": ("sidetone", "Sidetone", "sidetone"),
        "multipoint": ("multipoint", "Multipoint", "multipoint"),
        "auto_pause": ("autoPause", "Auto-pause", "auto_pause"),
        "auto_answer": ("autoAnswer", "Auto-answer", "auto_answer"),
    }
    for feature, (key, label, method) in features.items():
        if device.has_feature(feature):
            read(key, label, getattr(device, method))

    if device.has_feature("voice_prompts"):
        read("prompts", "Voice prompts", lambda: device.prompts()[0])
    if device.has_feature("current_mode"):
        if fields is None:
            modes = {entry["idx"]: name for name, entry in device.preset_modes.items()}
            if device.has_feature("get_all_modes"):
                read("profiles", "Custom modes", lambda: [
                    {"id": p.mode_idx, "name": p.name, "command": p.name}
                    for p in device.profiles()
                    if p.editable and p.configured and p.name and p.mode_idx not in modes
                ])
            snapshot["profiles"] = [
                {"id": idx, "name": name.capitalize(), "command": name}
                for idx, name in sorted(modes.items())
            ] + (snapshot.get("profiles") or [])
        read("mode", "Active mode", device.mode_idx)
    if device.has_feature("audio_settings"):
        def read_audio():
            settings = device.audio_settings()
            return settings._asdict() if settings is not None else None
        read("audio", "Audio settings", read_audio)
    if device.has_feature("eq"):
        def read_eq():
            bands = sorted(device.eq() or [], key=lambda band: band.band_id)
            if [band.band_id for band in bands] != [0, 1, 2]:
                return None
            return [
                {"id": b.band_id, "name": b.name, "minimum": b.min_val,
                 "maximum": b.max_val, "value": b.current}
                for b in bands
            ]
        read("eq", "Equalizer", read_eq)
    return snapshot


def update_device(device, control, value):
    controls = {
        "mode": ("current_mode", "set_mode"),
        "anr": ("anr", "set_anr"),
        "noise": ("audio_settings", "set_cnc"),
        "anc": ("audio_settings", "set_anc"),
        "wind": ("audio_settings", "set_wind"),
        "spatial": ("audio_settings", "set_spatial"),
        "eq": ("eq", "set_eq"),
        "sidetone": ("sidetone", "set_sidetone"),
        "multipoint": ("multipoint", "set_multipoint"),
        "autoPause": ("auto_pause", "set_auto_pause"),
        "autoAnswer": ("auto_answer", "set_auto_answer"),
        "prompts": ("voice_prompts", "set_prompts"),
    }
    if control not in controls:
        raise ValueError("Unknown headphone control")
    feature, method = controls[control]
    if not device.has_feature(feature):
        raise ValueError("This control is unavailable on the connected headphones")
    if control == "eq":
        if len(value) != 3 or any(type(v) is not int or not -10 <= v <= 10 for v in value):
            raise ValueError("Expected three EQ values from −10 to +10")
        device.set_eq(*value)
    else:
        getattr(device, method)(value)


def apply_and_read(device, control, value, previous):
    warning = None
    try:
        update_device(device, control, value)
    except (pybmap.BmapError, ValueError) as error:
        warning = str(error)
    fields = {control}
    if control == "mode":
        fields.update(("audio", "eq"))
    elif control in {"noise", "anc", "wind", "spatial"}:
        fields = {"audio", "mode"}
    snapshot = read_device(device, fields=fields if previous else None, previous=previous)
    if control == "eq" and warning is None:
        # EQ band writes in the backend do not check individual acknowledgments.
        if [band["value"] for band in snapshot.get("eq") or []] != value:
            warning = "Couldn’t confirm every EQ value on the headphones."
    if warning is None and any(key in snapshot and snapshot[key] is None for key in fields):
        warning = "Couldn’t read the updated setting. Use Refresh to retry."
    return snapshot, warning


class BridgeSession:
    """One RFCOMM connection for a sequence of serialized app requests."""

    def __init__(self):
        self.device = None
        self.address = None
        self.model = None

    def close(self):
        device, self.device = self.device, None
        if device is not None:
            device.close()

    def request(self, request):
        if request.get("check"):
            return {"ready": True}
        address, model = request.get("address"), request.get("deviceType")
        if not address:
            address, model = self.address, self.model
        if not address:
            address, model = pybmap.find_bmap_device()
            if not address:
                raise pybmap.BmapNotFoundError(
                    "Connect your QuietComfort headphones in System Settings → Bluetooth, then try again."
                )
        get_device(model)
        if self.device is None or (address, model) != (self.address, self.model):
            self.close()
            self.device = pybmap.connect(mac=address, device_type=model)
            self.address, self.model = address, model
        warning = None
        if control := request.get("control"):
            snapshot, warning = apply_and_read(
                self.device, control, request["value"], request.get("previous"))
        else:
            snapshot = read_device(self.device)
        # Reconnect on the next request after a failed operation. Never replay
        # writes: a timed-out command may already have reached the headphones.
        if warning or (not request.get("control") and snapshot["unavailable"]):
            self.close()
        return {"snapshot": snapshot, "address": address,
                "deviceType": model, "warning": warning}


def serve(source, output):
    session = BridgeSession()
    try:
        for line in source:
            try:
                reply = session.request(json.loads(line))
            except Exception as error:
                session.close()
                session.address = session.model = None
                reply = {"error": str(error) or type(error).__name__}
            print(json.dumps(reply), file=output, flush=True)
    finally:
        session.close()


def main():
    if sys.argv[1:] == ["--server"]:
        serve(sys.stdin, sys.stdout)
    else:
        # Retain the single-request interface for build checks and debugging.
        serve([sys.argv[1]], sys.stdout)


if __name__ == "__main__":
    main()
