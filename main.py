
"""
main.py — Camera loop + Gesture detection + UI overlay
=======================================================
Gesture:
  ☝️  1 ngón trỏ                   → Di chuyển chuột
  🤏  Cái + Trỏ                   → Tăng/giảm âm lượng
  ✌️  2 ngón (trỏ+giữa)           → Scroll lên
  🤟  3 ngón (trỏ+giữa+áp út)     → Scroll xuống
  🖐️  4 ngón giữ 5 frame (không cái) → Click chuột phải
  ✋  5 ngón giữ 5 frame           → Click chuột trái
  ✊  Nắm tay giữ 10 frame         → Mute / Unmute

Nhấn Q để thoát.
"""

import cv2, math, time, os, shutil, tempfile, urllib.request
from pathlib import Path
import numpy as np
import mediapipe as mp
import controller as ctrl

# ══════════════════════════════════════════════════════════════════
# MediaPipe HandLandmarker
# ══════════════════════════════════════════════════════════════════
MODEL_URL  = ("https://storage.googleapis.com/mediapipe-models/"
              "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task")
PROJECT_MODEL_FILE = Path(__file__).resolve().with_name("hand_landmarker.task")
CACHE_DIR = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "HandControlCache"
MODEL_FILE = CACHE_DIR / "hand_landmarker.task"

