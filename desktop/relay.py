"""One private shared directory per Parallels test. No network listener."""

import json
from pathlib import Path
import time
import uuid


def publish(path, payload):
    tmp = path.with_name(uuid.uuid4().hex)
    with tmp.open("x", encoding="utf-8") as file:
        json.dump(payload, file)
    tmp.replace(path)


class MacSession:
    def __init__(self, directory):
        self.folder = Path(directory)

    def close(self):
        pass

    def request(self, request):
        key = uuid.uuid4().hex
        publish(self.folder / "request.json", {
            "id": key, "control": request.get("control"), "value": request.get("value")
        })
        reply = self.folder / (key + ".json")
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            if reply.exists():
                result = json.loads(reply.read_text(encoding="utf-8"))
                reply.unlink()
                return result
            time.sleep(0.1)
        raise TimeoutError("No reply from the Mac. Restart the Parallels test launcher.")
