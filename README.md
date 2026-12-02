# VirtualMonitor — Windows Extended Display + Galaxy S9

This repository builds one final ZIP containing:
- Android receiver APK.
- Windows GUI sender EXE.
- Signed Windows Virtual Display Driver package (downloaded from the upstream release during GitHub Actions).
- Driver installation script and installation guide.

## This version is designed to create an actual extended Windows display

It uses the signed **Virtual Display Driver / IddCx** from `VirtualDrivers/Virtual-Display-Driver` release 25.7.23. The Windows installation script registers the signed driver using NefCon, imports the driver's publisher certificate as documented by the upstream community installation script, and invokes `DisplaySwitch.exe /extend`.

After installation, Windows should enumerate an additional virtual monitor in **Settings → System → Display**. The Windows GUI uses MSS to enumerate monitors, select the virtual display, capture that monitor and stream it over Wi-Fi to the Android receiver. Drag a window onto the extra monitor to display it on the phone.

This is **not Miracast** and does not add the phone to `Win + K`. It creates an IddCx virtual monitor on the PC and streams that display to Android.

## GitHub build

1. Create a GitHub repository.
2. Extract this project ZIP and upload all contents to the repository root.
3. Open **Actions** and run `Build VirtualMonitor Extended Display`.
4. Wait for the `android`, `windows`, and `final-package` jobs to complete.
5. Download artifact **VirtualMonitor-FINAL-ZIP**.
6. That artifact contains the installable APK, EXE, signed VDD driver files and instructions.

The Windows job downloads fixed upstream driver releases:
- VirtualDrivers VDD 25.7.23 signed x64 driver-only package.
- NefCon v1.14.0.

Driver code is not modified or silently re-signed by this project. The upstream driver package and source are identified in `windows/DRIVER-SOURCES.txt`.

## Installation

Follow `INSTALL_RU.txt` included in the repository and final artifact.

## Architecture

`Windows extended desktop -> IddCx virtual monitor -> MSS capture of selected virtual display -> JPEG/TCP over local Wi-Fi -> Android ServerSocket -> Bitmap preview`

The virtual display is created by the third-party signed IddCx driver. The in-project Windows application streams the selected monitor. Android remains a normal app; no root or bootloader unlock is required on Galaxy S9.

## Current limitations

- JPEG/TCP is a first working transport, not an optimized low-latency H.264 pipeline.
- The virtual monitor is installed on Windows, not announced as Miracast in `Win + K`.
- Touch back-channel, audio, HDR, HDCP and automatic resolution negotiation are not included.
- The driver install needs administrator approval and is intended for Windows 10/11 x64.
- A driver can affect display topology. If anything goes wrong, boot into Safe Mode and uninstall the Virtual Display Driver from Device Manager.

## Upstream references

- Virtual Display Driver: https://github.com/VirtualDrivers/Virtual-Display-Driver
- NefCon: https://github.com/nefarius/nefcon
- Microsoft IddCx overview: https://learn.microsoft.com/windows-hardware/drivers/display/indirect-display-driver-model-overview
- Upstream driver install procedure: https://github.com/VirtualDrivers/Virtual-Display-Driver/blob/master/Community%20Scripts/silent-install.ps1
