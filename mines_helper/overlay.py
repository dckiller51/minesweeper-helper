"""A transparent, click-through window drawn over the game: red crosses on
certain mines, green rings on safe cells. On Windows the overlay is excluded
from screen captures, so the next reading of the board does not see it."""

from __future__ import annotations

import tkinter as tk
from typing import Dict, Iterable, Optional, Tuple

from .game import IS_WINDOWS

KEY = "#ff00fe"          # drawn in this colour = transparent
MINE = "#e53935"
SAFE = "#1fa64a"
GUESS = "#ff9800"
BADFLAG = "#8e24aa"


class Overlay:
    def __init__(self, root: tk.Misc):
        self.top = tk.Toplevel(root)
        self.top.withdraw()
        self.top.overrideredirect(True)
        self.top.configure(bg=KEY)
        try:
            self.top.attributes("-topmost", True)
            self.top.attributes("-transparentcolor", KEY)
        except tk.TclError:
            self.top.attributes("-alpha", 0.6)          # non-Windows fallback
        self.canvas = tk.Canvas(self.top, bg=KEY, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self._styled = False
        self.visible = False

    def _style(self):
        """Click-through, no taskbar button, never activated, not captured."""
        if self._styled or not IS_WINDOWS:
            return
        import ctypes
        user32 = ctypes.windll.user32
        self.top.update_idletasks()
        hwnd = user32.GetParent(self.top.winfo_id()) or self.top.winfo_id()
        GWL_EXSTYLE = -20
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        style |= 0x00080000 | 0x00000020 | 0x00000080 | 0x08000000
        # WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        try:
            user32.SetWindowDisplayAffinity(hwnd, 0x11)   # WDA_EXCLUDEFROMCAPTURE
        except Exception:
            pass
        self._styled = True

    def show(self, rect: Tuple[int, int, int, int], marks: Dict[str, Iterable],
             cell: float, labels: Optional[Dict[Tuple[float, float], str]] = None):
        """rect: screen rectangle of the game window; marks: kind -> screen
        points (x, y) of cell centres; cell: cell size in screen pixels."""
        l, t, r, b = rect
        self.top.geometry(f"{r - l}x{b - t}+{l}+{t}")
        cv = self.canvas
        cv.delete("all")
        rad = max(5.0, cell * 0.34)
        w = max(2, int(cell * 0.09))
        for (x, y) in marks.get("mines", ()):
            x, y = x - l, y - t
            d = rad * 0.62
            cv.create_line(x - d, y - d, x + d, y + d, fill=MINE, width=w + 1, capstyle="round")
            cv.create_line(x - d, y + d, x + d, y - d, fill=MINE, width=w + 1, capstyle="round")
        for (x, y) in marks.get("safes", ()):
            x, y = x - l, y - t
            cv.create_oval(x - rad, y - rad, x + rad, y + rad, outline=SAFE, width=w + 1)
        for (x, y) in marks.get("bad_flags", ()):
            x, y = x - l, y - t
            cv.create_rectangle(x - rad, y - rad, x + rad, y + rad, outline=BADFLAG, width=w + 1)
        for (x, y) in marks.get("guess", ()):
            x, y = x - l, y - t
            cv.create_oval(x - rad, y - rad, x + rad, y + rad, outline=GUESS, width=w + 1, dash=(4, 3))
        for (x, y), text in (labels or {}).items():
            cv.create_text(x - l, y - t - rad - 9, text=text, fill=GUESS,
                           font=("Segoe UI", max(8, int(cell * 0.28)), "bold"))
        self.top.deiconify()
        self.top.lift()
        self._style()
        self.visible = True

    def hide(self):
        if self.visible:
            self.top.withdraw()
            self.visible = False

    def destroy(self):
        try:
            self.top.destroy()
        except tk.TclError:
            pass
