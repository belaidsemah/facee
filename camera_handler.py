import cv2
import numpy as np
import threading
import time


class CameraHandler:
    def __init__(self, camera_index=0):
        self.camera_index = camera_index
        self.capture = None
        self.current_frame = None
        self._is_running = False
        self.thread = None
        self.lock = threading.Lock()

    def start(self):
        if self._is_running:
            return
        
        self.capture = cv2.VideoCapture(self.camera_index)
        
        if not self.capture.isOpened():
            raise RuntimeError(f"Cannot open camera {self.camera_index}")
        
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        self._is_running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self._is_running = False
        
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        
        if self.capture:
            self.capture.release()
            self.capture = None

    def _capture_loop(self):
        while self._is_running:
            ret, frame = self.capture.read()
            
            if ret:
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                with self.lock:
                    self.current_frame = frame_rgb
            else:
                time.sleep(0.01)

    def get_frame(self):
        with self.lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
        return None

    def is_available(self):
        return self.is_running and self.get_frame() is not None

    @property
    def is_active(self):
        return self.is_running

    @property
    def is_running(self):
        return self._is_running
    
    @is_running.setter
    def is_running(self, value):
        self._is_running = value

    def get_brightness_level(self):
        frame = self.get_frame()
        
        if frame is None:
            return 0
        
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        brightness = np.mean(gray)
        
        if brightness < 50:
            return "low"
        elif brightness < 150:
            return "good"
        else:
            return "high"

    def get_display_frame(self):
        frame = self.get_frame()
        
        if frame is None:
            return None
        
        return cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)