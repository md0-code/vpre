import cv2
import time
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QImage
import pygrabber.dshow_graph
from pygrabber.dshow_core import ISpecifyPropertyPages, IAMStreamConfig, VIDEOINFOHEADER
import pygrabber.dshow_ids
from ctypes import windll, oledll, byref, cast, POINTER
from comtypes import IUnknown

LPUNKNOWN = POINTER(IUnknown)


def _fourcc_int_to_str(value):
    try:
        value = int(value)
        chars = [chr((value >> (8 * offset)) & 0xFF) for offset in range(4)]
        fourcc = "".join(chars).strip("\x00 ")
        return fourcc if len(fourcc) == 4 else ""
    except Exception:
        return ""


def _find_matching_format_index(formats, width, height, fps, fourcc):
    if not formats:
        return None

    normalized_fourcc = (fourcc or "").upper()
    exact_matches = []
    size_matches = []

    for fmt in formats:
        fmt_fourcc = str(fmt.get("media_type_str", "")).upper()
        fmt_width = int(fmt.get("width", 0))
        fmt_height = int(fmt.get("height", 0))
        min_fps = float(fmt.get("min_framerate", 0.0) or 0.0)
        max_fps = float(fmt.get("max_framerate", 0.0) or 0.0)

        if fmt_width != width or fmt_height != height:
            continue

        size_matches.append(fmt)

        if normalized_fourcc and fmt_fourcc != normalized_fourcc:
            continue

        if fps > 0 and min_fps > 0 and max_fps > 0 and not (min_fps <= fps <= max_fps):
            continue

        exact_matches.append(fmt)

    if exact_matches:
        if fps > 0:
            return min(
                exact_matches,
                key=lambda fmt: abs(float(fmt.get("max_framerate", fps)) - fps)
            ).get("index")
        return exact_matches[0].get("index")

    if size_matches:
        if normalized_fourcc:
            same_codec = [fmt for fmt in size_matches if str(fmt.get("media_type_str", "")).upper() == normalized_fourcc]
            if same_codec:
                return same_codec[0].get("index")
        return size_matches[0].get("index")

    return None

def _custom_show_properties(obj):
    try:
        spec_pages = obj.QueryInterface(ISpecifyPropertyPages)
        cauuid = spec_pages.GetPages()
        if cauuid.element_count > 0:
            oledll.oleaut32.OleCreatePropertyFrame(
                0, 0, 0, None,
                1, byref(cast(obj, LPUNKNOWN)),
                cauuid.element_count, cauuid.elements,
                0, 0, None)
            windll.ole32.CoTaskMemFree(cauuid.elements)
    except Exception as e:
        print(f"Properties error: {e}")

