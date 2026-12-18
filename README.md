# Bose Control

**Control Bose headphones from macOS, Windows and Linux. No Bose app, no account, no cloud.**

Noise cancellation, listening modes, EQ, immersive audio and headphone
preferences, over a direct Bluetooth connection. Built on
[aaronsb/bosectl](https://github.com/aaronsb/bosectl).

<p align="center">
  <img src="docs/media/macos-listening.png" alt="Bose Control on macOS: listening modes and noise control" width="49%">
  <img src="docs/media/macos-equalizer.png" alt="Bose Control on macOS: three-band equalizer" width="49%">
</p>
<p align="center">
  <img src="docs/media/windows-listening.png" alt="Bose Control on Windows: listening dashboard" width="70%">
</p>
<p align="center"><sub>macOS (top) and Windows (bottom), shown with example device data.</sub></p>

<p align="center">
  <a href="https://github.com/alabalag1/BoseControl/releases/latest"><b>Download the latest release</b></a>
  ·
  <a href="#supported-headphones">Supported headphones</a>
  ·
  <a href="#build-from-source">Build from source</a>
  ·
  <a href="#credits">Credits</a>
</p>

[![Latest release](https://img.shields.io/github/v/release/alabalag1/BoseControl?label=release)](https://github.com/alabalag1/BoseControl/releases/latest)
[![Desktop packages](https://github.com/alabalag1/BoseControl/actions/workflows/desktop.yml/badge.svg)](https://github.com/alabalag1/BoseControl/actions/workflows/desktop.yml)
[![Tests](https://github.com/alabalag1/BoseControl/actions/workflows/test.yml/badge.svg)](https://github.com/alabalag1/BoseControl/actions/workflows/test.yml)
[![Platform: macOS / Windows / Linux](https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-blue.svg)](#download)
[![Built on aaronsb/bosectl](https://img.shields.io/badge/built%20on-aaronsb%2Fbosectl-181717?logo=github)](https://github.com/aaronsb/bosectl)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Built on [aaronsb/bosectl](https://github.com/aaronsb/bosectl).** The BMAP
> protocol research, the Python, Rust and C++ libraries, the CLIs and the
> device support come from [Aaron Bockelie](https://github.com/aaronsb) and
> the upstream contributors. Bose Control is a set of desktop front ends to
> that work. This repository started as a fork and keeps upstream's full
> source and history. Please star and support the
> [upstream project](https://github.com/aaronsb/bosectl).
>
> Not affiliated with or endorsed by Bose Corporation. "Bose" and product
> names are trademarks of their owners, used only to identify compatible
> hardware.

## Download

Get the files from the [latest release](https://github.com/alabalag1/BoseControl/releases/latest).
Each app is self-contained: nothing else to install.

| Platform | File | First launch |
| --- | --- | --- |
| **macOS 14+** (Apple silicon) | `BoseControl-macOS-arm64.zip` | Unzip and move **BoseControl.app** to Applications. The app is not notarized, so macOS blocks the first launch: open **System Settings → Privacy & Security** and choose **Open Anyway**. Allow Bluetooth when asked. |
| **Windows 10/11** (x64) | `BoseControl.exe` | Portable, with no installer. It is unsigned, so SmartScreen may ask you to confirm with **More info → Run anyway**. |
| **Linux** x86-64 (glibc) | `BoseControl-x86_64.AppImage` | `chmod +x BoseControl-x86_64.AppImage`, then run it. Needs BlueZ and an X11 or XWayland desktop. Without FUSE, add `--appimage-extract-and-run`. |

`SHA256SUMS` in the release lists each file's checksum
(`shasum -a 256 -c SHA256SUMS` on macOS, `sha256sum -c SHA256SUMS` on Linux).

## Getting started

1. Pair and connect the headphones in your system's Bluetooth settings.
2. Open Bose Control. It finds connected, supported headphones by itself:
   - **macOS** by product ID.
   - **Linux** through BlueZ (`bluetoothctl`).
   - **Windows** by the paired device name. If you renamed the headphones,
     or the wrong pair is picked, use **Connect manually** with the model and
     the classic Bluetooth address.
3. Change settings. Toggles and choices apply immediately. Sliders apply
   when you press **Apply** or **Apply EQ**.

If Bose Control can't connect, close other programs on the same computer
that talk to the headphones (such as `bosectl` or a second Bose Control
window), then use **Refresh** or **Find headphones** again.

## Features

- **Listening modes:** switch presets and your custom modes.
- **Noise control:** cancellation level, ANC on/off and wind block, where
  the model has them.
- **Immersive audio:** off, still or motion on models that support it.
- **Three-band EQ**, with a response curve on Windows and Linux.
- **Preferences:** sidetone, multipoint, auto-pause, auto-answer and voice
  prompts.
- **Battery and status** at a glance.
- **USB detection:** shows headphones attached by USB cable. On macOS it
  also controls USB playback volume and mute.
- **Safe by design:** each change re-reads only that setting. A failed write
  is never replayed automatically. Settings the library cannot yet write
  safely are shown read-only.

## Supported headphones

The apps show only the controls the connected model supports.

| Model | Noise control in the apps | Modes | EQ | Other |
| --- | --- | --- | --- | --- |
| QC Ultra Headphones 2 / QC Headphones (2nd Gen) | Level 0–10, ANC and wind block toggles, immersive audio | Presets and custom | 3-band | Sidetone, multipoint, auto-pause, auto-answer, prompts |
| QC Ultra Earbuds 2 | Same as QC Ultra Headphones 2 | Presets and custom | 3-band | Same as QC Ultra Headphones 2 |
| QuietComfort Headphones | Level, written through the current mode | Presets and custom | 3-band | Voice prompts |
| QuietComfort 45 | Level, written through the current mode | Presets and custom | 3-band | Sidetone, multipoint, prompts |
| QuietComfort Earbuds | Level 0–10 (direct) | Fixed modes | 3-band | Sidetone, multipoint, prompts |
| QuietComfort 35 / 35 II | Off, low, wind or high | — | — | Sidetone, prompts |
| Ultra Open Earbuds | — | Fixed modes | 3-band | Multipoint, prompts |
| Noise Cancelling Headphones 700 | Level 0–10 (direct) | — | Read-only | Sidetone and multipoint read-only |


Bose Control was developed and tested with **QC Ultra Headphones 2**.
Support for the other models relies on upstream's hardware reports and the
library's tests; they have not yet been tried with these apps. Reports are
welcome in [issues](https://github.com/alabalag1/BoseControl/issues).

On QuietComfort Headphones and QC45, the noise level belongs to the active
mode. The library refuses to change it while a built-in preset such as Quiet
or Aware is active. Switch to a custom mode first.

### USB

| Feature | macOS | Windows and Linux |
| --- | --- | --- |
| USB detection | IOKit | Windows Configuration Manager or Linux sysfs |
| USB playback volume and mute | In the app for a uniquely matched, writable USB output | Use system sound controls |
| Battery, noise cancellation, EQ, modes and preferences | Bluetooth | Bluetooth |

USB detection and Bluetooth pairing are independent. If two devices are
present, check the displayed names before changing settings. USB audio
controls affect the named output and leave the default audio route unchanged.


A charge-only cable carries no device information. USB detection and
Bluetooth pairing are independent. If two devices are present, check the
displayed names before changing settings.

## How it works

Bose headphones speak **BMAP** (Bose Messaging and Protocol) over Bluetooth
RFCOMM. The protocol is organized into function blocks (groups of features)
and operators (read, write, action). Bose gates SET (operator 0) behind
cloud-mediated authentication. Upstream found that **SETGET** (operator 2)
and **START** (operator 5) are unauthenticated on the Settings and
AudioModes blocks, which covers every user-facing setting.

How upstream found this:

1. Connected over RFCOMM, probed all channels — channel 2 (QC Ultra 2) and 8 (QC35) responded with BMAP
2. Captured Bluetooth HCI traffic while toggling settings in the Bose app
3. DNS-hijacked the cloud API and noticed mode switching still worked — the app uses START, not SET
4. Systematically tested every operator on every function block to map the auth boundary

> **This is not an exploit.** BMAP's standard SETGET operator is accepted by
> the headphones without authentication. No keys are extracted, no
> encryption is broken, no traffic is replayed.

```
SwiftUI app (macOS) ─┐
                     ├─ bridge.py ─ pybmap ─ RFCOMM ─ headphones
Tk app (Win/Linux) ──┘
```

- **macOS:** a native SwiftUI app. It runs a bundled Python helper
  (`macos/bridge.py` with `pybmap` and PyObjC/IOBluetooth) and keeps one
  connection open between actions.
- **Windows and Linux:** a Tk app with Python and `pybmap` packaged inside.
  Windows uses native RFCOMM sockets and paired-device discovery. Linux uses
  BlueZ sockets, with a fallback for Python builds compiled without
  Bluetooth support.
- **One bridge, all platforms:** `macos/bridge.py` turns app requests into
  library calls and reports back a snapshot of what changed.

Protocol details: [NOTES.md](NOTES.md), [docs/architecture.md](docs/architecture.md),
the [QuietComfort Headphones](docs/quietcomfort-headphones-prince.md) and
[QuietComfort 45](docs/quietcomfort-45-duran.md) reports.

## Build from source

```bash
git clone https://github.com/alabalag1/BoseControl.git
cd BoseControl
```

### macOS

Needs Xcode or the command line tools, and [`uv`](https://docs.astral.sh/uv/).

```bash
make macos-standalone   # self-contained dist/standalone/BoseControl.app + zip
```

For development, build against the checkout's own Python environment instead:

```bash
make python-setup
make macos-app          # dist/BoseControl.app, uses python/.venv
open -n dist/BoseControl.app --args --demo   # explore without headphones
make macos-test         # bridge and helper lifecycle tests
```

`BOSECTL_PYTHON` selects a different interpreter with PyObjC for the
development build.

### Windows and Linux

From macOS or Linux, with Python 3.10+, `uv`, `curl`, NSIS and SquashFS
tools (`brew install makensis squashfs`, or `sudo apt install nsis squashfs-tools`):

```bash
python3 desktop/build.py   # dist/BoseControl.exe and dist/BoseControl-x86_64.AppImage
python3 desktop/app.py     # or run directly with a local Python that has Tk
```

The first build downloads the target Python runtimes and a checksum-verified
AppImage runtime. A native **Windows ARM64** build (`BoseControl-arm64.exe`)
is built on Windows ARM64 with Python 3.13, Tk and PyInstaller 6.22.3:
`python desktop/build_arm64.py`.

<details>
<summary><b>Testing the Windows app in Parallels with a Mac's headphones</b></summary>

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

</details>

### Releases

The [desktop workflow](.github/workflows/desktop.yml) builds all three
apps on every change. It starts each one in CI, and checks that the macOS
app runs from its zip alone. Pushing a `v*` tag publishes a release with
the three apps and `SHA256SUMS`.

## Library and CLI (from bosectl)

This repository includes upstream's libraries and CLIs unchanged, apart from
Windows support in the Python library. Upstream's
[README](https://github.com/aaronsb/bosectl#readme) is the reference; the
essentials are below.

<details>
<summary><b>Devices supported by the library</b></summary>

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

#### Device Roadmap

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

</details>

<details>
<summary><b>Library and CLI usage</b></summary>

#### Library Usage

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

#### CLI Usage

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

#### Device Catalog API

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

</details>

<details>
<summary><b>Installing the CLI</b></summary>

#### Prerequisites

##### Linux

- **Linux** with BlueZ (standard Bluetooth stack)
- **Bluetooth** adapter (built-in or USB)
- **Bose headphones** paired via `bluetoothctl`

##### macOS

- **macOS** 10.15+
- **Bluetooth** enabled in System Settings
- **Bose headphones** paired/connected via System Settings

#### Installation (Python CLI)

Run the installer for your platform. It checks prerequisites (PyObjC on macOS, a Bluetooth-capable Python on Linux) and symlinks `bosectl` into `/usr/local/bin`:

```bash
git clone https://github.com/aaronsb/bosectl.git
cd bosectl
./linux_install.sh    # or ./macOS_install.sh
```

#### With pipx (Linux, macOS)

Installs `bosectl` into its own environment and puts it on your `PATH`. On macOS this also pulls in PyObjC.

```bash
git clone https://github.com/aaronsb/bosectl.git
pipx install ./bosectl/python
```

#### From Release Binaries (Linux)

```bash
# Download from GitHub releases
curl -LO https://github.com/aaronsb/bosectl/releases/latest/download/bmapctl-rust-linux-x86_64
curl -LO https://github.com/aaronsb/bosectl/releases/latest/download/SHA256SUMS
sha256sum -c SHA256SUMS
chmod +x bmapctl-rust-linux-x86_64
sudo cp bmapctl-rust-linux-x86_64 /usr/local/bin/bmapctl
```

#### From crates.io (Rust, Linux)

```bash
cargo install bose-bmap   # installs the bmapctl binary
cargo add bose-bmap       # use as a library; the import is still `use bmap::`
```

#### From Source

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

#### Pairing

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

</details>

<details>
<summary><b>Library architecture</b></summary>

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

</details>

## Repository layout

```
├── macos/               # Bose Control for macOS + the shared Python bridge
├── desktop/             # Bose Control for Windows and Linux, packaging, tests
├── python/pybmap/       # Python library + bosectl CLI (upstream; Windows support added here)
├── rust/src/            # Rust library + bmapctl CLI (upstream)
├── cpp/src/             # C++ library + bmapctl CLI (upstream)
├── conformance/         # Cross-language conformance cases (upstream)
├── docs/                # Architecture guide, device reports, screenshots
├── NOTES.md             # Protocol reverse-engineering notes (upstream)
└── Makefile             # Build, test and release targets (`make help`)
```

## Development

```bash
make test                       # All tests (Python, Rust, C++)
make artifacts                  # Build + strip + SHA256SUMS in dist/
make release VERSION=vX.Y.Z     # Test → build → tag main and create the GitHub release
make clean                      # Remove all build artifacts
```

Agents working on the code also read [AGENTS.md](AGENTS.md).

## Contributing

- **Apps** (`macos/`, `desktop/`): open issues and pull requests here, in
  [BoseControl](https://github.com/alabalag1/BoseControl/issues).
- **Protocol, library and device support:** contribute
  [upstream](https://github.com/aaronsb/bosectl). Its
  [CONTRIBUTING.md](CONTRIBUTING.md) says what a pull request needs to show,
  and upstream pull requests target its `integration` branch.

Hardware reports for models not yet tried with the apps are especially
welcome.

## Credits

- [Aaron Bockelie](https://github.com/aaronsb) and the
  [bosectl contributors](https://github.com/aaronsb/bosectl/graphs/contributors)
  for the BMAP reverse-engineering, the libraries and the device reports.
- Upstream's author also maintains
  [bosectl-qt](https://github.com/aaronsb/bosectl-qt), a Qt6 tray app for
  Linux built on the C++ library.

## License

MIT. See [LICENSE](LICENSE). The copyright is Aaron Bockelie's, as
upstream. The app additions in Bose Control are released under the same
license.
