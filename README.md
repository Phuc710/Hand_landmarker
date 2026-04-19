# 🖐️ Advanced Hand Gesture Control System (AHGC)

![Advanced Hand Gesture Control Hero](img_demo/hero.png)

> **Project:** Computer Vision (CV) Application  
> **Core Stack:** MediaPipe · OpenCV · PyAutoGUI · Pycaw  
> **Objective:** A high-precision, low-latency system that allows full computer control (Mouse, Audio, Scrolling) using only hand gestures via a standard webcam.

---

## 🚀 Key Features

- **🎯 Precision Tracking:** Utilizes MediaPipe's Hand Landmarker for 21-point skeletal tracking.
- **✨ Smooth Motion:** Implements Exponential Moving Average (EMA) to eliminate jitter and provide fluid cursor movement.
- **🛡️ Gesture Debouncing:** Hardware-like debounce logic to prevent accidental clicks or false triggers.
- **🔊 Smart Audio Control:** Intuitive pinch gesture for volume control with system-level integration.
- **🔄 Auto-Model Management:** Automatically handles MediaPipe model downloads and caching.

---

## ⚙️ Quick Start

### 1. Requirements
Ensure you have Python 3.8+ installed.

```bash
pip install -r requirements.txt
```

### 2. Running the System
```bash
python main.py
```
> [!TIP]
> Keep your hand roughly 0.5m - 1.5m away from the camera for optimal detection. Press `Q` to exit anytime.

---

## 🎯 Gesture Mapping

| Gesture | Name | Description | Logic |
| :--- | :--- | :--- | :--- |
| ☝️ | **Point** | Move Mouse | Map Index Finger TIP (LM 8) to screen coordinates. |
| 🤏 | **Pinch** | volume Control | Distance between Thumb & Index TIPs -> 0-100% Volume. |
| ✌️ | **Double** | Scroll Up | Index + Middle fingers extended. |
| 🤟 | **Triple** | Scroll Down | Index + Middle + Ring fingers extended. |
| ✋ | **Palm** | Left Click | Hold 5 fingers for 5 frames to trigger a click. |
| 🖐️ | **Four** | Right Click | Hold 4 fingers (hide thumb) for 5 frames. |
| ✊ | **Fist** | Mute Toggle | Hold fist for 10 frames to toggle system mute. |

---

## 🧠 System Mechanism (The "Core")

### 1. Data Pipeline Architecture

```mermaid
graph TD
    A[Webcam Feed] -->|640x480 RGB| B[Image Preprocessing]
    B -->|Mirror Flip| C[MediaPipe HandLandmarker]
    C -->|21 Landmarks| D[Gesture Interpretation Engine]
    
    subgraph "Logic Processing"
    D --> E{Gesture?}
    E -->|1 Finger| F[Mouse Movement EMA]
    E -->|Pinch| G[Volume Interpolation]
    E -->|Hold| H[State Machine / Counter]
    E -->|2-3 Fingers| I[Scroll Cooldown]
    end
    
    F --> J[PyAutoGUI execution]
    G --> K[Pycaw Audio API]
    H --> J
    I --> J
    
    J --> L[System Interaction]
    K --> L
```

### 2. EMA Smoothing (Reducing Jitter)
Hand landmarks from a webcam are naturally noisy. To prevent the mouse from "shaking," we apply an **Exponential Moving Average (EMA)** filter:

$$V_{smooth} = V_{prev} + \alpha \times (V_{curr} - V_{prev})$$

- **$\alpha = 0.25$ (Mouse):** High responsiveness for movement.
- **$\alpha = 0.20$ (Volume):** Extra smooth transitions for audio feedback.

### 3. Coordinate Mapping with Margin
To ensure you can reach every corner of the screen without putting your hand at the extreme edges of the camera frame, we use a **12% safety margin**:

```python
# controller.py Logic
MX = int(CAM_W * 0.12)  # Margin X
tx = np.interp(ix, [MX, CAM_W - MX], [0, SCREEN_W])
```
This maps the inner **76%** of the camera frame to **100%** of your monitor.

### 4. Gesture State Machine (Stability)
Actions like Left Click or Mute toggle are sensitive. We use a **Frame Debounce** logic:
- A counter increments while the gesture is detected.
- The action triggers **only** when the counter reaches a threshold (e.g., 5 frames for Click, 10 for Mute).
- This prevents "ghost clicks" from momentary hand movements.

---

## 📁 Project Structure

```text
Tiến/
├── main.py              # Main loop, UI rendering, and gesture detection
├── controller.py        # System control logic (PyAutoGUI, Pycaw, EMA)
├── hand_landmarker.task # MediaPipe pre-trained model (binary)
├── img_demo/            # Assets & Screenshots
│   └── hero.png         # Project Banner
└── requirements.txt     # Python dependencies
```

---

## 🛠️ Tech Stack Implementation

- **MediaPipe:** Finger state detection by comparing TIP vs PIP landmark Y-coordinates.
- **NumPy:** Linear interpolation for smooth value mapping.
- **Pycaw:** Direct interface with Windows Core Audio API for zero-latency volume control.
- **OpenCV:** Real-time UI overlay with dynamic volume bars and gesture labels.

---

*Developed with ❤️ for Computer Vision Enthusiasts.*
