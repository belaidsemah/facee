import cv2
import numpy as np


class FaceDetector:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )

    def detect_face(self, frame):
        if frame is None:
            return None, None
        
        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame
        
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        
        if len(faces) > 0:
            x, y, w, h = faces[0]
            
            padding = 20
            x = max(0, x - padding)
            y = max(0, y - padding)
            w = w + padding * 2
            h = h + padding * 2
            
            return (x, y, x + w, y + h), faces[0]
        
        return None, None

    def extract_face_roi(self, frame, bbox):
        if bbox is None:
            return None
        
        x_min, y_min, x_max, y_max = bbox
        
        h, w = frame.shape[:2]
        
        x_min = max(0, x_min)
        y_min = max(0, y_min)
        x_max = min(w, x_max)
        y_max = min(h, y_max)
        
        if x_max <= x_min or y_max <= y_min:
            return None
        
        face_roi = frame[y_min:y_max, x_min:x_max]
        
        return face_roi

    def draw_face_box(self, frame, bbox, label=None, color=(0, 255, 0)):
        if bbox is None or frame is None:
            return frame
        
        x_min, y_min, x_max, y_max = bbox
        
        cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), color, 2)
        
        if label:
            cv2.putText(frame, label, (x_min, y_min - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        return frame

    def get_face_landmarks(self, frame):
        return None