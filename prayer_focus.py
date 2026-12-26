import ctypes
from ctypes import wintypes
import json, os, sys, sqlite3, random, tkinter as tk
try:
    import pystray
    from PIL import Image
except ImportError:
    pystray = None
    Image = None
from tkinter import messagebox, font as tkfont
from pathlib import Path
from datetime import datetime, timedelta

APP_NAME = "Prayer Focus"

def resource_path(filename):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / filename

CONFIG_PATH = Path(os.getenv("APPDATA", str(Path.home()))) / "PrayerFocus" / "config.json"

DEFAULT_CONFIG = {
    "prayers": [
        {"name": "Fajr", "enabled": True, "time": "05:00 AM", "duration": 25},
        {"name": "Dhuhr", "enabled": True, "time": "12:45 PM", "duration": 20},
        {"name": "Asr", "enabled": True, "time": "04:15 PM", "duration": 20},
        {"name": "Maghrib", "enabled": True, "time": "05:25 PM", "duration": 15},
        {"name": "Isha", "enabled": True, "time": "07:15 PM", "duration": 20}
    ],
    "start_with_windows": False
}

C = {
    "bg": "#071D1B", "panel": "#0D2925", "panel2": "#12352E",
    "emerald": "#176B55", "green": "#2C8B6D", "gold": "#D7B56D",
    "cream": "#F3EBD8", "muted": "#A8B9AE", "line": "#285046",
    "white": "#F7F5EC", "warning": "#E4BD73"
}

def normalize_time(value):
    value = str(value).strip().upper()
    for fmt in ("%I:%M %p", "%I:%M%p"):
        try: return datetime.strptime(value, fmt).strftime("%I:%M %p")
        except ValueError: pass
    try: return datetime.strptime(value, "%H:%M").strftime("%I:%M %p")
    except ValueError: return "12:00 AM"

def load_config():
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if len(data.get("prayers", [])) == 5:
            for p in data["prayers"]:
                p["time"] = normalize_time(p.get("time", "12:00 AM"))
                p.setdefault("enabled", True); p.setdefault("duration", 20)
            data.setdefault("start_with_windows", False)
            return data
    except Exception: pass
    return json.loads(json.dumps(DEFAULT_CONFIG))

def save_config(data):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

class MonitorInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD),
                ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD)]

def get_monitors():
    if sys.platform != "win32": return [(0, 0, 1280, 720)]
    found = []
    CALLBACK = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                                  ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    def cb(handle, dc, rect, data):
        info = MonitorInfo(); info.cbSize = ctypes.sizeof(MonitorInfo)
        if ctypes.windll.user32.GetMonitorInfoW(handle, ctypes.byref(info)):
            r = info.rcMonitor
            found.append((r.left, r.top, r.right-r.left, r.bottom-r.top))
        return True
    callback = CALLBACK(cb)
    ctypes.windll.user32.EnumDisplayMonitors(0, 0, callback, 0)
    return found or [(0, 0, 1280, 720)]

def draw_pattern(canvas, width, height, color="#1A443A"):
    # Subtle eight-point geometric motifs, intentionally low contrast.
    for y in range(25, height, 105):
        for x in range(25, width, 105):
            r = 17
            pts = []
            for i in range(16):
                import math
                a = math.pi * i / 8
                rr = r if i % 2 == 0 else r * .48
                pts.extend([x + rr*math.cos(a), y + rr*math.sin(a)])
            canvas.create_polygon(pts, outline=color, fill="", width=1)

class FocusSession:
    def __init__(self, root, prayer, seconds, on_finish):
        self.root, self.prayer, self.on_finish = root, prayer, on_finish
        self.end = datetime.now() + timedelta(seconds=seconds)
        self.reflection = self.get_reflection()
        self.windows, self.closed, self.bindings = [], False, []
        monitors = get_monitors()
        for x, y, w, h in monitors:
            win = tk.Toplevel(root); win.overrideredirect(True)
            win.attributes("-topmost", True); win.configure(bg=C["bg"])
            win.geometry(f"{w}x{h}{x:+d}{y:+d}")
            canvas = tk.Canvas(win, bg=C["bg"], highlightthickness=0)
            canvas.pack(fill="both", expand=True)
            canvas.bind("<Configure>", lambda e, c=canvas: self.paint(c, e.width, e.height))
            self.windows.append((win, canvas))
            win.protocol("WM_DELETE_WINDOW", self.block)
        for seq in ("<Key>", "<Button>", "<Motion>", "<MouseWheel>", "<ButtonRelease>", "<KeyRelease>"):
            root.bind_all(seq, self.block, add="+"); self.bindings.append(seq)
        for win, _ in self.windows:
            win.bind("<Escape>", self.block); win.bind("<Alt-F4>", self.block)
        try: self.windows[0][0].grab_set()
        except Exception: pass
        for _, canvas in self.windows:
            canvas.update_idletasks()
            if canvas.winfo_width() > 1 and canvas.winfo_height() > 1:
                self.paint(canvas, canvas.winfo_width(), canvas.winfo_height())
        self.keep_front(); self.tick()

    def get_reflection(self):
        path = Path(__file__).with_name("quran_reflections_en.json")
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
            state_path = CONFIG_PATH.parent / "quran_reflection_state.json"
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
            except Exception:
                state = {}
            used = state.get("used", [])
            available = [v for v in items if f'{v["surah"]}:{v["number"]}:{v["ayah"]}' not in used]
            if not available:
                available, used = items, []
            selected = random.choice(available)
            used.append(f'{selected["surah"]}:{selected["number"]}:{selected["ayah"]}')
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps({"used": used}, ensure_ascii=False, indent=2), encoding="utf-8")
            return selected
        except Exception:
            return {"surah":"Al-Baqarah","number":2,"ayah":45,
                    "meaning":"Seek help through patience and prayer. Indeed, it is difficult except for the humble.",
                    "topic":"Prayer & Patience"}

    def paint(self, c, w, h):
        c.delete("all"); draw_pattern(c, w, h, "#123B32")
        # mosque silhouette and central arch
        c.create_oval(w*.44, h*.07, w*.56, h*.27, outline="#9B8050", width=2)
        c.create_arc(w*.25, h*.14, w*.75, h*1.02, start=0, extent=180,
                     style="arc", outline="#B9985A", width=3)
        c.create_rectangle(w*.26, h*.53, w*.74, h*1.03, fill="#0B2823", outline="")
        c.create_text(w/2, h*.17, text="☾", fill=C["gold"], font=("Georgia", 48))
        c.create_text(w/2, h*.31, text="PRAYER FOCUS MODE ON", fill=C["gold"],
                      font=("Segoe UI", 13, "bold"))
        prayer_title = (f"{self.prayer.upper()} PRAYER TIME" if self.prayer != "Manual"
                        else "MANUAL FOCUS")
        c.create_text(w/2, h*.40, text=prayer_title, fill=C["white"],
                      font=("Segoe UI", 29, "bold"))
        c.create_text(w/2, h*.47, text="Step away from your computer and make time for Salah.",
                      fill=C["muted"], font=("Segoe UI", 13))
        left = max(0, int((self.end-datetime.now()).total_seconds()))
        timer_text = f"{left//60:02d}:{left%60:02d}"
        timer_id = c.create_text(w/2, h*.58, text=timer_text, fill=C["gold"],
                                 font=("Segoe UI", 38, "bold"), tags=("timer",))
        c._prayer_focus_timer_id = timer_id
        meaning = self.reflection.get("meaning", "Seek help through patience and prayer.")
        # Keep every reflection fully inside the dark-green panel. Wrap by actual
        # rendered font width, then reduce the type size until the full text fits.
        panel_left, panel_right = w*.26, w*.74
        text_width = max(180, int((panel_right-panel_left) - w*.07))
        text_top, text_bottom = h*.595, h*.765
        max_text_height = max(70, int(text_bottom-text_top))
        reflection_font = None
        wrapped_lines = [meaning]
        for font_size in range(24, 10, -1):
            candidate_font = tkfont.Font(family="Palatino Linotype",
                                         size=font_size, weight="normal")
            words = meaning.split()
            lines, line = [], ""
            for word in words:
                trial = word if not line else line + " " + word
                if candidate_font.measure(trial) <= text_width or not line:
                    line = trial
                else:
                    lines.append(line)
                    line = word
            if line:
                lines.append(line)
            line_height = candidate_font.metrics("linespace")
            if len(lines) * line_height <= max_text_height:
                reflection_font, wrapped_lines = candidate_font, lines
                break
        if reflection_font is None:
            reflection_font = tkfont.Font(family="Palatino Linotype", size=11,
                                          weight="normal")
            wrapped_lines = []
            line = ""
            for word in meaning.split():
                trial = word if not line else line + " " + word
                if reflection_font.measure(trial) <= text_width or not line:
                    line = trial
                else:
                    wrapped_lines.append(line); line = word
            if line:
                wrapped_lines.append(line)
        c.create_text(w/2, (text_top+text_bottom)/2, text="\\n".join(wrapped_lines),
                      fill=C["cream"], font=reflection_font, width=text_width,
                      justify="center", anchor="center", tags=("reflection",))
        c.create_text(w/2, h*.80,
                      text=f'{self.reflection.get("surah","Al-Baqarah")} • Surah {self.reflection.get("number","2")}, Ayah {self.reflection.get("ayah","45")}',
                      fill=C["gold"], font=("Segoe UI", 13, "bold"))
        c.create_text(w/2, h*.85,
                      text=f'Topic: {self.reflection.get("topic","Prayer & Patience")}',
                      fill=C["muted"], font=("Segoe UI", 11))
        c.create_text(w/2, h*.93, text="Pause your work. Make time for Salah.",
                      fill=C["gold"], font=("Segoe UI", 11, "bold"))
    def block(self, event=None): return "break"
    def keep_front(self):
        if self.closed: return
        for win, _ in self.windows:
            try: win.lift(); win.attributes("-topmost", True)
            except tk.TclError: pass
        self.root.after(900, self.keep_front)
    def tick(self):
        if self.closed: return
        left = max(0, int((self.end-datetime.now()).total_seconds()))
        label = f"{left//60:02d}:{left%60:02d}"
        for _, canvas in self.windows:
            try:
                timer_id = getattr(canvas, "_prayer_focus_timer_id", None)
                if timer_id is not None:
                    canvas.itemconfigure(timer_id, text=label)
            except tk.TclError:
                pass
        if left <= 0: self.close()
        else: self.root.after(500, self.tick)
    def close(self):
        if self.closed: return
        self.closed = True
        try: self.windows[0][0].grab_release()
        except Exception: pass
        for seq in self.bindings:
            try: self.root.unbind_all(seq)
            except Exception: pass
        for win, _ in self.windows:
            try: win.destroy()
            except Exception: pass
        self.on_finish()

