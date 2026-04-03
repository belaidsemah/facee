import argparse
import threading
import time
import os
import sys

from camera_handler import CameraHandler
from face_detector import FaceDetector
from face_encoder import FaceEncoder
from face_authenticator import FaceAuthenticator
from system_controller import SystemController
from folder_monitor import FolderAccessWatcher


class FaceLockCLI:
    def __init__(self):
        self.camera = None
        self.detector = None
        self.encoder = None
        self.authenticator = None
        self.system_controller = None
        self.folder_watcher = None
        self.is_monitoring = False
        self.monitoring_thread = None
        self.last_recognized_time = time.time()
        self.lock_timeout = 30
        self.is_locked = False

    def initialize(self):
        try:
            print("[+] Initialisation des composants...")
            self.camera = CameraHandler(0)
            self.detector = FaceDetector()
            self.encoder = FaceEncoder()
            self.encoder.initialize()
            self.authenticator = FaceAuthenticator(threshold=0.5)
            self.system_controller = SystemController()
            self.folder_watcher = FolderAccessWatcher()

            protected_folders = self.authenticator.get_protected_folders()
            if protected_folders:
                self.folder_watcher.set_protected_folders(protected_folders)
                self.folder_watcher.start(self.on_protected_folder_access)

            print(f"[+] {self.authenticator.get_user_count()} utilisateur(s) charge(s)")
            print("[+] Initialisation terminee")
        except Exception as e:
            print(f"[-] Erreur d'initialisation: {e}")
            sys.exit(1)

    def add_user(self, name):
        if self.authenticator.is_registered(name):
            print(f"[-] L'utilisateur '{name}' existe deja")
            return

        print("[*] Positionnez-vous devant la camera...")

        for i in range(10):
            time.sleep(0.5)
            frame = self.camera.get_frame()

            if frame is not None:
                bbox, landmarks = self.detector.detect_face(frame)

                if bbox is not None:
                    face_roi = self.detector.extract_face_roi(frame, bbox)
                    embedding = self.encoder.get_embedding(face_roi)

                    if embedding is not None:
                        if self.authenticator.add_user(name, embedding):
                            print(f"[+] Utilisateur '{name}' ajoute avec succes!")
                            return
                        else:
                            print("[-] Erreur lors de l'ajout")
                            return

        print("[-] Visage non detecte. Veuillez reessayer.")

    def delete_user(self, name):
        if self.authenticator.delete_user(name):
            print(f"[+] Utilisateur '{name}' supprime")
        else:
            print(f"[-] Erreur lors de la suppression")

    def list_users(self):
        users = self.authenticator.get_all_users()
        if users:
            print("[*] Utilisateurs enregistres:")
            for user in users:
                print(f"  - {user}")
        else:
            print("[*] Aucun utilisateur enregistre")

    def add_protected_folder(self, folder_path, owner):
        if not os.path.exists(folder_path):
            print(f"[-] Le dossier n'existe pas: {folder_path}")
            return

        if self.authenticator.is_folder_protected(folder_path):
            print(f"[-] Ce dossier est deja protege")
            return

        if self.authenticator.add_protected_folder(folder_path, owner):
            print(f"[+] Dossier protege: {folder_path}")

            protected_folders = self.authenticator.get_protected_folders()
            self.folder_watcher.set_protected_folders(protected_folders)
            if not self.folder_watcher.is_active:
                self.folder_watcher.start(self.on_protected_folder_access)
        else:
            print("[-] Erreur lors de la protection du dossier")

    def remove_protected_folder(self, folder_path):
        if self.authenticator.remove_protected_folder(folder_path):
            print(f"[+] Dossier retire de la protection: {folder_path}")
        else:
            print("[-] Erreur lors de la suppression")

    def list_protected_folders(self):
        folders = self.authenticator.get_protected_folders()
        if folders:
            print("[*] Dossiers proteges:")
            for folder in folders:
                print(f"  - {folder['folder_path']} (proprietaire: {folder['owner_name']})")
        else:
            print("[*] Aucun dossier protege")

    def start_monitoring(self):
        if self.is_monitoring:
            print("[*] Surveillance deja en cours")
            return

        try:
            self.camera.start()
            self.is_monitoring = True

            self.monitoring_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
            self.monitoring_thread.start()

            print("[+] Surveillance demarree")
        except Exception as e:
            print(f"[-] Erreur: {e}")

    def stop_monitoring(self):
        self.is_monitoring = False
        if self.camera:
            self.camera.stop()
        print("[+] Surveillance arretee")

    def monitoring_loop(self):
        consecutive_no_face = 0
        check_interval = 0.5

        while self.is_monitoring:
            frame = self.camera.get_frame()

            if frame is not None:
                bbox, landmarks = self.detector.detect_face(frame)

                if bbox is not None:
                    face_roi = self.detector.extract_face_roi(frame, bbox)

                    if face_roi is not None:
                        embedding = self.encoder.get_embedding(face_roi)

                        if embedding is not None:
                            name, similarity = self.authenticator.authenticate(embedding)

                            if name:
                                consecutive_no_face = 0
                                self.last_recognized_time = time.time()
                                self.is_locked = False
                                print(f"[*] Utilisateur reconnu: {name} ({similarity:.2f})")
                            else:
                                consecutive_no_face += 1
                                print(f"[*] Visage non reconnu (confiance: {similarity:.2f})")
                else:
                    consecutive_no_face += 1
                    print("[*] Aucun visage detecte")

                if consecutive_no_face > 3 and not self.is_locked:
                    if time.time() - self.last_recognized_time > self.lock_timeout:
                        self.system_controller.lock_workstation()
                        self.is_locked = True
                        print("[!] Session verrouillee!")
            else:
                consecutive_no_face += 1

            time.sleep(check_interval)

    def on_protected_folder_access(self, folder_path):
        print(f"[*] Acces detecte au dossier protege: {folder_path}")
        self.verify_face_for_folder(folder_path)

    def verify_face_for_folder(self, folder_path):
        users = self.authenticator.get_all_users()
        for user in users:
            if self.authenticator.is_admin(user):
                print(f"[+] Admin {user} - Acces automatique")
                os.startfile(folder_path)
                return
        
        owner = self.authenticator.get_folder_owner(folder_path)
        allowed_users = self.authenticator.get_folder_allowed_users(folder_path)

        if not allowed_users:
            allowed_users = [owner]

        print(f"[*] Verification pour: {owner}")

        if not self.camera.is_running:
            self.camera.start()

        verified = False

        for attempt in range(30):
            if verified:
                break

            frame = self.camera.get_frame()

            if frame is not None:
                bbox, landmarks = self.detector.detect_face(frame)

                if bbox is not None:
                    face_roi = self.detector.extract_face_roi(frame, bbox)

                    if face_roi is not None:
                        embedding = self.encoder.get_embedding(face_roi)

                        if embedding is not None:
                            name, similarity = self.authenticator.authenticate(embedding)

                            if name and similarity >= 0.5:
                                if name in allowed_users:
                                    verified = True
                                    print(f"[+] Verification reussie: {name}")
                                    os.startfile(folder_path)
                                    return
                                else:
                                    print(f"[-] Utilisateur non autorise: {name}")
                            else:
                                print(f"[*] Visage non reconnu (confiance: {similarity:.2f})")

            time.sleep(0.5)

        print("[-] Verification echouee")

    def lock_now(self):
        if self.system_controller:
            self.system_controller.lock_workstation()
            print("[+] Session verrouillee")

    def set_threshold(self, value):
        self.authenticator.set_threshold(value)
        print(f"[+] Seuil defini a: {value}")

    def set_timeout(self, value):
        self.lock_timeout = value
        self.system_controller.set_idle_timeout(value)
        print(f"[+] Timeout defini a: {value}s")

    def run_interactive(self):
        print("\n=== FaceLock CLI - Mode interactif ===")
        print("Entrez une commande (help pour la liste):")

        while True:
            try:
                cmd = input("\n> ").strip()

                if cmd == "quit" or cmd == "exit":
                    break
                elif cmd == "help":
                    print("Commandes disponibles:")
                    print("  users              - Liste des utilisateurs")
                    print("  add <nom>          - Ajouter un utilisateur")
                    print("  delete <nom>       - Supprimer un utilisateur")
                    print("  folders            - Liste des dossiers proteges")
                    print("  protect <dossier> - Ajouter un dossier protege")
                    print("  unprotect <dossier> - Retirer la protection")
                    print("  start              - Demarrer la surveillance")
                    print("  stop               - Arreter la surveillance")
                    print("  lock               - Verrouiller maintenant")
                    print("  threshold <val>    - Definir le seuil (0.3-0.9)")
                    print("  timeout <sec>      - Definir le timeout")
                    print("  quit               - Quitter")
                elif cmd == "users":
                    self.list_users()
                elif cmd.startswith("add "):
                    name = cmd[4:].strip()
                    if name:
                        self.add_user(name)
                elif cmd.startswith("delete "):
                    name = cmd[7:].strip()
                    if name:
                        self.delete_user(name)
                elif cmd == "folders":
                    self.list_protected_folders()
                elif cmd.startswith("protect "):
                    folder = cmd[8:].strip()
                    if folder and os.path.exists(folder):
                        users = self.authenticator.get_all_users()
                        if users:
                            self.add_protected_folder(folder, users[0])
                    elif folder:
                        print("[-] Le dossier n'existe pas")
                elif cmd.startswith("unprotect "):
                    folder = cmd[10:].strip()
                    if folder:
                        self.remove_protected_folder(folder)
                elif cmd == "start":
                    self.start_monitoring()
                elif cmd == "stop":
                    self.stop_monitoring()
                elif cmd == "lock":
                    self.lock_now()
                elif cmd.startswith("threshold "):
                    try:
                        val = float(cmd[10:])
                        self.set_threshold(val)
                    except:
                        print("[-] Valeur invalide")
                elif cmd.startswith("timeout "):
                    try:
                        val = int(cmd[8:])
                        self.set_timeout(val)
                    except:
                        print("[-] Valeur invalide")
                else:
                    print("Commande inconnue. Tapez 'help' pour la liste.")
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Erreur: {e}")

        self.stop_monitoring()
        if self.folder_watcher:
            self.folder_watcher.stop()
        print("[+] Au revoir!")


