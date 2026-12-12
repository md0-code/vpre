import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from config import AppConfig
from gui import MainWindow

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

    return os.path.join(base_path, relative_path)

def main():
    # Hide verbose Qt multimedia logs
    os.environ["QT_LOGGING_RULES"] = "qt.multimedia.*.debug=false;qt.multimedia.*.info=false;qt.multimedia.*.warning=false"

    # Set the App User Model ID on Windows so the taskbar icon is correctly displayed
    if sys.platform == "win32":
        import ctypes
        
        # Hide the console window if it spawned
        ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)

        myappid = 'vpre.webcam.preview.standalone.1' # arbitrary string
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        
    app = QApplication(sys.argv)
    app_icon = QIcon(resource_path("vpre_icon.ico"))
    app.setWindowIcon(app_icon)
    
    # Initialize Configuration
    config = AppConfig()
    
    # Create and show Main Window
    window = MainWindow(config)
    window.setWindowIcon(app_icon)  # must be set on the window directly for the taskbar
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
