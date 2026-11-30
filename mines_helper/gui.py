"""Window of Minesweeper Helper (tkinter)."""

from __future__ import annotations

import os
import queue
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

import cv2
import numpy as np

from . import KOFI_URL, __version__
from .game import (IS_WINDOWS, bring_to_front, capture_game, enable_dpi_awareness, find_game_window,
                   foreground_window)
from .i18n import (LANGUAGES, cell_name, detect_language, get_language, load_settings,
                   save_settings, set_language, t)
from .overlay import BADFLAG, GUESS, MINE, SAFE, Overlay
from .solver import Contradiction, analyse_reading
from .adventure import looks_like_adventure, read_adventure
from .vision import board_clipped, read_board

ACCENT = "#0a5bd3"
KOFI_RED = "#FF5E5B"
KOFI_RED_DARK = "#e04845"
COVERED = "#9fd3f7"


MODES = ("auto", "classic", "challenge", "adventure")


def read_any(img, mode="auto"):
    """Adventure view or classic board ("auto": recognised from the picture)."""
    if mode == "adventure" or (mode == "auto" and looks_like_adventure(img)):
        return read_adventure(img)
    return read_board(img, challenge=(mode == "challenge"))


def save_debug(image, name="MinesweeperHelper-capture.png") -> str:
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "diag")
    folder = here if os.path.isdir(here) else os.path.join(os.path.expanduser("~"), "Documents")
    if not os.path.isdir(folder):
        folder = os.path.expanduser("~")
    path = os.path.join(folder, name)
    try:
        cv2.imencode(".png", image)[1].tofile(path)
    except Exception:
        return t("save_failed")
    return path


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.settings = load_settings()
        set_language(self.settings.get("language") or detect_language())
        root.minsize(900, 560)
        self.events: "queue.Queue" = queue.Queue()
        self.busy = False
        self.board = None            # last BoardReading
        self.result = None           # last Analysis
        self.capture = None          # last Capture (None for images)
        self.overlay = Overlay(root)
        self.show_overlay = tk.BooleanVar(value=self.settings.get("overlay", True))
        self.live = tk.BooleanVar(value=False)
        self.trust_flags = tk.BooleanVar(value=False)
        self.hunt = tk.BooleanVar(value=False)
        self.mode = self.settings.get("mode", "auto")
        if self.mode not in MODES:
            self.mode = "auto"
        self.show_overlay.trace_add("write", lambda *_: self._on_overlay_toggle())
        self.live.trace_add("write", lambda *_: self._on_live_toggle())
        self.trust_flags.trace_add("write", lambda *_: self._reanalyse())
        self.hunt.trace_add("write", lambda *_: self._show_result())
        self._mouse_down = False
        self._pending = None
        self._game_rect = None
        self.zone = None             # (zone in the window, window size) chosen by the user
        self._thanked = False
        self._build()
        self._draw()
        root.protocol("WM_DELETE_WINDOW", self._quit)
        root.after(100, self._poll)
        root.after(50, self._watch)
        if not IS_WINDOWS:
            self.log(t("not_windows"))

    def _save(self):
        self.settings.update(language=get_language(), overlay=bool(self.show_overlay.get()),
                             mode=self.mode)
        save_settings(self.settings)

    def _quit(self):
        self.overlay.destroy()
        self.root.destroy()

    # ------------------------------------------------------------- layout
    def _build(self):
        self.root.title(t("title", v=__version__))
        style = ttk.Style()
        style.configure("Big.TButton", font=("Segoe UI", 13, "bold"), padding=10)
        style.configure("TButton", padding=6)

        left = ttk.Frame(self.root, padding=12)
        left.grid(row=0, column=0, sticky="nsew")
        right = ttk.Frame(self.root, padding=(0, 12, 12, 12))
        right.grid(row=0, column=1, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.columnconfigure(1, weight=0)
        self.root.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(left, width=560, height=380, bg="#262a35", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        self.canvas.bind("<Configure>", lambda _e: self._draw())
        ttk.Label(left, text=t("legend"), foreground="#555").grid(row=1, column=0, pady=(8, 0))

        kofi = tk.Frame(left, bg="#fff3f2", highlightthickness=1, highlightbackground="#ffc9c7")
        kofi.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        tk.Label(kofi, text=t("kofi_text"), bg="#fff3f2", fg="#7a2a28",
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=10, pady=8)
        tk.Button(kofi, text=t("kofi_btn"), command=self.on_kofi, bg=KOFI_RED, fg="white",
                  activebackground=KOFI_RED_DARK, activeforeground="white",
                  font=("Segoe UI", 12, "bold"), relief="flat", bd=0, padx=18, pady=6,
                  cursor="hand2").pack(side="right", padx=10, pady=8)

        self.analyse_btn = ttk.Button(right, text=t("btn_analyse"), style="Big.TButton",
                                      command=self.on_analyse)
        self.analyse_btn.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Checkbutton(right, text=t("show_overlay"), variable=self.show_overlay).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Checkbutton(right, text=t("live"), variable=self.live).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Checkbutton(right, text=t("trust_flags"), variable=self.trust_flags).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Checkbutton(right, text=t("hunt"), variable=self.hunt).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(4, 0))
        bars = ttk.Frame(right)
        bars.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        bar = ttk.Frame(bars)
        bar.pack(fill="x")
        ttk.Button(bar, text=t("btn_open"), command=self.on_open).pack(side="left", expand=True, fill="x")
        ttk.Button(bar, text=t("btn_paste"), command=self.on_paste).pack(side="left", expand=True,
                                                                          fill="x", padx=(6, 0))
        self.zone_btn = ttk.Button(bars, text=t("btn_zone_on" if self.zone else "btn_zone"),
                                   command=self.on_zone)
        self.zone_btn.pack(fill="x", pady=(6, 0))

        self.summary = ttk.Label(right, text="", font=("Segoe UI", 11, "bold"), wraplength=340,
                                 justify="left")
        self.summary.grid(row=6, column=0, columnspan=2, sticky="w", pady=(14, 0))

        opts = ttk.Frame(right)
        opts.grid(row=7, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Label(opts, text=t("language")).pack(side="left")
        self.lang_box = ttk.Combobox(opts, state="readonly", width=12, values=list(LANGUAGES.values()))
        self.lang_box.set(LANGUAGES[get_language()])
        self.lang_box.pack(side="left", padx=6)
        self.lang_box.bind("<<ComboboxSelected>>", self._on_language)
        ttk.Label(opts, text=t("mode")).pack(side="left", padx=(10, 0))
        self.mode_box = ttk.Combobox(opts, state="readonly", width=13,
                                     values=[t("mode_" + m) for m in MODES])
        self.mode_box.set(t("mode_" + self.mode))
        self.mode_box.pack(side="left", padx=6)
        self.mode_box.bind("<<ComboboxSelected>>", self._on_mode)

        ttk.Label(right, text=t("log_title")).grid(row=8, column=0, sticky="w", pady=(10, 0))
        self.logbox = tk.Text(right, height=9, width=44, wrap="word", state="disabled",
                              font=("Segoe UI", 9), relief="flat", bg="#f6f7f9")
        self.logbox.grid(row=9, column=0, columnspan=2, sticky="nsew")
        right.rowconfigure(9, weight=1)
        self.status = ttk.Label(right, text=t("ready"), foreground=ACCENT, wraplength=340,
                                justify="left", font=("Segoe UI", 9, "bold"))
        self.status.grid(row=10, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(right, text=t("disclaimer"), foreground="#888", font=("Segoe UI", 8),
                  wraplength=340, justify="left").grid(row=11, column=0, columnspan=2, sticky="w",
                                                       pady=(8, 0))

    def _on_mode(self, _ev=None):
        names = {t("mode_" + m): m for m in MODES}
        mode = names.get(self.mode_box.get(), "auto")
        if mode != self.mode:
            self.mode = mode
            self._save()
            self.log(t("mode_set", mode=self.mode_box.get()))

    def _on_language(self, _ev=None):
        names = {v: k for k, v in LANGUAGES.items()}
        code = names.get(self.lang_box.get(), "en")
        if code == get_language():
            return
        set_language(code)
        self._save()
        old_log = self.logbox.get("1.0", "end-1c")
        for w in self.root.winfo_children():
            if w is not self.overlay.top:
                w.destroy()
        self._build()
        if old_log:
            self.logbox.configure(state="normal")
            self.logbox.insert("end", old_log + "\n")
            self.logbox.configure(state="disabled")
        self._show_result()

    # ------------------------------------------------------------ drawing
    def _draw(self):
        cv = self.canvas
        cv.delete("all")
        if not self.board:
            return
        m = self.board.margin
        b = [row[m:len(row) - m] for row in self.board.board[m:len(self.board.board) - m]]
        rows, cols = len(b), len(b[0])
        W, H = max(cv.winfo_width(), 100), max(cv.winfo_height(), 100)
        s = max(8, min(40, int(min((W - 8) / cols, (H - 8) / rows))))
        ox, oy = (W - s * cols) // 2, (H - s * rows) // 2
        res = self.result
        mines = res.mines if res else set()
        safes = res.safes if res else set()
        bad = res.wrong_flags if res else set()
        guess = self._guess()
        f = ("Segoe UI", max(7, int(s * 0.5)), "bold")
        colours = {"1": "#1976d2", "2": "#388e3c", "3": "#d32f2f", "4": "#283593", "5": "#8d1b1b",
                   "6": "#00838f", "7": "#222", "8": "#666"}
        for r in range(rows):
            for c in range(cols):
                ch = b[r][c]
                x, y = ox + c * s, oy + r * s
                if ch == "#":
                    continue
                fill = COVERED if ch in ".?F" else "#ffffff"
                cv.create_rectangle(x + 1, y + 1, x + s - 1, y + s - 1, fill=fill, outline="")
                if ch.isdigit() and ch != "0":
                    cv.create_text(x + s / 2, y + s / 2, text=ch, font=f, fill=colours.get(ch, "#000"))
                elif ch == "u":
                    cv.create_text(x + s / 2, y + s / 2, text="?", font=f, fill="#999")
                elif ch == "F":
                    cv.create_text(x + s / 2, y + s / 2, text="⚑", font=f, fill="#d32f2f")
                elif ch == "*":
                    cv.create_rectangle(x + 1, y + 1, x + s - 1, y + s - 1, fill="#222", outline="")
                    cv.create_text(x + s / 2, y + s / 2, text="✹", font=f, fill="#4fc3f7")
                p = (r + m, c + m)
                if not self.board.visible(p):
                    continue
                rad = s * 0.34
                cx, cy = x + s / 2, y + s / 2
                if p in mines and ch != "F":
                    d = rad * 0.7
                    cv.create_line(cx - d, cy - d, cx + d, cy + d, fill=MINE, width=max(2, s // 10))
                    cv.create_line(cx - d, cy + d, cx + d, cy - d, fill=MINE, width=max(2, s // 10))
                elif p in safes:
                    cv.create_oval(cx - rad, cy - rad, cx + rad, cy + rad, outline=SAFE, width=max(2, s // 10))
                if p in bad:
                    cv.create_rectangle(x + 3, y + 3, x + s - 3, y + s - 3, outline=BADFLAG,
                                        width=max(2, s // 10))
                if guess and p == guess[0]:
                    cv.create_oval(cx - rad, cy - rad, cx + rad, cy + rad, outline=GUESS,
                                   width=max(2, s // 10), dash=(3, 2))

    def _guess(self):
        """(cell, risk) to suggest: when nothing is safe, the least risky cell;
        in the Detonation challenge, when no mine is certain, the most likely
        mine."""
        res = self.result
        if not res or not self.board:
            return None
        vis = self.board.visible
        if self.hunt.get():
            if res.mines:
                return None
            cand = {p: r for p, r in res.risk.items() if p not in res.safes and vis(p)}
            if not cand:
                return None
            g = max(cand, key=cand.get)
            return g, cand[g]
        if any(vis(p) for p in res.safes):
            return None
        cand = {p: r for p, r in res.risk.items() if p not in res.mines and vis(p)}
        if not cand:
            return None
        g = min(cand, key=cand.get)
        return g, cand[g]

    # ----------------------------------------------------------- analysis
    def _reanalyse(self):
        if self.board:
            self._analyse_board(self.board, self.capture, quiet=True)

    def _analyse_board(self, rd, cap, quiet=False, result="compute"):
        self.board, self.capture = rd, cap
        try:
            if result == "compute":
                result = analyse_reading(rd, trust_flags=bool(self.trust_flags.get()))
            if result is None:
                raise Contradiction("inconsistent")
            self.result = result
        except Contradiction:
            self.result = None
            self.overlay.hide()
            path = save_debug(cap.image if cap else np.zeros((10, 10, 3), np.uint8))
            self.set_status(t("contradiction", path=path), error=True)
            self.summary.configure(text="")
            self._draw()
            return
        if not quiet:
            if rd.adventure:
                self.log(t("adventure"))
            else:
                self.log(t("board_read", cols=len(rd.board[0]), rows=len(rd.board)))
        self._show_result()

    def _show_result(self):
        self._draw()
        res = self.result
        if not res or not self.board:
            return
        vis = self.board.visible
        n_mines = sum(1 for p in res.mines if vis(p))
        n_safes = sum(1 for p in res.safes if vis(p))
        lines = [t("summary", m=n_mines, s=n_safes)]
        g = self._guess()
        if self.hunt.get() and not n_mines:
            if g:
                lines.append(t("no_mine", cell=cell_name(*g[0]), p=int(round(100 * g[1]))))
            else:
                lines.append(t("no_info"))
        elif not self.hunt.get() and not n_safes:
            if g:
                lines.append(t("no_safe", cell=cell_name(*g[0]), p=int(round(100 * g[1]))))
            else:
                lines.append(t("no_info"))
        if res.wrong_flags:
            lines.append(t("bad_flags", cells=", ".join(cell_name(*p) for p in sorted(res.wrong_flags))))
        if self.board.unsure:
            lines.append(t("unsure", n=len(self.board.unsure)))
        if getattr(self.board, "conflicts", None):
            lines.append(t("conflicts", n=len(self.board.conflicts)))
        self.summary.configure(text="\n".join(lines))
        self.set_status(lines[0])
        self._update_overlay()
        if (n_mines or n_safes) and not self._thanked:
            self._thanked = True
            self.log(t("thanks"))

    def _update_overlay(self):
        res, cap, rd = self.result, self.capture, self.board
        if not (self.show_overlay.get() and res and cap and rd):
            self.overlay.hide()
            return
        win = find_game_window()
        if not win:
            self.overlay.hide()
            return
        rect = win[1]
        # the window may have moved since the capture: shift the marks with it
        wx, wy = cap.window or cap.origin
        dx, dy = rect[0] - wx, rect[1] - wy
        lat = rd.lattice

        def pts(cells):
            out = []
            for (r, c) in cells:
                if not rd.visible((r, c)):
                    continue
                x, y = cap.to_screen(*lat.centre(r, c))
                out.append((x + dx, y + dy))
            return out

        flags = {(r, c) for r, row in enumerate(rd.board) for c, ch in enumerate(row) if ch == "F"}
        marks = {"mines": pts(res.mines - flags), "safes": pts(res.safes - flags),
                 "bad_flags": pts(res.wrong_flags)}
        labels = {}
        g = self._guess()
        if g:
            marks["guess"] = pts([g[0]])
            labels[marks["guess"][0]] = f"{int(round(100 * g[1]))} %"
        self._game_rect = rect
        self.overlay.show(rect, marks, lat.px / cap.scale, labels)

    def _on_overlay_toggle(self):
        self._save()
        self._update_overlay()

    # ----------------------------------------------------------- commands
    def on_analyse(self):
        if self.busy:
            return
        if not IS_WINDOWS:
            messagebox.showinfo(t("win_only_title"), t("win_only"))
            return
        if find_game_window() is None:
            messagebox.showwarning(t("game_missing_title"), t("game_missing"))
            return
        self._start_reading(activate=True)

    def _start_reading(self, activate):
        self.busy = True
        self._started = time.monotonic()
        # never read our own marks nor our own window when it overlaps the game
        self.overlay.hide()
        self._set_invisible(True)
        self.root.after(150, lambda: threading.Thread(target=self._worker, args=(activate,),
                                                      daemon=True).start())

    def _set_invisible(self, on):
        try:
            self.root.attributes("-alpha", 0.0 if on else 1.0)
        except tk.TclError:
            pass

    def _worker(self, activate):
        try:
            cap = capture_game(activate=activate)
            if cap is None:
                self.events.put(("error", t("game_missing")))
                return
            zoned = False
            if self.zone:
                zone, size = self.zone
                h, w = cap.image.shape[:2]
                if (round(w / cap.scale), round(h / cap.scale)) == size:
                    cap = cap.crop(zone)
                    zoned = True
                else:                         # the window was resized: the zone no longer fits
                    self.zone = None
                    self.events.put(("zone_reset", None))
            rd = read_any(cap.image, self.mode)
            if rd is None:
                self.events.put(("error", t("no_board_game", path=save_debug(cap.image))))
                return
            if rd.adventure and (rd.lattice.cols > 30 or rd.lattice.rows > 24):
                # an Adventure window shows about 12 x 9 cells: a much finer
                # grid is a misreading (e.g. a picture taken while scrolling)
                self.events.put(("error", t("no_board_game", path=save_debug(cap.image))))
                return
            # (a zone drawn by the player may hug the board: no clipping test)
            if not rd.adventure and not zoned and board_clipped(cap.image, rd.lattice):
                self.events.put(("error", t("clipped")))
                return
            try:
                res = analyse_reading(rd, trust_flags=bool(self.trust_flags.get()))
            except Contradiction:
                res = None
            self.events.put(("board", (rd, cap, res)))
        except Exception as e:
            self.events.put(("error", t("error", e=f"{e.__class__.__name__} {e}")))

    def _poll(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                self.busy = False
                self._set_invisible(False)
                if kind == "zone_reset":
                    self.log(t("zone_reset"))
                    self.zone_btn.configure(text=t("btn_zone"))
                    continue
                if kind == "board":
                    rd, cap, res = payload
                    self._analyse_board(rd, cap, quiet=self.live.get(), result=res)
                elif kind == "error":
                    self.log(payload)
                    self.set_status(payload, error=True)
                    self.result = None
                    self.summary.configure(text="")
                    self._draw()
                    self.overlay.hide()
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    # ------------------------------------------------------------ game zone
    def on_zone(self):
        """The player draws a rectangle around the board on the game window;
        only that part is read from then on. Esc or a click: automatic."""
        if not IS_WINDOWS:
            messagebox.showinfo(t("win_only_title"), t("win_only"))
            return
        win = find_game_window()
        if win is None:
            messagebox.showwarning(t("game_missing_title"), t("game_missing"))
            return
        hwnd, (l, tp, r, b) = win
        self.overlay.hide()
        bring_to_front(hwnd)
        sel = tk.Toplevel(self.root)
        sel.overrideredirect(True)
        sel.geometry(f"{r - l}x{b - tp}+{l}+{tp}")
        try:
            sel.attributes("-topmost", True)
            sel.attributes("-alpha", 0.35)
        except tk.TclError:
            pass
        cv = tk.Canvas(sel, bg="#202040", highlightthickness=0, cursor="crosshair")
        cv.pack(fill="both", expand=True)
        cv.create_text((r - l) // 2, 40, text=t("zone_help"), fill="white",
                       font=("Segoe UI", 16, "bold"))
        state = {"start": None, "rect": None}

        def down(ev):
            state["start"] = (ev.x, ev.y)
            if state["rect"]:
                cv.delete(state["rect"])
            state["rect"] = cv.create_rectangle(ev.x, ev.y, ev.x, ev.y, outline="#ffd400", width=3)

        def move(ev):
            if state["start"]:
                cv.coords(state["rect"], *state["start"], ev.x, ev.y)

        def finish(zone):
            sel.destroy()
            if zone:
                self.zone = (zone, (r - l, b - tp))
                self.log(t("zone_set"))
                self.zone_btn.configure(text=t("btn_zone_on"))
                self._start_reading(activate=True)
            else:
                self.zone = None
                self.log(t("zone_auto"))
                self.zone_btn.configure(text=t("btn_zone"))

        def up(ev):
            if not state["start"]:
                return
            x0, y0 = state["start"]
            x0, x1 = sorted((x0, ev.x))
            y0, y1 = sorted((y0, ev.y))
            finish((x0, y0, x1, y1) if x1 - x0 > 40 and y1 - y0 > 40 else None)

        cv.bind("<ButtonPress-1>", down)
        cv.bind("<B1-Motion>", move)
        cv.bind("<ButtonRelease-1>", up)
        sel.bind("<Escape>", lambda _e: finish(None))
        sel.focus_force()
        sel.grab_set()

    # ---------------------------------------------------- following a game
    def _on_live_toggle(self):
        if self.live.get():
            self.log(t("live_on"))
            if IS_WINDOWS and find_game_window() and not self.busy:
                self._start_reading(activate=True)
        else:
            self.log(t("live_off"))

    def _watch(self):
        """Live mode: re-read the board a moment after each click in the game;
        keep the overlay on the game window when it moves or hides."""
        if self.busy and time.monotonic() - getattr(self, "_started", time.monotonic()) > 20:
            self.busy = False                   # a reading that never ends must not block the app
            self._set_invisible(False)
            self.log(t("timeout"))
        try:
            if IS_WINDOWS:
                import ctypes
                user32 = ctypes.windll.user32
                win = find_game_window() if (self.overlay.visible or self.live.get()) else None
                if self.overlay.visible:
                    if not win:
                        self.overlay.hide()
                    elif win[1] != self._game_rect:
                        self._update_overlay()
                if self.live.get() and win:
                    down = bool(user32.GetAsyncKeyState(0x01) & 0x8000 or user32.GetAsyncKeyState(0x02) & 0x8000)
                    if self._mouse_down and not down and foreground_window() == win[0]:
                        if self._pending:
                            self.root.after_cancel(self._pending)
                        self._pending = self.root.after(450, self._live_read)
                    self._mouse_down = down
        except Exception:
            pass
        self.root.after(50, self._watch)

    def _live_read(self):
        self._pending = None
        if self.live.get() and not self.busy:
            self._start_reading(activate=False)

    # -------------------------------------------------------------- images
    def on_open(self):
        path = filedialog.askopenfilename(title=t("open_title"),
                                          filetypes=[(t("images"), "*.png *.jpg *.jpeg *.bmp *.webp"),
                                                     (t("all_files"), "*.*")])
        if path:
            img = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
            self._read_image(img)

    def on_paste(self):
        try:
            from PIL import ImageGrab
            im = ImageGrab.grabclipboard()
        except Exception as e:
            im = None
            self.log(t("clipboard_err", e=e))
        if isinstance(im, list) and im:
            img = cv2.imdecode(np.fromfile(im[0], np.uint8), cv2.IMREAD_COLOR)
        elif im is not None and not isinstance(im, list):
            img = cv2.cvtColor(np.asarray(im.convert("RGB")), cv2.COLOR_RGB2BGR)
        else:
            messagebox.showinfo(t("paste_title"), t("paste_none"))
            return
        self._read_image(img)

    def _read_image(self, img):
        if img is None:
            self.set_status(t("img_bad"), error=True)
            return
        rd = read_any(img, self.mode)
        if rd is None:
            self.set_status(t("img_nogrid"), error=True)
            return
        if self.live.get():
            self.live.set(False)
        self._analyse_board(rd, None)

    def on_kofi(self):
        webbrowser.open(KOFI_URL)

    # -------------------------------------------------------------- utils
    def log(self, msg):
        self.logbox.configure(state="normal")
        self.logbox.insert("end", time.strftime("%H:%M:%S  ") + msg + "\n")
        self.logbox.see("end")
        self.logbox.configure(state="disabled")

    def set_status(self, msg, error=False):
        self.status.configure(text=msg, foreground="#c0392b" if error else ACCENT)


def main():
    enable_dpi_awareness()
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", root.winfo_fpixels("1i") / 72.0)
    except tk.TclError:
        pass
    import sys
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    icon = os.path.join(base, "assets", "mines.ico")
    if IS_WINDOWS and os.path.exists(icon):
        try:
            root.iconbitmap(icon)
        except tk.TclError:
            pass
    App(root)
    root.mainloop()
