# Smart Screen Recorder Walkthrough

A Python-based screen recording tool that creates professional, tutorial-style videos by automatically zooming and panning to follow your mouse and keyboard interactions.

## Features

- **Virtual Camera**: Smoothly zooms in on clicks and typing, then zooms out to full screen when idle.
- **Dual Modes**:
    - **Auto Mode**: Automatically focuses on interaction points.
    - **Manual Mode**: Toggle follow-mouse mode with a hotkey.
- **Recording Overlay**: A red frame indicates the current recording area. It is **invisible** in the final video.
- **Cinematic Smoothing**: Linear interpolation ensures steady, wobble-free camera movements.
- **Frame Synchronization**: Ensures the output video matches real-time speed, even if processing lags.

## Usage

### Prerequisites
```bash
pip install -r requirements.txt
```

### Running the App
**Auto Mode (Default)**
```bash
python main.py
```
- **Behavior**: Zooms in when you click or type. Zooms out after 2 seconds of inactivity.

**Manual Mode**
```bash
python main.py --manual
```
- **Behavior**: Starts in Full Screen. Press `Ctrl+Alt+z` to toggle "Follow Mouse" mode.

### Hotkeys
- **Start Recording**: Click the "Start" button in the UI.
- **Stop Recording**: Press `Ctrl+s` (Global Hotkey) or click "Stop" in the UI.
- **Toggle Zoom (Manual Mode)**: `Ctrl+Alt+z`

## Technical Details

### File Structure
- `main.py`: Entry point, GUI (Tkinter), and logic coordination.
- `recorder.py`: Handles screen capture (MSS), video encoding (OpenCV), and input listeners (Pynput).
- `virtual_camera.py`: Calculates the "camera" position and crop rectangle with smooth interpolation.
- `overlay.py`: Manages the transparent red frame window using Windows API (or AppKit on macOS) to ensure it is click-through and excluded from capture.

### Key Algorithms
- **Linear 3D Interpolation**: `smooth_factor` and `zoom_speed` are unified to ensure the camera moves in a straight line in 3D space (X, Y, Zoom), preventing "wobble".
- **Frame Sync**: The recorder accumulates time debt and duplicates frames if necessary to maintain perfect A/V sync (prevents "fast-forward" effect).
