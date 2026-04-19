# -*- coding: utf-8 -*-
"""
controller.py — Toàn bộ logic điều khiển hệ thống
====================================================
  move_mouse()   — Di chuyển chuột mượt (EMA)
  left_click()   — Click trái (có cooldown)
  scroll()       — Cuộn trang (có cooldown)
  set_volume()   — Đặt âm lượng theo khoảng cách pinch
  toggle_mute()  — Bật/tắt mute
  get_volume()   — Lấy âm lượng hiện tại (%)
"""

import time
import numpy as np
import pyautogui
from pycaw.pycaw import AudioUtilities

pyautogui.FAILSAFE = False
pyautogui.PAUSE    = 0.0

# ── Màn hình ──────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = pyautogui.size()

# ── Cấu hình ──────────────────────────────────────────────────────
MOUSE_ALPHA     = 0.25    # EMA chuột (nhỏ hơn = mượt hơn)
VOL_ALPHA       = 0.20    # EMA khoảng cách volume
VOL_DIST_MIN    = 20      # px → 0%
VOL_DIST_MAX    = 200     # px → 100%
CLICK_THRESH    = 35      # px — khoảng cách thumb-index để click
SCROLL_AMT      = 20      # Đơn vị cuộn mỗi lần
SCROLL_CD       = 0.08    # Cooldown scroll (giây)
CLICK_CD        = 0.40    # Cooldown click (giây)
MUTE_CD         = 1.0     # Cooldown mute (giây)

# Vùng điều khiển chuột (camera margin)
CAM_W, CAM_H = 640, 480
MX = int(CAM_W * 0.12)
MY = int(CAM_H * 0.12)

# ── Trạng thái nội bộ ─────────────────────────────────────────────
_sm_x        = None    # Smooth tọa độ X chuột
_sm_y        = None    # Smooth tọa độ Y chuột
_sm_vol_dist = None    # Smooth khoảng cách volume
_t_click     = 0.0
_t_rclick    = 0.0
_t_scroll    = 0.0
_t_mute      = 0.0

# ── Pycaw (âm lượng Windows) ──────────────────────────────────────
_vol_intf = AudioUtilities.GetSpeakers().EndpointVolume
_vrange   = _vol_intf.GetVolumeRange()   # (min_dB, max_dB, step_dB)


def _ema(prev, curr, a):
    return curr if prev is None else prev + a * (curr - prev)


# ══════════════════════════════════════════════════════════════════
# Hàm điều khiển
# ══════════════════════════════════════════════════════════════════

def move_mouse(ix: int, iy: int):
    """Di chuyển chuột theo tọa độ ngón trỏ (pixel trên frame camera)."""
    global _sm_x, _sm_y
    tx = int(np.interp(ix, [MX, CAM_W - MX], [0, SCREEN_W]))
    ty = int(np.interp(iy, [MY, CAM_H - MY], [0, SCREEN_H]))
    _sm_x = int(_ema(_sm_x, tx, MOUSE_ALPHA))
    _sm_y = int(_ema(_sm_y, ty, MOUSE_ALPHA))
    pyautogui.moveTo(_sm_x, _sm_y)


def reset_mouse():
    """Reset khi mất tay — tránh chuột bị 'nhớ' vị trí cũ."""
    global _sm_x, _sm_y
    _sm_x = _sm_y = None


def left_click() -> bool:
    """Click trái (cooldown 0.4s). Trả về True nếu click thực sự xảy ra."""
    global _t_click
    now = time.time()
    if now - _t_click > CLICK_CD:
        _t_click = now
        pyautogui.click()
        return True
    return False

def right_click() -> bool:
    """Click phải (cooldown 0.4s). Trả về True nếu click thực sự xảy ra."""
    global _t_rclick
    now = time.time()
    if now - _t_rclick > CLICK_CD:
        _t_rclick = now
        pyautogui.rightClick()
        return True
    return False


def scroll(direction: int):
    """
    Cuộn trang (cooldown 0.08s).
      direction =  1 → lên
      direction = -1 → xuống
    """
    global _t_scroll
    now = time.time()
    if now - _t_scroll > SCROLL_CD:
        _t_scroll = now
        pyautogui.scroll(direction * SCROLL_AMT)


def set_volume_by_dist(dist: float) -> float:
    """
    Đặt âm lượng hệ thống theo khoảng cách pinch (px).
    Trả về phần trăm âm lượng hiện tại.
    """
    global _sm_vol_dist
    _sm_vol_dist = _ema(_sm_vol_dist, dist, VOL_ALPHA)
    pct = float(np.interp(_sm_vol_dist, [VOL_DIST_MIN, VOL_DIST_MAX], [0.0, 100.0]))
    pct = max(0.0, min(100.0, pct))
    db  = float(np.interp(pct, [0, 100], [_vrange[0], _vrange[1]]))
    _vol_intf.SetMasterVolumeLevel(db, None)
    return pct


def reset_volume_dist():
    """Reset smooth volume khi không còn gesture volume."""
    global _sm_vol_dist
    _sm_vol_dist = None


def toggle_mute() -> bool:
    """Bật/tắt mute (cooldown 1s). Trả về True nếu đang mute sau toggle."""
    global _t_mute
    now = time.time()
    if now - _t_mute > MUTE_CD:
        _t_mute = now
        muted = not _vol_intf.GetMute()
        _vol_intf.SetMute(int(muted), None)
        return muted
    return _vol_intf.GetMute()


def get_volume() -> float:
    """Lấy âm lượng hiện tại của hệ thống (%)."""
    db = _vol_intf.GetMasterVolumeLevel()
    return float(np.interp(db, [_vrange[0], _vrange[1]], [0.0, 100.0]))


def is_muted() -> bool:
    return bool(_vol_intf.GetMute())


def smooth_vol_dist() -> float | None:
    """Trả về khoảng cách pinch đã smooth (dùng để vẽ overlay)."""
    return _sm_vol_dist
