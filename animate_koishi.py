"""
Standalone Physics Settings animation driver for Koishi-Live2D.cmo3.
Pure Python standard library (zero external packages needed).

Usage:
  1. Open Koishi-Live2D.cmo3 in Live2D Cubism Editor.
  2. Open Modeling -> Open Physics/Scene Blending Settings.
  3. Make sure [Pattern A] is STOPPED, frame Koishi in the white preview pane,
     and position your screen recorder (OBS / ShareX / ScreenToGif) over the preview.
  4. Run one of:
       python animate_koishi.py expr    # Facial expressions + blink + blush + gaze
       python animate_koishi.py body    # Smooth 60Hz Body X/Z/Y + skirt/hair physics
"""

import sys
import time
import math
import ctypes
import ctypes.wintypes as wt

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32
user32.SetProcessDPIAware()

WM_ACTIVATE = 0x0006
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
MK_LBUTTON = 0x0001

PARAMS = {
    'AngleX':     (0,  -30.0, 0.0, 30.0),
    'AngleY':     (1,  -30.0, 0.0, 30.0),
    'AngleZ':     (2,  -30.0, 0.0, 30.0),
    'EyeLOpen':   (3,    0.0, 1.0,  1.0),
    'EyeLSmile':  (4,    0.0, 0.0,  1.0),
    'EyeROpen':   (5,    0.0, 1.0,  1.0),
    'EyeRSmile':  (6,    0.0, 0.0,  1.0),
    'EyeballX':   (7,   -1.0, 0.0,  1.0),
    'EyeballY':   (8,   -1.0, 0.0,  1.0),
    'BrowLY':     (9,   -1.0, 0.0,  1.0),
    'BrowRY':     (10,  -1.0, 0.0,  1.0),
    'BrowLX':     (11,  -1.0, 0.0,  1.0),
    'BrowRX':     (12,  -1.0, 0.0,  1.0),
    'BrowLAngle': (13,  -1.0, 0.0,  1.0),
    'BrowRAngle': (14,  -1.0, 0.0,  1.0),
    'BrowLForm':  (15,  -1.0, 0.0,  1.0),
    'BrowRForm':  (16,  -1.0, 0.0,  1.0),
    'MouthForm':  (17,  -1.0, 0.0,  1.0),
    'MouthOpen':  (18,   0.0, 0.0,  1.0),
    'Cheek':      (19,   0.0, 0.0,  1.0),
    'BodyX':      (20, -10.0, 0.0, 10.0),
    'BodyY':      (21, -10.0, 0.0, 10.0),
    'BodyZ':      (22, -10.0, 0.0, 10.0),
    'Breath':     (23,   0.0, 0.0,  1.0),
}


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
        ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
        ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG),
        ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD),
    ]


def find_physics_hwnd():
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _lp):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value == 'Physics Settings':
                found.append(hwnd)
        return True

    user32.EnumWindows(cb, 0)
    if not found:
        raise RuntimeError("Could not find an open 'Physics Settings' window.")
    return found[0]


def grab_window_bgra(hwnd):
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    hdc_win = user32.GetWindowDC(hwnd)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_win)
    hbmp = gdi32.CreateCompatibleBitmap(hdc_win, w, h)
    old = gdi32.SelectObject(hdc_mem, hbmp)
    user32.PrintWindow(hwnd, hdc_mem, 2)
    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth = w
    bmi.biHeight = -h
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    bmi.biCompression = 0
    buf = (ctypes.c_ubyte * (w * h * 4))()
    gdi32.GetDIBits(hdc_mem, hbmp, 0, h, buf, ctypes.byref(bmi), 0)
    gdi32.SelectObject(hdc_mem, old)
    gdi32.DeleteObject(hbmp)
    gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(hwnd, hdc_win)
    return r, w, h, bytes(buf)


