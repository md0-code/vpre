from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QComboBox, QGroupBox,
    QMessageBox, QCheckBox, QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSlot, QTimer
from PyQt6.QtGui import QImage, QPixmap, QIcon, QPainter

from src.config import AppConfig

class VideoPreviewLabel(QLabel):
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: black;")
        self._current_pixmap = None

    def set_pixmap(self, pixmap):
        self._current_pixmap = pixmap
        self.update_display()

    def update_display(self):
        if self._current_pixmap and not self._current_pixmap.isNull():
            # Scale pixmap to fit the label while keeping its internal aspect ratio
            scaled_pixmap = self._current_pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            super().setPixmap(scaled_pixmap)
        else:
            self.clear()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_display()


class MainWindow(QMainWindow):
    def __init__(self, config: AppConfig):
        super().__init__()
        self.config = config
        
        try:
            from src.version import BUILD_NUMBER
            version_str = f" (Build {BUILD_NUMBER})"
        except ImportError:
            version_str = ""
            
        self.setWindowTitle(f"VPre - Video Preview{version_str}")
        self.setMinimumSize(800, 600)
        
        self.camera_thread = None
        self.is_fullscreen = False
        self.aspect_ratio_constraint = self.config.get_aspect_ratio_constraint()
        
        # UI Setup
        self._init_ui()
        
        # Disable controls initially while loading
        self.cam_combo.addItem("Loading cameras...", 0)
        self.cam_combo.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        self.record_btn.setEnabled(False)
        
        # Defer the camera population so the main window paints immediately
        QTimer.singleShot(50, self._delayed_startup)

    def _delayed_startup(self):
        self.cam_combo.clear()
        self.cam_combo.setEnabled(True)
        self._populate_cameras()
        self._load_settings()

    def _init_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Preview Area
        self.preview_label = VideoPreviewLabel()
        self.main_layout.addWidget(self.preview_label, stretch=1)
        
        # Control Panel
        self.control_panel = QWidget()
        self.control_layout = QHBoxLayout(self.control_panel)
        
        # 1. Video Source & Controls
        cam_group = QGroupBox("Video Source")
        cam_layout = QVBoxLayout()
        self.cam_combo = QComboBox()
        self.cam_combo.currentIndexChanged.connect(self._on_camera_selected)
        cam_layout.addWidget(self.cam_combo)
        
        checkbox_layout = QHBoxLayout()
        self.set_default_cb = QCheckBox("Set Default")
        self.autostart_cb = QCheckBox("Autostart")
        
        self.set_default_cb.toggled.connect(self._on_set_default_toggled)
        self.autostart_cb.toggled.connect(self._on_autostart_toggled)
        
        checkbox_layout.addWidget(self.set_default_cb)
        checkbox_layout.addWidget(self.autostart_cb)
        cam_layout.addLayout(checkbox_layout)
        
        cmd_layout = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.stop_btn = QPushButton("Stop")
        self.record_btn = QPushButton("Record")

        self.start_btn.clicked.connect(self.start_capture)
        self.stop_btn.clicked.connect(self.stop_capture)
        self.record_btn.clicked.connect(self.toggle_recording)

        self.stop_btn.setEnabled(False)
        self.record_btn.setEnabled(False)
        self.record_btn.setCheckable(True)

        cmd_layout.addWidget(self.start_btn)
        cmd_layout.addWidget(self.stop_btn)
        cmd_layout.addWidget(self.record_btn)
        cam_layout.addLayout(cmd_layout)
        
        cam_group.setLayout(cam_layout)

        # 3. View Settings
        view_group = QGroupBox("View")
        view_layout = QVBoxLayout()
        self.aspect_combo = QComboBox()
        self.aspect_combo.addItems(["Auto", "Native", "16:9", "4:3", "1:1"])    
        self.aspect_combo.currentTextChanged.connect(self._on_aspect_changed) 
        
        self.fullscreen_btn = QPushButton("Fullscreen (F11)")
        self.fullscreen_btn.clicked.connect(self.toggle_fullscreen)
        
        view_layout.addWidget(self.aspect_combo)
        view_layout.addWidget(self.fullscreen_btn)
        view_group.setLayout(view_layout)
        
        # 4. Properties Display
        props_group = QGroupBox("Properties")
        props_layout = QVBoxLayout()
        self.res_lbl = QLabel("Resolution: N/A")
        self.fps_lbl = QLabel("FPS: N/A")

        self.settings_btn = QPushButton("Driver Settings")
        self.pin_btn = QPushButton("Pin Properties")

        self.settings_btn.clicked.connect(self.open_driver_settings)
        self.pin_btn.clicked.connect(self.open_pin_properties)

        self.settings_btn.setEnabled(False)
        self.pin_btn.setEnabled(False)

        props_layout.addWidget(self.settings_btn)
        props_layout.addWidget(self.pin_btn)
        props_layout.addWidget(self.res_lbl)
        props_layout.addWidget(self.fps_lbl)
        props_group.setLayout(props_layout)
        
        # Add groups to control layout
        self.control_layout.addWidget(cam_group)
        self.control_layout.addWidget(view_group)
        self.control_layout.addWidget(props_group)
        
        self.main_layout.addWidget(self.control_panel)

    def _populate_cameras(self):
        # Using pygrabber to get friendly names. 
        # The index exactly corresponds to cv2 DirectShow index.
        try:
            import pygrabber.dshow_graph
            graph = pygrabber.dshow_graph.FilterGraph()
            cameras = graph.get_input_devices()
        except Exception:
            cameras = []
            
        for idx, cam_name in enumerate(cameras):
            self.cam_combo.addItem(cam_name, idx)
            
        if self.cam_combo.count() == 0:
            self.cam_combo.addItem("No Camera Found", 0)
            self.start_btn.setEnabled(False)

    def _load_settings(self):
        autostart = self.config.get_autostart()
        self.autostart_cb.setChecked(autostart)
        
        default_idx = self.config.get_default_camera_index()
        last_idx = self.config.get_last_camera_index()
        
        # Decide which camera to select initially
        target_idx = default_idx if default_idx >= 0 else last_idx
        
        # Select the saved camera index
        cb_index = -1
        for i in range(self.cam_combo.count()):
            if self.cam_combo.itemData(i) == target_idx:
                cb_index = i
                break
                
        # If autostart is True and our target camera exists, start it up. 
        # (Connect first so `setCurrentIndex` toggles the correct defaults if needed, 
        # but we also explicitly check autostart flag)
        if cb_index >= 0:
            self.cam_combo.setCurrentIndex(cb_index)
            
        ratio = self.config.get_aspect_ratio_constraint()
        idx = self.aspect_combo.findText(ratio)
        if idx >= 0:
            self.aspect_combo.setCurrentIndex(idx)
            
        if autostart and self.cam_combo.count() > 0 and self.cam_combo.itemData(0) != "No Camera Found":
            self.start_capture()

    def _on_camera_selected(self, index):
        if index >= 0:
            # Save the selected camera to config
            cam_idx = self.cam_combo.itemData(index)
            if cam_idx is not None:
                self.config.set_last_camera_index(cam_idx)
                
                # Update Set Default checkbox to match
                default_idx = self.config.get_default_camera_index()
                self.set_default_cb.blockSignals(True)
                self.set_default_cb.setChecked(cam_idx == default_idx)
                self.set_default_cb.blockSignals(False)

            if self.camera_thread and self.camera_thread.running:
                self.stop_capture()
                self.start_capture()

    def _on_set_default_toggled(self, checked):
        if checked:
            cam_idx = self.cam_combo.currentData()
            if cam_idx is not None:
                self.config.set_default_camera_index(cam_idx)
        else:
            self.config.set_default_camera_index(-1)

    def _on_autostart_toggled(self, checked):
        self.config.set_autostart(checked)

    def _on_aspect_changed(self, ratio_str):
        self.aspect_ratio_constraint = ratio_str
        self.config.set_aspect_ratio_constraint(ratio_str)

    def start_capture(self):
        cam_idx = self.cam_combo.currentData()
        if cam_idx is None:
            return
            
        cam_name = self.cam_combo.currentText()
        initial_props = self.config.get_pin_properties(cam_name)
            
        # Defer import to this point to speed up global startup
        from src.camera import CameraThread
            
        self.camera_thread = CameraThread(camera_index=cam_idx, initial_pin_props=initial_props)
        self.camera_thread.frame_ready.connect(self.update_frame)
        self.camera_thread.properties_updated.connect(self.update_properties)
        self.camera_thread.pin_properties_applied.connect(self.save_pin_properties)
        self.camera_thread.error_occurred.connect(self.handle_error)
        
        self.camera_thread.start()
        
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.record_btn.setEnabled(True)
        self.record_btn.setChecked(False)
        self.record_btn.setText("Record")
        self.settings_btn.setEnabled(True)
        self.pin_btn.setEnabled(True)
        self.cam_combo.setEnabled(False)

    def stop_capture(self):
        if self.camera_thread:
            if getattr(self.camera_thread, "is_recording", False):
                self.toggle_recording()
            self.camera_thread.stop()
            self.camera_thread = None

        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.record_btn.setEnabled(False)
        self.record_btn.setChecked(False)
        self.record_btn.setText("Record")
        self.settings_btn.setEnabled(False)
        self.pin_btn.setEnabled(False)
        self.cam_combo.setEnabled(True)
        self.res_lbl.setText("Resolution: N/A")
        self.fps_lbl.setText("FPS: N/A")

    def toggle_recording(self):
        if not self.camera_thread or not self.camera_thread.running:
            return

        if not self.record_btn.isChecked():
            # Stop recording
            self.camera_thread.stop_recording()
            self.record_btn.setText("Record")
        else:
            # Start recording
            import datetime
            import re
            import os
            raw_cam_name = self.cam_combo.currentText()
            # Clean camera name for safe filename
            cam_name = re.sub(r'[\\/*?:"<>|]', "", raw_cam_name).replace(" ", "_")
            timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            default_filename = f"{cam_name}-{timestamp}.mp4"
            
            filepath, _ = QFileDialog.getSaveFileName(
                self, "Save Video", os.path.abspath(default_filename),
                "MP4 Video (*.mp4);;All Files (*)"
            )
            
            if not filepath:
                self.record_btn.setChecked(False)
                return

            success = self.camera_thread.start_recording(filepath)
            if success:
                self.record_btn.setText("Stop Rec")
            else:
                self.record_btn.setChecked(False)
                QMessageBox.warning(self, "Recording Error", "Failed to start recording.")

    def open_driver_settings(self):
        if self.camera_thread and self.camera_thread.running:
            self.camera_thread.request_show_settings()

    def open_pin_properties(self):
        if self.camera_thread and self.camera_thread.running:
            self.camera_thread.request_show_pin_properties()

    @pyqtSlot(QImage)
    def update_frame(self, q_img):
        # Handle aspect ratio view mode.
        # Most modes preserve the full frame with padding, but 4:3 intentionally
        # squeezes over-wide input to correct streams that were pre-stretched to 16:9.
        if self.aspect_ratio_constraint != "Native":
            orig_w = q_img.width()
            orig_h = q_img.height()

            if orig_w > 0 and orig_h > 0:
                current_ratio = orig_w / orig_h

                target_ratio = None
                if self.aspect_ratio_constraint == "Auto":
                    # Find the closest standard ratio based on input resolution
                    ratios = [16 / 9, 16 / 10, 4 / 3, 1.0, 21 / 9]
                    target_ratio = min(ratios, key=lambda r: abs(r - current_ratio))
                elif self.aspect_ratio_constraint == "16:9":
                    target_ratio = 16 / 9
                elif self.aspect_ratio_constraint == "4:3":
                    target_ratio = 4 / 3
                elif self.aspect_ratio_constraint == "1:1":
                    target_ratio = 1.0

                if target_ratio and abs(current_ratio - target_ratio) > 0.01:
                    if self.aspect_ratio_constraint == "4:3" and current_ratio > target_ratio:
                        squeezed_w = max(1, int(round(orig_h * target_ratio)))
                        q_img = q_img.scaled(
                            squeezed_w,
                            orig_h,
                            Qt.AspectRatioMode.IgnoreAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                    else:
                        if current_ratio > target_ratio:
                            canvas_w = orig_w
                            canvas_h = int(round(orig_w / target_ratio))
                        else:
                            canvas_h = orig_h
                            canvas_w = int(round(orig_h * target_ratio))

                        canvas_w = max(canvas_w, orig_w)
                        canvas_h = max(canvas_h, orig_h)

                        padded = QImage(canvas_w, canvas_h, QImage.Format.Format_RGB32)
                        padded.fill(Qt.GlobalColor.black)

                        x = (canvas_w - orig_w) // 2
                        y = (canvas_h - orig_h) // 2

                        painter = QPainter(padded)
                        try:
                            painter.drawImage(x, y, q_img)
                        finally:
                            painter.end()

                        q_img = padded

        pixmap = QPixmap.fromImage(q_img)
        self.preview_label.set_pixmap(pixmap)

    @pyqtSlot(dict)
    def update_properties(self, props):
        w = props.get("width", 0)
        h = props.get("height", 0)
        t_fps = props.get("fps", 0.0)
        a_fps = props.get("actual_fps", 0.0)

        self.res_lbl.setText(f"Resolution: {w}x{h}")
        self.fps_lbl.setText(f"FPS: {a_fps} (Target: {int(t_fps)})")

    @pyqtSlot(dict)
    def save_pin_properties(self, props):
        cam_name = self.cam_combo.currentText()
        if cam_name:
            self.config.set_pin_properties(cam_name, props)

    @pyqtSlot(str)
    def handle_error(self, err_msg):
        self.stop_capture()
        QMessageBox.critical(self, "Camera Error", err_msg)

    def toggle_fullscreen(self):
        if not self.is_fullscreen:
            self.control_panel.hide()
            self.showFullScreen()
            self.is_fullscreen = True
        else:
            self.control_panel.show()
            self.showNormal()
            self.is_fullscreen = False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_F11:
            self.toggle_fullscreen()
        elif event.key() == Qt.Key.Key_Escape and self.is_fullscreen:
            self.toggle_fullscreen()
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self.stop_capture()
        event.accept()
