import sqlite3
import numpy as np
import os
import json
from pathlib import Path


class Database:
    def __init__(self, db_path="faceauth.db"):
        self.db_path = db_path
        self.init_database()
        self.init_protected_folders()

    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                embedding BLOB NOT NULL,
                is_admin INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Add is_admin column if it doesn't exist
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0")
        except:
            pass
        
        conn.commit()
        conn.close()

    def add_user(self, name, embedding):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        embedding_bytes = embedding.tobytes()
        
        try:
            cursor.execute(
                "INSERT INTO users (name, embedding) VALUES (?, ?)",
                (name, embedding_bytes)
            )
            conn.commit()
            result = True
        except sqlite3.IntegrityError:
            result = False
        finally:
            conn.close()
        
        return result

    def get_all_users(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, name, embedding FROM users")
        rows = cursor.fetchall()
        
        users = []
        for row in rows:
            users.append({
                'id': row[0],
                'name': row[1],
                'embedding': np.frombuffer(row[2], dtype=np.float32)
            })
        
        conn.close()
        return users

    def delete_user(self, name):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM users WHERE name = ?", (name,))
        conn.commit()
        
        deleted = cursor.rowcount > 0
        conn.close()
        
        return deleted

    def user_exists(self, name):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE name = ?", (name,))
        count = cursor.fetchone()[0]
        
        conn.close()
        return count > 0

    def get_user_count(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM users")
        count = cursor.fetchone()[0]
        
        conn.close()
        return count

    def get_all_user_names(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM users")
        rows = cursor.fetchall()
        
        conn.close()
        return [row[0] for row in rows]

    def set_admin(self, name, is_admin=1):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("UPDATE users SET is_admin = ? WHERE name = ?", (is_admin, name))
        conn.commit()
        
        updated = cursor.rowcount > 0
        conn.close()
        
        return updated

    def is_admin(self, name):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT is_admin FROM users WHERE name = ?", (name,))
        row = cursor.fetchone()
        
        conn.close()
        
        return row and row[0] == 1

    def get_admin_count(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_admin = 1")
        count = cursor.fetchone()[0]
        
        conn.close()
        return count

    def get_admins(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM users WHERE is_admin = 1")
        rows = cursor.fetchall()
        
        conn.close()
        return [row[0] for row in rows]


    def init_protected_folders(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS protected_folders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_path TEXT NOT NULL UNIQUE,
                owner_name TEXT NOT NULL,
                allowed_users TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        try:
            cursor.execute("ALTER TABLE protected_folders ADD COLUMN allowed_users TEXT DEFAULT '[]'")
        except:
            pass
        
        conn.commit()
        conn.close()

    def add_protected_folder(self, folder_path, owner_name):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "INSERT INTO protected_folders (folder_path, owner_name) VALUES (?, ?)",
                (folder_path, owner_name)
            )
            conn.commit()
            result = True
        except sqlite3.IntegrityError:
            result = False
        finally:
            conn.close()
        
        return result

    def remove_protected_folder(self, folder_path):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM protected_folders WHERE folder_path = ?", (folder_path,))
        conn.commit()
        
        deleted = cursor.rowcount > 0
        conn.close()
        
        return deleted

    def get_protected_folders(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, folder_path, owner_name FROM protected_folders")
        rows = cursor.fetchall()
        
        conn.close()
        return [{'id': row[0], 'folder_path': row[1], 'owner_name': row[2]} for row in rows]

    def is_folder_protected(self, folder_path):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM protected_folders WHERE folder_path = ?", (folder_path,))
        count = cursor.fetchone()[0]
        
        conn.close()
        return count > 0

    def get_folder_owner(self, folder_path):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT owner_name FROM protected_folders WHERE folder_path = ?", (folder_path,))
        row = cursor.fetchone()
        
        conn.close()
        return row[0] if row else None

    def update_folder_allowed_users(self, folder_path, allowed_users):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("UPDATE protected_folders SET allowed_users = ? WHERE folder_path = ?", 
                       (json.dumps(allowed_users), folder_path))
        conn.commit()
        
        updated = cursor.rowcount > 0
        conn.close()
        
        return updated

    def get_folder_allowed_users(self, folder_path):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT allowed_users FROM protected_folders WHERE folder_path = ?", (folder_path,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row and row[0]:
            return json.loads(row[0])
        return []