import threading
import time
import cv2
import numpy as np
import mss
from pynput import mouse, keyboard
from virtual_camera import VirtualCamera

class ScreenRecorder:
    def __init__(self, output_file="output.mp4", fps=30.0, mode="auto"):
        self.output_file = output_file
        self.fps = fps
        self.mode = mode  # 'auto' or 'manual'
        self.running = False
        self.recording_thread = None
        
        # 螢幕擷取初始化 (僅用於取得螢幕資訊)
        with mss.mss() as sct:
            self.monitor = sct.monitors[1] # 主要螢幕
            self.screen_width = self.monitor["width"]
            self.screen_height = self.monitor["height"]

        # 虛擬攝影機
        self.camera = VirtualCamera(self.screen_width, self.screen_height, mode=self.mode)

        # 輸入監聽
        self.mouse_listener = None
        self.keyboard_listener = None
        self.mouse_pos = (self.screen_width // 2, self.screen_height // 2)

    def start(self):
        if self.running:
            return
        
        self.running = True
        self.recording_thread = threading.Thread(target=self._record_loop)
        self.recording_thread.start()

        # 啟動輸入監聽
        self.mouse_listener = mouse.Listener(on_click=self._on_click, on_move=self._on_move)
        self.mouse_listener.start()
        
        # 鍵盤監聽 (用於 auto 模式的打字偵測)
        self.keyboard_listener = keyboard.Listener(on_press=self._on_press)
        self.keyboard_listener.start()
        
        # 額外的熱鍵監聽 (用於 manual 模式的 Ctrl+Alt+z)
        # 注意：GlobalHotKeys 會建立新的執行緒
        self.hotkey_listener = keyboard.GlobalHotKeys({
            '<ctrl>+<alt>+z': self._on_hotkey_ctrl_m
        })
        self.hotkey_listener.start()
        
        print(f"錄影開始... 模式: {self.mode}")

    def stop(self):
        self.running = False
        if self.recording_thread:
            self.recording_thread.join()
        
        if self.mouse_listener:
            self.mouse_listener.stop()
        if self.keyboard_listener:
            self.keyboard_listener.stop()
        if hasattr(self, 'hotkey_listener') and self.hotkey_listener:
            self.hotkey_listener.stop()
            
        print("錄影結束，檔案已儲存。")

    def _on_move(self, x, y):
        self.mouse_pos = (x, y)
        self.camera.update_mouse_pos(x, y)

    def _on_click(self, x, y, button, pressed):
        if self.mode == "auto" and pressed:
            self.camera.on_event(x, y, is_click=True)

    def _on_press(self, key):
        # 檢查 Ctrl+m
        try:
            if key.char == 'm' and (keyboard.Key.ctrl_l in self._pressed_keys or keyboard.Key.ctrl_r in self._pressed_keys):
                # 這邊需要一個更穩健的熱鍵偵測，因為 on_press 只給單一 key
                # 簡單起見，我們改用 GlobalHotKeys 或者維護 pressed_keys set
                pass 
        except AttributeError:
            pass

        # 為了簡單處理 Ctrl+m，我們在 start() 裡面用 GlobalHotKeys 比較方便，
        # 但這裡已經有 Listener 了。
        # 讓我們用一個簡單的 trick: 
        # 如果是 auto 模式，打字就觸發聚焦
        if self.mode == "auto":
             x, y = self.mouse_pos
             self.camera.on_event(x, y, is_click=False)

    def _on_hotkey_ctrl_m(self):
        if self.mode == "manual":
            active = self.camera.toggle_manual_mode()
            print(f"手動變焦: {'開啟' if active else '關閉'}")

    def _record_loop(self):
        # 設定影片寫入器
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        # 輸出解析度固定為 1920x1080 (或根據需求調整)
        out = cv2.VideoWriter(self.output_file, fourcc, self.fps, (1920, 1080))

        frame_interval = 1.0 / self.fps
        next_frame_time = time.time()
        
        # 在執行緒內部初始化 mss 以確保執行緒安全
        with mss.mss() as sct:
            while self.running:
                # 1. 更新攝影機狀態
                self.camera.update()
                crop_rect = self.camera.get_crop_rect()

                # 2. 擷取螢幕
                sct_img = sct.grab(self.monitor)
                frame = np.array(sct_img)
                
                # 轉換顏色 BGR (OpenCV)
                frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

                # 3. 裁切與縮放
                x = crop_rect["left"]
                y = crop_rect["top"]
                w = crop_rect["width"]
                h = crop_rect["height"]
                
                final_frame = None
                # 確保裁切範圍有效
                if w > 0 and h > 0:
                    cropped_frame = frame[y:y+h, x:x+w]
                    # 4. 調整大小至輸出解析度
                    final_frame = cv2.resize(cropped_frame, (1920, 1080), interpolation=cv2.INTER_LINEAR)
                
                if final_frame is None:
                    continue

                # 5. 影格同步 (Frame Synchronization)
                # 檢查現在時間是否已經超過下一幀應有的時間
                # 如果是，代表我們落後了 (Lag)，需要補幀 (寫入重複的畫面)
                # 如果否，代表我們超前了，需要等待
                
                now = time.time()
                
                # 如果落後太多 (例如超過 1 秒)，重置時間軸以避免無限補幀造成卡死
                if now - next_frame_time > 1.0:
                    next_frame_time = now
                
                # 補幀迴圈：只要「現在時間」大於「下一幀時間」，就寫入畫面
                while now >= next_frame_time:
                    out.write(final_frame)
                    next_frame_time += frame_interval
                
                # 計算需要等待的時間
                sleep_time = next_frame_time - time.time()
                if sleep_time > 0:
                    time.sleep(sleep_time)

        out.release()