def ensure_model_file() -> str:
    # MediaPipe on Windows can fail on Unicode paths, so keep the model in an ASCII-safe cache dir.
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    if PROJECT_MODEL_FILE.exists():
        src_size = PROJECT_MODEL_FILE.stat().st_size
        if (not MODEL_FILE.exists()) or MODEL_FILE.stat().st_size != src_size:
            print("[INFO] Dong bo model vao thu muc cache...")
            shutil.copyfile(PROJECT_MODEL_FILE, MODEL_FILE)
    elif not MODEL_FILE.exists():
        print("[INFO] Dang tai model (~25MB)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_FILE)

    return str(MODEL_FILE)

MODEL_FILE = ensure_model_file()

_mp      = mp.tasks
detector = _mp.vision.HandLandmarker.create_from_options(
    _mp.vision.HandLandmarkerOptions(
        base_options=_mp.BaseOptions(model_asset_path=MODEL_FILE),
        running_mode=_mp.vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.65,
        min_hand_presence_confidence=0.55,
        min_tracking_confidence=0.55,
    )
)

# Đường nối skeleton
CONNS = [(0,1),(1,2),(2,3),(3,4),(5,6),(6,7),(7,8),(9,10),(10,11),(11,12),
         (13,14),(14,15),(15,16),(17,18),(18,19),(19,20),
         (0,5),(5,9),(9,13),(13,17),(0,17)]

# ══════════════════════════════════════════════════════════════════
# Camera
# ══════════════════════════════════════════════════════════════════
CAM_W, CAM_H  = 640, 480
FIST_FRAMES   = 10   # Frame nắm tay để mute
CLICK_FRAMES  = 5    # Frame giữ để click (trái/phải)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAM_W)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
cap.set(cv2.CAP_PROP_FPS, 30)

# ══════════════════════════════════════════════════════════════════
# Trạng thái gesture
# ══════════════════════════════════════════════════════════════════
fist_cnt = 0
palm_cnt = 0   # Đếm frame 5 ngón xòe → click trái
four_cnt = 0   # Đếm frame 4 ngón → click phải
vol_pct  = ctrl.get_volume()

def px(lm, w, h):
    return int(lm.x * w), int(lm.y * h)

print("[OK] San sang - nhan Q de thoat")

# ══════════════════════════════════════════════════════════════════
# Hàm vẽ thanh âm lượng
# ══════════════════════════════════════════════════════════════════
def draw_vol_bar(frame, pct, muted):
    w, h   = frame.shape[1], frame.shape[0]
    bx     = w - 38
    b_top  = 55
    b_bot  = h - 42
    bw     = 16
    bh     = b_bot - b_top
    fh     = int(bh * pct / 100)
    c      = (50, 50, 220) if muted else (50, 200, 80) if pct > 35 else (30, 180, 220)
    cv2.rectangle(frame, (bx, b_top), (bx+bw, b_bot), (25, 25, 25), -1)
    if fh > 0:
        cv2.rectangle(frame, (bx, b_bot-fh), (bx+bw, b_bot), c, -1)
    cv2.rectangle(frame, (bx, b_top), (bx+bw, b_bot), (100, 100, 100), 1)
    lbl = "MUTE" if muted else f"{int(pct)}%"
    cv2.putText(frame, lbl, (bx-10, b_bot+13), cv2.FONT_HERSHEY_SIMPLEX, 0.36, c, 1)

# ══════════════════════════════════════════════════════════════════
# Vòng lặp chính
# ══════════════════════════════════════════════════════════════════
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    h, w  = frame.shape[:2]

    rgb    = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    res    = detector.detect(mp_img)

    gesture = "none"

    if res.hand_landmarks:
        lm  = res.hand_landmarks[0]
        pts = [px(lm[i], w, h) for i in range(21)]

        # ── Vẽ skeleton ──────────────────────────────────────────
        for a, b in CONNS:
            cv2.line(frame, pts[a], pts[b], (40, 180, 40), 1)
        for i, p in enumerate(pts):
            cv2.circle(frame, p, 6 if i in (4, 8, 12) else 3, (200, 60, 220), -1)

        # ── Trạng thái ngón tay ───────────────────────────────────
        thb = lm[4].x  < lm[3].x    # ngón cái (frame đã flip)
        idx = lm[8].y  < lm[6].y    # ngón trỏ
        mid = lm[12].y < lm[10].y   # ngón giữa
        rng = lm[16].y < lm[14].y   # ngón áp út
        pky = lm[20].y < lm[18].y   # ngón út

        is_fist = not idx and not mid and not rng and not pky
        is_palm = thb and idx and mid and rng and pky
        is_four = not thb and idx and mid and rng and pky

        # ── ✊ FIST → Mute (10 frame) ─────────────────────────────
        if is_fist:
            fist_cnt += 1
            palm_cnt = four_cnt = 0
            gesture = "fist"
            if fist_cnt >= FIST_FRAMES:
                muted   = ctrl.toggle_mute()
                vol_pct = ctrl.get_volume()
                fist_cnt = 0
        else:
            fist_cnt = 0

        if not is_fist:
            # ── ✋ 5 NGÓN giữ 5 frame → Click trái ─────────────────
            if is_palm:
                palm_cnt += 1
                four_cnt  = 0
                gesture   = "palm_hold"
                if palm_cnt == CLICK_FRAMES:   # Chỉ trigger đúng frame thứ 5
                    ctrl.left_click()
                    gesture = "click"
                elif palm_cnt > CLICK_FRAMES:
                    gesture = "click"           # Tiếp tục hiển thị nhãn click

            # ── 🖐️ 4 NGÓN giữ 5 frame → Click phải ─────────────────
            elif is_four:
                four_cnt += 1
                palm_cnt  = 0
                gesture   = "four_hold"
                if four_cnt == CLICK_FRAMES:   # Chỉ trigger đúng frame thứ 5
                    ctrl.right_click()
                    gesture = "rclick"
                elif four_cnt > CLICK_FRAMES:
                    gesture = "rclick"          # Tiếp tục hiển thị nhãn
                ctrl.reset_volume_dist()

            # ── 🤏 CÁI + TRỎ → Volume ────────────────
            elif thb and idx and not mid and not rng and not pky:
                dist = math.hypot(pts[4][0]-pts[8][0], pts[4][1]-pts[8][1])
                gesture = "volume"
                vol_pct = ctrl.set_volume_by_dist(dist)
                sd = ctrl.smooth_vol_dist()
                c  = (50, 50, 220) if (sd or 0) < 35 else (50, 220, 100)
                cv2.line(frame, pts[4], pts[8], c, 2)
                cv2.circle(frame, pts[4], 11, c, -1)
                cv2.circle(frame, pts[8], 11, c, -1)
                mid_pt = ((pts[4][0]+pts[8][0])//2, (pts[4][1]+pts[8][1])//2)
                cv2.putText(frame, f"{int(dist)}px", (mid_pt[0]+6, mid_pt[1]-6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.42, (220, 220, 220), 1)

            # ── 🤟 3 NGÓN → Scroll xuống ──────────────────────────
            elif idx and mid and rng and not pky:
                gesture = "scroll_down"
                ctrl.scroll(-1)
                ctrl.reset_volume_dist()

            # ── ✌️ 2 NGÓN → Scroll lên ────────────────────────────
            elif idx and mid and not rng and not pky:
                gesture = "scroll_up"
                ctrl.scroll(1)
                ctrl.reset_volume_dist()

            # ── ☝️ 1 NGÓN TRỎ → Di chuột ──────────────────────────
            elif idx and not mid and not rng and not pky:
                gesture = "mouse"
                palm_cnt = four_cnt = 0
                ctrl.move_mouse(pts[8][0], pts[8][1])
                ctrl.reset_volume_dist()

            else:
                palm_cnt = four_cnt = 0
                ctrl.reset_mouse()
                ctrl.reset_volume_dist()

    else:
        fist_cnt = palm_cnt = four_cnt = 0
        ctrl.reset_mouse()
        ctrl.reset_volume_dist()

    # ══════════════════════════════════════════════════════════════
    # Overlay UI
    # ══════════════════════════════════════════════════════════════
    ov = frame.copy()
    cv2.rectangle(ov, (0, 0), (w - 45, 50), (15, 15, 15), -1)
    cv2.addWeighted(ov, 0.6, frame, 0.4, 0, frame)

    GM = {
        "none":       ("---",           (100, 100, 100)),
        "fist":       ("FIST - MUTE",   (50,  50,  220)),
        "palm_hold":  ("5 NGON...",     (0,   150, 200)),
        "click":      ("CLICK TRAI!",   (0,   80,  255)),
        "four_hold":  ("4 NGON...",     (150, 50,  150)),
        "rclick":     ("CLICK PHAI!",   (180, 50,  200)),
        "volume":     ("VOLUME",        (50,  200,  80)),
        "scroll_up":  ("SCROLL LEN",    (255, 200,  30)),
        "scroll_down":("SCROLL XUONG",  (200, 130,  30)),
        "mouse":      ("MOUSE",         (0,   200, 255)),
    }
    label, color = GM.get(gesture, GM["none"])
    cv2.rectangle(frame, (0, 0), (4, 50), color, -1)
    cv2.putText(frame, label, (12, 33), cv2.FONT_HERSHEY_SIMPLEX, 0.75, color, 2)

    draw_vol_bar(frame, vol_pct, ctrl.is_muted())

    cv2.putText(frame,
                "1ng=chuot | Cai+Tro=vol | 2/3ng=scr | 5ng=trai | 4ng=phai | Fist=mute | Q:quit",
                (6, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.31, (85, 85, 85), 1)

    cv2.imshow("Hand Control | Q de thoat", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

# ══════════════════════════════════════════════════════════════════
detector.close()
cap.release()
cv2.destroyAllWindows()
print("[OK] Da thoat.")
