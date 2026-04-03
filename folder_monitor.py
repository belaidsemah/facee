import threading
import time
import os


class FolderAccessWatcher:
    def __init__(self):
        self.protected_folders = []
        self.monitor = None
        self._is_active = False
        self.last_check_times = {}
        self.cooldown = 5
        self._is_active = False
    
    @property
    def is_active(self):
        return self._is_active
    
    @is_active.setter
    def is_active(self, value):
        self._is_active = value
    
    def set_protected_folders(self, folders):
        self.protected_folders = [f['folder_path'] for f in folders]
        self.last_check_times = {f: time.time() for f in self.protected_folders}
    
    def start(self, on_access_callback):
        if self._is_active:
            return
        
        self.on_access_callback = on_access_callback
        self._is_active = True
        
        self.monitor = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor.start()
    
    def stop(self):
        self._is_active = False
        
        if self.monitor:
            self.monitor.join(timeout=2)
            self.monitor = None
    
    def _monitor_loop(self):
        while self._is_active:
            try:
                for folder_path in list(self.protected_folders):
                    if not os.path.exists(folder_path):
                        continue
                    
                    current_time = time.time()
                    
                    if folder_path in self.last_check_times:
                        last_check = self.last_check_times[folder_path]
                        
                        if current_time - last_check < self.cooldown:
                            continue
                    
                    try:
                        files = os.listdir(folder_path)
                        
                        self.last_check_times[folder_path] = current_time
                        
                        for file in files:
                            file_path = os.path.join(folder_path, file)
                            try:
                                stat = os.stat(file_path)
                                
                                access_key = f"{folder_path}:{file}"
                                
                                if access_key not in self.last_check_times:
                                    self.last_check_times[access_key] = stat.st_mtime
                                else:
                                    if abs(stat.st_mtime - self.last_check_times[access_key]) > 0.1:
                                        self.last_check_times[access_key] = stat.st_mtime
                                        self.on_access_callback(folder_path)
                            except:
                                pass
                    
                    except PermissionError:
                        pass
                    except Exception:
                        pass
            
            except Exception:
                pass
            
            time.sleep(1)