class CameraThread(QThread):
    # Signals
    frame_ready = pyqtSignal(QImage)
    properties_updated = pyqtSignal(dict)
    pin_properties_applied = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)

    def __init__(self, camera_index=0, initial_pin_props=None):
        super().__init__()
        self.camera_index = camera_index
        self.initial_pin_props = initial_pin_props or {}
        self.running = False
        self.cap = None
        self._show_settings_requested = False
        self._show_pin_properties_requested = False
        self._active_fps = 0.0
        
        # Recording state
        self.is_recording = False
        self.video_writer = None
        self.recording_error = False

    def start_recording(self, filepath):
        if self.cap is None or not self.cap.isOpened():
            return False

        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30.0

        fourcc = cv2.VideoWriter_fourcc(*'HEVC')
        
        self.video_writer = cv2.VideoWriter(filepath, fourcc, fps, (width, height))
        if not self.video_writer.isOpened():
            self.error_occurred.emit("Failed to open VideoWriter for recording (HEVC/MP4).")
            return False

        self.is_recording = True
        self.recording_error = False
        return True

    def stop_recording(self):
        self.is_recording = False
        if self.video_writer is not None:
            self.video_writer.release()
            self.video_writer = None

    def set_camera_index(self, index):
        self.camera_index = index

    def request_show_settings(self):
        self._show_settings_requested = True

    def request_show_pin_properties(self):
        self._show_pin_properties_requested = True

    def run(self):
        self.running = True
        try:
            # Initialize with DirectShow for deep Windows integration
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
            
            # Apply initial pin properties if provided
            if self.initial_pin_props:
                fcc = self.initial_pin_props.get('fourcc', None)
                w = self.initial_pin_props.get('width', 0)
                h = self.initial_pin_props.get('height', 0)
                fps = self.initial_pin_props.get('fps', 0.0)

                if fcc:
                    self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*fcc))
                if w > 0 and h > 0:
                    self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
                    self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
                if fps > 0:
                    self.cap.set(cv2.CAP_PROP_FPS, fps)
            
            if not self.cap.isOpened():
                self.error_occurred.emit(f"Failed to open video source {self.camera_index}.")
                self.running = False
                return

            # Initial property fetch
            width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            target_fps = self.cap.get(cv2.CAP_PROP_FPS)
            
            self.properties_updated.emit({
                "width": width,
                "height": height,
                "fps": target_fps,
                "actual_fps": 0.0
            })

            frame_count = 0
            start_time = time.time()
            fps_update_time = time.time()

            while self.running:
                # Handle driver settings request in the thread loop
                # because showing settings might block or require thread context
                if self._show_settings_requested:
                    self.cap.set(cv2.CAP_PROP_SETTINGS, 1)
                    self._show_settings_requested = False
                    
                    # Update properties as they might have changed
                    width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    target_fps = self.cap.get(cv2.CAP_PROP_FPS)
                    
                if self._show_pin_properties_requested:
                    self._show_pin_properties_requested = False

                    current_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    current_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    current_fps = float(self.cap.get(cv2.CAP_PROP_FPS))
                    current_fourcc = _fourcc_int_to_str(self.cap.get(cv2.CAP_PROP_FOURCC))
                    
                    # Release the camera so the properties dialog has full control over the pin format
                    self.cap.release()
                    time.sleep(0.1)
                    
                    new_w, new_h, new_fps = 0, 0, 0.0
                    new_fourcc = None
                    format_str = current_fourcc
                    unsupported_h264 = False
                    
                    try:
                        # Use pygrabber to specifically pop up the Pin properties (Stream Format)
                        # because OpenCV does not cleanly separate this from the driver property page.
                        graph = pygrabber.dshow_graph.FilterGraph()
                        graph.add_video_input_device(self.camera_index)
                        device = graph.get_input_device()

                        matching_index = _find_matching_format_index(
                            device.get_formats(),
                            current_w,
                            current_h,
                            current_fps,
                            current_fourcc,
                        )
                        if matching_index is not None:
                            device.set_format(matching_index)

                        _custom_show_properties(device.get_out())
                        
                        new_w, new_h = device.get_current_format()

                        # Extract frame rate too if available 
                        stream_config = device.get_out().QueryInterface(IAMStreamConfig)
                        media_type = stream_config.GetFormat()
                        
                        # Extract the exact FourCC / Color Space format
                        subtype_guid_str = str(media_type.contents.subtype).upper()
                        format_str = pygrabber.dshow_ids.subtypes.get(subtype_guid_str, "")
                        
                        if len(format_str) == 4:
                            new_fourcc = cv2.VideoWriter_fourcc(*format_str)
                            if format_str.upper() in ["H264", "X264", "HEVC", "AVC1"]:
                                unsupported_h264 = True

                        p_video_info_header = cast(media_type.contents.pbFormat, POINTER(VIDEOINFOHEADER))
                        
                        # Fallback for compression format extraction if subtype was weird
                        if new_fourcc is None:
                            compression = p_video_info_header.contents.bmi_header.biCompression
                            if compression > 0:
                                import struct
                                try:
                                    fourcc_str = struct.pack('<I', compression).decode('ascii').strip()
                                    if len(fourcc_str) == 4:
                                        new_fourcc = cv2.VideoWriter_fourcc(*fourcc_str)
                                        if fourcc_str.upper() in ["H264", "X264", "HEVC", "AVC1"]:
                                            unsupported_h264 = True
                                except Exception:
                                    pass
                                    
                        avg_time_per_frame = p_video_info_header.contents.avg_time_per_frame
                        if avg_time_per_frame > 0:
                            new_fps = 10000000.0 / avg_time_per_frame

                    except Exception as e:
                        print(f"Failed to open pin properties via pygrabber: {e}")
                        self.error_occurred.emit(f"Failed to open pin properties via pygrabber: {e}")

                    if unsupported_h264:
                        self.error_occurred.emit("H.264/HEVC formats are currently unsupported by OpenCV's native Windows backends. Falling back to MJPG/YUY2.")
                        new_fourcc = cv2.VideoWriter_fourcc(*'MJPG')

                    # Determine backend: DirectShow struggles with native H264 decoding on Windows,
                    # but Media Foundation (MSMF) handles it effortlessly. 
                    backend = cv2.CAP_DSHOW

                    # Re-open the camera capture stream to apply the new stream format settings
                    self.cap = cv2.VideoCapture(self.camera_index, backend)
                    
                    if new_fourcc is not None:
                        self.cap.set(cv2.CAP_PROP_FOURCC, new_fourcc)
                    if new_w > 0 and new_h > 0:
                        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, new_w)
                        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, new_h)
                    if new_fps > 0:
                        self.cap.set(cv2.CAP_PROP_FPS, new_fps)

                    if not self.cap.isOpened():
                        self.error_occurred.emit("Failed to re-initialize camera after properties adjustment.")
                        self.running = False
                        break

                    # Emit the properties so the GUI can save them to config
                    self.pin_properties_applied.emit({
                        "fourcc": format_str if not unsupported_h264 else "MJPG",
                        "width": new_w,
                        "height": new_h,
                        "fps": new_fps
                    })

                    # Wait a bit to ensure camera frames have started
                    time.sleep(0.5)
                        
                    # Re-open or update frame properties
                    width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    target_fps = self.cap.get(cv2.CAP_PROP_FPS)

                ret, frame = self.cap.read()

                if ret:
                    # FPS calculation
                    frame_count += 1
                    current_time = time.time()
                    if current_time - fps_update_time >= 1.0:
                        self._active_fps = frame_count / (current_time - fps_update_time)
                        frame_count = 0
                        fps_update_time = current_time

                        # Emit properties update including the real measured FPS
                        self.properties_updated.emit({
                            "width": width,
                            "height": height,
                            "fps": target_fps,
                            "actual_fps": round(self._active_fps, 2)
                        })

                    # Convert BGR to RGB
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    
                    if getattr(self, "is_recording", False) and getattr(self, "video_writer", None) is not None:
                        try:
                            self.video_writer.write(frame)
                        except Exception as e:
                            if not self.recording_error:
                                self.error_occurred.emit(f"Error writing to video file: {e}")
                                self.recording_error = True

                    # Convert to QImage
                    h, w, ch = rgb_frame.shape
                    bytes_per_line = ch * w
                    q_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
                    
                    # Emit a copy since the underlying buffer will be reused by OpenCV
                    self.frame_ready.emit(q_img.copy())
                else:
                    self.error_occurred.emit("Lost connection to video source.")
                    break
                    
        except Exception as e:
            self.error_occurred.emit(f"Camera error: {str(e)}")
            
        finally:
            if getattr(self, "is_recording", False):
                self.stop_recording()
            if self.cap is not None:
                self.cap.release()

    def stop(self):
        self.running = False
        if getattr(self, "is_recording", False):
            self.stop_recording()
        self.wait()
