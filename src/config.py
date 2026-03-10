from PyQt6.QtCore import QSettings

class AppConfig:
    def __init__(self, organization="VPre", application="VPre Webcam Control"):
        self.settings = QSettings(organization, application)
        
    def get_last_camera_index(self):
        # Default to 0 if not previously set
        return int(self.settings.value("camera/last_index", 0))
        
    def set_last_camera_index(self, index):
        self.settings.setValue("camera/last_index", int(index))
        
    def get_aspect_ratio_constraint(self):
        # Default to Auto constraint
        # 0 = Auto
        # 1 = Native
        # 2 = 16:9
        # 3 = 4:3
        # 4 = 1:1
        return self.settings.value("view/aspect_ratio", "Auto")
        
    def set_aspect_ratio_constraint(self, ratio_str):
        self.settings.setValue("view/aspect_ratio", str(ratio_str))

    def get_autostart(self):
        return self.settings.value("camera/autostart", False, type=bool)

    def set_autostart(self, autostart: bool):
        self.settings.setValue("camera/autostart", bool(autostart))

    def get_default_camera_index(self):
        return int(self.settings.value("camera/default_index", -1))

    def set_default_camera_index(self, index: int):
        self.settings.setValue("camera/default_index", int(index))

    def get_pin_properties(self, source_name: str) -> dict:
        import json
        val = self.settings.value(f"camera/pin_props/{source_name}", "{}")
        try:
            return json.loads(val)
        except:
            return {}

    def set_pin_properties(self, source_name: str, props: dict):
        import json
        self.settings.setValue(f"camera/pin_props/{source_name}", json.dumps(props))