class App:
    def __init__(self, root):
        self.root = root; self.cfg = load_config(); self.rows = []
        self.session = None; self.session_active = False; self.warned = set()
        self.active_prayer = None
        self.prompt_window = None
        self.db_path = CONFIG_PATH.parent / "salah_history.db"
        self.init_database()
        root.title("Prayer Focus | Salah, on time")
        try:
            logo = tk.PhotoImage(file=str(resource_path("prayer_focus_logo.png")))
            root.iconphoto(True, logo)
            root._app_logo = logo
        except Exception:
            pass
        root.geometry("1120x790"); root.minsize(980, 700); root.configure(bg=C["bg"])
        self.build_shell(); self.show_dashboard(); self.clock_tick(); self.poll()
        self.root.after(900, self.restore_pending_prompt)
        self.tray_icon = None
        self.exit_requested = False
        self.root.protocol('WM_DELETE_WINDOW', self.hide_to_tray)
        self.start_tray_icon()
    def start_tray_icon(self):
        if pystray is None or Image is None:
            return
        try:
            tray_image = Image.open(resource_path('prayer_focus_logo.png')).convert('RGBA')
            menu = pystray.Menu(
                pystray.MenuItem('Open Prayer Focus', lambda icon, item: self.root.after(0, self.show_from_tray), default=True),
                pystray.MenuItem('Start Custom Focus', lambda icon, item: self.root.after(0, self.start_custom_from_tray)),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem('Status: Running', None, enabled=False),
                pystray.MenuItem('Exit Prayer Focus', lambda icon, item: self.root.after(0, self.exit_app))
            )
            self.tray_icon = pystray.Icon('PrayerFocus', tray_image, 'Prayer Focus — Running', menu)
            self.tray_icon.run_detached()
        except Exception:
            self.tray_icon = None

    def hide_to_tray(self):
        if self.tray_icon is None:
            self.root.iconify()
            return
        self.root.withdraw()

    def show_from_tray(self):
        if not self.root.winfo_exists():
            return
        self.root.deiconify()
        self.root.state('normal')
        self.root.lift()
        self.root.focus_force()

    def start_custom_from_tray(self):
        self.show_from_tray()
        self.root.after(200, self.open_custom_focus)

    def exit_app(self):
        if self.exit_requested:
            return
        self.exit_requested = True
        try:
            if self.tray_icon is not None:
                self.tray_icon.stop()
        except Exception:
            pass
        self.root.destroy()
    def init_database(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS salah_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prayer_date TEXT NOT NULL,
                prayer_name TEXT NOT NULL,
                focus_started TEXT,
                focus_ended TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                jamaat TEXT,
                recorded_at TEXT,
                note TEXT
            )""")
            columns = {row[1] for row in con.execute("PRAGMA table_info(salah_log)")}
            if "note" not in columns:
                con.execute("ALTER TABLE salah_log ADD COLUMN note TEXT")
            con.execute("CREATE INDEX IF NOT EXISTS idx_salah_date ON salah_log(prayer_date)")

    def db_pending(self):
        with sqlite3.connect(self.db_path) as con:
            return con.execute(
                "SELECT id, prayer_date, prayer_name FROM salah_log WHERE status='pending' ORDER BY id"
            ).fetchall()

    def db_add_pending(self, prayer, started, ended):
        with sqlite3.connect(self.db_path) as con:
            cur = con.execute(
                "INSERT INTO salah_log(prayer_date, prayer_name, focus_started, focus_ended, status) "
                "VALUES(?,?,?,?, 'pending')",
                (ended.strftime("%Y-%m-%d"), prayer, started.isoformat(timespec="seconds"),
                 ended.isoformat(timespec="seconds"))
            )
            return cur.lastrowid

    def db_save_answer(self, record_id, status, jamaat=None, note=None):
        with sqlite3.connect(self.db_path) as con:
            con.execute(
                "UPDATE salah_log SET status=?, jamaat=?, note=?, recorded_at=? WHERE id=?",
                (status, jamaat, (note or "").strip() or None,
                 datetime.now().isoformat(timespec="seconds"), record_id)
            )

    def label(self, parent, text, size=10, color=None, bold=False, font="Segoe UI", **kw):
        return tk.Label(parent, text=text, bg=kw.pop("bg", C["panel"]),
                        fg=color or C["white"], font=(font, size, "bold" if bold else "normal"), **kw)
    def card(self, parent, padx=18, pady=16):
        return tk.Frame(parent, bg=C["panel"], highlightbackground=C["line"],
                        highlightthickness=1, padx=padx, pady=pady)
    def build_shell(self):
        self.sidebar = tk.Frame(self.root, bg="#061714", width=255); self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.label(self.sidebar, "☾  PRAYER FOCUS", 17, C["gold"], True, bg="#061714").pack(anchor="w", padx=18, pady=(28, 3))
        self.label(self.sidebar, "Take a break. Pray on time.", 9, C["muted"], bg="#061714").pack(anchor="w", padx=23, pady=(0, 32))
        self.nav = {}
        for key, title in [("Dashboard","⌂   Dashboard"),("Schedule","◷   Prayer Schedule"),
                           ("Settings","⚙   Settings"),("History","▤   History"),("About","ⓘ   About")]:
            b = tk.Button(self.sidebar, text=title, anchor="w", command=lambda k=key:self.navigate(k),
                          bg="#061714", fg=C["muted"], activebackground=C["panel2"],
                          activeforeground=C["gold"], relief="flat", bd=0,
                          font=("Segoe UI", 11), padx=22, pady=13, cursor="hand2")
            b.pack(fill="x", padx=8, pady=2); self.nav[key] = b
        self.label(self.sidebar, "A SMALL PAUSE.\nA MEANINGFUL RETURN.", 9, C["gold"], True,
                   bg="#061714", justify="left").pack(side="bottom", anchor="w", padx=24, pady=28)
        self.main = tk.Frame(self.root, bg=C["bg"]); self.main.pack(side="left", fill="both", expand=True)
        self.header = tk.Frame(self.main, bg=C["bg"]); self.header.pack(fill="x", padx=30, pady=(24, 10))
        self.page_title = self.label(self.header, "Dashboard", 24, C["white"], True, bg=C["bg"])
        self.page_title.pack(side="left")
        self.clock = self.label(self.header, "", 12, C["gold"], True, bg=C["bg"])
        self.clock.pack(side="right")
        # Scrollable page area: header and footer stay fixed while page content scrolls.
        scroll_wrap = tk.Frame(self.main, bg=C["bg"])
        scroll_wrap.pack(fill="both", expand=True, padx=(22, 12), pady=(8, 10))
        self.content_canvas = tk.Canvas(scroll_wrap, bg=C["bg"], highlightthickness=0, bd=0)
        self.content_scrollbar = tk.Scrollbar(scroll_wrap, orient="vertical",
                                              command=self.content_canvas.yview,
                                              bg=C["panel"], troughcolor=C["bg"],
                                              activebackground=C["gold"], relief="flat")
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)
        self.content_scrollbar.pack(side="right", fill="y")
        self.content_canvas.pack(side="left", fill="both", expand=True)
        self.content = tk.Frame(self.content_canvas, bg=C["bg"])
        self.content_window = self.content_canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.content.bind("<Configure>", self._update_scroll_region)
        self.content_canvas.bind("<Configure>", self._resize_scroll_content)
        self.content_canvas.bind("<Enter>", self._bind_mousewheel)
        self.content_canvas.bind("<Leave>", self._unbind_mousewheel)
        self.footer = self.label(self.main, "Prayer Focus Prototype  •  Windows local time  •  12-hour AM/PM",
                                 9, C["muted"], bg=C["bg"])
        self.footer.pack(anchor="w", padx=30, pady=(0, 15))
    def _update_scroll_region(self, event=None):
        self.content_canvas.configure(scrollregion=self.content_canvas.bbox("all"))

    def _resize_scroll_content(self, event):
        self.content_canvas.itemconfigure(self.content_window, width=event.width)

    def _bind_mousewheel(self, event=None):
        self.content_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, event=None):
        self.content_canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        self.content_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        return "break"

    def navigate(self, page):
        if self.session_active:
            messagebox.showinfo(APP_NAME, "Settings are locked during an active focus session."); return
        {"Dashboard":self.show_dashboard,"Schedule":self.show_schedule,
         "Settings":self.show_settings,"History":self.show_history,"About":self.show_about}[page]()
    def clear(self, title):
        for w in self.content.winfo_children(): w.destroy()
        self.page_title.config(text=title)
        for k,b in self.nav.items():
            b.config(bg=C["panel2"] if k==title else "#061714",
                     fg=C["gold"] if k==title else C["muted"])
    def show_dashboard(self):
        self.clear("Dashboard")
        hero = tk.Frame(self.content, bg=C["panel2"], highlightbackground=C["gold"], highlightthickness=1)
        hero.pack(fill="x", pady=(0,16))
        art = tk.Canvas(hero, height=142, bg=C["panel2"], highlightthickness=0); art.pack(fill="x")
        draw_pattern(art, 900, 142, "#1C4B3E")
        art.create_text(30,42,anchor="w",text="Salah is a pause that brings you back to what matters.",
                        fill=C["cream"],font=("Georgia",20,"bold"))
        art.create_text(32,88,anchor="w",text="Your work can wait a little. Your prayer deserves its time.",
                        fill=C["muted"],font=("Segoe UI",11))
        art.create_text(850,72,text="☾",fill=C["gold"],font=("Georgia",62))
        top = tk.Frame(self.content,bg=C["bg"]); top.pack(fill="x",pady=(0,16))
        nowcard=self.card(top); nowcard.pack(side="left",fill="both",expand=True,padx=(0,8))
        self.label(nowcard,"CURRENT TIME",9,C["muted"],True).pack(anchor="w")
        self.now_big=self.label(nowcard,"--:--",27,C["gold"],True); self.now_big.pack(anchor="w",pady=(7,2))
        self.label(nowcard,"Windows local time",9,C["muted"]).pack(anchor="w")
        nextcard=self.card(top); nextcard.pack(side="left",fill="both",expand=True,padx=(8,0))
        self.label(nextcard,"NEXT FOCUS SESSION",9,C["muted"],True).pack(anchor="w")
        self.next_big=self.label(nextcard,"Loading…",20,C["white"],True); self.next_big.pack(anchor="w",pady=(9,4))
        self.next_sub=self.label(nextcard,"",9,C["muted"]); self.next_sub.pack(anchor="w")
        sched=self.card(self.content); sched.pack(fill="both",expand=True)
        head=tk.Frame(sched,bg=C["panel"]); head.pack(fill="x")
        self.label(head,"TODAY’S PRAYER FOCUS SCHEDULE",11,C["gold"],True).pack(side="left")
        tk.Button(head,text="Edit schedule  →",command=self.show_schedule,bg=C["panel"],fg=C["gold"],
                  relief="flat",font=("Segoe UI",9,"bold"),cursor="hand2").pack(side="right")
        self.schedule_area=tk.Frame(sched,bg=C["panel"]); self.schedule_area.pack(fill="both",expand=True,pady=(13,0))
        self.render_schedule()
        self.refresh_dashboard_cards()
        buttons=tk.Frame(self.content,bg=C["bg"]); buttons.pack(fill="x",pady=15)
        tk.Button(buttons,text="▶  START CUSTOM FOCUS NOW",command=self.open_custom_focus,
                  bg=C["panel2"],fg=C["gold"],relief="flat",padx=18,pady=11,
                  font=("Segoe UI",10,"bold"),cursor="hand2").pack(side="left")
        self.label(self.content,"Choose your own break duration. Manual focus does not create a Salah record.",
                   8,C["muted"],bg=C["bg"]).pack(anchor="w",pady=(0,8))
        self.status_line=self.label(self.content,"●  Schedule monitoring is active",9,C["green"],True,bg=C["bg"])
        self.status_line.pack(anchor="w")
    def render_schedule(self):
        for w in self.schedule_area.winfo_children(): w.destroy()
        for i,p in enumerate(self.cfg["prayers"]):
            row=tk.Frame(self.schedule_area,bg=C["panel2"] if i%2==0 else C["panel"]); row.pack(fill="x",pady=2)
            self.label(row,p["name"].upper(),10,C["cream"],True,bg=row["bg"],width=14,anchor="w").pack(side="left",padx=12,pady=11)
            self.label(row,normalize_time(p["time"]),11,C["white"],True,bg=row["bg"],width=16,anchor="w").pack(side="left")
            self.label(row,f'{p["duration"]} min focus',9,C["muted"],bg=row["bg"],width=17,anchor="w").pack(side="left")
            state="ON" if p.get("enabled",True) else "OFF"
            self.label(row,state,9,C["gold"] if state=="ON" else C["muted"],True,bg=row["bg"]).pack(side="right",padx=18)
    def show_schedule(self):
        self.clear("Schedule")
        self.label(self.content,"Set the time when your computer should enter Salah Focus Mode.",11,C["muted"],bg=C["bg"]).pack(anchor="w",pady=(0,16))
        box=self.card(self.content); box.pack(fill="x")
        heads=tk.Frame(box,bg=C["panel"]); heads.pack(fill="x",pady=(0,10))
        for text,width in [("ENABLE",12),("PRAYER",18),("FOCUS START (AM/PM)",25),("DURATION (MIN)",18)]:
            self.label(heads,text,9,C["gold"],True,width=width,anchor="w").pack(side="left")
        self.rows=[]
        for p in self.cfg["prayers"]:
            row=tk.Frame(box,bg=C["panel2"]); row.pack(fill="x",pady=3)
            en=tk.BooleanVar(value=p.get("enabled",True)); tv=tk.StringVar(value=normalize_time(p["time"])); dv=tk.StringVar(value=str(p["duration"]))
            tk.Checkbutton(row,variable=en,bg=C["panel2"],activebackground=C["panel2"],selectcolor=C["bg"]).pack(side="left",padx=(8,27))
            self.label(row,p["name"],10,C["cream"],True,bg=C["panel2"],width=16,anchor="w").pack(side="left")
            tk.Entry(row,textvariable=tv,width=18,bg="#09221E",fg=C["white"],insertbackground="white",
                     relief="flat",font=("Segoe UI",10)).pack(side="left",ipady=7,padx=(0,32))
            tk.Entry(row,textvariable=dv,width=9,bg="#09221E",fg=C["white"],insertbackground="white",
                     relief="flat",font=("Segoe UI",10)).pack(side="left",ipady=7)
            self.rows.append((p["name"],en,tv,dv))
        self.label(self.content,"Example: 05:00 AM  •  12:45 PM  •  04:15 PM     |     Duration: 1–180 minutes",
                   9,C["muted"],bg=C["bg"]).pack(anchor="w",pady=14)
        tk.Button(self.content,text="SAVE PRAYER SCHEDULE",command=self.save_schedule,bg=C["emerald"],fg="white",
                  relief="flat",padx=20,pady=11,font=("Segoe UI",10,"bold"),cursor="hand2").pack(anchor="w")
    def save_schedule(self):
        new=[]
        try:
            for name,en,tv,dv in self.rows:
                parsed=datetime.strptime(tv.get().strip().upper(),"%I:%M %p")
                dur=int(dv.get())
                if not 1<=dur<=180: raise ValueError("Duration must be between 1 and 180 minutes.")
                new.append({"name":name,"enabled":en.get(),"time":parsed.strftime("%I:%M %p"),"duration":dur})
        except Exception as e:
            messagebox.showerror("Check your settings",f"Please check the time and duration.\n\n{e}"); return
        self.cfg["prayers"]=new; save_config(self.cfg)
        messagebox.showinfo(APP_NAME,"Prayer schedule saved.")
        self.show_schedule()
    def show_settings(self):
        self.clear("Settings")
        box=self.card(self.content); box.pack(fill="x")
        self.label(box,"GENERAL SETTINGS",11,C["gold"],True).pack(anchor="w",pady=(0,12))
        self.startup=tk.BooleanVar(value=self.cfg.get("start_with_windows",False))
        tk.Checkbutton(box,text="Start Prayer Focus automatically with Windows",
                       variable=self.startup,bg=C["panel"],fg=C["white"],selectcolor=C["bg"],
                       activebackground=C["panel"],activeforeground=C["white"],
                       font=("Segoe UI",11)).pack(anchor="w",pady=6)
        self.label(box,"The app follows your Windows date, local time and time zone. Set Windows to Bangladesh Standard Time (UTC+06:00) if you are in Bangladesh.",
                   10,C["muted"],bg=C["panel"],wraplength=760,justify="left").pack(anchor="w",pady=12)
        tk.Button(self.content,text="SAVE SETTINGS",command=self.save_settings,bg=C["emerald"],fg="white",
                  relief="flat",padx=20,pady=11,font=("Segoe UI",10,"bold")).pack(anchor="w",pady=14)
    def save_settings(self):
        self.cfg["start_with_windows"]=self.startup.get(); save_config(self.cfg); self.apply_startup()
        messagebox.showinfo(APP_NAME,"Settings saved.")
    def apply_startup(self):
        if sys.platform!="win32": return
        try:
            import winreg
            key=winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run",0,winreg.KEY_SET_VALUE)
            if self.cfg.get("start_with_windows"):
                command = f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{Path(__file__).resolve()}"'
                winreg.SetValueEx(key,"PrayerFocus",0,winreg.REG_SZ,command)
            else:
                try: winreg.DeleteValue(key,"PrayerFocus")
                except FileNotFoundError: pass
            winreg.CloseKey(key)
        except Exception as e: messagebox.showwarning("Startup setting",str(e))
    def show_history(self):
        self.clear("History")
        today = datetime.now().strftime("%Y-%m-%d")
        month = datetime.now().strftime("%Y-%m")
        with sqlite3.connect(self.db_path) as con:
            today_rows = con.execute(
                "SELECT status, jamaat FROM salah_log WHERE prayer_date=?", (today,)
            ).fetchall()
            month_rows = con.execute(
                "SELECT status, jamaat FROM salah_log WHERE prayer_date LIKE ?", (month + "%",)
            ).fetchall()
            rows = con.execute(
                "SELECT id, prayer_date, prayer_name, status, jamaat, recorded_at, note "
                "FROM salah_log ORDER BY prayer_date DESC, id DESC LIMIT 100"
            ).fetchall()
        done_today = sum(1 for r in today_rows if r[0] in ("prayed", "missed"))
        jamaat_today = sum(1 for r in today_rows if r[0] == "prayed" and r[1] == "jamaat")
        jamaat_month = sum(1 for r in month_rows if r[0] == "prayed" and r[1] == "jamaat")
        top = tk.Frame(self.content, bg=C["bg"]); top.pack(fill="x", pady=(0,12))
        stats = (("TODAY'S RESPONSES", str(done_today)),
                 ("TODAY'S JAMAAT", str(jamaat_today)),
                 ("THIS MONTH'S RESPONSES", str(len(month_rows))),
                 ("THIS MONTH'S JAMAAT", str(jamaat_month)))
        for title, value in stats:
            card = self.card(top, padx=10, pady=10); card.pack(side="left", fill="both", expand=True, padx=3)
            self.label(card, title, 7, C["muted"], True).pack(anchor="w")
            self.label(card, value, 20, C["gold"], True).pack(anchor="w", pady=(4,0))
        actions=tk.Frame(self.content,bg=C["bg"]); actions.pack(fill="x",pady=(0,10))
        tk.Button(actions,text="+  ADD SALAH RECORD MANUALLY",command=self.open_manual_record,
                  bg=C["emerald"],fg="white",relief="flat",padx=16,pady=10,
                  font=("Segoe UI",9,"bold"),cursor="hand2").pack(side="left")
        tk.Button(actions,text="CLEAR HISTORY",command=self.clear_history,
                  bg="#542D2A",fg="#F7F5EC",relief="flat",padx=14,pady=10,
                  font=("Segoe UI",9,"bold"),cursor="hand2").pack(side="left",padx=(10,0))
        self.label(actions,"For prayers missed by the app because the PC was off or you were away.",
                   8,C["muted"],bg=C["bg"]).pack(side="left",padx=12)
        box=self.card(self.content); box.pack(fill="both", expand=True)
        self.label(box,"SALAH HISTORY",11,C["gold"],True).pack(anchor="w",pady=(0,10))
        headings = tk.Frame(box, bg=C["panel"]); headings.pack(fill="x")
        for title, width in (("DATE",11),("PRAYER",10),("STATUS",13),("DETAIL",10),("NOTE",27)):
            self.label(headings,title,8,C["muted"],True,bg=C["panel"],width=width,anchor="w").pack(side="left",padx=4,pady=7)
        self.label(headings,"",8,bg=C["panel"],width=7).pack(side="left")
        if not rows:
            self.label(box,"No Salah records yet. Your completed scheduled focus sessions will appear here.",
                       10,C["muted"],bg=C["panel"],wraplength=700,justify="left").pack(anchor="w",pady=15)
        for i, (record_id, day, prayer, status, jamaat, recorded, note) in enumerate(rows):
            row=tk.Frame(box,bg=C["panel2"] if i%2==0 else C["panel"]); row.pack(fill="x",pady=1)
            status_text = {"pending":"Awaiting response","prayed":"Prayed","missed":"Not prayed"}.get(status,status)
            detail = "Jamaat" if jamaat=="jamaat" else ("Alone" if jamaat=="alone" else "—")
            note_text = (note or "—").replace("\\n"," ")
            if len(note_text) > 58: note_text = note_text[:55] + "..."
            for value,width in ((day,13),(prayer,12),(status_text,16),(detail,14),(note_text,34)):
                self.label(row,value,9,C["cream"],False,bg=row["bg"],width=width,anchor="w").pack(side="left",padx=5,pady=8)
            tk.Button(row, text="EDIT", command=lambda rid=record_id: self.open_edit_record(rid),
                      bg=C["emerald"], fg="white", relief="flat", padx=10, pady=4,
                      font=("Segoe UI",8,"bold"), cursor="hand2").pack(side="left", padx=5, pady=4)
    def open_edit_record(self, record_id):
        if self.session_active:
            messagebox.showinfo(APP_NAME, "Records cannot be edited during an active focus session.")
            return
        with sqlite3.connect(self.db_path) as con:
            record = con.execute(
                "SELECT prayer_date, prayer_name, status, jamaat, note FROM salah_log WHERE id=?",
                (record_id,)
            ).fetchone()
        if not record:
            messagebox.showerror(APP_NAME, "This record no longer exists.")
            self.show_history(); return
        day, prayer, status, jamaat, note = record
        w=tk.Toplevel(self.root); w.title("Edit Salah Record"); w.configure(bg=C["panel"])
        w.resizable(False,False); w.attributes("-topmost",True); w.geometry("460x550")
        self.label(w,"EDIT SALAH RECORD",15,C["gold"],True,bg=C["panel"]).pack(anchor="w",padx=20,pady=(18,5))
        body=tk.Frame(w,bg=C["panel"],padx=20); body.pack(fill="both",expand=True)
        self.label(body,"DATE  (YYYY-MM-DD)",9,C["muted"],True,bg=C["panel"]).pack(anchor="w")
        date_var=tk.StringVar(value=day)
        tk.Entry(body,textvariable=date_var,bg="#09221E",fg=C["white"],insertbackground="white",relief="flat",font=("Segoe UI",11),width=22).pack(anchor="w",ipady=7,pady=(5,13))
        self.label(body,"PRAYER",9,C["muted"],True,bg=C["panel"]).pack(anchor="w")
        prayer_var=tk.StringVar(value=prayer if prayer in ("Fajr","Dhuhr","Asr","Maghrib","Isha") else "Fajr")
        tk.OptionMenu(body,prayer_var,"Fajr","Dhuhr","Asr","Maghrib","Isha").pack(anchor="w",pady=(4,12))
        self.label(body,"DID YOU PRAY?",9,C["muted"],True,bg=C["panel"]).pack(anchor="w")
        status_var=tk.StringVar(value=status)
        sf=tk.Frame(body,bg=C["panel"]); sf.pack(anchor="w",pady=4)
        for label,value in (("Yes, I prayed","prayed"),("No, I did not","missed")):
            tk.Radiobutton(sf,text=label,variable=status_var,value=value,bg=C["panel"],fg=C["white"],selectcolor=C["bg"],activebackground=C["panel"]).pack(side="left",padx=(0,10))
        self.label(body,"IF PRAYED — HOW?",9,C["muted"],True,bg=C["panel"]).pack(anchor="w",pady=(8,0))
        jamaat_var=tk.StringVar(value=jamaat or "alone")
        jf=tk.Frame(body,bg=C["panel"]); jf.pack(anchor="w",pady=4)
        for label,value in (("With Jamaat","jamaat"),("Alone","alone")):
            tk.Radiobutton(jf,text=label,variable=jamaat_var,value=value,bg=C["panel"],fg=C["white"],selectcolor=C["bg"],activebackground=C["panel"]).pack(side="left",padx=(0,12))
        self.label(body,"OPTIONAL NOTE",9,C["muted"],True,bg=C["panel"]).pack(anchor="w",pady=(10,3))
        note_text=tk.Text(body,height=3,width=48,bg="#09221E",fg=C["white"],insertbackground=C["white"],relief="flat",font=("Segoe UI",9),wrap="word")
        note_text.pack(fill="x",pady=(0,8)); note_text.insert("1.0",note or "")
        def save_edit():
            try: valid_day=datetime.strptime(date_var.get().strip(),"%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Invalid date","Enter the date in YYYY-MM-DD format.",parent=w); return
            new_status=status_var.get(); new_jamaat=jamaat_var.get() if new_status=="prayed" else None
            new_note=note_text.get("1.0","end").strip() or None
            with sqlite3.connect(self.db_path) as con:
                con.execute("UPDATE salah_log SET prayer_date=?,prayer_name=?,status=?,jamaat=?,note=?,recorded_at=? WHERE id=?",
                            (valid_day,prayer_var.get(),new_status,new_jamaat,new_note,datetime.now().isoformat(timespec="seconds"),record_id))
            w.destroy(); self.show_history(); messagebox.showinfo(APP_NAME,"Salah record updated.")
        tk.Button(body,text="SAVE CHANGES",command=save_edit,bg=C["emerald"],fg="white",relief="flat",padx=18,pady=10,font=("Segoe UI",9,"bold"),cursor="hand2").pack(anchor="w",pady=(12,16))

    def clear_history(self):
        if self.session_active:
            messagebox.showinfo(APP_NAME, "History cannot be cleared during an active focus session.")
            return
        confirmed = messagebox.askyesno(
            "Clear all Salah history?",
            "Are you sure you want to permanently delete ALL Salah history records?\\n\\n"
            "This cannot be undone. Choose Yes to clear everything, or No to keep your history.",
            icon="warning"
        )
        if not confirmed:
            return
        try:
            with sqlite3.connect(self.db_path) as con:
                con.execute("DELETE FROM salah_log")
                con.execute("DELETE FROM sqlite_sequence WHERE name='salah_log'")
            self.show_history()
            messagebox.showinfo(APP_NAME, "All Salah history has been cleared.")
        except Exception as e:
            messagebox.showerror("Could not clear history", str(e))

    def open_manual_record(self):
        if self.session_active:
            messagebox.showinfo(APP_NAME, "Please add a record after the active focus session.")
            return
        w=tk.Toplevel(self.root); w.title("Add Salah Record"); w.configure(bg=C["panel"])
        w.resizable(False,False); w.attributes("-topmost",True)
        w.geometry("460x550")
        self.label(w,"ADD SALAH RECORD",15,C["gold"],True,bg=C["panel"]).pack(anchor="w",padx=20,pady=(18,5))
        self.label(w,"Record a prayer even if Prayer Focus was not running.",9,C["muted"],bg=C["panel"]).pack(anchor="w",padx=20,pady=(0,15))
        body=tk.Frame(w,bg=C["panel"],padx=20); body.pack(fill="both",expand=True)
        self.label(body,"DATE  (YYYY-MM-DD)",9,C["muted"],True,bg=C["panel"]).pack(anchor="w")
        date_var=tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        tk.Entry(body,textvariable=date_var,bg="#09221E",fg=C["white"],insertbackground="white",
                 relief="flat",font=("Segoe UI",11),width=22).pack(anchor="w",ipady=7,pady=(5,13))
        self.label(body,"PRAYER",9,C["muted"],True,bg=C["panel"]).pack(anchor="w")
        prayer_var=tk.StringVar(value="Fajr")
        tk.OptionMenu(body,prayer_var,"Fajr","Dhuhr","Asr","Maghrib","Isha").pack(anchor="w",pady=(4,12))
        self.label(body,"DID YOU PRAY?",9,C["muted"],True,bg=C["panel"]).pack(anchor="w")
        status_var=tk.StringVar(value="prayed")
        status_frame=tk.Frame(body,bg=C["panel"]); status_frame.pack(anchor="w",pady=4)
        tk.Radiobutton(status_frame,text="Yes, I prayed",variable=status_var,value="prayed",
                       bg=C["panel"],fg=C["white"],selectcolor=C["bg"],activebackground=C["panel"]).pack(side="left",padx=(0,12))
        tk.Radiobutton(status_frame,text="No, I did not",variable=status_var,value="missed",
                       bg=C["panel"],fg=C["white"],selectcolor=C["bg"],activebackground=C["panel"]).pack(side="left")
        self.label(body,"IF PRAYED — HOW?",9,C["muted"],True,bg=C["panel"]).pack(anchor="w",pady=(8,0))
        jamaat_var=tk.StringVar(value="jamaat")
        jframe=tk.Frame(body,bg=C["panel"]); jframe.pack(anchor="w",pady=4)
        tk.Radiobutton(jframe,text="With Jamaat",variable=jamaat_var,value="jamaat",
                       bg=C["panel"],fg=C["white"],selectcolor=C["bg"],activebackground=C["panel"]).pack(side="left",padx=(0,12))
        tk.Radiobutton(jframe,text="Alone",variable=jamaat_var,value="alone",
                       bg=C["panel"],fg=C["white"],selectcolor=C["bg"],activebackground=C["panel"]).pack(side="left")
        self.label(body,"OPTIONAL NOTE",9,C["muted"],True,bg=C["panel"]).pack(anchor="w",pady=(10,3))
        note_text=tk.Text(body,height=3,width=48,bg="#09221E",fg=C["white"],
                          insertbackground="white",relief="flat",font=("Segoe UI",9),wrap="word")
        note_text.pack(fill="x",pady=(0,8))
        def save_manual():
            try:
                day=datetime.strptime(date_var.get().strip(),"%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Invalid date","Enter the date in YYYY-MM-DD format.",parent=w); return
            status=status_var.get()
            jamaat=jamaat_var.get() if status=="prayed" else None
            note=note_text.get("1.0","end").strip() or None
            with sqlite3.connect(self.db_path) as con:
                con.execute(
                    "INSERT INTO salah_log(prayer_date,prayer_name,status,jamaat,recorded_at,note) VALUES(?,?,?,?,?,?)",
                    (day,prayer_var.get(),status,jamaat,datetime.now().isoformat(timespec="seconds"),note)
                )
            w.destroy()
            self.show_history()
            messagebox.showinfo(APP_NAME,"Manual Salah record saved.")
        tk.Button(body,text="SAVE RECORD",command=save_manual,bg=C["emerald"],fg="white",
                  relief="flat",padx=18,pady=10,font=("Segoe UI",9,"bold"),cursor="hand2").pack(anchor="w",pady=(12,16))

    def show_about(self):
        self.clear("About")
        box=self.card(self.content); box.pack(fill="x")
        self.label(box,"A GENTLE REMINDER TO PRIORITIZE SALAH",14,C["gold"],True).pack(anchor="w")
        self.label(box,"Prayer Focus is a personal focus aid. At your chosen time, it covers every active display with a calming Salah screen for a set duration, then returns you to your desktop.",
                   11,C["cream"],bg=C["panel"],wraplength=760,justify="left").pack(anchor="w",pady=14)
        self.label(box,"Prototype limitation: this is not a hardened kiosk. Windows security screens, Ctrl+Alt+Del, forced restart or administrator actions can bypass the overlay. Monitor backlights remain on.",
                   9,C["warning"],bg=C["panel"],wraplength=760,justify="left").pack(anchor="w")
    def clock_tick(self):
        now=datetime.now()
        self.clock.config(text=now.strftime("%A, %d %B  •  %I:%M:%S %p"))
        self.refresh_dashboard_cards()
        self.root.after(1000,self.clock_tick)

    def refresh_dashboard_cards(self):
        now=datetime.now()
        if hasattr(self,"now_big") and self.now_big.winfo_exists():
            self.now_big.config(text=now.strftime("%I:%M:%S %p"))
        if hasattr(self,"next_big") and self.next_big.winfo_exists():
            self.update_next(now)

    def update_next(self, now=None):
        now = now or datetime.now()
        candidates=[]
        for p in self.cfg["prayers"]:
            if not p.get("enabled",True):
                continue
            try:
                prayer_time=datetime.strptime(p["time"].strip().upper(),"%I:%M %p").time()
                target=datetime.combine(now.date(),prayer_time)
                if target <= now:
                    target += timedelta(days=1)
                candidates.append((target,p))
            except Exception:
                continue
        if candidates:
            target,p=min(candidates,key=lambda x:x[0])
            remaining=max(0,int((target-now).total_seconds()))
            hours,rem=divmod(remaining,3600)
            minutes,seconds=divmod(rem,60)
            day_label="Today" if target.date()==now.date() else "Tomorrow"
            self.next_big.config(text=f'{p["name"]}  •  {target.strftime("%I:%M %p")}')
            countdown=f"{hours}h {minutes}m {seconds}s" if hours else (f"{minutes}m {seconds}s" if minutes else f"{seconds}s")
            self.next_sub.config(text=f"{day_label}  •  Focus begins in {countdown}")
        else:
            self.next_big.config(text="No enabled sessions")
            self.next_sub.config(text="Enable a prayer in Prayer Schedule.")

    def play_reminder_sound(self):
        """Play the Windows notification sound without adding dependencies."""
        try:
            winsound.PlaySound("SystemNotification",
                               winsound.SND_ALIAS | winsound.SND_ASYNC)
        except Exception:
            try:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                try:
                    self.root.bell()
                except Exception:
                    pass

    def toast(self, prayer, when):
        self.play_reminder_sound()
        w=tk.Toplevel(self.root); w.title("Prayer Focus reminder"); w.configure(bg=C["panel2"])
        w.attributes("-topmost",True); w.resizable(False,False); w.geometry("390x135")
        self.label(w,f"{prayer} focus starts in {when}",13,C["gold"],True,bg=C["panel2"]).pack(pady=(20,8))
        self.label(w,"Finish your work and get ready for Salah.",10,C["white"],bg=C["panel2"]).pack()
        tk.Button(w,text="OK",command=w.destroy,bg=C["emerald"],fg="white",relief="flat",padx=20).pack(pady=12)
        w.after(9000,lambda:w.destroy() if w.winfo_exists() else None)
    def poll(self):
        if not self.session_active:
            now=datetime.now(); today=now.strftime("%Y-%m-%d")
            for p in self.cfg["prayers"]:
                if not p.get("enabled",True): continue
                try: target=datetime.strptime(p["time"],"%I:%M %p").replace(year=now.year,month=now.month,day=now.day)
                except Exception: continue
                delta=(target-now).total_seconds(); key=f'{today}-{p["name"]}-{p["time"]}'
                for sec,txt in ((120,"2 minutes"),(60,"1 minute"),(30,"30 seconds")):
                    if 0<delta<=sec and f"{key}-{sec}" not in self.warned:
                        self.warned.add(f"{key}-{sec}"); self.toast(p["name"],txt)
                if 0<=delta<=1:
                    self.start_session(p["name"],int(p["duration"])*60); break
        self.root.after(500,self.poll)
    def start_session(self,prayer,seconds):
        if self.session_active: return
        self.session_active=True
        self.active_prayer = prayer
        self.session_started = datetime.now()
        self.session=FocusSession(self.root,prayer,seconds,self.session_finished)
    def session_finished(self):
        self.session_active=False; self.session=None
        ended = datetime.now()
        prayer = self.active_prayer
        self.active_prayer = None
        if hasattr(self,"status_line"):
            self.status_line.config(text="●  Focus session completed — welcome back",fg=C["green"])
        # Only real scheduled prayer sessions enter the Salah tracker.
        if prayer and prayer != "Manual":
            record_id = self.db_add_pending(prayer, self.session_started, ended)
            self.show_salah_prompt(record_id, prayer, ended.strftime("%Y-%m-%d"))

    def restore_pending_prompt(self):
        pending = self.db_pending()
        if pending and not self.prompt_window:
            record_id, day, prayer = pending[0]
            self.show_salah_prompt(record_id, prayer, day)

    def show_salah_prompt(self, record_id, prayer, prayer_date):
        if getattr(self, "prompt_window", None) and self.prompt_window.winfo_exists():
            return
        w = tk.Toplevel(self.root)
        self.prompt_window = w
        w.title("Prayer Focus — Salah check-in")
        w.configure(bg=C["panel"])
        w.resizable(False, False)
        w.attributes("-topmost", True)
        w.protocol("WM_DELETE_WINDOW", lambda: self.minimize_salah_prompt(w, prayer))
        width, height = 405, 340
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        w.geometry(f"{width}x{height}+{max(0,sw-width-24)}+{max(0,sh-height-70)}")
        header=tk.Frame(w,bg=C["panel2"]); header.pack(fill="x")
        self.label(header,"☾  PRAYER FOCUS",11,C["gold"],True,bg=C["panel2"]).pack(anchor="w",padx=18,pady=(14,4))
        self.label(header,"SESSION COMPLETE",8,C["muted"],True,bg=C["panel2"]).pack(anchor="w",padx=19,pady=(0,12))
        body=tk.Frame(w,bg=C["panel"],padx=18,pady=14); body.pack(fill="both",expand=True)
        self.label(body,f"{prayer} prayer — did you pray?",16,C["cream"],True,bg=C["panel"]).pack(anchor="w")
        self.label(body,prayer_date,9,C["muted"],bg=C["panel"]).pack(anchor="w",pady=(4,12))
        self.label(body,"Choose one option to save your Salah record.",9,C["muted"],bg=C["panel"]).pack(anchor="w")
        buttons=tk.Frame(body,bg=C["panel"]); buttons.pack(fill="x",pady=(13,8))
        tk.Button(buttons,text="YES, I PRAYED",command=lambda:self.choose_prayed(record_id,prayer,prayer_date,w),
                  bg=C["emerald"],fg="white",activebackground=C["green"],relief="flat",
                  font=("Segoe UI",9,"bold"),padx=12,pady=10,cursor="hand2").pack(side="left",expand=True,fill="x",padx=(0,5))
        tk.Button(buttons,text="NO, NOT YET",command=lambda:self.choose_missed(record_id,w),
                  bg="#3A3022",fg=C["warning"],activebackground="#51402A",relief="flat",
                  font=("Segoe UI",9,"bold"),padx=12,pady=10,cursor="hand2").pack(side="left",expand=True,fill="x",padx=(5,0))
        self.label(body,"If you are busy, keep this reminder minimized. It will stay pending until you answer.",
                   8,C["muted"],bg=C["panel"],wraplength=350,justify="left").pack(anchor="w",pady=(8,6))
        tk.Button(body,text="MINIMIZE REMINDER",command=lambda:self.minimize_salah_prompt(w,prayer),
                  bg=C["panel2"],fg=C["gold"],relief="flat",font=("Segoe UI",8,"bold"),
                  padx=10,pady=7,cursor="hand2").pack(anchor="e")
        w.lift()

    def choose_prayed(self, record_id, prayer, prayer_date, window):
        if not window.winfo_exists(): return
        for child in window.winfo_children(): child.destroy()
        window.geometry("405x290")
        body=tk.Frame(window,bg=C["panel"],padx=18,pady=18); body.pack(fill="both",expand=True)
        self.label(body,"Alhamdulillah. How did you pray?",15,C["cream"],True,bg=C["panel"]).pack(anchor="w",pady=(4,16))
        tk.Button(body,text="WITH JAMAAT",command=lambda:self.open_prayer_note(record_id,prayer,prayer_date,"jamaat",window),
                  bg=C["emerald"],fg="white",relief="flat",font=("Segoe UI",10,"bold"),
                  padx=14,pady=12,cursor="hand2").pack(fill="x",pady=5)
        tk.Button(body,text="PRAYED ALONE",command=lambda:self.open_prayer_note(record_id,prayer,prayer_date,"alone",window),
                  bg=C["panel2"],fg=C["gold"],relief="flat",font=("Segoe UI",10,"bold"),
                  padx=14,pady=12,cursor="hand2").pack(fill="x",pady=5)
        tk.Button(body,text="BACK",command=lambda:self.rebuild_salah_prompt(record_id,prayer,prayer_date,window),
                  bg=C["panel"],fg=C["muted"],relief="flat",font=("Segoe UI",8),
                  padx=10,pady=6).pack(anchor="e",pady=(8,0))

    def open_prayer_note(self, record_id, prayer, prayer_date, jamaat, window):
        if not window.winfo_exists(): return
        for child in window.winfo_children(): child.destroy()
        window.geometry("430x350")
        body=tk.Frame(window,bg=C["panel"],padx=18,pady=16); body.pack(fill="both",expand=True)
        self.label(body,"ADD A NOTE (OPTIONAL)",14,C["gold"],True,bg=C["panel"]).pack(anchor="w",pady=(2,6))
        self.label(body,"You can briefly note why the prayer was delayed or add any personal detail. You can also leave this blank.",
                   9,C["muted"],bg=C["panel"],wraplength=380,justify="left").pack(anchor="w",pady=(0,10))
        note_text=tk.Text(body,height=5,bg="#09221E",fg=C["white"],insertbackground="white",
                          relief="flat",font=("Segoe UI",10),wrap="word")
        note_text.pack(fill="both",expand=True,pady=(0,12))
        buttons=tk.Frame(body,bg=C["panel"]); buttons.pack(fill="x")
        tk.Button(buttons,text="SAVE NOTE",command=lambda:self.finish_salah_answer(
                      record_id,"prayed",jamaat,window,note_text.get("1.0","end").strip()),
                  bg=C["emerald"],fg="white",relief="flat",font=("Segoe UI",9,"bold"),
                  padx=14,pady=10).pack(side="left",expand=True,fill="x",padx=(0,5))
        tk.Button(buttons,text="SKIP NOTE",command=lambda:self.finish_salah_answer(
                      record_id,"prayed",jamaat,window,None),
                  bg=C["panel2"],fg=C["gold"],relief="flat",font=("Segoe UI",9,"bold"),
                  padx=14,pady=10).pack(side="left",expand=True,fill="x",padx=(5,0))

    def rebuild_salah_prompt(self, record_id, prayer, prayer_date, window):
        try: window.destroy()
        except Exception: pass
        self.prompt_window = None
        self.show_salah_prompt(record_id, prayer, prayer_date)

    def choose_missed(self, record_id, window):
        self.finish_salah_answer(record_id,"missed",None,window)

    def finish_salah_answer(self, record_id, status, jamaat, window, note=None):
        self.db_save_answer(record_id,status,jamaat,note)
        try: window.destroy()
        except Exception: pass
        self.prompt_window = None
        if self.page_title.cget("text") == "History": self.show_history()
        # If more than one pending record exists, bring up the next one.
        pending = self.db_pending()
        if pending:
            rid, day, prayer = pending[0]
            self.root.after(350, lambda:self.show_salah_prompt(rid,prayer,day))

    def minimize_salah_prompt(self, window, prayer):
        if not window.winfo_exists(): return
        for child in window.winfo_children(): child.destroy()
        window.geometry("250x86")
        window.title("Pending Salah reminder")
        bar=tk.Frame(window,bg=C["panel2"],padx=12,pady=10); bar.pack(fill="both",expand=True)
        self.label(bar,f"◷  {prayer} record pending",10,C["gold"],True,bg=C["panel2"]).pack(anchor="w")
        tk.Button(bar,text="OPEN & ANSWER",command=lambda:self.restore_prompt_window(window),
                  bg=C["emerald"],fg="white",relief="flat",font=("Segoe UI",8,"bold"),
                  padx=10,pady=5,cursor="hand2").pack(anchor="e",pady=(5,0))
        sw, sh = window.winfo_screenwidth(), window.winfo_screenheight()
        window.geometry(f"250x86+{max(0,sw-274)}+{max(0,sh-120)}")
        window.attributes("-topmost",True)

    def restore_prompt_window(self, window):
        try: window.destroy()
        except Exception: pass
        self.prompt_window = None
        self.restore_pending_prompt()
    def open_custom_focus(self):
        if self.session_active:
            messagebox.showinfo(APP_NAME,"A focus session is already active."); return
        w=tk.Toplevel(self.root)
        w.title("Start a Custom Focus Break")
        w.configure(bg=C["panel"]); w.resizable(False,False); w.transient(self.root)
        w.grab_set()
        self.label(w,"☾  CUSTOM FOCUS BREAK",13,C["gold"],True,bg=C["panel"]).pack(anchor="w",padx=22,pady=(20,8))
        self.label(w,"How long would you like to take a break?",10,C["cream"],bg=C["panel"]).pack(anchor="w",padx=22,pady=(3,12))
        row=tk.Frame(w,bg=C["panel"]); row.pack(anchor="w",padx=22)
        duration_var=tk.StringVar(value="20")
        entry=tk.Entry(row,textvariable=duration_var,width=8,font=("Segoe UI",14),justify="center",
                       bg=C["panel2"],fg=C["white"],insertbackground=C["white"],relief="flat")
        entry.pack(side="left",ipady=6)
        self.label(row,"minutes",10,C["muted"],bg=C["panel"]).pack(side="left",padx=10)
        self.label(w,"Enter a whole number from 1 to 1440 minutes.",8,C["muted"],bg=C["panel"]).pack(anchor="w",padx=22,pady=(8,14))
        actions=tk.Frame(w,bg=C["panel"]); actions.pack(fill="x",padx=22,pady=(0,20))
        def begin():
            try: minutes=int(duration_var.get().strip())
            except (TypeError,ValueError):
                messagebox.showerror("Invalid duration","Enter a whole number of minutes.",parent=w); return
            if not 1 <= minutes <= 1440:
                messagebox.showerror("Invalid duration","Duration must be between 1 and 1440 minutes.",parent=w); return
            w.grab_release(); w.destroy()
            self.start_session("Manual",minutes*60)
        tk.Button(actions,text="CANCEL",command=w.destroy,bg=C["panel2"],fg=C["muted"],relief="flat",
                  padx=14,pady=9,font=("Segoe UI",9,"bold")).pack(side="right")
        tk.Button(actions,text="START FOCUS",command=begin,bg=C["emerald"],fg="white",relief="flat",
                  padx=16,pady=9,font=("Segoe UI",9,"bold")).pack(side="right",padx=(0,8))
        entry.focus_set(); entry.selection_range(0,"end")
        w.bind("<Return>",lambda event:begin())
        w.bind("<Escape>",lambda event:w.destroy())
        w.update_idletasks()
        x=self.root.winfo_rootx()+(self.root.winfo_width()-w.winfo_width())//2
        y=self.root.winfo_rooty()+(self.root.winfo_height()-w.winfo_height())//2
        w.geometry(f"+{max(0,x)}+{max(0,y)}")

def main():
    root=tk.Tk(); App(root); root.mainloop()

if __name__=="__main__": main()
