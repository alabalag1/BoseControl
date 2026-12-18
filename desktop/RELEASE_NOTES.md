Bose Control desktop apps for macOS, Windows and Linux. They control Bose headphones over Bluetooth, with no Bose app or cloud account.

> This is a fork of **[aaronsb/bosectl](https://github.com/aaronsb/bosectl)**. The BMAP protocol research, the `pybmap` library and the device support all come from Aaron Bockelie and the upstream contributors; these apps are front ends to that work. Not affiliated with or endorsed by Bose Corporation.

## Downloads

| Platform | File | How to open |
| --- | --- | --- |
| macOS 14+ (Apple silicon) | `BoseControl-macOS-arm64.zip` | Unzip and move **BoseControl.app** to Applications. The app is not notarized, so the first launch is blocked: open **System Settings → Privacy & Security** and choose **Open Anyway**. Allow Bluetooth when asked. |
| Windows 10/11 (x64) | `BoseControl.exe` | A portable app with no installer. It is unsigned, so SmartScreen may warn: choose **More info → Run anyway**. |
| Linux x86-64 (glibc) | `BoseControl-x86_64.AppImage` | `chmod +x BoseControl-x86_64.AppImage && ./BoseControl-x86_64.AppImage`. Needs BlueZ and an X11 or XWayland desktop. Without FUSE, add `--appimage-extract-and-run`. |

`SHA256SUMS` lists each file's checksum. Check a download with `shasum -a 256 -c SHA256SUMS` (macOS) or `sha256sum -c SHA256SUMS` (Linux).

Pair and connect the headphones in your system's Bluetooth settings first, then open the app.

## Supported headphones

The apps support every model in upstream `pybmap` 0.6.0: QC Ultra Headphones 2, QC Headphones (2nd Gen), QC Ultra Earbuds 2, QuietComfort Headphones, QuietComfort 45, QuietComfort Earbuds, QuietComfort 35 / 35 II, Ultra Open Earbuds and Noise Cancelling Headphones 700. See the [README](https://github.com/alabalag1/bosectl/tree/{{TAG}}#what-the-apps-control) for what each model can change.

## Testing status

- **macOS:** tested with QC Ultra Headphones 2.
- **Windows and Linux:** the packages start and pass their tests in CI. Neither has been tested with real headphones yet.
- **Other models:** support relies on upstream's hardware reports and the library's tests. They have not been tried with these apps.

Report app problems in [this repository's issues](https://github.com/alabalag1/bosectl/issues). Report library or device-support problems [upstream](https://github.com/aaronsb/bosectl/issues).