def main():
    parser = argparse.ArgumentParser(description="FaceLock - Authentication Faciale CLI")
    parser.add_argument("--add-user", dest="add_user", help="Ajouter un utilisateur")
    parser.add_argument("--delete-user", dest="delete_user", help="Supprimer un utilisateur")
    parser.add_argument("--list-users", action="store_true", help="Lister les utilisateurs")
    parser.add_argument("--protect", dest="protect", help="Proteger un dossier (chemin:owner)")
    parser.add_argument("--unprotect", dest="unprotect", help="Retirer la protection d'un dossier")
    parser.add_argument("--list-folders", action="store_true", help="Lister les dossiers proteges")
    parser.add_argument("--start", action="store_true", help="Demarrer la surveillance")
    parser.add_argument("--stop", action="store_true", help="Arreter la surveillance")
    parser.add_argument("--lock", action="store_true", help="Verrouiller la session")
    parser.add_argument("--threshold", type=float, help="Definir le seuil de reconnaissance")
    parser.add_argument("--timeout", type=int, help="Definir le timeout en secondes")
    parser.add_argument("--interactive", "-i", action="store_true", help="Mode interactif")

    args = parser.parse_args()

    cli = FaceLockCLI()
    cli.initialize()

    if args.add_user:
        cli.add_user(args.add_user)
    elif args.delete_user:
        cli.delete_user(args.delete_user)
    elif args.list_users:
        cli.list_users()
    elif args.protect:
        if ":" in args.protect:
            folder, owner = args.protect.split(":", 1)
            cli.add_protected_folder(folder, owner)
        else:
            print("Usage: --protect dossier:proprietaire")
    elif args.unprotect:
        cli.remove_protected_folder(args.unprotect)
    elif args.list_folders:
        cli.list_protected_folders()
    elif args.start:
        cli.start_monitoring()
        print("[*] Surveillance en cours (Ctrl+C pour arreter)...")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            cli.stop_monitoring()
    elif args.stop:
        cli.stop_monitoring()
    elif args.lock:
        cli.lock_now()
    elif args.threshold:
        cli.set_threshold(args.threshold)
    elif args.timeout:
        cli.set_timeout(args.timeout)
    elif args.interactive:
        cli.run_interactive()
    else:
        parser.print_help()
        print("\nExemple mode interactif: python cli.py --interactive")


if __name__ == "__main__":
    main()