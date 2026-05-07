"""
系统托盘模块
负责系统托盘图标的创建和管理
"""
import threading
from typing import Optional, Callable
from PIL import Image, ImageDraw
import pystray

from models import Settings, TranslateMode


class TrayIconManager:
    """系统托盘图标管理器类"""
    
    def __init__(self, 
                 title: str = "划词翻译",
                 icon_path: Optional[str] = None):
        """
        初始化系统托盘管理器
        
        Args:
            title: 托盘图标标题
            icon_path: 图标图片路径，如果为 None 则使用默认图标
        """
        self.title = title
        self.icon_path = icon_path
        self.tray: Optional[pystray.Icon] = None
        self.tray_thread: Optional[threading.Thread] = None
        self._icon_image: Optional[Image.Image] = None
        
        self._load_icon()
    
    def _load_icon(self):
        """加载图标图片"""
        try:
            if self.icon_path:
                image = Image.open(self.icon_path)
                image = image.resize((64, 64), Image.Resampling.LANCZOS)
            else:
                # 创建默认图标
                image = Image.new('RGBA', (64, 64), (255, 255, 255, 255))
                draw = ImageDraw.Draw(image)
                draw.ellipse([16, 16, 48, 48], fill=(255, 192, 203))
            
            self._icon_image = image
        except Exception as e:
            print(f"加载图标失败：{e}")
            # 创建默认图标
            image = Image.new('RGBA', (64, 64), (255, 255, 255, 255))
            draw = ImageDraw.Draw(image)
            draw.ellipse([16, 16, 48, 48], fill=(255, 192, 203))
            self._icon_image = image
    
    def create_menu(self, callbacks: dict) -> pystray.Menu:
        """
        创建托盘菜单
        
        Args:
            callbacks: 回调函数字典，包含以下键:
                - show_window: 显示窗口
                - hide_window: 隐藏窗口
                - open_settings: 打开设置
                - exit_app: 退出应用
                
        Returns:
            pystray.Menu 对象
        """
        # 创建菜单（移除翻译方式选项，只保留必要功能）
        menu = pystray.Menu(
            pystray.MenuItem("显示/隐藏窗口", callbacks['show_window']),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("设置", callbacks['open_settings']),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", callbacks['exit_app'])
        )
        
        return menu
    
    def start(self, callbacks: dict):
        """
        启动系统托盘
        
        Args:
            callbacks: 回调函数字典
        """
        if self.tray is not None:
            self.stop()
        
        menu = self.create_menu(callbacks)
        self.tray = pystray.Icon(self.title, self._icon_image, self.title, menu)
        
        # 在后台线程中运行系统托盘
        self.tray_thread = threading.Thread(target=self.tray.run, daemon=True)
        self.tray_thread.start()
    
    def stop(self):
        """停止系统托盘"""
        if self.tray is not None:
            try:
                self.tray.stop()
                if self.tray_thread and self.tray_thread.is_alive():
                    self.tray_thread.join(timeout=1.0)
            except Exception as e:
                print(f"停止托盘图标失败：{e}")
            finally:
                self.tray = None
                self.tray_thread = None
    
    def is_running(self) -> bool:
        """检查托盘是否正在运行"""
        return self.tray is not None and self.tray_thread is not None
    

