#!/usr/bin/env python3
"""
Standalone folder access verification script
Used by desktop shortcuts to verify facial recognition before opening folders
Privacy by Design: Photos are deleted immediately after verification
"""

import customtkinter as ctk
from tkinter import messagebox
import cv2
import sys
import os
import time
from PIL import Image, ImageTk
from pathlib import Path

from camera_handler import CameraHandler
from face_detector import FaceDetector
from face_encoder import FaceEncoder
from face_authenticator import FaceAuthenticator
from database import Database

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

FONT_TITLE = ctk.CTkFont(family="Segoe UI", size=24, weight="bold")
FONT_HEADER = ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
FONT_BODY = ctk.CTkFont(family="Segoe UI", size=14)
FONT_BUTTON = ctk.CTkFont(family="Segoe UI", size=14, weight="bold")
FONT_SMALL = ctk.CTkFont(family="Segoe UI", size=12)


class FolderAccessWindow(ctk.CTkToplevel):
    """Standalone window for verifying folder access"""
    def __init__(self, folder_path):
        super().__init__()
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.title(f"Vérification - {Path(folder_path).name}")
        self.geometry("700x600")
        self.resizable(False, False)
        
        self.folder_path = folder_path
        self.camera = None
        self.detector = None
        self.encoder = None
        self.authenticator = None
        self.database = None
        
        self.is_running = False
        self.current_frame = None
        self.verified = False
        self.attempted_count = 0
        self.max_attempts = 30  # 30 frames = ~1 second at 30fps
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.create_widgets()
        self.initialize_components()
    
    def create_widgets(self):
        # Title
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=20, pady=20)
        
        folder_name = Path(self.folder_path).name
        ctk.CTkLabel(
            title_frame,
            text=f"🔓 Accès: {folder_name}",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#00BCD4"
        ).pack()
        
        # Camera frame
        self.camera_frame = ctk.CTkFrame(self, corner_radius=15)
        self.camera_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.video_label = ctk.CTkLabel(self.camera_frame, text="", fg_color="black")
        self.video_label.pack(fill="both", expand=True)
        
        # Info frame
        info_frame = ctk.CTkFrame(self, corner_radius=10)
        info_frame.pack(fill="x", padx=20, pady=(10, 20))
        
        self.status_label = ctk.CTkLabel(
            info_frame,
            text="Présentez votre visage à la caméra...",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.status_label.pack(pady=15)
        
        self.result_label = ctk.CTkLabel(
            info_frame,
            text="",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.result_label.pack(pady=5)
        
        # Button frame
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        ctk.CTkButton(
            btn_frame,
            text="Annuler",
            command=self.on_closing,
            height=40,
            font=ctk.CTkFont(size=12),
            fg_color="#E63946",
            hover_color="#C1121F"
        ).pack(fill="x")
    
    def initialize_components(self):
        try:
            self.database = Database()
            self.camera = CameraHandler(0)
            self.camera.start()
            self.detector = FaceDetector()
            self.encoder = FaceEncoder()
            self.encoder.initialize()
            self.authenticator = FaceAuthenticator(threshold=0.5)
            
            self.is_running = True
            self.verification_loop()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur caméra: {e}")
            self.on_closing()
    
    def verification_loop(self):
        if not self.is_running or self.verified:
            return
        
        frame = self.camera.get_frame()
        if frame is not None:
            self.current_frame = frame.copy()
            
            # Detect face
            bbox, _ = self.detector.detect_face(frame)
            
            display_frame = frame.copy()
            if bbox:
                x_min, y_min, x_max, y_max = bbox
                cv2.rectangle(display_frame, (x_min, y_min), (x_max, y_max), (76, 201, 133), 3)
                
                # Try to authenticate
                face_roi = self.detector.extract_face_roi(frame, bbox)
                if face_roi is not None:
                    embedding = self.encoder.get_embedding(face_roi)
                    # Clean up the face ROI (Privacy by Design)
                    del face_roi
                    
                    if embedding is not None:
                        name, similarity = self.authenticator.authenticate(embedding)
                        
                        # Check if user is allowed to access folder
                        if name:
                            allowed_users = self.database.get_folder_allowed_users(self.folder_path)
                            is_admin = self.database.is_admin(name)
                            
                            if is_admin or name in allowed_users:
                                self.result_label.configure(
                                    text=f"✓ Accès accordé: {name}",
                                    text_color="#00BCD4"
                                )
                                self.status_label.configure(text="Ouverture du dossier...")
                                self.verified = True
                                
                                # Open folder
                                self.after(1000, self.open_folder)
                                return
                            else:
                                self.result_label.configure(
                                    text=f"✗ Accès refusé pour {name}",
                                    text_color="#E63946"
                                )
                        else:
                            self.attempted_count += 1
                            self.result_label.configure(
                                text=f"Visage non reconnu ({similarity:.0%})",
                                text_color="#F4A261"
                            )
                            
                            if self.attempted_count >= self.max_attempts:
                                self.result_label.configure(
                                    text="Vérification échouée",
                                    text_color="#E63946"
                                )
                                self.status_label.configure(text="Fermeture...")
                                self.after(2000, self.on_closing)
                                return
            else:
                self.result_label.configure(text="Aucun visage détecté", text_color="gray")
            
            # Display frame
            img = Image.fromarray(display_frame)
            img = img.resize((660, 400), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.video_label.imgtk = photo
            self.video_label.configure(image=photo)
            
            # Clean up display_frame (Privacy by Design)
            del display_frame
        
        self.after(30, self.verification_loop)
    
    def open_folder(self):
        """Open the folder"""
        try:
            os.startfile(self.folder_path)
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'ouvrir le dossier: {e}")
        finally:
            self.after(500, self.on_closing)
    
    def on_closing(self):
        self.is_running = False
        if self.camera:
            self.camera.stop()
        self.destroy()


class StandaloneApp(ctk.CTk):
    """Standalone application for folder verification"""
    def __init__(self, folder_path):
        super().__init__()
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.title("FaceLock - Vérification d'Accès")
        self.geometry("1x1")
        self.withdraw()  # Hide the main window
        
        # Create verification window
        self.verify_window = FolderAccessWindow(folder_path)
    
    def start(self):
        self.mainloop()


def main():
    if len(sys.argv) < 2:
        print("Usage: python lock_folder.py <folder_path>")
        sys.exit(1)
    
    folder_path = sys.argv[1]
    
    if not os.path.isdir(folder_path):
        messagebox.showerror("Erreur", f"Le dossier n'existe pas: {folder_path}")
        sys.exit(1)
    
    db = Database()
    protected_folders = [f['folder_path'] for f in db.get_protected_folders()]
    
    if folder_path not in protected_folders:
        db.add_protected_folder(folder_path, "system")
    
    app = StandaloneApp(folder_path)
    app.start()


if __name__ == "__main__":
    main()