def calibrate_sliders(hwnd):
    """Auto-detect slider track bounds and row Y coordinates from the live Physics Settings UI."""
    r, w, h, raw = grab_window_bgra(hwnd)
    stride = w * 4
    y_lim = min(h - 20, 740)
    x_start = int(w * 0.25)
    x_end = int(w * 0.85)

    def find_runs_in_row(y, x0, x1):
        base = y * stride
        xs = []
        for x in range(x0, x1):
            idx = base + x * 4
            # Slider thumbs are vivid rose-red (~#F84668: R>190, R-B>90), rejecting ClearType text fringes
            if raw[idx + 2] > 190 and raw[idx + 1] < 110 and (raw[idx + 2] - raw[idx]) > 90:
                xs.append(x)
        if not xs:
            return []
        out = []
        s = p = xs[0]
        for x in xs[1:]:
            if x - p <= 2:
                p = x
            else:
                if 2 <= p - s <= 12:
                    out.append(0.5 * (s + p))
                s = p = x
        if 2 <= p - s <= 12:
            out.append(0.5 * (s + p))
        return out

    runs = []
    for y in range(100, y_lim):
        for xm in find_runs_in_row(y, x_start, x_end):
            runs.append((y, xm))

    best_overall = []
    for xw in range(x_start, int(w * 0.72), 30):
        sub = [item for item in runs if xw <= item[1] <= xw + 340]
        groups = []
        for y, xm in sub:
            if not groups or y - groups[-1][-1][0] > 4:
                groups.append([(y, xm)])
            else:
                groups[-1].append((y, xm))
        sliders = [(sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g)) for g in groups]
        best, cur = [], []
        for item in sliders:
            if not cur or 13.0 <= item[0] - cur[-1][0] <= 19.0:
                cur.append(item)
            else:
                if len(cur) > len(best):
                    best = cur
                cur = [item]
        if len(cur) > len(best):
            best = cur
        if len(best) > len(best_overall):
            best_overall = best

    if len(best_overall) < 23:
        raise RuntimeError(
            f"Found only {len(best_overall)} sliders. Make sure all Parameter sliders in Physics Settings are visible."
        )

    y0 = best_overall[0][0]
    dy = (best_overall[-1][0] - y0) / (len(best_overall) - 1)
    xs_sorted = sorted(p[1] for p in best_overall)
    approx_mid = xs_sorted[len(xs_sorted) // 2]

    # Reset all sliders to known defaults first (button sits ~1.72 * dy above Row 0)
    click_win(hwnd, r, approx_mid, y0 - 1.72 * dy)
    time.sleep(0.25)

    # Re-scan tightly centered around detected slider tracks (covers full -100%..+100% span safely)
    r, w, h, raw = grab_window_bgra(hwnd)
    stride = w * 4
    tx_lo = max(x_start, int(approx_mid - 160))
    tx_hi = min(x_end, int(approx_mid + 160))

    def thumb_at(row_idx):
        cy = int(round(y0 + row_idx * dy))
        centers = []
        for y in range(cy - 4, cy + 5):
            centers.extend(find_runs_in_row(y, tx_lo, tx_hi))
        if not centers:
            return None
        centers.sort()
        return centers[len(centers) // 2]

    def median_valid(rows):
        vals = sorted(v for v in (thumb_at(idx) for idx in rows) if v is not None)
        if not vals:
            raise RuntimeError(f"Could not locate slider thumbs for rows {rows}.")
        return vals[len(vals) // 2]

    # Use non-blinking rows for calibration (EyeL/EyeR Open auto-blinks by default in Physics Settings)
    x_mid = median_valid((0, 1, 2))
    x_min = median_valid((4, 6, 17, 18, 19))
    x_max = 2.0 * x_mid - x_min
    if x_max - x_min < 80:
        raise RuntimeError(
            f"Slider reset did not take effect (x_min={x_min:.1f}, x_mid={x_mid:.1f}, x_max={x_max:.1f}). "
            "Ensure the Physics Settings window is visible and not scrolled, then retry."
        )
    return r, x_min, x_mid, x_max, y0, dy


def screen_to_lparam(hwnd, sx, sy):
    pt = wt.POINT(int(round(sx)), int(round(sy)))
    user32.ScreenToClient(hwnd, ctypes.byref(pt))
    return ((pt.y & 0xFFFF) << 16) | (pt.x & 0xFFFF)


def attach_activate(hwnd):
    tid_cur = kernel32.GetCurrentThreadId()
    tid_win = user32.GetWindowThreadProcessId(hwnd, None)
    user32.AttachThreadInput(tid_cur, tid_win, True)
    user32.SetForegroundWindow(hwnd)
    user32.SetActiveWindow(hwnd)
    user32.SetFocus(hwnd)
    user32.SendMessageW(hwnd, WM_ACTIVATE, 1, 0)
    return tid_cur, tid_win


def click_win(hwnd, rect, wx, wy):
    sx, sy = int(round(rect.left + wx)), int(round(rect.top + wy))
    tid_cur, tid_win = attach_activate(hwnd)
    try:
        lp = screen_to_lparam(hwnd, sx, sy)
        user32.SetCursorPos(sx, sy)
        user32.PostMessageW(hwnd, WM_MOUSEMOVE, 0, lp)
        time.sleep(0.02)
        user32.PostMessageW(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lp)
        time.sleep(0.03)
        user32.PostMessageW(hwnd, WM_LBUTTONUP, 0, lp)
    finally:
        user32.AttachThreadInput(tid_cur, tid_win, False)


def ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


class LiveAnimator:
    def __init__(self, hwnd, rect, x_min, x_mid, x_max, y0, dy):
        self.hwnd = hwnd
        self.rect = rect
        self.x_min = x_min
        self.x_mid = x_mid
        self.x_max = x_max
        self.y0 = y0
        self.dy = dy
        self.vals = {k: v[2] for k, v in PARAMS.items()}

    def val_to_x(self, name, val):
        _, vmin, _, vmax = PARAMS[name]
        t = max(0.0, min(1.0, (val - vmin) / (vmax - vmin)))
        return self.x_min + t * (self.x_max - self.x_min)

    def row_y(self, name):
        return self.y0 + PARAMS[name][0] * self.dy

    def reset_all(self):
        click_win(self.hwnd, self.rect, self.x_mid, self.y0 - 1.72 * self.dy)
        self.vals = {k: v[2] for k, v in PARAMS.items()}
        time.sleep(0.25)

    def _click_px_attached(self, sx, sy, hold_s=0.005):
        lp = screen_to_lparam(self.hwnd, sx, sy)
        user32.SetCursorPos(sx, sy)
        user32.PostMessageW(self.hwnd, WM_MOUSEMOVE, 0, lp)
        user32.PostMessageW(self.hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lp)
        time.sleep(hold_s)
        user32.PostMessageW(self.hwnd, WM_LBUTTONUP, 0, lp)

    def set_val(self, name, target_val, duration_s=0.0):
        """Jump or smoothly sweep one slider cleanly via direct track clicks."""
        if duration_s > 0.02:
            self.sweep(name, [(target_val, duration_s)])
            return
        sx2 = int(round(self.rect.left + self.val_to_x(name, target_val)))
        sy = int(round(self.rect.top + self.row_y(name)))
        tid_cur, tid_win = attach_activate(self.hwnd)
        try:
            time.sleep(0.006)
            self._click_px_attached(sx2, sy, hold_s=0.012)
            time.sleep(0.008)
        finally:
            user32.AttachThreadInput(tid_cur, tid_win, False)
        self.vals[name] = target_val

    def set_pair_smooth(self, name_a, name_b, v_start, v_end, duration_s, hz=30):
        """Smoothly animate two paired parameters (like EyeL + EyeR or BrowL + BrowR) in tight sync."""
        steps = max(2, int(round(duration_s * hz)))
        dt = duration_s / steps
        sya = int(round(self.rect.top + self.row_y(name_a)))
        syb = int(round(self.rect.top + self.row_y(name_b)))
        tid_cur, tid_win = attach_activate(self.hwnd)
        try:
            last_nx = None
            for s in range(1, steps + 1):
                t0 = time.perf_counter()
                val = v_start + (v_end - v_start) * ease_in_out(s / steps)
                nx_a = int(round(self.rect.left + self.val_to_x(name_a, val)))
                nx_b = int(round(self.rect.left + self.val_to_x(name_b, val)))
                if nx_a != last_nx or s == steps:
                    self._click_px_attached(nx_a, sya, hold_s=0.004)
                    self._click_px_attached(nx_b, syb, hold_s=0.004)
                    last_nx = nx_a
                rem = dt - (time.perf_counter() - t0)
                if rem > 0:
                    time.sleep(rem)
        finally:
            user32.AttachThreadInput(tid_cur, tid_win, False)
        self.vals[name_a] = v_end
        self.vals[name_b] = v_end

    def sweep(self, name, segments, hz=50):
        """Stream 50Hz eased track-click updates across one parameter slider cleanly."""
        sy = int(round(self.rect.top + self.row_y(name)))
        tid_cur, tid_win = attach_activate(self.hwnd)
        try:
            v_cur = self.vals[name]
            last_nx = int(round(self.rect.left + self.val_to_x(name, v_cur)))
            for v_tgt, dur_s in segments:
                steps = max(2, int(round(dur_s * hz)))
                dt = dur_s / steps
                for s in range(1, steps + 1):
                    t0 = time.perf_counter()
                    val = v_cur + (v_tgt - v_cur) * ease_in_out(s / steps)
                    nx = int(round(self.rect.left + self.val_to_x(name, val)))
                    if nx != last_nx or s == steps:
                        self._click_px_attached(nx, sy, hold_s=0.005)
                        last_nx = nx
                    rem = dt - (time.perf_counter() - t0)
                    if rem > 0:
                        time.sleep(rem)
                v_cur = v_tgt
            time.sleep(0.012)
            self.vals[name] = v_cur
        finally:
            user32.AttachThreadInput(tid_cur, tid_win, False)


def play_expressions(anim):
    anim.reset_all()
    time.sleep(0.5)

    # 1. Smooth synced 2-eye blink
    anim.set_pair_smooth('EyeLOpen', 'EyeROpen', 1.0, 0.0, 0.16)
    time.sleep(0.06)
    anim.set_pair_smooth('EyeLOpen', 'EyeROpen', 0.0, 1.0, 0.18)
    time.sleep(0.4)

    # 2. Happy smile + cheek blush + joyful brows + talking mouth + playful head tilt
    anim.set_pair_smooth('EyeLSmile', 'EyeRSmile', 0.0, 1.0, 0.18)
    anim.set_pair_smooth('BrowLY', 'BrowRY', 0.0, 0.45, 0.18)
    anim.set_pair_smooth('BrowLForm', 'BrowRForm', 0.0, 0.80, 0.18)
    anim.set_val('MouthForm', 1.0)
    anim.sweep('Cheek', [(1.0, 0.45)])
    anim.sweep('MouthOpen', [(0.90, 0.25), (0.35, 0.22), (0.85, 0.25)])
    anim.sweep('AngleZ', [(12.0, 0.55), (-10.0, 0.85), (0.0, 0.55)])

    # 3. Closed cheerful ^ ^ smile & cute wink
    anim.set_pair_smooth('EyeLOpen', 'EyeROpen', 1.0, 0.0, 0.20)
    time.sleep(0.55)
    anim.set_val('EyeROpen', 1.0)  # Wink (left eye open, right eye closed smile) -> wait a beat!
    anim.sweep('EyeLOpen', [(0.0, 0.05), (0.0, 0.45), (1.0, 0.22)])
    time.sleep(0.25)

    # 4. Curious / surprised "o" + raised brows + eye gaze sweep
    anim.set_pair_smooth('EyeLSmile', 'EyeRSmile', 1.0, 0.0, 0.15)
    anim.sweep('Cheek', [(0.0, 0.30)])
    anim.set_val('MouthForm', -0.85)
    anim.set_pair_smooth('BrowLY', 'BrowRY', 0.45, 0.80, 0.18)
    anim.sweep('MouthOpen', [(0.55, 0.25)])
    anim.sweep('EyeballX', [(-0.85, 0.45), (0.85, 0.70), (0.0, 0.45)])

    # 5. Clean return to neutral
    anim.sweep('MouthOpen', [(0.0, 0.25)])
    anim.reset_all()
    time.sleep(0.6)


def play_body_sway(anim):
    anim.reset_all()
    time.sleep(0.45)

    # Smooth 60Hz Body X lean left -> right -> left -> center with live skirt/hair physics
    anim.sweep('BodyX', [
        (-10.0, 0.90), (-10.0, 0.25),
        (10.0, 1.35), (10.0, 0.25),
        (-7.5, 1.05), (0.0, 0.70),
    ])
    time.sleep(0.35)

    # Smooth 60Hz Body Z tilt
    anim.sweep('BodyZ', [
        (-10.0, 0.80), (10.0, 1.25), (0.0, 0.75),
    ])
    time.sleep(0.25)

    # Smooth 60Hz Body Y crouch/flare + lift
    anim.sweep('BodyY', [
        (-10.0, 0.75), (10.0, 1.15), (0.0, 0.70),
    ])
    time.sleep(0.8)  # let spring physics settle cleanly for loop end


def main():
    mode = sys.argv[1].lower() if len(sys.argv) > 1 else 'all'
    if mode not in ('expr', 'body', 'all'):
        print('Usage: python animate_koishi.py [expr|body|all]')
        sys.exit(1)

    hwnd = find_physics_hwnd()
    r, x_min, x_mid, x_max, y0, dy = calibrate_sliders(hwnd)
    print(f'Calibrated Physics Settings sliders: x=[{x_min:.1f} .. {x_mid:.1f} .. {x_max:.1f}], y0={y0:.1f}, dy={dy:.2f}')
    anim = LiveAnimator(hwnd, r, x_min, x_mid, x_max, y0, dy)

    for sec in (3, 2, 1):
        print(f'Starting in {sec}...', flush=True)
        time.sleep(1.0)
    print('GO!', flush=True)

    if mode in ('expr', 'all'):
        print('Playing expressions sequence...')
        play_expressions(anim)
    if mode == 'all':
        time.sleep(1.0)
    if mode in ('body', 'all'):
        print('Playing body sway sequence...')
        play_body_sway(anim)

    print('Done!')


if __name__ == '__main__':
    main()
