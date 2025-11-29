import time
import numpy as np

class VirtualCamera:
    def __init__(self, screen_width, screen_height, output_width=1920, output_height=1080, mode="auto"):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.output_width = output_width
        self.output_height = output_height
        self.mode = mode

        # 初始狀態：顯示全螢幕 (zoom=1.0)
        self.current_x = screen_width / 2
        self.current_y = screen_height / 2
        self.current_zoom = 1.0

        # 目標狀態
        self.target_x = self.current_x
        self.target_y = self.current_y
        self.target_zoom = 1.0

        # 動畫參數
        # 將平滑度與縮放速度設為一致，確保移動軌跡是線性的 (避免晃動)
        self.unified_speed = 0.25 
        self.smooth_factor = self.unified_speed
        self.zoom_speed = self.unified_speed
        
        self.last_interaction_time = 0 
        self.idle_timeout = 2.0   
        
        # 狀態標記
        self.manual_active = False 
        self.mouse_x = screen_width / 2
        self.mouse_y = screen_height / 2

        # 縮放設定
        self.max_zoom = 2.0       
        self.min_zoom = 1.0       # 最小縮放 (全景)       

    def update(self):
        """更新攝影機位置與縮放，進行平滑插值"""
        now = time.time()
        
        if self.mode == "manual":
            if self.manual_active:
                self.target_zoom = self.max_zoom
                self.target_x = self.mouse_x
                self.target_y = self.mouse_y
            else:
                self.target_zoom = self.min_zoom
                self.target_x = self.screen_width / 2
                self.target_y = self.screen_height / 2
        else:
            if now - self.last_interaction_time > self.idle_timeout:
                self.target_zoom = self.min_zoom
                self.target_x = self.screen_width / 2
                self.target_y = self.screen_height / 2
            else:
                self.target_zoom = self.max_zoom

        # 平滑移動 (Lerp)
        # 加大吸附範圍到 2.0 像素，確保停止時絕對穩定
        if abs(self.target_x - self.current_x) < 2.0:
            self.current_x = self.target_x
        else:
            self.current_x += (self.target_x - self.current_x) * self.smooth_factor

        if abs(self.target_y - self.current_y) < 2.0:
            self.current_y = self.target_y
        else:
            self.current_y += (self.target_y - self.current_y) * self.smooth_factor
            
        if abs(self.target_zoom - self.current_zoom) < 0.0005:
            self.current_zoom = self.target_zoom
        else:
            self.current_zoom += (self.target_zoom - self.current_zoom) * self.zoom_speed

        # 確保邊界不超出螢幕
        self._constrain_bounds()

    def _constrain_bounds(self):
        """確保視窗不會超出螢幕範圍"""
        # 計算當前視野大小
        view_w = self.screen_width / self.current_zoom
        view_h = self.screen_height / self.current_zoom

        # 限制中心點位置
        min_x = view_w / 2
        max_x = self.screen_width - view_w / 2
        min_y = view_h / 2
        max_y = self.screen_height - view_h / 2

        self.current_x = np.clip(self.current_x, min_x, max_x)
        self.current_y = np.clip(self.current_y, min_y, max_y)

    def on_event(self, x, y, is_click=False):
        """接收滑鼠點擊或打字事件 (僅用於自動模式)"""
        self.last_interaction_time = time.time()
        self.target_x = x
        self.target_y = y
        
    def update_mouse_pos(self, x, y):
        """更新滑鼠位置 (用於手動模式跟隨)"""
        self.mouse_x = x
        self.mouse_y = y

    def toggle_manual_mode(self):
        self.manual_active = not self.manual_active
        return self.manual_active

    def get_crop_rect(self):
        """取得當前需要裁切的區域 (left, top, right, bottom)"""
        view_w = self.screen_width / self.current_zoom
        view_h = self.screen_height / self.current_zoom

        left = int(self.current_x - view_w / 2)
        top = int(self.current_y - view_h / 2)
        right = int(left + view_w)
        bottom = int(top + view_h)

        # 最後的安全檢查
        left = max(0, left)
        top = max(0, top)
        right = min(self.screen_width, right)
        bottom = min(self.screen_height, bottom)

        return {"top": top, "left": left, "width": right - left, "height": bottom - top}
