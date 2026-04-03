import ctypes
import time
import subprocess
import os
import sys


class SystemController:
    def __init__(self):
        self.user32 = ctypes.windll.user32
        self.last_activity_time = time.time()
        self.is_locked = False
        self.idle_timeout = 30

    def lock_workstation(self):
        try:
            self.user32.LockWorkStation()
            self.is_locked = True
            return True
        except Exception as e:
            print(f"Error locking workstation: {e}")
            return False

    def check_lock_status(self):
        try:
            import win32api
            
            hdesktop = self.user32.OpenDesktop(None, 0, False, 0x1)
            
            if hdesktop:
                self.user32.CloseDesktop(hdesktop)
            
            return False
        except:
            pass
        
        return False

    def update_activity(self):
        self.last_activity_time = time.time()

    def check_idle_time(self):
        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [
                ('cbSize', ctypes.c_uint),
                ('dwTime', ctypes.c_uint)
            ]
        
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
        
        if self.user32.GetLastInputInfo(ctypes.byref(lii)):
            idle_time = (self.user32.GetTickCount() - lii.dwTime) / 1000.0
            return idle_time
        else:
            return 0

    def set_idle_timeout(self, seconds):
        self.idle_timeout = seconds

    def should_lock(self):
        idle_time = self.check_idle_time()
        
        if idle_time >= self.idle_timeout:
            return True
        
        return False

    def simulate_presence(self):
        try:
            import ctypes
            
            MOUSEEVENTF_MOVE = 0x0001
            MOUSEEVENTF_ABSOLUTE = 0x8000
            
            self.user32.mouse_event(MOUSEEVENTF_MOVE, 1, 1, 0, 0)
            
            return True
        except:
            return False

    def prevent_sleep(self):
        try:
            ES_CONTINUOUS = 0x80000000
            ES_SYSTEM_REQUIRED = 0x00000001
            ES_DISPLAY_REQUIRED = 0x00000002
            
            kernel32 = ctypes.windll.kernel32
            kernel32.SetThreadExecutionState(
                ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
            )
            
            return True
        except Exception as e:
            print(f"Error preventing sleep: {e}")
            return False

    def allow_sleep(self):
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.SetThreadExecutionState(0x80000000)
            
            return True
        except:
            return False

    def get_current_user(self):
        try:
            return os.getenv('USERNAME', 'Unknown')
        except:
            return 'Unknown'

    def get_computer_name(self):
        try:
            return os.getenv('COMPUTERNAME', 'Unknown')
        except:
            return 'Unknown'

    def run_command(self, command):
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        except:
            return False