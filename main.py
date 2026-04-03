# -*- coding: utf-8 -*-
import customtkinter as ctk
from tkinter import filedialog, messagebox
import cv2
import numpy as np
import threading
import time
import os
import sys
import winreg
from PIL import Image, ImageTk
from pathlib import Path
from camera_handler import CameraHandler
from face_detector import FaceDetector
from face_encoder import FaceEncoder
from face_authenticator import FaceAuthenticator
from system_controller import SystemController
from folder_monitor import FolderAccessWatcher
from database import Database


class CapturePhotosWindow(ctk.CTkToplevel):
    """Window for capturing 5 face photos for registration"""
    def __init__(self, parent, title="Enregistrement du Visage"):
        super().__init__(parent)
        self.title(title)
        self.geometry("800x600")
        self.resizable(False, False)
        
        self.camera = None
        self.detector = None
        self.encoder = None
        self.photos_captured = []
        self.max_photos = 5
        self.is_capturing = False
        self.current_frame = None
        
        self.result_embedding = None
        self.result_name = None
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.create_widgets()
        self.initialize_components()
        
    def create_widgets(self):
        # Camera frame
        self.camera_frame = ctk.CTkFrame(self, corner_radius=15)
        self.camera_frame.pack(fill="both", expand=True, padx=15, pady=15)
        
        self.video_label = ctk.CTkLabel(self.camera_frame, text="", fg_color="black")
        self.video_label.pack(fill="both", expand=True)
        
        # Info frame
        info_frame = ctk.CTkFrame(self, height=100, corner_radius=10)
        info_frame.pack(fill="x", padx=15, pady=(0, 15))
        info_frame.grid_columnconfigure(0, weight=1)
        info_frame.grid_columnconfigure(1, weight=1)
        info_frame.grid_columnconfigure(2, weight=1)
        
        self.status_label = ctk.CTkLabel(
            info_frame,
            text=f"Photos capturées: 0/{self.max_photos}",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.status_label.grid(row=0, column=0, padx=10, pady=10)
        
        self.capture_btn = ctk.CTkButton(
            info_frame,
            text="📷 Capturer Photo",
            command=self.capture_photo,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00BCD4",
            hover_color="#0097A7"
        )
        self.capture_btn.grid(row=0, column=1, padx=10, pady=10)
        
        self.clear_btn = ctk.CTkButton(
            info_frame,
            text="🔄 Réinitialiser",
            command=self.clear_photos,
            height=40,
            font=ctk.CTkFont(size=14)
        )
        self.clear_btn.grid(row=0, column=2, padx=10, pady=10)
        
        # Name input frame
        name_frame = ctk.CTkFrame(self, corner_radius=10)
        name_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        ctk.CTkLabel(
            name_frame,
            text="Nom:",
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        self.name_entry = ctk.CTkEntry(name_frame, font=ctk.CTkFont(size=14))
        self.name_entry.pack(side="left", fill="x", expand=True, padx=10)
        
        # Button frame
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        ctk.CTkButton(
            btn_frame,
            text="💾 Enregistrer",
            command=self.save_user,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00BCD4",
            hover_color="#0097A7"
        ).pack(side="left", fill="x", expand=True, padx=5)
        
        ctk.CTkButton(
            btn_frame,
            text="✖ Annuler",
            command=self.on_closing,
            height=40,
            font=ctk.CTkFont(size=14),
            fg_color="#E63946",
            hover_color="#C1121F"
        ).pack(side="left", fill="x", expand=True, padx=5)
    
    def initialize_components(self):
        try:
            self.camera = CameraHandler(0)
            self.camera.start()
            self.detector = FaceDetector()
            self.encoder = FaceEncoder()
            self.encoder.initialize()
            self.is_capturing = True
            self.capture_loop()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur caméra: {e}")
            self.on_closing()
    
    def capture_loop(self):
        if not self.is_capturing:
            return
        
        frame = self.camera.get_frame()
        if frame is not None:
            self.current_frame = frame.copy()
            
            bbox, _ = self.detector.detect_face(frame)
            
            display_frame = frame.copy()
            if bbox:
                x_min, y_min, x_max, y_max = bbox
                cv2.rectangle(display_frame, (x_min, y_min), (x_max, y_max), (0, 188, 212), 3)
            
            img = Image.fromarray(display_frame)
            img = img.resize((780, 440), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.video_label.imgtk = photo
            self.video_label.configure(image=photo)
        
        self.after(30, self.capture_loop)
    
    def capture_photo(self):
        if self.current_frame is None:
            messagebox.showwarning("Attention", "Aucune image disponible")
            return
        
        bbox, _ = self.detector.detect_face(self.current_frame)
        if bbox is None:
            messagebox.showwarning("Attention", "Aucun visage détecté!")
            return
        
        face_roi = self.detector.extract_face_roi(self.current_frame, bbox)
        if face_roi is None:
            messagebox.showwarning("Attention", "Erreur extraction visage")
            return
        
        self.photos_captured.append(face_roi)
        self.status_label.configure(
            text=f"Photos capturées: {len(self.photos_captured)}/{self.max_photos}"
        )
        
        if len(self.photos_captured) >= self.max_photos:
            self.create_embedding()
    
    def clear_photos(self):
        self.photos_captured = []
        self.status_label.configure(text=f"Photos capturées: 0/{self.max_photos}")
    
    def create_embedding(self):
        embeddings = []
        for photo in self.photos_captured:
            emb = self.encoder.get_embedding(photo)
            if emb is not None:
                embeddings.append(emb)
        
        if embeddings:
            avg_embedding = np.mean(embeddings, axis=0)
            avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
            self.result_embedding = avg_embedding
            
            self.photos_captured = []
            
            messagebox.showinfo("Succès", "Photos traitées avec succès!")
            self.save_user()
        else:
            messagebox.showerror("Erreur", "Impossible de créer l'embedding")
    
    def save_user(self):
        if self.result_embedding is None:
            messagebox.showwarning("Attention", "Complétez d'abord la capture (5 photos)")
            return
        
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Attention", "Entrez un nom")
            return
        
        db = Database()
        
        if db.user_exists(name):
            messagebox.showerror("Erreur", "Cet utilisateur existe déjà")
            return
        
        if db.add_user(name, self.result_embedding):
            messagebox.showinfo("Succès", f"Utilisateur {name} enregistré!")
            self.result_name = name
            self.on_closing()
        else:
            messagebox.showerror("Erreur", "Erreur lors de l'enregistrement")
    
    def on_closing(self):
        self.is_capturing = False
        if self.camera:
            self.camera.stop()
        self.destroy()


class AuthenticationWindow(ctk.CTkToplevel):
    """Window for admin authentication"""
    def __init__(self, parent, authenticator):
        super().__init__(parent)
        self.title("Vérification Admin")
        self.geometry("700x600")
        self.resizable(False, False)
        
        self.authenticator = authenticator
        self.camera = None
        self.detector = None
        self.is_running = False
        self.current_frame = None
        self.authenticated_user = None
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.create_widgets()
        self.initialize_components()
    
    def create_widgets(self):
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(
            title_frame,
            text="🔐 Vérification Admin",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack()
        
        self.camera_frame = ctk.CTkFrame(self, corner_radius=15)
        self.camera_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.video_label = ctk.CTkLabel(self.camera_frame, text="", fg_color="black")
        self.video_label.pack(fill="both", expand=True)
        
        info_frame = ctk.CTkFrame(self, corner_radius=10)
        info_frame.pack(fill="x", padx=20, pady=(10, 20))
        
        self.status_label = ctk.CTkLabel(
            info_frame,
            text="Présentez votre visage à la caméra...",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.status_label.pack(pady=15)
        
        self.result_label = ctk.CTkLabel(
            info_frame,
            text="",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.result_label.pack(pady=5)
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        ctk.CTkButton(
            btn_frame,
            text="Annuler",
            command=self.on_closing,
            height=40,
            font=ctk.CTkFont(size=14),
            fg_color="#E63946",
            hover_color="#C1121F"
        ).pack(fill="x")
    
    def initialize_components(self):
        try:
            self.camera = CameraHandler(0)
            self.camera.start()
            self.detector = FaceDetector()
            self.is_running = True
            self.authentication_loop()
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur caméra: {e}")
            self.on_closing()
    
    def authentication_loop(self):
        if not self.is_running:
            return
        
        frame = self.camera.get_frame()
        if frame is not None:
            self.current_frame = frame.copy()
            
            bbox, _ = self.detector.detect_face(frame)
            
            display_frame = frame.copy()
            if bbox:
                x_min, y_min, x_max, y_max = bbox
                cv2.rectangle(display_frame, (x_min, y_min), (x_max, y_max), (0, 188, 212), 3)
                
                face_roi = self.detector.extract_face_roi(frame, bbox)
                if face_roi is not None:
                    embedding = self.authenticator.encoder.get_embedding(face_roi)
                    if embedding is not None:
                        name, similarity = self.authenticator.authenticate(embedding)
                        
                        if name and self.authenticator.database.is_admin(name):
                            self.result_label.configure(
                                text=f"✓ Bienvenue {name}!",
                                text_color="#00BCD4"
                            )
                            self.authenticated_user = name
                            self.status_label.configure(text="Authentification réussie!")
                            self.after(1500, self.on_closing)
                        else:
                            self.result_label.configure(
                                text="Utilisateur non autorisé",
                                text_color="#E63946"
                            )
            
            img = Image.fromarray(display_frame)
            img = img.resize((660, 400), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.video_label.imgtk = photo
            self.video_label.configure(image=photo)
        
        self.after(30, self.authentication_loop)
    
    def on_closing(self):
        self.is_running = False
        if self.camera:
            self.camera.stop()
        self.destroy()


class MainApp(ctk.CTk):
    """Main application with tabbed interface"""
    def __init__(self):
        super().__init__()
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.title("FaceLock - Protection par Faciale")
        self.geometry("1100x700")
        self.resizable(False, False)
        
        self.authenticator = None
        self.camera = None
        self.detector = None
        self.current_admin = None
        self.database = None
        
        self.initialize_components()
        self.create_widgets()
        self.check_admin_status()
    
    def initialize_components(self):
        self.database = Database()
        self.encoder = FaceEncoder()
        self.encoder.initialize()
        self.detector = FaceDetector()
        self.authenticator = FaceAuthenticator(threshold=0.5)
        
        try:
            self.camera = CameraHandler(0)
        except:
            pass
    
    def check_admin_status(self):
        admin_count = self.database.get_admin_count()
        
        if admin_count == 0:
            self.show_setup_admin()
        else:
            self.show_authentication()
    
    def show_setup_admin(self):
        dialog = CapturePhotosWindow(self, "Premier Lancement - Setup Admin")
        self.wait_window(dialog)
        
        if dialog.result_name:
            self.database.set_admin(dialog.result_name)
            self.current_admin = dialog.result_name
            messagebox.showinfo("Succès", f"Admin {dialog.result_name} créé avec succès!")
        else:
            messagebox.showwarning("Annulé", "Setup admin annulé!")
            self.destroy()
    
    def show_authentication(self):
        auth_window = AuthenticationWindow(self, self.authenticator)
        self.wait_window(auth_window)
        
        if auth_window.authenticated_user:
            self.current_admin = auth_window.authenticated_user
        else:
            messagebox.showwarning("Accès Refusé", "Authentification échouée!")
            self.destroy()
    
    def create_widgets(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        header_frame = ctk.CTkFrame(self, height=60, corner_radius=0)
        header_frame.grid(row=0, column=0, sticky="ew")
        header_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(
            header_frame,
            text="🔒 FACELOCK - Protection par Faciale",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#00BCD4"
        ).pack(side="left", padx=20, pady=15)
        
        ctk.CTkLabel(
            header_frame,
            text=f"Admin: {self.current_admin or 'N/A'}",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        ).pack(side="right", padx=20, pady=15)
        
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=1, column=0, sticky="nsew", padx=15, pady=15)
        
        self.users_tab = self.tabview.add("👥 Utilisateurs")
        self.folders_tab = self.tabview.add("📁 Dossiers")
        
        self.create_users_tab()
        self.create_folders_tab()
    
    def create_users_tab(self):
        btn_frame = ctk.CTkFrame(self.users_tab, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkButton(
            btn_frame,
            text="➕ Ajouter Utilisateur",
            command=self.add_user,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00BCD4",
            hover_color="#0097A7"
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            btn_frame,
            text="🔄 Rafraîchir",
            command=self.refresh_users,
            height=40,
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        self.users_frame = ctk.CTkScrollableFrame(self.users_tab, fg_color="transparent")
        self.users_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.refresh_users()
    
    def refresh_users(self):
        for widget in self.users_frame.winfo_children():
            widget.destroy()
        
        users = self.database.get_all_user_names()
        
        if not users:
            ctk.CTkLabel(
                self.users_frame,
                text="Aucun utilisateur",
                font=ctk.CTkFont(size=14),
                text_color="gray"
            ).pack(pady=20)
            return
        
        for user in users:
            is_admin = self.database.is_admin(user)
            user_frame = ctk.CTkFrame(self.users_frame, corner_radius=10, height=60)
            user_frame.pack(fill="x", pady=5)
            user_frame.grid_columnconfigure(0, weight=1)
            
            user_label = f"👤 {user}"
            if is_admin:
                user_label += " [ADMIN]"
            
            ctk.CTkLabel(
                user_frame,
                text=user_label,
                font=ctk.CTkFont(size=14, weight="bold")
            ).grid(row=0, column=0, sticky="w", padx=15, pady=15)
            
            btn_del = ctk.CTkButton(
                user_frame,
                text="🗑 Supprimer",
                command=lambda u=user: self.delete_user(u),
                width=100,
                height=30,
                font=ctk.CTkFont(size=12),
                fg_color="#E63946",
                hover_color="#C1121F"
            )
            btn_del.grid(row=0, column=1, sticky="e", padx=15, pady=15)
    
    def add_user(self):
        dialog = CapturePhotosWindow(self, "Ajouter Utilisateur")
        self.wait_window(dialog)
        
        if dialog.result_name:
            self.refresh_users()
    
    def delete_user(self, name):
        if name == self.current_admin:
            messagebox.showerror("Erreur", "Impossible de supprimer l'admin actuel!")
            return
        
        if messagebox.askyesno("Confirmation", f"Supprimer {name}?"):
            self.database.delete_user(name)
            self.refresh_users()
    
    def create_folders_tab(self):
        btn_frame = ctk.CTkFrame(self.folders_tab, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkButton(
            btn_frame,
            text="➕ Ajouter Dossier",
            command=self.add_folder,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#00BCD4",
            hover_color="#0097A7"
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            btn_frame,
            text="💻 Créer Raccourci Bureau",
            command=self.create_desktop_shortcut,
            height=40,
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            btn_frame,
            text="🖱 Menu Contextuel",
            command=self.add_to_context_menu,
            height=40,
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        ctk.CTkButton(
            btn_frame,
            text="🔄 Rafraîchir",
            command=self.refresh_folders,
            height=40,
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        self.folders_frame = ctk.CTkScrollableFrame(self.folders_tab, fg_color="transparent")
        self.folders_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.refresh_folders()
    
    def refresh_folders(self):
        for widget in self.folders_frame.winfo_children():
            widget.destroy()
        
        folders = self.database.get_protected_folders()
        
        if not folders:
            ctk.CTkLabel(
                self.folders_frame,
                text="Aucun dossier protégé",
                font=ctk.CTkFont(size=14),
                text_color="gray"
            ).pack(pady=20)
            return
        
        for folder in folders:
            folder_frame = ctk.CTkFrame(self.folders_frame, corner_radius=10)
            folder_frame.pack(fill="x", pady=5)
            folder_frame.grid_columnconfigure(0, weight=1)
            
            info_text = f"📁 {Path(folder['folder_path']).name}\n{folder['folder_path']}"
            ctk.CTkLabel(
                folder_frame,
                text=info_text,
                font=ctk.CTkFont(size=12),
                justify="left"
            ).grid(row=0, column=0, sticky="w", padx=15, pady=10)
            
            ctrl_frame = ctk.CTkFrame(folder_frame, fg_color="transparent")
            ctrl_frame.grid(row=0, column=1, sticky="e", padx=15, pady=10)
            
            ctk.CTkButton(
                ctrl_frame,
                text="⚙ Accès",
                command=lambda f=folder['folder_path']: self.manage_folder_access(f),
                width=80,
                height=30,
                font=ctk.CTkFont(size=12)
            ).pack(side="left", padx=5)
            
            ctk.CTkButton(
                ctrl_frame,
                text="🗑",
                command=lambda f=folder['folder_path']: self.delete_folder(f),
                width=50,
                height=30,
                font=ctk.CTkFont(size=12),
                fg_color="#E63946",
                hover_color="#C1121F"
            ).pack(side="left", padx=5)
    
    def add_folder(self):
        folder_path = filedialog.askdirectory(title="Sélectionner un dossier")
        if not folder_path:
            return
        
        if self.database.add_protected_folder(folder_path, self.current_admin):
            messagebox.showinfo("Succès", "Dossier ajouté!")
            self.refresh_folders()
        else:
            messagebox.showerror("Erreur", "Dossier déjà protégé ou erreur!")
    
    def delete_folder(self, folder_path):
        if messagebox.askyesno("Confirmation", "Supprimer ce dossier protégé?"):
            self.database.remove_protected_folder(folder_path)
            self.refresh_folders()
    
    def manage_folder_access(self, folder_path):
        allowed_users = self.database.get_folder_allowed_users(folder_path)
        all_users = self.database.get_all_user_names()
        
        select_window = ctk.CTkToplevel(self)
        select_window.title("Gérer l'accès")
        select_window.geometry("400x400")
        
        ctk.CTkLabel(
            select_window,
            text="Utilisateurs autorisés:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(padx=20, pady=(20, 10))
        
        scrollable_frame = ctk.CTkScrollableFrame(select_window)
        scrollable_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        var_list = []
        for user in all_users:
            var = ctk.BooleanVar(value=user in allowed_users)
            var_list.append((user, var))
            
            ctk.CTkCheckBox(
                scrollable_frame,
                text=user,
                variable=var,
                font=ctk.CTkFont(size=13)
            ).pack(anchor="w", pady=5)
        
        def save_access():
            selected = [user for user, var in var_list if var.get()]
            self.database.update_folder_allowed_users(folder_path, selected)
            messagebox.showinfo("Succès", "Accès mis à jour!")
            select_window.destroy()
        
        ctk.CTkButton(
            select_window,
            text="Enregistrer",
            command=save_access,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(fill="x", padx=20, pady=20)
    
    def create_desktop_shortcut(self):
        folder_path = filedialog.askdirectory(title="Sélectionner le dossier à protéger")
        if not folder_path:
            return
        
        desktop_path = Path.home() / "Desktop"
        folder_name = Path(folder_path).name
        bat_path = desktop_path / f"{folder_name}.bat"
        
        script_dir = os.path.dirname(os.path.abspath(__file__))
        
        batch_content = f'''@echo off
chcp 65001 >nul
title Vérification Faciale - {folder_name}
cd /d "{script_dir}"
python lock_folder.py "{folder_path}"
'''
        
        try:
            with open(bat_path, 'w', encoding='utf-8') as f:
                f.write(batch_content)
            
            messagebox.showinfo("Succès", f"Raccourci créé sur le bureau!\n{bat_path}")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur création raccourci: {e}")
    
    def add_to_context_menu(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        python_exe = sys.executable
        
        try:
            key_path = r"Directory\shell\FaceLock"
            key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path)
            key.SetValue("", winreg.REG_SZ, "🔒 FaceLock - Ouvrir")
            key.SetValue("Icon", winreg.REG_SZ, f'"{python_exe}",0')
            
            command_key = winreg.CreateKey(key, "command")
            command_key.SetValue("", winreg.REG_SZ, f'cmd /c "cd /d "{script_dir}" && {python_exe} lock_folder.py \\"%V\\""')
            
            winreg.CloseKey(command_key)
            winreg.CloseKey(key)
            
            key_path2 = r"Directory\shell\FaceLockProtect"
            key2 = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path2)
            key2.SetValue("", winreg.REG_SZ, "🔐 FaceLock - Protéger")
            key2.SetValue("Icon", winreg.REG_SZ, f'"{python_exe}",0')
            
            cmd_key2 = winreg.CreateKey(key2, "command")
            protect_script = f'{python_exe} -c "import sys; sys.path.insert(0, r\\"{script_dir}\\"); from database import Database; db = Database(); db.add_protected_folder(r\\"%V\\", None); print(\\"Dossier protégé!\\")"'
            cmd_key2.SetValue("", winreg.REG_SZ, protect_script)
            
            winreg.CloseKey(cmd_key2)
            winreg.CloseKey(key2)
            
            winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Directory\Background\shell\FaceLockOpen")
            bg_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Directory\Background\shell\FaceLockOpen", 0, winreg.KEY_WRITE)
            bg_key.SetValue("", winreg.REG_SZ, "🔒 FaceLock - Dossier Sécurisé")
            bg_key.SetValue("Icon", winreg.REG_SZ, f'"{python_exe}",0')
            bg_cmd = winreg.CreateKey(bg_key, "command")
            bg_cmd.SetValue("", winreg.REG_SZ, f'cmd /c "cd /d \\"%V\\" && {python_exe} \\"{script_dir}\\lock_folder.py\\" \\"%V\\""')
            winreg.CloseKey(bg_cmd)
            winreg.CloseKey(bg_key)
            
            messagebox.showinfo("Succès", "Options ajoutées au menu contextuel!\n\n💻 Sur dossier:\n• Clic droit → \"FaceLock - Ouvrir\"\n• Clic droit → \"FaceLock - Protéger\"\n\n🖥 Sur zone vide (dans dossier):\n• Clic droit → \"FaceLock - Dossier Sécurisé\"")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {e}")


def main():
    app = MainApp()
    app.mainloop()


if __name__ == "__main__":
    main()