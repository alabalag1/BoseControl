# bosectl

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/aaronsb/bosectl)](https://github.com/aaronsb/bosectl/releases/latest)
[![Devices](https://img.shields.io/badge/Devices-3_supported_·_39_known-green)](docs/architecture.md#device-catalog)
[![Python 3](https://img.shields.io/badge/Python-3-3572A5.svg)](python/)
[![Rust](https://img.shields.io/badge/Rust-1.70+-DEA584.svg)](rust/)
[![C++17](https://img.shields.io/badge/C++-17-f34b7d.svg)](cpp/)
[![Platform: Windows / Linux / macOS](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-blue.svg)](#)

**Control Bose headphones from Windows, Linux and macOS, with no cloud account required.**

![bosectl CLI](docs/media/screenshot.png)

Libraries in Python, Rust, and C++ implementing the Bose BMAP protocol
over Bluetooth RFCOMM. Full control over noise cancellation, EQ, spatial
audio, button mapping, profiles, and device settings through a direct
connection to the headphones.

**Want a desktop app?** [bosectl-qt](https://github.com/aaronsb/bosectl-qt)
is a Qt6 system tray app built on the C++ library, and a working reference
for embedding it: noise cancellation, modes, EQ, and battery reporting to
the desktop through BlueZ. On Arch it's in the AUR as `bosectl-qt`.

> **This is not an exploit.** We use the BMAP protocol's standard SETGET
> operator, which the headphones accept without authentication. No keys
> are extracted, no encryption is broken, no traffic is replayed.

## Supported Devices

| Device                      | NC Control                            | EQ     | Spatial        | Profiles              | Buttons                | Status             |
| --------------------------- | ------------------------------------- | ------ | -------------- | --------------------- | ---------------------- | ------------------ |
| **QC Ultra Headphones 2**   | CNC 0-10 slider                       | 3-band | room/head      | 7 custom slots        | Shortcut remap         | Verified           |
| **QC Ultra Earbuds 2**      | CNC 0-10 (verified)                   | inherited | modes verified | inherited           | inherited              | Battery/status/modes/CNC verified (`edith`) |
| **QuietComfort Headphones** | CNC 0-10 + Wind Block via ModeConfig  | 3-band | field observed | 2 user slots observed | —                      | Verified (`prince`) |
| **QuietComfort 35 / 35 II** | ANR off/high/wind/low                 | —      | —              | —                     | Action remap (VPA/ANC) | Verified           |
| **QuietComfort Earbuds**    | CNC 0-10 via direct SETGET            | 3-band | —              | 4 fixed modes         | Remap                  | Verified (`lando`) |
| **QuietComfort 45**         | CNC 0-10 via ModeConfig               | 3-band | —              | 2 user slots          | Remap                  | Verified (`duran`) |
| **Ultra Open Earbuds**      | — (open-ear)                          | 3-band | —              | switch only           | —                      | Partial (`serena`), from device report |
| **Noise Cancelling Headphones 700** | CNC 0-10 via direct SETGET    | read   | —              | —                     | —                      | Verified (`goodyear`) |

### Device Roadmap

The library includes a [device catalog](docs/architecture.md#device-catalog)
of all known BMAP-capable Bose products. These are recognized by Bluetooth
product ID but don't have tested configurations yet — contributions welcome:

| Device                          | Codename  | Category   | PID      |
| ------------------------------- | --------- | ---------- | -------- |
| QuietComfort Ultra Headphones   | lonestarr | Headphones | `0x4066` |
| QuietComfort Earbuds II         | smalls    | Earbuds    | `0x4064` |
| QuietComfort Ultra Earbuds      | scotty    | Earbuds    | `0x4072` |
| SoundLink Flex                  | phelps    | Speaker    | `0xBC59` |
| SoundLink Flex 2                | mathers   | Speaker    | `0xBC61` |

Adding a new device is usually a configuration entry; devices with different
payload layouts may need a parser/builder pair.
See [Adding a New Device](docs/architecture.md#adding-a-new-device).

## Quick Start

### Library Usage

```python
import pybmap

with pybmap.connect() as dev:
    print(dev.battery())            # 80
    print(dev.name())               # "Obsidian Countess"
    dev.set_anr("high")             # QC35: full noise cancellation
    dev.set_cnc(8)                  # CNC level 0-10 (0=max ANC)
    dev.set_eq(3, 0, -2)            # Bass +3, mid flat, treble -2
    dev.set_buttons(0x10, 4, 2)     # Remap Action button to ANC
```

```rust
use bmap::connect;

let dev = connect(None, None)?;
println!("{}%", dev.battery()?);    // 80
dev.set_anr("high")?;              // QC35
dev.set_cnc(8)?;                   // CNC level 0-10 (0=max ANC)
```

```cpp
#include "bmap.h"

auto dev = bmap::connect();
std::cout << (int)dev->battery() << "%\n";
dev->set_anr("high");              // QC35
dev->set_cnc(8);                   // CNC level 0-10 (0=max ANC)
```

### CLI Usage

```bash
# Auto-detects paired Bose device
bosectl status              # Show model, battery, mode, settings
bosectl cnc 7               # Noise cancellation level (0=max ANC)
bosectl anr high            # Noise cancellation mode (QC35)
bosectl eq 3 0 -2           # EQ: bass/mid/treble
bosectl buttons set ANC     # Remap programmable button
bosectl quiet               # Switch to Quiet mode
```

When `BMAP_MAC` (or Python CLI alias `BOSE_MAC`) is set, also set
`BMAP_DEVICE` to the matching config key. Device type is auto-detected only
when the MAC address is auto-detected.

### Device Catalog API

```python
import pybmap

# Look up any known Bose device by product ID
dev = pybmap.lookup_device(0x4082)
print(dev.name)       # "QuietComfort Ultra Headphones (2nd Gen)"
print(dev.codename)   # "wolverine"

# USB/Bluetooth identification
pybmap.usb_ids(0x4082)    # (0x05A7, 0x4082)
pybmap.modalias(0x4082)   # "bluetooth:v05A7p4082d0000"

# Check support status
pybmap.is_supported(0x4082)  # True — has tested config
pybmap.is_supported(0x4075)  # True — QuietComfort Headphones (prince)
pybmap.is_supported(0x4039)  # True — QuietComfort 45 (duran)
pybmap.supported_devices()   # [wolfcastle, baywolf, duran, prince, wolverine, lando, edith, serena]
pybmap.known_devices()       # full catalog
```

## Installation

### Prerequisites

#### Linux

- **Linux** with BlueZ (standard Bluetooth stack)
- **Bluetooth** adapter (built-in or USB)
- **Bose headphones** paired via `bluetoothctl`

#### macOS

- **macOS** 10.15+
- **Bluetooth** enabled in System Settings
- **Bose headphones** paired/connected via System Settings

### Installation (Python CLI)

Run the installer for your platform. It checks prerequisites (PyObjC on macOS, a Bluetooth-capable Python on Linux) and symlinks `bosectl` into `/usr/local/bin`:

```bash
git clone https://github.com/aaronsb/bosectl.git
cd bosectl
./linux_install.sh    # or ./macOS_install.sh
```

### With pipx (Linux, macOS)

Installs `bosectl` into its own environment and puts it on your `PATH`. On macOS this also pulls in PyObjC.

```bash
git clone https://github.com/aaronsb/bosectl.git
pipx install ./bosectl/python
```

### USB detection in the desktop apps

Connect the headphones with a USB data cable. The macOS, Windows and Linux
apps check for attached Bose devices every few seconds, even if Bluetooth is
disconnected. A charge-only cable cannot carry device information.

| Feature | macOS | Windows and Linux |
| --- | --- | --- |
| USB detection | IOKit | Windows Configuration Manager or Linux sysfs |
| USB playback volume and mute | In the app for a uniquely matched, writable USB output | Use system sound controls |
| Battery, noise cancellation, EQ, modes and preferences | Bluetooth | Bluetooth |

USB detection and Bluetooth pairing are independent. If two devices are
present, check the displayed names before changing settings. USB audio
controls affect the named output and leave the default audio route unchanged.

### Windows and Linux desktop app

![Windows listening dashboard with example device data](docs/media/windows-listening.png)

Both desktop packages include Python, Tk and the `pybmap` Bluetooth library.
They communicate with the headphones directly. Neither requires the
`bosectl` CLI, a separate Python installation or a cloud account.

| Platform | File in `dist/` | Launch |
| --- | --- | --- |
| Windows ARM64 | `BoseControl-arm64.exe` | Double-click for native Windows Bluetooth |
| Windows x64 | `BoseControl.exe` | Double-click the portable executable |
| Linux x86-64 (glibc) | `BoseControl-x86_64.AppImage` | Run `chmod +x BoseControl-x86_64.AppImage` once, then `./BoseControl-x86_64.AppImage` |

The unsigned Windows executable extracts its files into a temporary directory
for the lifetime of the app. If FUSE is unavailable on Linux, launch with
`./BoseControl-x86_64.AppImage --appimage-extract-and-run`.

Linux needs a graphical desktop with X11 or XWayland and BlueZ with
`bluetoothctl` for discovery. Pair and connect the headphones in Bluetooth
settings, then choose **Find headphones**. Windows matches the paired
device name. If discovery misses renamed headphones or selects the wrong
pair, use **Connect manually** with the model and classic Bluetooth address.

The app shows controls supported by the connected model. Use **Apply EQ**
or **Apply** to send slider changes. Other settings apply immediately.
These builds are experimental pending testing with real headphones on each OS.

To build both packages on macOS or Linux, install Python 3.10+, `uv`, `curl`,
NSIS and SquashFS tools (`brew install makensis squashfs` on macOS or
`sudo apt install nsis squashfs-tools` on Ubuntu). Run
`python3 desktop/build.py` from the repository root. The first build downloads
the target Python runtimes and a checksum-verified AppImage runtime. To run directly with a local Python that includes Tk,
use `python3 desktop/app.py`. The desktop workflow tests startup on both OSes.

### Testing Windows ARM64 in Parallels

[Parallels Desktop 26 and later](https://kb.parallels.com/en/114686) share
host audio without exposing the Mac Bluetooth radio to Windows. To exercise
the Windows UI with a real headset, start the Windows VM and connect one
supported headset to macOS. Quit the macOS Bose Control app to release its
connection. Double-click `desktop/Test in Parallels.command` on the Mac.
The default VM is `Windows 11 local`. For another VM, run
`desktop/Test\ in\ Parallels.command "VM name"`.

This requires the project's macOS Python environment, the ARM64 executable
in `dist/`, Parallels Tools and a checkout accessible through `\\Mac\Home`.
The launcher starts the Windows executable in a temporary shared directory.
While the window is open, the Mac reads requests from that directory and
applies selected settings to the connected headphones. Use only with a
trusted guest. Closing the Windows window ends the session. No network
listener is used. To test the Windows Bluetooth stack itself, attach a
Windows ARM64-compatible USB Bluetooth adapter directly to the guest.

To rebuild the ARM64 executable on Windows, use native ARM64 Python 3.13
with working Tk and PyInstaller 6.22.3. From the project root run
`python desktop/build_arm64.py`.

### Native macOS app

Bose Control is a SwiftUI app for macOS 14 and later. It uses the same
Bluetooth backend as the Python CLI. The dashboard shows battery and the
active listening mode. Controls follow the connected model, with noise
control, immersive audio, custom mode selection, and three-band EQ on
QuietComfort Ultra Headphones (2nd Gen), and noise reduction on QC35 and QC35 II.

With Xcode or the macOS command line tools and Python 3 installed, run:

```bash
make python-setup
make macos-app
open dist/BoseControl.app
```

Pair and connect your headphones in System Settings → Bluetooth. Allow
Bluetooth access if macOS prompts, then use Refresh in the app. The app
uses the local Python environment selected at build time. Set
`BOSECTL_PYTHON` to the path of another Python interpreter with PyObjC and
IOBluetooth installed to use that interpreter.

The app keeps its Python helper and Bluetooth connection open between actions,
avoiding repeated connection setup. A failed operation releases the connection
so the next request can reconnect; writes are never automatically replayed.
The first connection still takes longer than subsequent changes. Run
`make macos-test` to test bridge behavior and helper restart/timeout handling.

To explore the controls without paired headphones, run
`open -n dist/BoseControl.app --args --demo`.

### From Release Binaries (Linux)

```bash
# Download from GitHub releases
curl -LO https://github.com/aaronsb/bosectl/releases/latest/download/bmapctl-rust-linux-x86_64
curl -LO https://github.com/aaronsb/bosectl/releases/latest/download/SHA256SUMS
sha256sum -c SHA256SUMS
chmod +x bmapctl-rust-linux-x86_64
sudo cp bmapctl-rust-linux-x86_64 /usr/local/bin/bmapctl
```

### From crates.io (Rust, Linux)

```bash
cargo install bose-bmap   # installs the bmapctl binary
cargo add bose-bmap       # use as a library; the import is still `use bmap::`
```

### From Source

The C++ build and `make test` need the BlueZ development headers, plus CMake and a Rust toolchain:

| Distribution | Package |
|---|---|
| Debian / Ubuntu | `libbluetooth-dev` |
| Fedora | `bluez-libs-devel` |
| Arch | `bluez-libs` |

```bash
git clone https://github.com/aaronsb/bosectl.git
cd bosectl
make test          # Run all tests (Python + Rust + C++; automatically installs macOS test deps and handles missing toolchains)
make artifacts     # Build release binaries + SHA256SUMS
```

See `make help` for all targets.

### Pairing

If your headphones aren't already paired:

```bash
bluetoothctl
> scan on
> pair XX:XX:XX:XX:XX:XX
> trust XX:XX:XX:XX:XX:XX
> connect XX:XX:XX:XX:XX:XX
> exit
```

`bosectl` auto-detects paired Bose devices by their BMAP service UUID —
no MAC address configuration needed, even with renamed headphones.

## Architecture

Three libraries sharing the same layered design:

```
Application → BmapConnection → Device Config → Transport → Protocol → Bluetooth RFCOMM
```

- **Protocol** — binary BMAP packet codec
- **Transport** — RFCOMM socket with drain mode for async responses
- **Device Config** — data-only description of each headphone model (addresses, parsers, quirks)
- **BmapConnection** — typed API that dispatches to the right address/parser per device
- **Catalog** — all known Bose BMAP devices with product IDs, codenames, and USB identifiers

Device differences (RFCOMM channel, init packets, feature availability) are
expressed as config data. Devices with new payload layouts can point to
device-specific parsers and builders.

Full documentation: **[docs/architecture.md](docs/architecture.md)**

## How It Works

Bose headphones speak **BMAP** (Bose Messaging and Protocol) over
Bluetooth RFCOMM. The protocol is organized into function blocks
(groups of features) and operators (read, write, action).

The key insight: while Bose gates SET (operator 0) behind cloud-mediated
ECDH authentication, **SETGET** (operator 2) and **START** (operator 5)
are unauthenticated on the Settings and AudioModes blocks. This gives
full control over every user-facing setting.

Full protocol reference: **[NOTES.md](NOTES.md)**,
**[QuietComfort Headphones notes](docs/quietcomfort-headphones-prince.md)**, and
**[QuietComfort 45 notes](docs/quietcomfort-45-duran.md)**.

### How We Found This

1. Connected over RFCOMM, probed all channels — channel 2 (QC Ultra 2) and 8 (QC35) responded with BMAP
2. Captured Bluetooth HCI traffic while toggling settings in the Bose app
3. DNS-hijacked the cloud API and noticed mode switching still worked — the app uses START, not SET
4. Systematically tested every operator on every function block to map the auth boundary

## Project Structure

```
├── python/pybmap/       # Python library + bosectl CLI
├── rust/src/            # Rust library + bmapctl CLI
├── cpp/src/             # C++ library + bmapctl CLI
├── docs/                # Architecture guide, device docs
├── NOTES.md             # Protocol reverse engineering notes
├── Makefile             # Build, test, release across all languages
└── fixtures/            # Captured protocol data
```

## Building & Releasing

```bash
make test                       # All tests (Python, Rust, C++)
make artifacts                  # Build + strip + SHA256SUMS in dist/
make release VERSION=vX.Y.Z     # Test → build → tag main and create the GitHub release
make clean                      # Remove all build artifacts
```

## Contributing

Fixes, new devices and hardware reports are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says what a pull request needs to show, and pull requests target the `integration` branch. Agents working on the code also read [AGENTS.md](AGENTS.md).

## License

MIT
