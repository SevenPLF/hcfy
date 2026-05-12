"""
划词翻译应用主入口文件
整合所有模块：models, settings, translation, gui, utils, tray, keyboard_listener
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time
import os
import sys
from typing import Optional, Callable
from PIL import Image

# 导入自定义模块
from models import (
    Settings, TranslateMode, 
    WindowState, SelectionState, TranslationResult
)
from settings import SettingsManager
from translation import Translator
from history import HistoryManager
from gui import SettingsWindow
from history_gui import HistoryWindow
from utils import User32, smooth_step, limit_text_length, calculate_distance, has_chinese_char, resource_path
from tray import TrayIconManager
from keyboard_listener import KeyboardMouseListener
from window_manager import WindowManager
from function_mode import FunctionMode, FunctionModeManager
from screenshot_manager import ScreenshotManager
from sticker_window import StickerWindow
from ocr_service import OCRService


class FloatingWindow:
    """悬浮窗主类（新架构：双窗口模式）"""
    
    def __init__(self):
        """初始化悬浮窗"""
        # 不创建主窗口，使用 WindowManager 管理两个独立窗口
        # 但保留 root 用于兼容系统托盘和设置窗口
        self.root = tk.Tk()
        self.root.title("划词翻译")
        self.root.withdraw()  # 隐藏主窗口
        
        # 窗口尺寸设置（保留用于兼容性）
        self.window_width = 200
        self.min_window_height = 30
        self.max_window_height = 500
        self.window_height = self.min_window_height
        
        # 初始化设置管理器
        self.settings_manager = SettingsManager("settings.json")
        self.settings_manager.load()
        
        # 检查启动配置
        self._check_startup_config()
        
        # 初始化历史管理器
        self.history_manager = HistoryManager("translation_history.db")
        
        # 初始化翻译器（传入历史管理器）
        self.translator = Translator(self.settings_manager, self.history_manager)
        
        # 初始化OCR服务
        self.ocr_service = OCRService(self.settings_manager)
        
        # 窗口状态
        self.window_state = WindowState()
        self.selection_state = SelectionState()
        
        # 初始化窗口管理器（新架构）
        self.window_manager = WindowManager(
            cat_icon_path=resource_path("cat_icon.png"),
            translation_opacity=self.settings_manager.get("opacity", 0.5),
            master=self.root,  # 传递主窗口引用，避免多个 Tk 实例冲突
            settings_manager=self.settings_manager  # 传递设置管理器，用于获取颜色设置
        )
        
        # 设置翻译窗口关闭回调
        self.window_manager.on_translation_close = self._on_translation_window_close
        
        # 初始化截图管理器
        self.screenshot_manager = ScreenshotManager(
            settings_manager=self.settings_manager,
            on_screenshot_captured=self._on_screenshot_captured
        )
        
        # 获取功能模式管理器实例
        self.mode_manager = FunctionModeManager()
        
        # 注册模式切换回调
        self.mode_manager.register_mode_change_callback(self._on_mode_changed)
        
        # 当前翻译内容
        self.current_source_text = ""
        self.current_translation = ""
        
        # 创建系统托盘
        self._init_tray_icon()
        
        # 创建键盘监听器
        self._init_keyboard_listener()
        
        # 将键盘监听器设置到窗口管理器中
        self.window_manager.set_keyboard_listener(self.keyboard_listener)
        
        # 启动窗口管理器
        self.window_manager.start()
        
        # 直接显示小猫图标，不需要加载本地模型
        self.root.after(500, self._show_cat_on_startup)
    
    def _show_cat_on_startup(self):
        """启动后显示小猫图标"""
        self.window_manager.show_cat()
    
    def _check_startup_config(self):
        """启动配置检查"""
        # 检查是否为首次启动（设置文件不存在或为空）
        if not os.path.exists("settings.json") or os.path.getsize("settings.json") == 0:
            # 首次启动，显示引导提示
            self.root.after(100, self._show_first_time_guide)
            return
        
        # 检查百度 API 配置
        translate_mode = self.settings_manager.get("translate_mode")
        if translate_mode == TranslateMode.BAIDU.value:
            appid = self.settings_manager.get("baidu_appid")
            appkey = self.settings_manager.get("baidu_appkey")
            if not appid or not appkey:
                self.root.after(100, self._show_api_config_guide)
    
    def _show_first_time_guide(self):
        """显示首次使用引导"""
        guide_window = tk.Toplevel(self.root)
        guide_window.title("欢迎使用划词翻译")
        guide_window.geometry("500x400")
        guide_window.attributes("-topmost", True)
        guide_window.configure(bg="#f5f5f5")
        
        # 标题
        title_label = tk.Label(
            guide_window,
            text="🎉 欢迎使用划词翻译！",
            font=("Microsoft YaHei", 16, "bold"),
            bg="#f5f5f5",
            fg="#333"
        )
        title_label.pack(pady=(30, 20))
        
        # 说明文字
        intro_text = (
            "这是一款轻量级划词翻译工具\n\n"
            "使用前请先配置百度翻译 API：\n"
            "• 需要在百度翻译开放平台注册获取 App ID 和 App Key\n\n"
            "配置完成后，即可在任何应用中划词翻译！"
        )
        intro_label = tk.Label(
            guide_window,
            text=intro_text,
            font=("Microsoft YaHei", 11),
            bg="#f5f5f5",
            fg="#666",
            justify=tk.LEFT
        )
        intro_label.pack(pady=20)
        
        # 按钮框架
        btn_frame = tk.Frame(guide_window, bg="#f5f5f5")
        btn_frame.pack(pady=20)
        
        # 立即设置按钮
        def open_settings():
            guide_window.destroy()
            self._open_settings_window()
        
        settings_btn = tk.Button(
            btn_frame,
            text="立即设置",
            command=open_settings,
            bg="#4CAF50",
            fg="white",
            font=("Microsoft YaHei", 11, "bold"),
            padx=30,
            pady=10,
            relief="flat",
            cursor="hand2"
        )
        settings_btn.pack(side=tk.LEFT, padx=10)
        
        # 稍后设置按钮
        def close_guide():
            guide_window.destroy()
        
        later_btn = tk.Button(
            btn_frame,
            text="稍后设置",
            command=close_guide,
            bg="#e0e0e0",
            fg="#333",
            font=("Microsoft YaHei", 11),
            padx=30,
            pady=10,
            relief="flat",
            cursor="hand2"
        )
        later_btn.pack(side=tk.LEFT, padx=10)
    
    def _show_api_config_guide(self):
        """显示 API 配置引导"""
        guide_window = tk.Toplevel(self.root)
        guide_window.title("API 未配置")
        guide_window.geometry("500x400")
        guide_window.attributes("-topmost", True)
        guide_window.configure(bg="#f5f5f5")
        
        # 警告图标
        warning_label = tk.Label(
            guide_window,
            text="⚠️",
            font=("Segoe UI Emoji", 48),
            bg="#f5f5f5"
        )
        warning_label.pack(pady=(30, 10))
        
        # 标题
        title_label = tk.Label(
            guide_window,
            text="API 配置不完整",
            font=("Microsoft YaHei", 14, "bold"),
            bg="#f5f5f5",
            fg="#ff9800"
        )
        title_label.pack(pady=10)
        
        # 说明文字
        intro_text = (
            "当前选择了百度翻译模式，但未配置 API 密钥。\n\n"
            "请在设置中配置百度翻译 API：\n"
            "• 需要 App ID 和 App Key\n"
            "• 可以在百度翻译开放平台注册获取\n\n"
        )
        intro_label = tk.Label(
            guide_window,
            text=intro_text,
            font=("Microsoft YaHei", 11),
            bg="#f5f5f5",
            fg="#666",
            justify=tk.LEFT
        )
        intro_label.pack(pady=20)
        
        # 按钮
        def open_settings():
            guide_window.destroy()
            self._open_settings_window()
        
        settings_btn = tk.Button(
            guide_window,
            text="前往设置",
            command=open_settings,
            bg="#2196F3",
            fg="white",
            font=("Microsoft YaHei", 11, "bold"),
            padx=30,
            pady=10,
            relief="flat",
            cursor="hand2"
        )
        settings_btn.pack(pady=20)
    
    def _init_window(self):
        """初始化窗口基本属性"""
        # 设置窗口大小和位置
        self.root.geometry(f"{self.window_width}x{self.window_height}")
        
        # 设置透明度和置顶
        opacity = self.settings_manager.get("opacity", 0.5)
        self.root.attributes("-alpha", opacity)
        self.root.attributes("-topmost", True)
        
        # 设置无边框
        self.root.overrideredirect(True)
        
        # 设置背景颜色
        bg_color = self.settings_manager.get("bg_color", "lightblue")
        self.root.configure(bg=bg_color)
        
        # 初始时隐藏窗口
        self.root.withdraw()
    
    def _init_ui_components(self):
        """初始化 UI 组件"""
        bg_color = self.settings_manager.get("bg_color", "lightblue")
        font_family = self.settings_manager.get("font", "Arial")
        font_bold = self.settings_manager.get("font_bold", False)
        font = (font_family, 9, "bold" if font_bold else "normal")
        
        # 创建图片标签（初始显示）
        self.icon_label = tk.Label(self.root, bg=bg_color)
        try:
            icon_png = resource_path("cat_icon.png")
            if os.path.exists(icon_png):
                self.cat_icon = tk.PhotoImage(file=icon_png)
                self.icon_label.config(image=self.cat_icon)
                # 获取图片实际大小
                self.icon_width = self.cat_icon.width()
                self.icon_height = self.cat_icon.height()
                print(f"图片大小：{self.icon_width}x{self.icon_height}")
            else:
                # 如果没有图片，显示文字
                self.icon_label.config(text="🐱", font=("Segoe UI Emoji", 48), bg=bg_color)
                self.icon_width = 100
                self.icon_height = 100
        except Exception as e:
            print(f"加载图片失败：{e}")
            # 如果加载失败，显示文字
            self.icon_label.config(text="🐱", font=("Segoe UI Emoji", 48), bg=bg_color)
            self.icon_width = 100
            self.icon_height = 100
        self.icon_label.pack(fill=tk.BOTH, expand=True)
        
        # 创建主容器（翻译时使用）
        self.container = tk.Frame(self.root, bg=bg_color)
        # 初始时不显示 container
        self.container.place_forget()
        
        # 选中内容显示区域
        self.selected_text_frame = tk.Frame(self.container, bg=bg_color)
        self.selected_text_frame.pack(fill=tk.BOTH, expand=False, anchor=tk.N)
        
        # 选中内容文本框（高亮样式）
        self.selected_text = tk.Text(
            self.selected_text_frame, wrap=tk.WORD,
            bg="#E3F2FD",  # 浅蓝色背景高亮原文
            font=font, 
            borderwidth=0, 
            highlightthickness=0, 
            height=2, 
            state=tk.NORMAL,
            fg="#0D47A1"  # 深蓝色字体
        )
        self.selected_text.pack(fill=tk.BOTH, expand=False, pady=1)
        
        # 分割线
        self.separator = tk.Frame(self.container, height=1, bg="#BDBDBD")
        self.separator.pack(fill=tk.X, padx=2, pady=2)
        
        # 翻译结果显示区域
        self.translation_frame = tk.Frame(self.container, bg=bg_color)
        self.translation_frame.pack(fill=tk.BOTH, expand=True, anchor=tk.S)
        
        # 翻译结果文本框
        self.translation_text = tk.Text(
            self.translation_frame, wrap=tk.WORD,
            bg="#E8F5E9",  # 浅绿色背景高亮译文
            font=font, 
            borderwidth=0, 
            highlightthickness=0, 
            height=1,
            fg="#1B5E20"  # 深绿色字体
        )
        self.translation_text.pack(fill=tk.BOTH, expand=True, pady=1)
        
        # TTS 控制按钮区域
        self._create_tts_controls(bg_color, font)
        
        # 绑定双击事件
        self.container.bind("<Double-Button-1>", self.on_double_click)
        self.selected_text.bind("<Double-Button-1>", self.on_double_click)
        self.translation_text.bind("<Double-Button-1>", self.on_double_click)
        
        # 设置拖拽和调整大小功能
        self._setup_drag_resize()
    
    def _setup_drag_resize(self):
        """设置拖拽和调整大小功能"""
        # 拖拽事件绑定
        self.container.bind("<ButtonPress-1>", self.on_drag_start)
        self.container.bind("<B1-Motion>", self.on_dragging)
        self.container.bind("<ButtonRelease-1>", self.on_drag_release)
        
        # 内部组件拖拽事件
        self.selected_text.bind("<ButtonPress-1>", self.on_drag_start)
        self.selected_text.bind("<B1-Motion>", self.on_dragging)
        self.selected_text.bind("<ButtonRelease-1>", self.on_drag_release)
        self.translation_text.bind("<ButtonPress-1>", self.on_drag_start)
        self.translation_text.bind("<B1-Motion>", self.on_dragging)
        self.translation_text.bind("<ButtonRelease-1>", self.on_drag_release)
        
        # 调整大小事件
        self.root.bind("<Enter>", self.on_mouse_enter)
        self.root.bind("<Leave>", self.on_mouse_leave)
        self.root.bind("<Motion>", self.on_mouse_motion)
    
    def _create_tts_controls(self, bg_color: str, font):
        """创建 TTS 控制按钮"""
        # TTS 控制框架
        self.tts_control_frame = tk.Frame(self.container, bg=bg_color)
        self.tts_control_frame.pack(fill=tk.X, padx=2, pady=(5, 0))
        
        # 朗读原文按钮
        self.speak_source_btn = tk.Button(
            self.tts_control_frame,
            text="🔊 朗读原文",
            font=(font[0], 8),
            width=8,
            height=1,
            relief="flat",
            bg="#4caf50",
            fg="white",
            activebackground="#388e3c",
            cursor="hand2",
            command=self._on_speak_source
        )
        self.speak_source_btn.pack(side=tk.LEFT, padx=2)
        
        # 朗读翻译按钮
        self.speak_translation_btn = tk.Button(
            self.tts_control_frame,
            text="🔊 朗读翻译",
            font=(font[0], 8),
            width=8,
            height=1,
            relief="flat",
            bg="#2196f3",
            fg="white",
            activebackground="#1976d2",
            cursor="hand2",
            command=self._on_speak_translation
        )
        self.speak_translation_btn.pack(side=tk.LEFT, padx=2)
        
        # 朗读全部按钮
        self.speak_both_btn = tk.Button(
            self.tts_control_frame,
            text="🔊 朗读全部",
            font=(font[0], 8),
            width=8,
            height=1,
            relief="flat",
            bg="#ff9800",
            fg="white",
            activebackground="#f57c00",
            cursor="hand2",
            command=self._on_speak_both
        )
        self.speak_both_btn.pack(side=tk.LEFT, padx=2)
        
        # 停止朗读按钮
        self.stop_speak_btn = tk.Button(
            self.tts_control_frame,
            text="⏹ 停止",
            font=(font[0], 8),
            width=6,
            height=1,
            relief="flat",
            bg="#f44336",
            fg="white",
            activebackground="#d32f2f",
            cursor="hand2",
            command=self._on_stop_speaking
        )
        self.stop_speak_btn.pack(side=tk.LEFT, padx=2)
        
        # 初始化 TTS 设置
        self._apply_tts_settings()
    
    def _on_speak_source(self):
        """朗读原文"""
        text = self.selected_text.get(1.0, tk.END).strip()
        if text:
            self.translator.speak_source_text(text)
    
    def _on_speak_translation(self):
        """朗读翻译"""
        text = self.translation_text.get(1.0, tk.END).strip()
        if text:
            self.translator.speak_translation(text)
    
    def _on_speak_both(self):
        """朗读全部"""
        source_text = self.selected_text.get(1.0, tk.END).strip()
        trans_text = self.translation_text.get(1.0, tk.END).strip()
        if source_text and trans_text:
            self.translator.speak_both(source_text, trans_text, delay=0.5)
        elif source_text:
            self.translator.speak_source_text(source_text)
        elif trans_text:
            self.translator.speak_translation(trans_text)
    
    def _on_stop_speaking(self):
        """停止朗读"""
        self.translator.stop_speaking()
    
    def _apply_tts_settings(self):
        """应用 TTS 设置"""
        # 应用 TTS 设置到翻译器
        tts_rate = self.settings_manager.get("tts_rate", 150)
        tts_volume = self.settings_manager.get("tts_volume", 1.0)
        self.translator.set_tts_rate(tts_rate)
        self.translator.set_tts_volume(tts_volume)
    
    def _init_tray_icon(self):
        """初始化系统托盘图标"""
        tray_png = resource_path("cat_tray_icon.png")
        icon_path = tray_png if os.path.exists(tray_png) else None
        
        self.tray_manager = TrayIconManager(
            title="划词翻译",
            icon_path=icon_path
        )
        
        # 创建托盘菜单回调（移除翻译方式设置）
        callbacks = {
            'show_window': self.show_window,
            'open_settings': self.open_settings,
            'exit_app': self.exit_app
        }
        
        self.tray_manager.start(callbacks)
    
    def _init_keyboard_listener(self):
        """初始化键盘监听器"""
        wake_key = self.settings_manager.get("wake_key", "F2")
        screenshot_key = self.settings_manager.get("screenshot_hotkey", "F3")
        
        self.keyboard_listener = KeyboardMouseListener(
            shortcut=wake_key,
            screenshot_shortcut=screenshot_key,
            on_shortcut_pressed=self._on_shortcut_pressed,
            on_screenshot_pressed=self._on_screenshot_pressed,
            on_selection_changed=self._on_selection_changed
        )
        
        self.keyboard_listener.start()
        
        # 启动 ESC 键监听线程
        self._start_esc_listener()
    
    def _start_esc_listener(self):
        """
        启动 ESC 键监听线程
        已废弃：现在每个翻译窗口独立处理 ESC 键
        """
        print("ESC 监听已废弃，每个窗口独立处理 ESC 键")
    
    def _start_mouse_follow(self):
        """启动鼠标跟随"""
        self._follow_mouse()
    
    # ==================== 事件处理方法 ====================
    
    def _on_shortcut_pressed(self, hide: bool = True):
        """
        快捷键按下回调（F2 - 划词翻译）
        """
        print(f"快捷键触发！当前状态：cat_visible={self.window_manager.is_cat_visible()}")

        # 如果在截图翻译模式，尝试关闭截图
        if self.mode_manager.is_screenshot_translation_mode():
            if self.screenshot_manager.is_active:
                print("当前为截图翻译模式，取消截图")
                self.screenshot_manager.stop_screenshot_mode()
                # 取消截图后，通过after在主线程中执行切换
                self.root.after(0, lambda: self._toggle_translation_mode())
                return
            else:
                self.mode_manager.reset_to_none()

        self.root.after(0, lambda: self._toggle_translation_mode())

    def _toggle_translation_mode(self):
        """在主线程中切换翻译模式的显示/隐藏"""
        try:
            if self.window_manager.is_cat_visible():
                print("执行隐藏小猫窗口")
                self.window_manager.hide_cat()
                self.mode_manager.reset_to_none()
            else:
                print("执行显示小猫窗口")
                self.window_manager.show_cat()
                self.mode_manager.switch_to_mode(FunctionMode.WORD_TRANSLATION)
        except Exception as e:
            print(f"切换翻译模式失败：{e}")
    
    def _on_screenshot_pressed(self):
        """
        截图快捷键按下回调（F3）
        """
        print("截图快捷键触发！")

        # 如果在划词翻译模式（小猫可见），先关闭小猫
        if self.mode_manager.is_word_translation_mode():
            self.mode_manager.reset_to_none()

        # 在主线程中执行截图操作（Tkinter需要在主线程中运行）
        self.root.after(0, self._start_screenshot_in_main_thread)
    
    def _start_screenshot_in_main_thread(self):
        """
        在主线程中启动截图模式
        """
        # 隐藏小猫窗口
        if self.window_manager.is_cat_visible():
            self.window_manager.hide_cat()
        
        # 启动截图模式
        self.screenshot_manager.start_screenshot_mode()
    
    def _on_screenshot_captured(self, screenshot: Image.Image, sx: int = 0, sy: int = 0):
        """
        截图完成回调 - 直接创建贴图窗口

        Args:
            screenshot: 截图图像对象
            sx: 截图起始屏幕X坐标
            sy: 截图起始屏幕Y坐标
        """
        print(f"截图已捕获：{screenshot.size}，位置：({sx}, {sy})")

        save_dir = self.settings_manager.get("sticker_save_dir", "StickerFile")

        # 截图既复制到剪贴板
        if self.settings_manager.get("screenshot_copy_to_clipboard", False):
            self._copy_image_to_clipboard(screenshot)

        def show_sticker():
            sticker = StickerWindow(screenshot, screen_x=sx, screen_y=sy,
                                    master=self.root, save_dir=save_dir)
            sticker.show()

        self.root.after(0, show_sticker)

    def _copy_image_to_clipboard(self, image: Image.Image):
        try:
            import io
            output = io.BytesIO()
            image.convert("RGB").save(output, format='BMP')
            bmp_data = output.getvalue()
            dib_data = bmp_data[14:]

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32

            kernel32.GlobalAlloc.restype = ctypes.c_void_p
            kernel32.GlobalLock.restype = ctypes.c_void_p
            kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
            kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
            kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
            user32.SetClipboardData.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
            user32.SetClipboardData.restype = ctypes.c_void_p

            if not user32.OpenClipboard(None):
                print("截图复制失败：OpenClipboard 返回 False")
                return

            try:
                user32.EmptyClipboard()
                GMEM_MOVEABLE = 0x0002
                h_mem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(dib_data))
                if not h_mem:
                    print("截图复制失败：GlobalAlloc 返回 NULL")
                    return

                p_mem = kernel32.GlobalLock(h_mem)
                if not p_mem:
                    kernel32.GlobalFree(h_mem)
                    print("截图复制失败：GlobalLock 返回 NULL")
                    return

                try:
                    ctypes.memmove(p_mem, dib_data, len(dib_data))
                finally:
                    kernel32.GlobalUnlock(h_mem)

                result = user32.SetClipboardData(8, h_mem)
                if not result:
                    print("截图复制失败：SetClipboardData 返回 NULL")
            finally:
                user32.CloseClipboard()

            print("截图已复制到剪贴板")
        except Exception as e:
            print(f"截图复制到剪贴板失败：{e}")
    
    
    def _save_screenshot(self, image: Image.Image):
        """
        保存截图到文件
        """
        image.save("screenshot_result.png")
        print("截图已保存为 screenshot_result.png")
        self.window_manager.show_message("截图已保存", duration=2)
    
    def _translate_screenshot_text(self, ocr_text: str, screenshot: Image.Image):
        """
        翻译截图识别的文字
        
        Args:
            ocr_text: OCR识别的文字
            screenshot: 截图图像对象
        """
        # 显示旋转箭头
        self.window_manager.start_spinner()
        
        def on_translation_result(result: TranslationResult):
            # 停止旋转箭头
            self.window_manager.stop_spinner()
            
            if result.success:
                # 获取鼠标位置
                mouse_x, mouse_y = User32.get_cursor_pos()
                
                # 显示翻译结果
                self.window_manager.show_translation(
                    source_text=ocr_text,
                    translated_text=result.text,
                    x=mouse_x,
                    y=mouse_y
                )
            else:
                # 显示错误信息
                self.window_manager.show_message(
                    f"翻译失败：{result.error}", duration=3
                )
        
        # 执行翻译
        self.translator.translate(ocr_text, on_translation_result)
    
    def _on_mode_changed(self, old_mode: FunctionMode, new_mode: FunctionMode):
        """
        功能模式切换回调
        
        Args:
            old_mode: 旧模式
            new_mode: 新模式
        """
        print(f"功能模式切换：{old_mode.value} -> {new_mode.value}")
        
        # 根据新模式执行相应操作
        if new_mode == FunctionMode.NONE:
            # 无功能模式，隐藏所有窗口
            pass
        elif new_mode == FunctionMode.WORD_TRANSLATION:
            # 划词翻译模式，显示小猫窗口
            pass
        elif new_mode == FunctionMode.SCREENSHOT_TRANSLATION:
            # 截图翻译模式，隐藏小猫窗口
            if self.window_manager.is_cat_visible():
                self.window_manager.hide_cat()
    
    def _on_selection_changed(self, text: str):
        """
        选中内容变化回调
        """
        if text:
            self.selection_state.last_selected_text = text
            self.selection_state.last_selection_time = time.time()
            self.current_source_text = text
            # 触发翻译
            stripped_text = text.strip()
            if stripped_text:
                self._translate_text(stripped_text)
            else:
                # 显示无法获取翻译内容的提示，直接生成悬浮窗
                self.root.after(0, lambda: self.window_manager.show_translation(
                    source_text="",
                    translated_text="无法获取翻译内容",
                    x=self.root.winfo_pointerx(),
                    y=self.root.winfo_pointery()
                ))
                # 清空当前翻译内容
                self.current_source_text = ""
        else:
            # 没有选中内容，不执行任何操作
            # 不再显示无法获取翻译内容的提示，避免不必要的打扰
            self.selection_state.last_selected_text = ""
            self.current_source_text = ""
    
    def on_double_click(self, event):
        """双击事件处理"""
        self.clear_content()
    
    def on_drag_start(self, event):
        """拖拽开始"""
        edge = self._get_resize_edge(event.x_root, event.y_root)
        if edge:
            self.window_state.resizing = True
            self.window_state.resize_edge = edge
            self._set_resize_cursor(edge)
        else:
            self.window_state.dragging = True
            self.root.config(cursor="fleur")
        
        self.window_state.drag_start_x = event.x_root
        self.window_state.drag_start_y = event.y_root
        self.window_state.window_start_x = self.root.winfo_x()
        self.window_state.window_start_y = self.root.winfo_y()
    
    def on_dragging(self, event):
        """拖拽中"""
        dx = event.x_root - self.window_state.drag_start_x
        dy = event.y_root - self.window_state.drag_start_y
        
        if self.window_state.resizing:
            self._resize_window(dx, dy)
        elif self.window_state.dragging:
            new_x = self.window_state.window_start_x + dx
            new_y = self.window_state.window_start_y + dy
            self.root.geometry(f"+{new_x}+{new_y}")
    
    def on_drag_release(self, event):
        """拖拽结束"""
        self.window_state.dragging = False
        self.window_state.resizing = False
        self.window_state.resize_edge = None
        self.root.config(cursor="")
    
    def on_mouse_enter(self, event):
        """鼠标进入窗口"""
        edge = self._get_resize_edge(event.x_root, event.y_root)
        if edge:
            self._set_resize_cursor(edge)
    
    def on_mouse_leave(self, event):
        """鼠标离开窗口"""
        self.root.config(cursor="")
    
    def on_mouse_motion(self, event):
        """鼠标移动"""
        if not self.window_state.dragging:
            edge = self._get_resize_edge(event.x_root, event.y_root)
            if edge:
                self._set_resize_cursor(edge)
            else:
                self.root.config(cursor="")
    
    # ==================== 窗口控制方法 ====================
    
    def show_window(self, icon=None, item=None):
        """显示/隐藏窗口（切换功能，与快捷键相同）"""
        # 根据当前状态切换显示/隐藏，与快捷键功能相同
        if self.window_manager.is_cat_visible():
            print("执行隐藏小猫窗口")
            self.window_manager.hide_cat()
        else:
            print("执行显示小猫窗口")
            self.window_manager.show_cat()
    
    def show_translation_window(self, x, y):
        """显示翻译窗口（在选中区域下方）"""
        if not self.window_state.visible:
            self.window_state.visible = True
            
            # 获取鼠标位置
            mouse_x = self.root.winfo_pointerx()
            mouse_y = self.root.winfo_pointery()
            
            # 在选中区域下方显示
            new_x = mouse_x
            new_y = mouse_y + 10  # 在选中内容下方 10 像素
            
            # 设置透明度
            self.window_state.target_opacity = self.settings_manager.get("opacity", 0.5)
            self.window_state.current_opacity = self.window_state.target_opacity
            self.root.attributes("-alpha", self.window_state.target_opacity)
            
            # 显示在选中区域下方
            self.root.geometry(f"+{new_x}+{new_y}")
    
    def _follow_mouse(self):
        """跟随鼠标"""
        if self.window_state.visible and self.window_state.running:
            # 获取鼠标位置
            x = self.root.winfo_pointerx()
            y = self.root.winfo_pointery()
            
            # 判断当前显示的是图片还是翻译内容
            if hasattr(self, 'icon_label') and self.icon_label.winfo_ismapped():
                # 图片模式：向右向上偏移 3 像素
                new_x = x + 3
                new_y = y - 3
                self.root.geometry(f"+{new_x}+{new_y}")
            else:
                # 翻译内容模式：智能定位
                new_x, new_y = self._get_smart_position(x, y)
                self.root.geometry(f"+{new_x}+{new_y}")
        
        if self.window_state.running:
            self.root.after(10, self._follow_mouse)
    
    def _animation_loop(self):
        """动画循环"""
        if self.window_state.running:
            self._animate_opacity()
            self.root.after(16, self._animation_loop)
    
    def _animate_opacity(self):
        """透明度动画"""
        if abs(self.window_state.current_opacity - self.window_state.target_opacity) > 0.01:
            step = 0.05
            if self.window_state.current_opacity < self.window_state.target_opacity:
                self.window_state.current_opacity = min(
                    self.window_state.current_opacity + step, 
                    self.window_state.target_opacity
                )
            else:
                self.window_state.current_opacity = max(
                    self.window_state.current_opacity - step, 
                    self.window_state.target_opacity
                )
            
            self.root.attributes("-alpha", self.window_state.current_opacity)
    
    # ==================== 调整大小和拖拽辅助方法 ====================
    
    def _get_resize_edge(self, x, y):
        """获取调整边缘"""
        win_x = self.root.winfo_x()
        win_y = self.root.winfo_y()
        win_w = self.root.winfo_width()
        win_h = self.root.winfo_height()
        
        edge_size = 5
        
        left = abs(x - win_x) < edge_size
        right = abs(x - (win_x + win_w)) < edge_size
        top = abs(y - win_y) < edge_size
        bottom = abs(y - (win_y + win_h)) < edge_size
        
        if top and left:
            return "nw"
        elif top and right:
            return "ne"
        elif bottom and left:
            return "sw"
        elif bottom and right:
            return "se"
        elif top:
            return "n"
        elif bottom:
            return "s"
        elif left:
            return "w"
        elif right:
            return "e"
        
        return None
    
    def _set_resize_cursor(self, edge):
        """设置调整光标"""
        cursors = {
            "nw": "top_left_corner",
            "ne": "top_right_corner",
            "sw": "bottom_left_corner",
            "se": "bottom_right_corner",
            "n": "top_side",
            "s": "bottom_side",
            "w": "left_side",
            "e": "right_side"
        }
        self.root.config(cursor=cursors.get(edge, ""))
    
    def _resize_window(self, dx, dy):
        """调整窗口大小"""
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        
        new_x, new_y, new_w, new_h = x, y, w, h
        
        if "e" in self.window_state.resize_edge:
            new_w = max(150, w + dx)
        if "w" in self.window_state.resize_edge:
            new_w = max(150, w - dx)
            new_x = x + dx
        if "s" in self.window_state.resize_edge:
            new_h = max(self.min_window_height, h + dy)
            self.window_height = new_h
        if "n" in self.window_state.resize_edge:
            new_h = max(self.min_window_height, h - dy)
            new_y = y + dy
            self.window_height = new_h
        
        new_h = min(new_h, self.max_window_height)
        self.root.geometry(f"{int(new_w)}x{int(new_h)}+{int(new_x)}+{int(new_y)}")
    
    def _get_smart_position(self, x, y):
        """智能定位窗口位置（支持多显示器）"""
        # 获取鼠标所在的显示器
        monitor = User32.get_monitor_for_point(x, y)
        left, top, screen_width, screen_height = monitor
        
        # 计算屏幕实际宽高
        monitor_width = screen_width - left
        monitor_height = screen_height - top
        
        offset_x = 3
        offset_y = 3
        
        new_x = x + offset_x
        new_y = y + offset_y
        
        # 检查是否超出当前显示器右边界
        if new_x + self.window_width > screen_width:
            new_x = x - self.window_width - offset_x
        
        # 检查是否超出当前显示器下边界
        if new_y + self.window_height > screen_height:
            new_y = y - self.window_height - offset_y
        
        # 确保不超出当前显示器左边界
        if new_x < left:
            new_x = left + offset_x
        
        # 确保不超出当前显示器上边界
        if new_y < top:
            new_y = top + offset_y
        
        return new_x, new_y
    
    # ==================== 内容更新方法 ====================
    
    def update_selected_text(self, text: str):
        """更新选中内容"""
        # 限制文本长度
        max_length = self.settings_manager.get("max_input_length", 200)
        text = limit_text_length(text, max_length)
        
        # 隐藏图片，显示翻译容器
        self.icon_label.place_forget()
        self.container.place(relx=0, rely=0, relwidth=1, relheight=1)
        
        # 清空并更新
        self.selected_text.delete(1.0, tk.END)
        self.translation_text.delete(1.0, tk.END)
        self.selected_text.insert(tk.END, text)
        
        # 调用翻译
        if text.strip():
            self._translate_text(text.strip())
        
        # 更新窗口高度
        self._update_window_height()
    
    def clear_content(self):
        """清空内容"""
        self.selected_text.delete(1.0, tk.END)
        self.translation_text.delete(1.0, tk.END)
        
        # 隐藏翻译容器，显示图片
        self.container.place_forget()
        self.icon_label.pack(fill=tk.BOTH, expand=True)
        
        self.window_height = self.min_window_height
        self.root.geometry(f"{self.window_width}x{self.window_height}")
    
    def _translate_text(self, text: str):
        """翻译文本"""
        # 翻译开始，显示旋转箭头
        self.window_manager.start_spinner()
        
        def on_translation_result(result: TranslationResult):
            # 翻译完成，停止旋转箭头
            self.window_manager.stop_spinner()
            
            if result.success:
                self.current_translation = result.text
                # 在主线程中显示翻译窗口
                self.root.clipboard_clear()  # 先清空剪贴板
                
                # 翻译既复制原文和译文
                try:
                    self.root.clipboard_clear()  # 先清空剪贴板
                    clipboard_content = ""
                    
                    # 翻译既复制原文
                    if self.settings_manager.get("copy_source_on_translate", False):
                        clipboard_content += text + "\n"
                    
                    # 翻译既复制译文
                    if self.settings_manager.get("copy_target_on_translate", True):
                        clipboard_content += result.text
                    
                    # 只有当剪贴板内容不为空时才设置
                    if clipboard_content:
                        self.root.clipboard_append(clipboard_content)
                except Exception as e:
                    print(f"设置剪贴板失败: {e}")
                
                # 在主线程中显示翻译窗口
                self.root.after(0, lambda: self._show_translation_result(result))
                
                # 翻译既阅读原文
                if self.settings_manager.get("read_source_on_translate", False):
                    self.root.after(300, lambda: self.translator.speak_source_text(text))
                
                # 翻译既阅读译文
                if self.settings_manager.get("read_target_on_translate", False):
                    delay = 1000 if self.settings_manager.get("read_source_on_translate", False) else 300
                    self.root.after(delay, lambda: self.translator.speak_translation(result.text))
            else:
                # 在主线程中显示错误消息
                self.root.after(0, lambda: self._show_translation_error(result.error))
        
        # 只在文本不为空时进行翻译
        if text.strip():
            self.translator.translate(text, on_translation_result)
        else:
            # 显示无法获取翻译内容的提示（确保在主线程中）
            self.root.after(0, lambda: self.window_manager.show_message("无法获取翻译内容", duration=3))
            # 停止旋转箭头
            self.window_manager.stop_spinner()
    
    def _show_translation_result(self, result: TranslationResult):
        """显示翻译结果窗口"""
        # 获取鼠标位置
        mouse_x, mouse_y = User32.get_cursor_pos()
        
        # 使用窗口管理器显示翻译窗口
        self.window_manager.show_translation(
            source_text=self.current_source_text,
            translated_text=result.text,
            x=mouse_x,
            y=mouse_y
        )
    
    def _show_translation_error(self, error: str):
        """显示翻译错误"""
        try:
            def show_error_message():
                # 直接生成悬浮窗显示错误信息
                self.window_manager.show_translation(
                    source_text="翻译失败",
                    translated_text=error,
                    x=self.root.winfo_pointerx(),
                    y=self.root.winfo_pointery()
                )
            
            # 在主线程中执行
            self.root.after(0, show_error_message)
            print(f"翻译错误：{error}")
        except Exception as e:
            print(f"显示错误消息失败：{e}")
            # 只打印错误，不弹出消息框，防止程序崩溃
    
    def _on_translation_window_close(self):
        """翻译窗口关闭回调"""
        print("翻译窗口已关闭")
        # 清空当前翻译内容
        self.current_source_text = ""
        self.current_translation = ""
    
    def _update_translation_result(self, text: str):
        """更新翻译结果"""
        self.translation_text.delete(1.0, tk.END)
        self.translation_text.insert(tk.END, text)
        self._update_window_height()
    
    def _update_window_height(self):
        """更新窗口高度"""
        self.translation_text.update_idletasks()
        
        translation_index = self.translation_text.index(tk.END)
        translation_lines = int(translation_index.split('.')[0]) - 1
        
        estimated_line_height = 18
        base_height = self.min_window_height
        fixed_selected_height = 2 * estimated_line_height
        translation_height = translation_lines * estimated_line_height
        margin = 30
        
        required_height = base_height + fixed_selected_height + translation_height + margin
        new_height = max(self.min_window_height, min(required_height, self.max_window_height))
        
        if abs(new_height - self.window_height) > 5:
            self.window_height = new_height
            self.root.geometry(f"{self.window_width}x{self.window_height}")
    
    # ==================== 设置管理方法 ====================
    
    def open_settings(self, icon=None, item=None):
        """打开设置窗口"""
        self.root.after(0, self._open_settings_window)
    
    def _open_settings_window(self):
        """打开设置窗口"""
        settings_window = SettingsWindow(self, self.settings_manager, self.translator)
    
    def open_history(self, icon=None, item=None):
        """打开历史记录窗口"""
        self.root.after(0, self._open_history_window)
    
    def _open_history_window(self):
        """打开历史记录窗口"""
        history_window = HistoryWindow(self, self.history_manager)
    
    def restart_shortcut_listener(self):
        """
        重启快捷键监听
        """
        # 更新快捷键
        wake_key = self.settings_manager.get("wake_key", "F2")
        screenshot_key = self.settings_manager.get("screenshot_hotkey", "F3")
        self.keyboard_listener.set_shortcut(wake_key)
        self.keyboard_listener.set_screenshot_shortcut(screenshot_key)
        # 只更新快捷键，不重启监听器，因为我们使用的是动态热键监听
    
    def update_shortcut(self, new_shortcut: str):
        """
        更新快捷键并立即生效
        
        Args:
            new_shortcut: 新的快捷键
        """
        # 保存新的快捷键到设置
        self.settings_manager.set("wake_key", new_shortcut)
        self.settings_manager.save()
        # 更新并重启监听器
        self.keyboard_listener.set_shortcut(new_shortcut)
        self.keyboard_listener.restart()
    

    
    def _set_opacity(self, opacity: float):
        """设置透明度"""
        # 在主线程中执行设置操作
        self.root.after(0, lambda: self.settings_manager.set("opacity", opacity))
        self.root.after(0, lambda: self._apply_opacity(opacity))
    
    def _apply_opacity(self, opacity: float):
        """应用透明度设置"""
        self.window_state.target_opacity = opacity
        self.window_state.current_opacity = opacity
        self.root.attributes("-alpha", opacity)
    
    def _set_bg_color(self, color: str):
        """设置背景颜色"""
        # 在主线程中执行设置操作
        self.root.after(0, lambda: self.settings_manager.set("bg_color", color))
        self.root.after(0, lambda: self._apply_bg_color(color))
    
    def _apply_bg_color(self, color: str):
        """应用背景颜色设置"""
        self.root.configure(bg=color)
        self.container.configure(bg=color)
        self.selected_text_frame.configure(bg=color)
        self.selected_text.configure(bg="#E3F2FD")  # 保持高亮背景
        self.translation_frame.configure(bg=color)
        self.translation_text.configure(bg="#E8F5E9")  # 保持高亮背景
    
    # ==================== 应用生命周期方法 ====================
    
    def exit_app(self, icon=None, item=None):
        """退出应用"""
        self.window_state.running = False
        self.keyboard_listener.stop()
        self.tray_manager.stop()
        # 停止窗口管理器
        self.window_manager.stop()
        self.root.destroy()
    
    def run(self):
        """运行应用"""
        # 启动鼠标跟随线程
        self.window_manager.start_mouse_follow()
        # 运行主循环
        self.root.mainloop()


def main():
    """主函数"""
    try:
        # 创建并运行悬浮窗
        app = FloatingWindow()
        app.run()
    except Exception as e:
        import traceback
        print(f"应用启动失败：{e}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
