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
- Python 3.12 or newer
- A DirectShow-compatible webcam, capture card, or video input device

This project is Windows-only in its current form because it relies on DirectShow and Windows-specific camera property pages.

## Install

Create and activate a virtual environment, then install the dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

## Run

Start the desktop app with:

```powershell
python main.py
```

## Typical Usage

1. Launch the app.
2. Select the desired camera from `Video Source`.
3. Click `Start`.
4. If needed, click `Pin Properties` to choose the stream format exposed by the device.
5. If needed, click `Driver Settings` for device-specific controls such as exposure or focus.
6. Choose an aspect mode from `View`.
7. Use `4:3` when the incoming image looks unnaturally widened and should be squeezed back to its original 4:3 proportions.
8. Click `Record` to save an MP4 capture.
9. Press `F11` to toggle fullscreen preview.

## Saved Settings

VPre stores these values through `QSettings`:

- Last selected camera
- Default camera
- Autostart flag
- Selected view aspect mode
- Saved pin properties per camera

## Project Structure

```text
main.py              Application entry point
increment_build.py   Build number incrementer
requirements-dev.txt Runtime and packaging dependencies
src/config.py        Persistent app settings
src/camera.py        Camera capture thread and DirectShow pin handling
src/gui.py           Main window and preview logic
src/version.py       Build number
```