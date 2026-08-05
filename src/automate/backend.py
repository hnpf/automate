import threading
import os
import subprocess
import json
import random
import time

CONFIG_PATH = os.path.join(os.getcwd(), ".automate_cfg.json")

class Backend:
    def __init__(self):
        self.running = False
        self.interval = 0.04
        self.btn = "0xC0"
        self.hk_code = "KEY_F8"
        self.trigger_mode = "Toggle"
        self.randomize = False
        self.sound_enabled = False
        self.burst_mode = False
        self.burst_count = 5
        self.burst_delay = 0.4
        self.click_count = 0
        self.recording = False
        self.lock = threading.Lock()
        self.load_config()

    def load_config(self):
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, 'r') as f:
                    cfg = json.load(f)
                    self.interval = float(cfg.get("interval", 0.04))
                    self.btn = cfg.get("btn", "0xC0")
                    self.hk_code = cfg.get("hk_code", "KEY_F8")
                    self.trigger_mode = cfg.get("trigger_mode", "Toggle")
                    self.randomize = cfg.get("randomize", False)
                    self.sound_enabled = cfg.get("sound_enabled", False)
                    self.burst_mode = cfg.get("burst_mode", False)
                    self.burst_count = int(cfg.get("burst_count", 5))
                    self.burst_delay = float(cfg.get("burst_delay", 0.4))
            except: pass

    def save_config(self):
        try:
            with open(CONFIG_PATH, 'w') as f:
                json.dump({
                    "interval": self.interval, "btn": self.btn,
                    "hk_code": self.hk_code, "trigger_mode": self.trigger_mode,
                    "randomize": self.randomize, "sound_enabled": self.sound_enabled,
                    "burst_mode": self.burst_mode, "burst_count": self.burst_count,
                    "burst_delay": self.burst_delay
                }, f)
        except: pass

    def play_sound(self, path="audio/bell.oga"):
        full_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), path)
        if not os.path.exists(full_path):
            return
        for player in ("pw-play", "paplay", "aplay"):
            try:
                subprocess.Popen([player, full_path], stderr=subprocess.DEVNULL)
                return
            except FileNotFoundError:
                continue

    def toggle(self):
            with self.lock:
                self.running = not self.running
                if self.sound_enabled:
                    self.play_sound()
                return self.running

backend = Backend()
