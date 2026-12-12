# VPre

VPre is a lightweight Windows desktop app for previewing USB and DirectShow video sources with quick control over camera selection, driver property dialogs, stream pin formats, aspect correction, and local recording.

The app is built with PyQt6 for the UI, OpenCV for capture and recording, and pygrabber for DirectShow camera enumeration and Pin Properties access.

## Features

- Enumerate Windows camera devices by friendly name.
- Start and stop preview without leaving the main window.
- Save the last-used camera, optional default camera, and autostart preference.
- Open the camera driver settings page.
- Open the DirectShow Pin Properties dialog and persist the selected stream format per camera.
- Show live resolution and measured FPS.
- Toggle fullscreen preview with `F11`.
- Record the current feed to MP4.
- Apply preview aspect modes:
  - `Auto`
  - `Native`
  - `16:9`
  - `4:3`
  - `1:1`
- Use the `4:3` mode to horizontally compress stretched widescreen feeds back to 4:3 for legacy sources that were widened before they reached the PC.

## Requirements

- Windows
- Python 3.11 or newer
- A DirectShow-compatible webcam, capture card, or video input device

This project is Windows-only in its current form because it relies on DirectShow and Windows-specific camera property pages.

## Install from source

Create and activate a virtual environment, then install the dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

## Run

Start the desktop app from source with:

```powershell
python src/main.py
```

Or unpack the release archive `VPre-<version>-windows-x64.zip` and run `VPre.exe`; it needs no Python.

## Build

Needs Python 3.11 or newer and the dependencies above. `tools\build.bat` creates the virtual environment, installs
the requirements and builds `dist\VPre.exe` with PyInstaller; `python tools/build.py` does the build alone. The unpacked
package is in `dist/`, the archive in `dist/releases/`.

## More

The [notes](docs/NOTES.md) describe typical use and the saved settings.

- [Changelog](docs/CHANGELOG.md)
- [Third-party components](docs/THIRD_PARTY.md)
- License: [GPLv3](LICENSE)
