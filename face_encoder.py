import cv2
import numpy as np


class FaceEncoder:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.initialized = True

    def initialize(self):
        self.initialized = True

    def get_embedding(self, face_image):
        if not self.initialized or face_image is None or face_image.size == 0:
            return None
        
        if len(face_image.shape) == 2:
            gray = face_image
        else:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
        
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        
        if len(faces) == 0:
            return None
        
        x, y, w, h = faces[0]
        
        if len(face_image.shape) == 3:
            face_region = face_image[y:y+h, x:x+w]
        else:
            face_region = gray[y:y+h, x:x+w]
        
        face_resized = cv2.resize(face_region, (100, 100))
        
        if len(face_resized.shape) == 2:
            face_resized = cv2.cvtColor(face_resized, cv2.COLOR_GRAY2BGR)
        
        embedding = face_resized.flatten().astype(np.float32)
        
        embedding = embedding / np.linalg.norm(embedding)
        
        return embedding

    def compute_similarity(self, embedding1, embedding2):
        if embedding1 is None or embedding2 is None:
            return 0.0
        
        embedding1 = embedding1.flatten()
        embedding2 = embedding2.flatten()
        
        dot_product = np.dot(embedding1, embedding2)
        
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        
        return float(similarity)

    def compute_distance(self, embedding1, embedding2):
        if embedding1 is None or embedding2 is None:
            return float('inf')
        
        return np.linalg.norm(embedding1 - embedding2)