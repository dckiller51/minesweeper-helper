"""Finding and capturing the Microsoft Minesweeper window (Windows).

Nothing here clicks in the game: Minesweeper Helper only reads the board and
shows the answer."""

from __future__ import annotations

import platform
import time
from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np

WINDOW_TITLE = "Microsoft Minesweeper"
IS_WINDOWS = platform.system() == "Windows"


@dataclass
class Capture:
    image: np.ndarray            # BGR
    origin: Tuple[int, int]      # screen position of the image's top-left pixel
    scale: float = 1.0           # image pixels per screen unit
    window: Optional[Tuple[int, int]] = None   # screen position of the game window

    def crop(self, zone: Tuple[int, int, int, int]) -> "Capture":
        """Part of a window capture: zone = (left, top, right, bottom) in
        screen units from the window's top-left corner."""
        l, t, r, b = zone
        H, W = self.image.shape[:2]
        x0, y0 = max(0, int(l * self.scale)), max(0, int(t * self.scale))
        x1, y1 = min(W, int(r * self.scale)), min(H, int(b * self.scale))
        win = self.window or self.origin
        return Capture(self.image[y0:y1, x0:x1].copy(),
                       (self.origin[0] + int(x0 / self.scale), self.origin[1] + int(y0 / self.scale)),
                       self.scale, win)

    def to_screen(self, x: float, y: float) -> Tuple[int, int]:
        return int(round(self.origin[0] + x / self.scale)), int(round(self.origin[1] + y / self.scale))


def enable_dpi_awareness():
    """Screenshots and the overlay must use the same (physical) pixels."""
    if IS_WINDOWS:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def find_game_window():
    """(hwnd, (left, top, right, bottom)) of Microsoft Minesweeper, or None."""
    if not IS_WINDOWS:
        return None
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _):
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value.strip() == WINDOW_TITLE:
                rect = wintypes.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                if rect.right - rect.left > 200 and rect.bottom - rect.top > 200:
                    found.append((hwnd, (rect.left, rect.top, rect.right, rect.bottom)))
        return True

    user32.EnumWindows(callback, 0)
    if not found:
        return None
    return max(found, key=lambda f: (f[1][2] - f[1][0]) * (f[1][3] - f[1][1]))


def foreground_window():
    if not IS_WINDOWS:
        return None
    import ctypes
    return ctypes.windll.user32.GetForegroundWindow()


def bring_to_front(hwnd):
    """Put the game in front of every other window (Windows refuses
    SetForegroundWindow to a background process unless its input queue is
    attached to the foreground one)."""
    import ctypes
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)            # SW_RESTORE
    fg = user32.GetForegroundWindow()
    fg_thread = user32.GetWindowThreadProcessId(fg, None)
    me = kernel32.GetCurrentThreadId()
    attached = bool(fg_thread and fg_thread != me and user32.AttachThreadInput(fg_thread, me, True))
    try:
        user32.keybd_event(0x12, 0, 0, 0)    # a tap on Alt also unlocks focus changes
        user32.keybd_event(0x12, 0, 2, 0)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        flags = 0x0001 | 0x0002 | 0x0040      # SWP_NOSIZE | SWP_NOMOVE | SWP_SHOWWINDOW
        user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, flags)   # HWND_TOPMOST
        user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, flags)   # HWND_NOTOPMOST
    finally:
        if attached:
            user32.AttachThreadInput(fg_thread, me, False)


def capture_screen(region=None) -> Capture:
    import mss
    factory = getattr(mss, "MSS", None) or mss.mss
    with factory() as sct:
        if region is None:
            mon = sct.monitors[0]
        else:
            l, t, r, b = region
            mon = {"left": l, "top": t, "width": r - l, "height": b - t}
        shot = np.asarray(sct.grab(mon))[:, :, :3].copy()
    return Capture(shot, (mon["left"], mon["top"]), shot.shape[1] / mon["width"])


def capture_game(activate: bool = True, settle: float = 0.6, tries: int = 6) -> Optional[Capture]:
    """Capture the Minesweeper window, None if it is not open. Waits until
    the picture is still (no animation, no scrolling of the Adventure view):
    two captures in a row must match."""
    win = find_game_window()
    if win is None:
        return None
    hwnd, rect = win
    if activate:
        bring_to_front(hwnd)
        time.sleep(settle)
        win = find_game_window() or win
        rect = win[1]
    cap = capture_screen(rect)
    for _ in range(tries):
        time.sleep(0.15)
        nxt = capture_screen(rect)
        if nxt.image.shape == cap.image.shape and \
                np.abs(nxt.image.astype(np.int16) - cap.image.astype(np.int16)).mean() < 1.5:
            nxt.window = nxt.origin
            return nxt
        cap = nxt
    cap.window = cap.origin
    return cap
