import tkinter as tk
from tkinter import messagebox
import datetime
import time
import threading
import argparse
import sys
from pynput import keyboard
from recorder import ScreenRecorder
from overlay import Overlay

class App:
    def __init__(self, root, mode="auto"):
        self.root = root
        self.mode = mode
        self.root.title("智慧螢幕錄影 (Smart Screen Recorder)")
        self.root.geometry("400x200")
        self.root.resizable(False, False)

        self.recorder = None
        self.is_recording = False
        self.hotkey_listener = None
        self.overlay_update_counter = 0 # 用於控制更新頻率
        
        # 初始化 Overlay
        self.overlay = Overlay(root)
        
        # 啟動 Overlay 更新迴圈
        self.update_overlay_loop()

        # 標題
        self.label_title = tk.Label(root, text="智慧自動變焦錄影工具", font=("Arial", 16, "bold"))
        self.label_title.pack(pady=10)

        # 狀態標籤
        mode_text = "自動模式" if self.mode == "auto" else "手動模式 (Ctrl+Alt+z 切換)"
        self.label_status = tk.Label(root, text=f"就緒 - {mode_text}\n(按 Ctrl+s 停止錄影)", fg="gray")
        self.label_status.pack(pady=5)

        # 按鈕區域
        self.frame_buttons = tk.Frame(root)
        self.frame_buttons.pack(pady=20)

        self.btn_start = tk.Button(self.frame_buttons, text="開始錄影", width=15, height=2, 
                                   bg="#4CAF50", fg="white", font=("Arial", 10, "bold"),
                                   command=self.start_recording)
        self.btn_start.pack(side=tk.LEFT, padx=10)

        self.btn_stop = tk.Button(self.frame_buttons, text="停止錄影", width=15, height=2, 
                                  bg="#f44336", fg="white", font=("Arial", 10, "bold"),
                                  state=tk.DISABLED, command=self.stop_recording)
        self.btn_stop.pack(side=tk.LEFT, padx=10)

        # 說明
        self.label_info = tk.Label(root, text="錄影時，畫面會自動聚焦於滑鼠點擊或打字位置\n開始後倒數 3 秒並自動縮小視窗", font=("Arial", 9), fg="#555")
        self.label_info.pack(side=tk.BOTTOM, pady=10)

        # 註冊全域熱鍵 (Ctrl+s)
        self.setup_hotkey()

    def setup_hotkey(self):
        def on_activate():
            if self.is_recording:
                # 由於 pynput 在不同執行緒，需要透過 after 回到主執行緒操作 GUI
                self.root.after(0, self.stop_recording)

        self.hotkey_listener = keyboard.GlobalHotKeys({
            '<ctrl>+s': on_activate
        })
        self.hotkey_listener.start()

    def update_overlay_loop(self):
        """定期更新 Overlay 的位置與大小"""
        # 安排下一次更新 (保持高頻率 polling，但低頻率 drawing)
        self.root.after(10, self.update_overlay_loop)
        
        self.overlay_update_counter += 1
        # 每 3 次迴圈才更新一次畫面 (依使用者需求跳過部分幀數以加快處理)
        if self.overlay_update_counter % 3 != 0:
            return

        if self.is_recording and self.recorder:
            try:
                # 從 recorder 的 camera 取得當前裁切範圍
                rect = self.recorder.camera.get_crop_rect()
                x, y, w, h = rect['left'], rect['top'], rect['width'], rect['height']
                
                # 更新 Overlay
                self.overlay.show()
                self.overlay.update_geometry(x, y, w, h)
            except Exception:
                pass
        else:
            self.overlay.hide()

    def start_recording_sequence(self):
        """開始錄影的倒數計時序列"""
        self.btn_start.config(state=tk.DISABLED)
        self.label_status.config(text="準備中... 3", fg="orange")
        self.root.after(1000, lambda: self.label_status.config(text="準備中... 2"))
        self.root.after(2000, lambda: self.label_status.config(text="準備中... 1"))
        self.root.after(3000, self.start_recording_actual)

    def start_recording_actual(self):
        # 產生檔名 (依據時間)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"recording_{timestamp}.mp4"
        
        # 初始化錄影物件
        self.recorder = ScreenRecorder(output_file=filename, mode=self.mode)
        
        try:
            self.recorder.start()
            self.is_recording = True
            self.update_ui_state()
            self.label_status.config(text=f"正在錄影: {filename}\n(按 Ctrl+s 停止)", fg="red")
            
            # 最小化視窗
            self.root.iconify() 
            
        except Exception as e:
            messagebox.showerror("錯誤", f"無法開始錄影: {e}")
            self.update_ui_state()

    def start_recording(self):
        self.start_recording_sequence()

    def stop_recording(self):
        if self.recorder and self.is_recording:
            # 先隱藏 Overlay (雖然它有排除屬性，但以防萬一)
            self.overlay.hide()
            
            # 停止錄影 (這會等待錄影執行緒結束)
            self.recorder.stop()
            self.is_recording = False
            self.update_ui_state()
            self.label_status.config(text="錄影已儲存", fg="green")
            
            # 稍微等待一下，確保檔案寫入完全完成且系統緩衝區清除
            # 避免視窗還原太快被錄進去 (雖然理論上 stop() 後不會再錄，但這是雙重保險)
            time.sleep(0.5)
            
            # 還原視窗
            self.root.deiconify()
            
            messagebox.showinfo("完成", f"錄影已儲存至: {self.recorder.output_file}")
            self.recorder = None

    def update_ui_state(self):
        if self.is_recording:
            self.btn_start.config(state=tk.DISABLED, bg="#cccccc")
            self.btn_stop.config(state=tk.NORMAL, bg="#f44336")
        else:
            self.btn_start.config(state=tk.NORMAL, bg="#4CAF50")
            self.btn_stop.config(state=tk.DISABLED, bg="#cccccc")

    def on_close(self):
        if self.hotkey_listener:
            self.hotkey_listener.stop()
        
        if self.is_recording:
            if messagebox.askokcancel("離開", "正在錄影中，確定要停止並離開嗎？"):
                self.stop_recording()
                self.root.destroy()
        else:
            self.root.destroy()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smart Screen Recorder")
    parser.add_argument("--auto", action="store_true", help="自動變焦模式 (預設)")
    parser.add_argument("--manual", action="store_true", help="手動變焦模式 (使用 Ctrl+Alt+z)")
    args = parser.parse_args()

    mode = "manual" if args.manual else "auto"

    root = tk.Tk()
    app = App(root, mode=mode)
    
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
