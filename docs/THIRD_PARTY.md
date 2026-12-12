# Third-party components

The Windows package is a PyInstaller bundle of the program with these components.

| Component | License | Use |
|---|---|---|
| [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) with Qt 6 | GPL-3.0-only (PyQt6); Qt under LGPL-3.0 / GPL-3.0 | User interface |
| [opencv-python](https://github.com/opencv/opencv-python) (OpenCV, FFmpeg) | Apache-2.0; the bundled FFmpeg is LGPL-2.1-or-later | Video capture and MP4 recording |
| [pygrabber](https://github.com/bunkahle/pygrabber) with [comtypes](https://github.com/enthought/comtypes) | MIT | DirectShow camera enumeration and Pin Properties |
| [NumPy](https://numpy.org/) | BSD-3-Clause (and compatible licenses of its parts) | Image arrays |
| [PyInstaller](https://pyinstaller.org/) | GPL-2.0-or-later with the exception that allows distributing the bundled program under any license | Builds the executable |
