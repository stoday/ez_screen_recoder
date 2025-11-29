import tkinter as tk
import platform

class Overlay:
    def __init__(self, root):
        self.root = root
        self.system = platform.system()
        
        self.window = tk.Toplevel(root)
        self.window.title("Recording Overlay")
        
        # 移除標題列
        self.window.overrideredirect(True)
        
        # 設定置頂
        self.window.attributes('-topmost', True)
        
        # 設定背景顏色
        # macOS 需要特殊的透明設定
        if self.system == "Darwin":
            self.bg_color = 'systemTransparent'
            self.window.attributes('-transparent', True)
            self.window.config(bg=self.bg_color)
        else:
            self.bg_color = '#000001' 
            self.window.configure(bg=self.bg_color)
        
        # 取得螢幕解析度並設定全螢幕
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        self.window.geometry(f"{screen_width}x{screen_height}+0+0")
        
        # 建立全螢幕 Canvas
        # macOS 上 canvas 背景設為透明需要注意
        canvas_bg = self.bg_color if self.system != "Darwin" else 'white' # mac canvas 透明可能有怪異行為，先用預設
        # 但為了畫紅框，我們還是嘗試設為透明
        self.canvas = tk.Canvas(self.window, bg=self.bg_color, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # 畫紅框 (初始位置在螢幕外或 0,0)
        self.rect_id = self.canvas.create_rectangle(0, 0, 1, 1, outline='red', width=3)
        
        # 初始隱藏
        self.window.withdraw()
        
        # 綁定視窗建立後的事件，進行平台特定的 API 設定
        self.window.bind('<Map>', self._apply_platform_styles)

    def _apply_platform_styles(self, event=None):
        if self.system == "Windows":
            self._apply_windows_styles()
        elif self.system == "Darwin":
            self._apply_macos_styles()

    def _apply_windows_styles(self):
        try:
            import ctypes
            from ctypes import windll, wintypes
            
            # Windows API Constants
            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            WDA_EXCLUDEFROMCAPTURE = 0x00000011
            
            hwnd = windll.user32.GetParent(self.window.winfo_id())
            
            # 1. 設定 Click-through (穿透點擊)
            style = windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT
            windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            
            # 設定透明色
            self.window.attributes('-transparentcolor', self.bg_color)
            
            # 2. 設定 Exclude from Capture (錄影排除)
            windll.user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)
        except Exception as e:
            print(f"Windows Overlay 設定失敗: {e}")

    def _apply_macos_styles(self):
        """
        macOS 實作需要安裝 pyobjc-framework-Cocoa
        pip install pyobjc-framework-Cocoa
        """
        try:
            from AppKit import NSWindow, NSColor, NSWindowSharingNone
            import objc
            
            # 取得 NSWindow 物件
            # 透過 tkinter window id 取得 (這在 macOS 上需要一點技巧)
            # 這裡假設 tkinter 的 id 可以對應到 NSView/NSWindow
            
            # 取得視窗的記憶體位址 (這取決於 tkinter 版本與後端)
            # 在 macOS 上，winfo_id() 通常返回的是 NSView 的指標
            view_ptr = self.window.winfo_id()
            
            # 使用 objc 橋接
            ns_view = objc.objc_object(c_void_p=view_ptr)
            ns_window = ns_view.window()
            
            # 1. 設定 Click-through (忽略滑鼠事件)
            ns_window.setIgnoresMouseEvents_(True)
            
            # 2. 設定 Exclude from Capture (設定視窗分享屬性為 None)
            # NSWindowSharingNone = 0
            ns_window.setSharingType_(0)
            
            # 確保背景透明
            ns_window.setOpaque_(False)
            ns_window.setBackgroundColor_(NSColor.clearColor())
            
        except ImportError:
            print("MacOS Overlay 功能需要安裝 'pyobjc-framework-Cocoa'")
        except Exception as e:
            print(f"MacOS Overlay 設定失敗: {e}")

    def show(self):
        self.window.deiconify()
        self._apply_platform_styles()

    def hide(self):
        self.window.withdraw()

    def update_geometry(self, x, y, w, h):
        self.canvas.coords(self.rect_id, x, y, x+w, y+h)
