import numpy as np
from database import Database
from face_encoder import FaceEncoder


class FaceAuthenticator:
    def __init__(self, threshold=0.5):
        self.database = Database()
        self.encoder = FaceEncoder()
        self.threshold = threshold
        self.known_embeddings = []
        self.known_names = []
        self.load_users()

    def load_users(self):
        users = self.database.get_all_users()
        
        self.known_embeddings = []
        self.known_names = []
        
        for user in users:
            self.known_embeddings.append(user['embedding'])
            self.known_names.append(user['name'])

    def authenticate(self, face_embedding):
        if face_embedding is None or len(self.known_embeddings) == 0:
            return None, 0.0
        
        best_match = None
        best_similarity = 0.0
        
        for i, known_embedding in enumerate(self.known_embeddings):
            similarity = self.encoder.compute_similarity(face_embedding, known_embedding)
            
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = self.known_names[i]
        
        if best_similarity >= self.threshold:
            return best_match, best_similarity
        
        return None, best_similarity

    def add_user(self, name, face_embedding):
        success = self.database.add_user(name, face_embedding)
        
        if success:
            self.load_users()
        
        return success

    def delete_user(self, name):
        success = self.database.delete_user(name)
        
        if success:
            self.load_users()
        
        return success

    def get_user_count(self):
        return self.database.get_user_count()

    def get_all_users(self):
        return self.database.get_all_user_names()

    def set_threshold(self, threshold):
        self.threshold = threshold

    def get_threshold(self):
        return self.threshold

    def is_registered(self, name):
        return self.database.user_exists(name)

    def add_protected_folder(self, folder_path, owner_name):
        return self.database.add_protected_folder(folder_path, owner_name)

    def remove_protected_folder(self, folder_path):
        return self.database.remove_protected_folder(folder_path)

    def get_protected_folders(self):
        return self.database.get_protected_folders()

    def is_folder_protected(self, folder_path):
        return self.database.is_folder_protected(folder_path)

    def get_folder_owner(self, folder_path):
        return self.database.get_folder_owner(folder_path)

    def update_folder_allowed_users(self, folder_path, allowed_users):
        return self.database.update_folder_allowed_users(folder_path, allowed_users)

    def get_folder_allowed_users(self, folder_path):
        return self.database.get_folder_allowed_users(folder_path)

    def set_admin(self, name):
        return self.database.set_admin(name)

    def is_admin(self, name):
        return self.database.is_admin(name)