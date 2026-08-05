import gi
import evdev
from evdev import ecodes, InputDevice, list_devices
import threading
import time
import subprocess
import random

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, Gdk, GLib

from .backend import backend

class MainWindow(Adw.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_default_size(380, 750)
        self.set_title("Automate")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(box)
        box.append(Adw.HeaderBar())

        # Hero/Counter Section
        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        hero.set_margin_top(20)
        hero.set_margin_bottom(20)
        
        self.counter_label = Gtk.Label(label="0")
        self.counter_label.add_css_class("counter-text")
        
        self.status_label = Gtk.Label(label="READY")
        self.status_label.add_css_class("status-subtext")
        
        self.big_btn = Gtk.Button(label="AUTOMATE")
        self.big_btn.set_halign(Gtk.Align.CENTER)
        self.big_btn.set_size_request(220, 80)
        self.big_btn.add_css_class("hero-pill")
        self.big_btn.connect("clicked", self.manual_toggle)

        hero.append(self.counter_label)
        hero.append(self.status_label)
        hero.append(self.big_btn)
        box.append(hero)

        # Settings
        page = Adw.PreferencesPage()
        
        # BASIC CONFIG
        cfg_group = Adw.PreferencesGroup(title="Core Settings")
        
        self.speed = Adw.SpinRow.new_with_range(0.0001, 5.0, 0.0001)
        self.speed.set_title("Interval (Speed)")
        self.speed.set_digits(4)
        self.speed.set_value(backend.interval)
        self.speed.connect("changed", self.sync)
        cfg_group.add(self.speed)

        self.mode_row = Adw.ComboRow(title="Trigger Mode")
        self.mode_row.set_model(Gtk.StringList.new(["Toggle", "Hold"]))
        self.mode_row.set_selected(0 if backend.trigger_mode == "Toggle" else 1)
        self.mode_row.connect("notify::selected", self.sync)
        cfg_group.add(self.mode_row)

        self.btn_map = {"Left": "0xC0", "Middle": "0xC2", "Right": "0xC1"}
        self.btn_row = Adw.ComboRow(title="Mouse Button")
        self.btn_row.set_model(Gtk.StringList.new(list(self.btn_map.keys())))
        
        # Set initial selection for btn_row
        try:
            current_btn_name = next(name for name, code in self.btn_map.items() if code == backend.btn)
            self.btn_row.set_selected(list(self.btn_map.keys()).index(current_btn_name))
        except StopIteration:
            self.btn_row.set_selected(0) # Default to Left if not found
        
        self.btn_row.connect("notify::selected", self.sync)
        cfg_group.add(self.btn_row)
        
        page.add(cfg_group)

        # BURST MODE
        burst_group = Adw.PreferencesGroup(title="Burst Mode")
        self.burst_switch = Adw.SwitchRow(title="Enable Burst")
        self.burst_switch.set_active(backend.burst_mode)
        self.burst_switch.connect("notify::active", self.sync)
        burst_group.add(self.burst_switch)

        self.burst_count_row = Adw.SpinRow.new_with_range(1, 100, 1)
        self.burst_count_row.set_title("Clicks per Burst")
        self.burst_count_row.set_value(backend.burst_count)
        self.burst_count_row.connect("changed", self.sync)
        burst_group.add(self.burst_count_row)

        self.burst_delay_row = Adw.SpinRow.new_with_range(0.01, 10.0, 0.01)
        self.burst_delay_row.set_title("Delay between Bursts")
        self.burst_delay_row.set_value(backend.burst_delay)
        self.burst_delay_row.connect("changed", self.sync)
        burst_group.add(self.burst_delay_row)
        page.add(burst_group)

        # ADVANCED
        adv_group = Adw.PreferencesGroup(title="Advanced &amp; Feedback")
        
        self.rand_switch = Adw.SwitchRow(title="Humanizer")
        self.rand_switch.set_active(backend.randomize)
        self.rand_switch.connect("notify::active", self.sync)
        adv_group.add(self.rand_switch)

        self.sound_switch = Adw.SwitchRow(title="Toggle Audio")
        self.sound_switch.set_subtitle("tick sound on start/stop; only works on toggle mode")
        self.sound_switch.set_active(backend.sound_enabled)
        self.sound_switch.connect("notify::active", self.sync)
        adv_group.add(self.sound_switch)

        self.hk_row = Adw.ActionRow(title="Hotkey", subtitle=backend.hk_code)
        self.hk_btn = Gtk.Button(label="Change")
        self.hk_btn.set_valign(Gtk.Align.CENTER)
        self.hk_btn.connect("clicked", self.start_recording)
        self.hk_row.add_suffix(self.hk_btn)
        adv_group.add(self.hk_row)
        
        page.add(adv_group)
        box.append(page)

        GLib.timeout_add(100, self.refresh_counter)

    def refresh_counter(self):
        self.counter_label.set_label(f"{backend.click_count}")
        return True

    def start_recording(self, _):
        backend.recording = True
        self.hk_btn.set_label("...")
        self.hk_btn.set_sensitive(False)

    def sync(self, *args):
        backend.interval = self.speed.get_value()
        backend.trigger_mode = "Toggle" if self.mode_row.get_selected() == 0 else "Hold"
        
        selected_btn_name = list(self.btn_map.keys())[self.btn_row.get_selected()]
        backend.btn = self.btn_map[selected_btn_name]

        backend.randomize = self.rand_switch.get_active()
        backend.sound_enabled = self.sound_switch.get_active()
        backend.burst_mode = self.burst_switch.get_active()
        backend.burst_count = int(self.burst_count_row.get_value())
        backend.burst_delay = self.burst_delay_row.get_value()
        backend.save_config()

    def manual_toggle(self, *args):
        self.update_ui(backend.toggle())

    def update_ui(self, running):
        if running:
            self.big_btn.set_label("STOP")
            self.big_btn.add_css_class("active-pill")
            self.status_label.set_label("CLICKING")
        else:
            self.big_btn.set_label("AUTOMATE")
            self.big_btn.remove_css_class("active-pill")
            self.status_label.set_label("READY")


class App(Adw.Application):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        
        css = b"""
        window { background-color: #1a1a1a; }
        .counter-text { font-size: 3.5rem; font-weight: 800; color: #ffb7b2; font-family: monospace; }
        .status-subtext { font-weight: 700; opacity: 0.6; margin-bottom: 10px; font-size: 0.8rem; }
        .hero-pill { background-color: #333; color: white; border-radius: 40px; font-weight: 800; border: 2px solid #444; } 
        .active-pill { background-color: #ffb7b2; color: #2d0000; border-color: #ffb7b2; } 
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        self.win = MainWindow(application=self)
        # Attempt "Always on Top" (Works on most GNOME/Wayland versions)
        self.win.set_focus_on_click(True)
        self.win.present()
        
        threading.Thread(target=self.main_loop, daemon=True).start()
        threading.Thread(target=self.hotkey_watcher, daemon=True).start()

    def main_loop(self):
        while True:
            if backend.running:
                if backend.burst_mode:
                    for _ in range(backend.burst_count):
                        if not backend.running: break
                        self.do_click()
                    time.sleep(backend.burst_delay)
                else:
                    self.do_click()
            else:
                time.sleep(0.01)

    def do_click(self):
        t_start = time.perf_counter()
        try:
            subprocess.run(["ydotool", "click", backend.btn], capture_output=True)
            backend.click_count += 1
        except: pass
        
        elapsed = time.perf_counter() - t_start
        wait = 0 if backend.interval <= 0.0001 else backend.interval
        if backend.randomize:
            wait += random.uniform(-0.002, 0.002)
        time.sleep(max(0, wait - elapsed))

    def hotkey_watcher(self):
        try:
            kb_paths = [p for p in list_devices() if ecodes.EV_KEY in InputDevice(p).capabilities()]
            def listen(path):
                dev = InputDevice(path)
                for event in dev.read_loop():
                    if event.type == ecodes.EV_KEY:
                        data = evdev.categorize(event)
                        if backend.recording and data.keystate == 1:
                            backend.hk_code = data.keycode
                            backend.recording = False
                            backend.save_config()
                            GLib.idle_add(self.win.hk_row.set_subtitle, data.keycode)
                            GLib.idle_add(self.win.hk_btn.set_label, "Change")
                            GLib.idle_add(self.win.hk_btn.set_sensitive, True)
                        elif data.keycode == backend.hk_code:
                            if backend.trigger_mode == "Toggle" and data.keystate == 1:
                                GLib.idle_add(self.win.manual_toggle)
                            elif backend.trigger_mode == "Hold":
                                backend.running = (data.keystate > 0)
                                GLib.idle_add(self.win.update_ui, backend.running)
            for p in kb_paths:
                threading.Thread(target=listen, args=(p,), daemon=True).start()
        except: pass