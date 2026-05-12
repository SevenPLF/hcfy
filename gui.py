"""
GUI 界面组件模块
负责悬浮窗、设置窗口、下载进度窗口等 GUI 组件
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser
from typing import Optional, Callable, Dict, Any
import threading
import time
import os

from models import Settings, TranslateMode
from utils import User32, smooth_step, limit_text_length, calculate_distance





class SettingsWindow:
    """设置窗口类"""
    
    def __init__(self, parent, settings_manager, translator):
        """
        初始化设置窗口
        
        Args:
            parent: 父窗口（FloatingWindow 实例）
            settings_manager: 设置管理器
            translator: 翻译器
        """
        self.parent = parent
        self.settings_manager = settings_manager
        self.translator = translator
        self.settings = settings_manager.settings.to_dict().copy()
        self.temp_settings = settings_manager.settings.to_dict().copy()
        
        # 内容区域引用字典，用于滚动定位 - 提前初始化
        self.content_sections = {}
        
        # 创建窗口 - 正常风格
        self.window = tk.Toplevel(parent.root)
        self.window.title("设置中心")
        self.window.geometry("1000x700")
        self.window.resizable(True, True)
        # 只在显示时临时置顶，其他时候不置顶
        self.window.configure(bg="#f5f5f5")  # 正常浅灰色背景
        
        # 初始化
        self._init_settings_data()
        self._create_main_layout()
        
        # 绑定关闭事件
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)
        
        # 显示窗口时临时置顶，2秒后取消置顶
        self._show_with_temporary_topmost()
    
    def _show_with_temporary_topmost(self):
        """显示窗口时临时置顶，一段时间后取消置顶"""
        # 显示时置顶
        self.window.attributes("-topmost", True)
        self.window.lift()
        
        # 2秒后取消置顶
        self.window.after(2000, lambda: self.window.attributes("-topmost", False))
    
    def _init_settings_data(self):
        """初始化设置数据"""
        default_settings = {
            "wake_key": "F2",
            "opacity": 0.5,
            "bg_color": "lightblue",
            "font": "Arial",
            "font_bold": False,
            "translate_mode": "baidu",
            "copy_on_translate": True,
            "max_input_length": 200,
            "baidu_appid": "",
            "baidu_appkey": "",
            "baidu_endpoint": "http://api.fanyi.baidu.com",
            "baidu_path": "/api/trans/vip/translate",
            "netease_appid": "",
            "netease_appkey": "",
            "netease_endpoint": "",
            "netease_path": "",
            "show_source": True  # 是否显示原文，默认显示
        }
        
        for key, value in default_settings.items():
            if key not in self.settings:
                self.settings[key] = value
                self.temp_settings[key] = value
    
    def _create_main_layout(self):
        """创建主布局"""
        # 顶部工具栏
        self._create_toolbar()
        
        # 主容器 - 正常风格
        main_frame = tk.Frame(self.window, bg="#f5f5f5")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 左侧菜单 - 正常风格，改为点击跳转
        self.left_menu = tk.Frame(
            main_frame, bg="white", width=200, relief="solid", borderwidth=1
        )
        self.left_menu.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        self.left_menu.pack_propagate(False)
        
        # 右侧内容区 - 所有内容在同一个画布上，带滚动条
        # 创建滚动条容器
        right_scroll_frame = tk.Frame(main_frame, bg="white", relief="solid", borderwidth=1)
        right_scroll_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 创建垂直滚动条 - 正常风格
        v_scrollbar = tk.Scrollbar(right_scroll_frame, orient=tk.VERTICAL)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建画布 - 正常风格
        self.right_canvas = tk.Canvas(
            right_scroll_frame, 
            bg="white",
            yscrollcommand=v_scrollbar.set
        )
        self.right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        v_scrollbar.config(command=self.right_canvas.yview)
        
        # 创建右侧内容区框架，作为画布的内容 - 正常风格
        self.right_content = tk.Frame(self.right_canvas, bg="white")
        
        # 将内容区框架添加到画布
        self.canvas_window = self.right_canvas.create_window(
            (0, 0), 
            window=self.right_content, 
            anchor="nw",
            tags="right_content"
        )
        
        # 绑定滚动事件
        def on_configure(event):
            # 更新画布尺寸
            self.right_canvas.configure(scrollregion=self.right_canvas.bbox("all"))
            # 更新内容区宽度
            self.right_canvas.itemconfig(self.canvas_window, width=event.width)
        
        def on_mousewheel(event):
            # 鼠标滚轮滚动
            self.right_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        # 绑定配置变化事件
        self.right_content.bind("<Configure>", on_configure)
        self.right_canvas.bind("<Configure>", on_configure)
        
        # 绑定鼠标滚轮事件
        self.right_canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        # 菜单标题 - 正常风格
        menu_title = tk.Label(
            self.left_menu, 
            text="设置分类", 
            font=("Microsoft YaHei", 13, "bold"), 
            bg="#2e8b57", fg="white", height=2
        )
        menu_title.pack(fill=tk.X)
        
        # 菜单项 - 改为点击跳转
        self.menu_items = [
            ("快捷键设置", "wake_key"),
            ("外观设置", "appearance"),
            ("截图设置", "screenshot"),
            ("字体设置", "font"),
            ("翻译模型", "translation_model"),
            ("翻译与朗读", "translation_tts"),
            ("高级设置", "advanced")
        ]
        
        # 创建菜单按钮 - 改为点击跳转
        for text, section_id in self.menu_items:
            btn = tk.Button(
                self.left_menu,
                text=text,
                command=lambda id=section_id: self._scroll_to_section(id),
                bg="white",
                fg="#333333",
                font=("Microsoft YaHei", 10),
                anchor=tk.W,
                width=20,
                height=2,
                relief="flat",
                activebackground="#e6f2ff",
                activeforeground="#2196f3"
            )
            btn.pack(fill=tk.X, padx=0, pady=0)
        
        # 显示所有内容
        self._show_all_settings()
    
    def _scroll_to_section(self, section_id):
        """滚动到指定内容区域"""
        if section_id in self.content_sections:
            section_frame = self.content_sections[section_id]
            # 获取该区域在画布中的位置
            y = section_frame.winfo_y()
            # 滚动到该位置
            self.right_canvas.yview_moveto(y / self.right_content.winfo_height())
    
    def _show_all_settings(self):
        """显示所有设置内容"""
        # 显示所有设置内容，每个内容之间用分割线分隔
        self._show_wake_key_settings()
        
        # 添加分割线
        separator = ttk.Separator(self.right_content, orient='horizontal')
        separator.pack(fill=tk.X, padx=20, pady=20)
        
        self._show_appearance_settings()
        
        # 添加分割线
        separator = ttk.Separator(self.right_content, orient='horizontal')
        separator.pack(fill=tk.X, padx=20, pady=20)
        
        self._show_screenshot_settings()
        
        # 添加分割线
        separator = ttk.Separator(self.right_content, orient='horizontal')
        separator.pack(fill=tk.X, padx=20, pady=20)
        
        self._show_font_settings()
        
        # 添加分割线
        separator = ttk.Separator(self.right_content, orient='horizontal')
        separator.pack(fill=tk.X, padx=20, pady=20)
        
        self._show_translation_model_settings()
        
        # 添加分割线
        separator = ttk.Separator(self.right_content, orient='horizontal')
        separator.pack(fill=tk.X, padx=20, pady=20)
        
        self._show_translation_tts_settings()
        
        # 添加分割线
        separator = ttk.Separator(self.right_content, orient='horizontal')
        separator.pack(fill=tk.X, padx=20, pady=20)
        
        self._show_advanced_settings()
    
    def _create_toolbar(self):
        """创建顶部工具栏 - 正常风格"""
        toolbar = tk.Frame(self.window, bg="#e0e0e0", height=50)
        toolbar.pack(fill=tk.X, padx=10, pady=(10, 0))
        toolbar.pack_propagate(False)
        
        # 标题 - 正常风格
        title_label = tk.Label(
            toolbar, 
            text="设置中心", 
            font=("Microsoft YaHei", 16, "bold"), 
            bg="#e0e0e0", fg="#333333"
        )
        title_label.pack(side=tk.LEFT, padx=20)
        
        # 右侧按钮组 - 正常风格
        btn_frame = tk.Frame(toolbar, bg="#e0e0e0")
        btn_frame.pack(side=tk.RIGHT, padx=20)
        
        # 按钮 - 正常风格
        buttons = [
            ("导入设置", self._import_settings, "#2196f3"),
            ("导出设置", self._export_settings, "#4caf50"),
            ("恢复默认", self._reset_to_default, "#ff9800"),
            ("应用", self._apply_all_settings, "#2e8b57"),
            ("保存并关闭", self._save_and_close, "#007bff")
        ]
        
        for text, command, bg_color in buttons:
            btn = tk.Button(
                btn_frame, 
                text=text,
                command=command,
                bg=bg_color, fg="white", 
                font=("Microsoft YaHei", 10),
                width=10 if text != "保存并关闭" else 12, 
                height=1, relief="flat",
                activebackground=self._darker_color(bg_color)
            )
            btn.pack(side=tk.LEFT, padx=5)
    
    def _darker_color(self, hex_color: str) -> str:
        """生成较深的颜色"""
        hex_color = hex_color.lstrip('#')
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r, g, b = max(0, r - 30), max(0, g - 30), max(0, b - 30)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def _clear_right_content(self):
        """清空右侧内容区"""
        for widget in self.right_content.winfo_children():
            widget.destroy()
        self.content_sections.clear()
    
    def _show_wake_key_settings(self):
        """显示快捷键设置"""
        # 标题 - 统一样式
        title_frame = tk.Frame(self.right_content, bg="#f8f9fa", height=45)
        title_frame.pack(fill=tk.X, padx=20, pady=10)
        title = tk.Label(
            title_frame, 
            text="快捷键设置", 
            font=("Microsoft YaHei", 14, "bold"), 
            bg="#f8f9fa", fg="#212529"
        )
        title.pack(anchor=tk.W, padx=20, pady=12)
        
        # 内容区 - 记录引用，统一边距
        content_frame = tk.Frame(self.right_content, bg="white", padx=40, pady=25)
        content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_sections["wake_key"] = content_frame
        
        # 设置分组，使用LabelFrame统一分组样式
        shortcut_frame = tk.LabelFrame(
            content_frame, 
            text="翻译快捷键设置", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        shortcut_frame.pack(fill=tk.X, pady=10)
        
        # 快捷键设置 - 使用Grid布局，统一对齐
        tk.Label(
            shortcut_frame, 
            text="翻译快捷键", 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=15, 
            anchor=tk.E
        ).grid(row=0, column=0, pady=10, sticky=tk.E)
        
        # 控件容器
        control_frame = tk.Frame(shortcut_frame, bg="white")
        control_frame.grid(row=0, column=1, pady=10, padx=(15, 0), sticky=tk.W)
        
        # 当前快捷键显示
        current_key = self.temp_settings.get("wake_key", "F2")
        key_var = tk.StringVar(value=current_key)
        
        # 显示当前快捷键的标签，不可编辑 - 统一样式
        key_display = tk.Label(
            control_frame, 
            textvariable=key_var, 
            width=35, 
            font=("Microsoft YaHei", 11), 
            relief="solid", 
            borderwidth=1, 
            highlightbackground="#ced4da",
            bg="#f8f9fa",
            fg="#495057",
            anchor=tk.W,
            padx=10
        )
        key_display.pack(side=tk.LEFT, padx=(0, 15))
        
        # 监听状态
        is_listening = [False]
        
        # 按键记录
        pressed_keys = []
        
        # 开始监听按钮
        def start_listening():
            if not is_listening[0]:
                is_listening[0] = True
                pressed_keys.clear()
                key_var.set("正在监听... 按下您要设置的快捷键组合")
                status_label.config(text="请按下您要设置的快捷键组合（最多3个按键）", fg="#2196f3")
                
                # 绑定键盘事件
                def on_key_press(event):
                    if not is_listening[0]:
                        return
                    
                    # 按键映射
                    key_map = {
                        "Control_L": "ctrl",
                        "Control_R": "ctrl",
                        "Shift_L": "shift",
                        "Shift_R": "shift",
                        "Alt_L": "alt",
                        "Alt_R": "alt",
                        "space": "space",
                        "Return": "enter",
                        "Escape": "esc"
                    }
                    
                    # 获取按键名称
                    key_name = key_map.get(event.keysym, event.keysym)
                    
                    # 转换为小写
                    key_name = key_name.lower()
                    
                    # 只添加一次
                    if key_name not in pressed_keys:
                        pressed_keys.append(key_name)
                    
                    # 最多支持3个按键
                    if len(pressed_keys) > 3:
                        pressed_keys.pop(0)
                    
                    # 更新显示
                    key_var.set("+" .join(pressed_keys))
                
                def on_key_release(event):
                    if not is_listening[0]:
                        return
                    
                    # 结束监听
                    is_listening[0] = False
                    
                    # 移除绑定
                    self.window.unbind("<KeyPress>")
                    self.window.unbind("<KeyRelease>")
                    
                    if pressed_keys:
                        # 保存快捷键
                        new_key = "+" .join(sorted(pressed_keys, key=lambda k: {"ctrl": 0, "shift": 1, "alt": 2}.get(k, 3)))
                        key_var.set(new_key)
                        self.temp_settings["wake_key"] = new_key
                        status_label.config(text=f"当前快捷键：{new_key} (需重启监听生效)", fg="#666666")
                    else:
                        # 恢复原快捷键
                        key_var.set(self.temp_settings.get("wake_key", "F2"))
                        status_label.config(text=f"当前快捷键：{self.temp_settings.get('wake_key', 'F2')}", fg="#666666")
                
                # 绑定按键事件
                self.window.bind("<KeyPress>", on_key_press)
                self.window.bind("<KeyRelease>", on_key_release)
        
        listen_btn = tk.Button(
            control_frame, 
            text="设置快捷键", 
            command=start_listening,
            bg="#007bff",
            fg="white",
            font=("Microsoft YaHei", 11),
            relief="flat",
            padx=15,
            pady=5,
            activebackground="#0056b3",
            cursor="hand2"
        )
        listen_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        # 状态提示 - 统一样式
        status_label = tk.Label(
            control_frame, 
            text=f"当前快捷键：{current_key}", 
            font=("Microsoft YaHei", 10), 
            fg="#6c757d", 
            bg="white"
        )
        status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 提示信息
        tip_frame = tk.Frame(content_frame, bg="white")
        tip_frame.pack(fill=tk.X, pady=10)
        tip = tk.Label(
            tip_frame, 
            text="提示：支持最多3个按键的组合，如：ctrl+shift+F2", 
            font=("Microsoft YaHei", 10), 
            fg="#666666", bg="white", anchor=tk.W
        )
        tip.pack(padx=(140, 0))
        
        tip2 = tk.Label(
            tip_frame, 
            text="使用说明：点击'设置快捷键'按钮，然后按下您想要设置的快捷键组合，松开按键后自动保存", 
            font=("Microsoft YaHei", 10), 
            fg="#666666", bg="white", anchor=tk.W
        )
        tip2.pack(padx=(140, 0), pady=(5, 0))
        
        # ========== 截图快捷键设置 ==========
        screenshot_frame = tk.LabelFrame(
            content_frame, 
            text="截图快捷键设置", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        screenshot_frame.pack(fill=tk.X, pady=15)
        
        tk.Label(
            screenshot_frame, 
            text="截图快捷键", 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=15, 
            anchor=tk.E
        ).grid(row=0, column=0, pady=10, sticky=tk.E)
        
        sc_control_frame = tk.Frame(screenshot_frame, bg="white")
        sc_control_frame.grid(row=0, column=1, pady=10, padx=(15, 0), sticky=tk.W)
        
        current_sc_key = self.temp_settings.get("screenshot_hotkey", "F3")
        sc_key_var = tk.StringVar(value=current_sc_key)
        
        sc_key_display = tk.Label(
            sc_control_frame, 
            textvariable=sc_key_var, 
            width=35, 
            font=("Microsoft YaHei", 11), 
            relief="solid", 
            borderwidth=1, 
            highlightbackground="#ced4da",
            bg="#f8f9fa",
            fg="#495057",
            anchor=tk.W,
            padx=10
        )
        sc_key_display.pack(side=tk.LEFT, padx=(0, 15))
        
        sc_is_listening = [False]
        sc_pressed_keys = []
        
        def start_sc_listening():
            if not sc_is_listening[0]:
                sc_is_listening[0] = True
                sc_pressed_keys.clear()
                sc_key_var.set("正在监听... 按下您要设置的快捷键组合")
                sc_status_label.config(text="请按下您要设置的快捷键组合（最多3个按键）", fg="#2196f3")
                
                def on_sc_key_press(event):
                    if not sc_is_listening[0]:
                        return
                    key_map = {
                        "Control_L": "ctrl", "Control_R": "ctrl",
                        "Shift_L": "shift", "Shift_R": "shift",
                        "Alt_L": "alt", "Alt_R": "alt",
                        "space": "space", "Return": "enter", "Escape": "esc"
                    }
                    key_name = key_map.get(event.keysym, event.keysym).lower()
                    if key_name not in sc_pressed_keys:
                        sc_pressed_keys.append(key_name)
                    if len(sc_pressed_keys) > 3:
                        sc_pressed_keys.pop(0)
                    sc_key_var.set("+".join(sc_pressed_keys))
                
                def on_sc_key_release(event):
                    if not sc_is_listening[0]:
                        return
                    sc_is_listening[0] = False
                    self.window.unbind("<KeyPress>")
                    self.window.unbind("<KeyRelease>")
                    if sc_pressed_keys:
                        new_key = "+".join(sorted(sc_pressed_keys, key=lambda k: {"ctrl": 0, "shift": 1, "alt": 2}.get(k, 3)))
                        sc_key_var.set(new_key)
                        self.temp_settings["screenshot_hotkey"] = new_key
                        sc_status_label.config(text=f"当前快捷键：{new_key} (需重启监听生效)", fg="#666666")
                    else:
                        sc_key_var.set(self.temp_settings.get("screenshot_hotkey", "F3"))
                        sc_status_label.config(text=f"当前快捷键：{self.temp_settings.get('screenshot_hotkey', 'F3')}", fg="#666666")
                
                self.window.bind("<KeyPress>", on_sc_key_press)
                self.window.bind("<KeyRelease>", on_sc_key_release)
        
        sc_listen_btn = tk.Button(
            sc_control_frame, 
            text="设置快捷键", 
            command=start_sc_listening,
            bg="#007bff",
            fg="white",
            font=("Microsoft YaHei", 11),
            relief="flat",
            padx=15,
            pady=5,
            activebackground="#0056b3",
            cursor="hand2"
        )
        sc_listen_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        sc_status_label = tk.Label(
            sc_control_frame, 
            text=f"当前快捷键：{current_sc_key}", 
            font=("Microsoft YaHei", 10), 
            fg="#6c757d", 
            bg="white"
        )
        sc_status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
    
    def _show_appearance_settings(self):
        """
        显示外观设置
        """
        # 标题 - 统一样式
        title_frame = tk.Frame(self.right_content, bg="#f8f9fa", height=45)
        title_frame.pack(fill=tk.X, padx=20, pady=10)
        title = tk.Label(
            title_frame, 
            text="外观设置", 
            font=("Microsoft YaHei", 14, "bold"), 
            bg="#f8f9fa", fg="#212529"
        )
        title.pack(anchor=tk.W, padx=20, pady=12)
        
        # 内容区 - 记录引用，统一边距
        content_frame = tk.Frame(
            self.right_content, bg="white", padx=40, pady=25
        )
        content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_sections["appearance"] = content_frame
        
        # 预设颜色列表
        preset_colors = [
            '#E3F2FD', '#E8F5E9', '#FFF3E0', '#FCE4EC', '#F3E5F5',
            '#E0F7FA', '#F1F8E9', '#FFFDE7', '#FFEBEE', '#E8EAF6',
            '#FFFFFF', '#F5F5F5', '#E0E0E0', '#BDBDBD', '#9E9E9E'
        ]
        
        # 原文区背景颜色设置 - 统一样式
        source_frame = tk.LabelFrame(
            content_frame, 
            text="原文区域", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        source_frame.pack(fill=tk.X, pady=15)
        
        tk.Label(
            source_frame, text="背景颜色:", 
            font=("Microsoft YaHei", 11), 
            bg="white", width=12, anchor=tk.E
        ).grid(row=0, column=0, pady=5, padx=10)
        
        source_color_var = tk.StringVar(
            value=self.temp_settings.get("source_bg_color", '#E3F2FD')
        )
        
        # 原文颜色选择按钮网格
        source_color_frame = tk.Frame(source_frame, bg="white")
        source_color_frame.grid(row=0, column=1, padx=10, pady=5, sticky=tk.W)
        
        # 原文预设颜色按钮
        for i, color in enumerate(preset_colors):
            row = i // 5
            col = i % 5
            btn = tk.Button(
                source_color_frame,
                bg=color,
                width=3,
                height=2,
                relief="solid",
                borderwidth=2,
                command=lambda c=color: [
                    source_color_var.set(c),
                    self._preview_appearance(
                        c, 
                        self.temp_settings.get("translated_bg_color", '#E8F5E9')
                    )
                ]
            )
            btn.grid(row=row, column=col, padx=2, pady=2)
        
        # 原文自定义颜色按钮
        def source_custom_color():
            color = colorchooser.askcolor(color=source_color_var.get())[1]
            if color:
                source_color_var.set(color)
                self._preview_appearance(
                    source_color_var.get(), 
                    self.temp_settings.get("translated_bg_color", '#E8F5E9')
                )
        
        source_custom_btn = tk.Button(
            source_color_frame,
            text="自定义",
            font=("Microsoft YaHei", 9),
            width=12,
            height=2,
            bg="white",
            relief="solid",
            borderwidth=2,
            command=source_custom_color
        )
        source_custom_btn.grid(row=(len(preset_colors) + 4) // 5, column=0, columnspan=5, padx=2, pady=5)
        
        # 原文颜色预览
        source_preview_frame = tk.Frame(source_frame, bg="white", padx=10)
        source_preview_frame.grid(row=0, column=2, padx=10, pady=5, sticky=tk.N)
        
        source_preview_label = tk.Label(
            source_preview_frame,
            text="预览",
            font=("Microsoft YaHei", 10),
            bg=source_color_var.get(),
            width=15,
            height=5,
            relief="solid",
            borderwidth=1
        )
        source_preview_label.pack(pady=5)
        
        source_color_var.trace_add("write", lambda *args: source_preview_label.config(bg=source_color_var.get()))
        
        # 翻译区背景颜色设置 - 统一样式
        translated_frame = tk.LabelFrame(
            content_frame, 
            text="翻译区域", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        translated_frame.pack(fill=tk.X, pady=15)
        
        tk.Label(
            translated_frame, text="背景颜色:", 
            font=("Microsoft YaHei", 11), 
            bg="white", width=12, anchor=tk.E
        ).grid(row=0, column=0, pady=5, padx=10)
        
        translated_color_var = tk.StringVar(
            value=self.temp_settings.get("translated_bg_color", '#E8F5E9')
        )
        
        # 翻译颜色选择按钮网格
        translated_color_frame = tk.Frame(translated_frame, bg="white")
        translated_color_frame.grid(row=0, column=1, padx=10, pady=5, sticky=tk.W)
        
        # 翻译预设颜色按钮
        for i, color in enumerate(preset_colors):
            row = i // 5
            col = i % 5
            btn = tk.Button(
                translated_color_frame,
                bg=color,
                width=3,
                height=2,
                relief="solid",
                borderwidth=2,
                command=lambda c=color: [
                    translated_color_var.set(c),
                    self._preview_appearance(
                        self.temp_settings.get("source_bg_color", '#E3F2FD'), 
                        c
                    )
                ]
            )
            btn.grid(row=row, column=col, padx=2, pady=2)
        
        # 翻译自定义颜色按钮
        def translated_custom_color():
            color = colorchooser.askcolor(color=translated_color_var.get())[1]
            if color:
                translated_color_var.set(color)
                self._preview_appearance(
                    self.temp_settings.get("source_bg_color", '#E3F2FD'), 
                    translated_color_var.get()
                )
        
        translated_custom_btn = tk.Button(
            translated_color_frame,
            text="自定义",
            font=("Microsoft YaHei", 9),
            width=12,
            height=2,
            bg="white",
            relief="solid",
            borderwidth=2,
            command=translated_custom_color
        )
        translated_custom_btn.grid(row=(len(preset_colors) + 4) // 5, column=0, columnspan=5, padx=2, pady=5)
        
        # 翻译颜色预览
        translated_preview_frame = tk.Frame(translated_frame, bg="white", padx=10)
        translated_preview_frame.grid(row=0, column=2, padx=10, pady=5, sticky=tk.N)
        
        translated_preview_label = tk.Label(
            translated_preview_frame,
            text="预览",
            font=("Microsoft YaHei", 10),
            bg=translated_color_var.get(),
            width=15,
            height=5,
            relief="solid",
            borderwidth=1
        )
        translated_preview_label.pack(pady=5)
        
        translated_color_var.trace_add("write", lambda *args: translated_preview_label.config(bg=translated_color_var.get()))
        
        # 显示原文设置
        show_source_frame = tk.LabelFrame(
            content_frame, 
            text="显示设置", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        show_source_frame.pack(fill=tk.X, pady=15)
        
        show_source_var = tk.BooleanVar(value=not self.temp_settings.get("show_source", True))
        show_source_checkbox = tk.Checkbutton(
            show_source_frame,
            text="仅显示译文（隐藏原文）",
            variable=show_source_var,
            font=("Microsoft YaHei", 11),
            bg="white",
            fg="#212529",
            command=lambda: self._update_temp_setting("show_source", not show_source_var.get())
        )
        show_source_checkbox.pack(anchor=tk.W, padx=10)
        
        # 翻译悬浮窗透明度设置
        trans_opacity_frame = tk.LabelFrame(
            content_frame, 
            text="翻译悬浮窗透明度", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        trans_opacity_frame.pack(fill=tk.X, pady=15)
        
        trans_opacity_var = tk.IntVar(
            value=self.temp_settings.get("translation_opacity", 85)
        )
        
        opacity_slider_frame = tk.Frame(trans_opacity_frame, bg="white")
        opacity_slider_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(
            opacity_slider_frame, text="透明度:", 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=12, 
            anchor=tk.E
        ).grid(row=0, column=0, pady=5, padx=(0, 15))
        
        opacity_scale = tk.Scale(
            opacity_slider_frame, 
            from_=30, 
            to=100, 
            orient=tk.HORIZONTAL, 
            variable=trans_opacity_var,
            font=("Microsoft YaHei", 10),
            bg="white",
            length=300,
            command=lambda v: self._update_temp_setting(
                "translation_opacity", trans_opacity_var.get()
            )
        )
        opacity_scale.grid(row=0, column=1, pady=5, sticky=tk.W)
        
        opacity_value_label = tk.Label(
            opacity_slider_frame, 
            text=f"{trans_opacity_var.get()}%", 
            font=("Microsoft YaHei", 11), 
            bg="white",
            fg="#495057",
            width=8,
            anchor=tk.CENTER,
            relief="solid",
            borderwidth=1,
            highlightbackground="#ced4da"
        )
        opacity_value_label.grid(row=0, column=2, pady=5, padx=(15, 0))
        
        def update_opacity_label(*args):
            opacity_value_label.config(text=f"{trans_opacity_var.get()}%")
            self._update_temp_setting("translation_opacity", trans_opacity_var.get())
        
        trans_opacity_var.trace_add("write", update_opacity_label)
        
        # 实时预览区
        preview_frame = tk.LabelFrame(
            content_frame, text="实时预览", padx=20, pady=20, bg="white"
        )
        preview_frame.pack(fill=tk.X, pady=20)
        
        # 创建模拟预览，显示原文和翻译区域
        preview_content_frame = tk.Frame(preview_frame, bg="white")
        preview_content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 模拟原文区域
        source_preview = tk.Label(
            preview_content_frame,
            text="这是一段原文示例\nThis is a source text example",
            font=("Microsoft YaHei", 10),
            bg=source_color_var.get(),
            fg="#0D47A1",
            padx=10,
            pady=10,
            relief="solid",
            borderwidth=1,
            justify=tk.LEFT
        )
        source_preview.pack(fill=tk.X, pady=(0, 5))
        
        # 模拟翻译区域
        translated_preview = tk.Label(
            preview_content_frame,
            text="这是一段译文示例\nThis is a translated text example",
            font=("Microsoft YaHei", 10),
            bg=translated_color_var.get(),
            fg="#1B5E20",
            padx=10,
            pady=10,
            relief="solid",
            borderwidth=1,
            justify=tk.LEFT
        )
        translated_preview.pack(fill=tk.X, pady=(5, 0))
        
        # 更新预览的函数
        def update_preview_labels():
            source_preview.config(bg=source_color_var.get())
            translated_preview.config(bg=translated_color_var.get())
        
        # 初始化预览
        self._preview_appearance(
            source_color_var.get(),
            translated_color_var.get()
        )
        
        # 保存设置
        def save_settings():
            self.temp_settings["source_bg_color"] = source_color_var.get()
            self.temp_settings["translated_bg_color"] = translated_color_var.get()
            self._apply_all_settings()
        
        # 保存按钮
        save_btn = tk.Button(
            content_frame,
            text="保存设置",
            font=("Microsoft YaHei", 11, "bold"),
            bg="#4CAF50",
            fg="white",
            relief="flat",
            padx=30,
            pady=10,
            command=save_settings
        )
        save_btn.pack(pady=20)
        
        # 绑定变量变化事件，实时更新设置
        source_color_var.trace_add("write", lambda *args: [
            self.temp_settings.update({"source_bg_color": source_color_var.get()}),
            update_preview_labels()
        ])
        translated_color_var.trace_add("write", lambda *args: [
            self.temp_settings.update({"translated_bg_color": translated_color_var.get()}),
            update_preview_labels()
        ])
    
    def _show_screenshot_settings(self):
        """显示截图设置"""
        title_frame = tk.Frame(self.right_content, bg="#f8f9fa", height=45)
        title_frame.pack(fill=tk.X, padx=20, pady=10)
        title = tk.Label(
            title_frame, 
            text="截图设置", 
            font=("Microsoft YaHei", 14, "bold"), 
            bg="#f8f9fa", fg="#212529"
        )
        title.pack(anchor=tk.W, padx=20, pady=12)
        
        content_frame = tk.Frame(
            self.right_content, bg="white", padx=40, pady=25
        )
        content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_sections["screenshot"] = content_frame
        
        # 保存路径设置
        save_path_frame = tk.LabelFrame(
            content_frame, 
            text="贴图保存路径", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        save_path_frame.pack(fill=tk.X, pady=15)
        
        tk.Label(
            save_path_frame, 
            text="保存文件夹:", 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=12, 
            anchor=tk.E
        ).grid(row=0, column=0, pady=10, sticky=tk.E)
        
        save_path_var = tk.StringVar(
            value=self.temp_settings.get("sticker_save_dir", "StickerFile")
        )
        
        path_entry = tk.Entry(
            save_path_frame, 
            textvariable=save_path_var, 
            width=40,
            font=("Microsoft YaHei", 11),
            bg="#f8f9fa",
            fg="#495057",
            relief="solid",
            borderwidth=1,
            highlightbackground="#ced4da"
        )
        path_entry.grid(row=0, column=1, pady=10, padx=(15, 10), sticky=tk.W)
        
        def browse_save_path():
            from tkinter import filedialog
            folder = filedialog.askdirectory(
                title="选择贴图保存文件夹",
                initialdir=os.path.join(os.path.dirname(os.path.abspath(__file__)), save_path_var.get())
            )
            if folder:
                save_path_var.set(folder)
                self._update_temp_setting("sticker_save_dir", folder)
        
        browse_btn = tk.Button(
            save_path_frame, 
            text="浏览...", 
            command=browse_save_path,
            bg="#6c757d",
            fg="white",
            font=("Microsoft YaHei", 10),
            relief="flat",
            padx=12,
            pady=5,
            activebackground="#5a6268",
            cursor="hand2"
        )
        browse_btn.grid(row=0, column=2, pady=10)
        
        path_entry.bind(
            "<KeyRelease>", 
            lambda e: self._update_temp_setting("sticker_save_dir", save_path_var.get())
        )
        
        tip_label = tk.Label(
            save_path_frame, 
            text="支持相对路径（如 StickerFile）或绝对路径", 
            font=("Microsoft YaHei", 9), 
            fg="#6c757d", 
            bg="white",
            anchor=tk.W
        )
        tip_label.grid(row=1, column=1, columnspan=2, padx=(15, 0), pady=(0, 5), sticky=tk.W)

        # 截图既复制
        copy_frame = tk.LabelFrame(
            content_frame, 
            text="截图行为", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        copy_frame.pack(fill=tk.X, pady=15)

        copy_clipboard_var = tk.BooleanVar(
            value=self.temp_settings.get("screenshot_copy_to_clipboard", False)
        )
        tk.Checkbutton(
            copy_frame, text="截图既复制到剪贴板", variable=copy_clipboard_var,
            font=("Microsoft YaHei", 11),
            bg="white",
            fg="#495057",
            command=lambda: self._update_temp_setting(
                "screenshot_copy_to_clipboard", copy_clipboard_var.get()
            )
        ).pack(anchor=tk.W, pady=8)
    
    def _preview_appearance(self, source_bg_color: str, translated_bg_color: str):
        """
        实时预览外观设置
        
        Args:
            source_bg_color: 原文区域背景颜色
            translated_bg_color: 翻译区域背景颜色
        """
        self.temp_settings["source_bg_color"] = source_bg_color
        self.temp_settings["translated_bg_color"] = translated_bg_color
        
        # 实时更新主窗口
        try:
            # 更新原文区域颜色
            if hasattr(self.parent, 'selected_text'):
                self.parent.selected_text.configure(bg=source_bg_color)
            if hasattr(self.parent, 'selected_text_frame'):
                self.parent.selected_text_frame.configure(bg=source_bg_color)
            
            # 更新翻译区域颜色
            if hasattr(self.parent, 'translation_text'):
                self.parent.translation_text.configure(bg=translated_bg_color)
            if hasattr(self.parent, 'translation_frame'):
                self.parent.translation_frame.configure(bg=translated_bg_color)
            
            # 更新模型状态标签颜色
    
        except Exception as e:
            print(f"预览外观设置失败：{e}")
    
    def _show_font_settings(self):
        """显示字体设置"""
        # 标题 - 统一样式
        title_frame = tk.Frame(self.right_content, bg="#f8f9fa", height=45)
        title_frame.pack(fill=tk.X, padx=20, pady=10)
        title = tk.Label(
            title_frame, 
            text="字体设置", 
            font=("Microsoft YaHei", 14, "bold"), 
            bg="#f8f9fa", fg="#212529"
        )
        title.pack(anchor=tk.W, padx=20, pady=12)
        
        # 内容区 - 统一样式，记录引用
        content_frame = tk.Frame(
            self.right_content, bg="white", padx=40, pady=25
        )
        content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_sections["font"] = content_frame
        
        # 字体设置 - 统一样式，使用LabelFrame分组
        font_frame = tk.LabelFrame(
            content_frame, 
            text="字体设置", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        font_frame.pack(fill=tk.X, pady=15)
        
        # 字体选择
        tk.Label(
            font_frame, 
            text="字体:", 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=15, 
            anchor=tk.E
        ).grid(row=0, column=0, pady=10)
        
        fonts = [
            "Arial", "SimHei", "SimSun", "KaiTi", 
            "FangSong", "Microsoft YaHei"
        ]
        font_var = tk.StringVar(
            value=self.temp_settings.get("font", "Arial")
        )
        font_menu = tk.OptionMenu(font_frame, font_var, *fonts)
        font_menu.config(
            width=20, 
            font=("Microsoft YaHei", 11),
            bg="#f8f9fa",
            fg="#495057",
            relief="solid",
            borderwidth=1,
            highlightbackground="#ced4da"
        )
        font_menu.grid(row=0, column=1, padx=15, pady=10, sticky=tk.W)
        
        # 加粗选项 - 统一样式
        bold_var = tk.BooleanVar(
            value=self.temp_settings.get("font_bold", False)
        )
        bold_check = tk.Checkbutton(
            font_frame, 
            text="加粗", 
            variable=bold_var,
            font=("Microsoft YaHei", 11),
            bg="white",
            fg="#495057",
            command=lambda: self._preview_font(
                font_var.get(), bold_var.get()
            )
        )
        bold_check.grid(row=1, column=1, padx=15, pady=10, sticky=tk.W)
        
        def on_font_change(*args):
            self._preview_font(font_var.get(), bold_var.get())
        
        font_var.trace_add("write", on_font_change)
        
        # 预览区
        preview_frame = tk.LabelFrame(
            content_frame, text="字体预览", padx=20, pady=20, bg="white"
        )
        preview_frame.pack(fill=tk.X, pady=20)
        
        self.font_preview_label = tk.Label(
            preview_frame,
            text="这是字体预览效果\nThis is a font preview",
            font=(
                self.temp_settings.get("font", "Arial"), 12,
                "bold" if self.temp_settings.get("font_bold", False) else "normal"
            ),
            bg="white"
        )
        self.font_preview_label.pack(
            fill=tk.BOTH, expand=True, padx=10, pady=10
        )
    
    def _preview_font(self, font_family: str, font_bold: bool):
        """实时预览字体设置"""
        self.temp_settings["font"] = font_family
        self.temp_settings["font_bold"] = font_bold
        
        # 更新预览标签
        if hasattr(self, 'font_preview_label'):
            font = (
                font_family, 12,
                "bold" if font_bold else "normal"
            )
            self.font_preview_label.config(font=font)
        
        # 实时更新主窗口
        try:
            font = (
                font_family, 9,
                "bold" if font_bold else "normal"
            )
            self.parent.selected_text.configure(font=font)
            self.parent.translation_text.configure(font=font)
        except Exception:
            pass
    
    def _show_translation_model_settings(self):
        """显示翻译模型设置"""
        # 标题 - 统一样式
        title_frame = tk.Frame(self.right_content, bg="#f8f9fa", height=45)
        title_frame.pack(fill=tk.X, padx=20, pady=10)
        title = tk.Label(
            title_frame, 
            text="翻译模型设置", 
            font=("Microsoft YaHei", 14, "bold"), 
            bg="#f8f9fa", fg="#212529"
        )
        title.pack(anchor=tk.W, padx=20, pady=12)
        
        # 内容区 - 记录引用，统一边距
        content_frame = tk.Frame(
            self.right_content, bg="white", padx=40, pady=25
        )
        content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_sections["translation_model"] = content_frame
        
        # API 配置 - 统一样式
        self.api_config_frame = tk.LabelFrame(
            content_frame, 
            text="百度翻译 API 配置", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        self.api_config_frame.pack(
            fill=tk.BOTH, expand=True, pady=15
        )
        
        # 百度 API 配置（只保留App ID和App Key）
        self.baidu_config = tk.Frame(self.api_config_frame, bg="white")
        
        self._create_api_config_entry(
            self.baidu_config, "App ID:", "baidu_appid", 0
        )
        self._create_api_config_entry(
            self.baidu_config, "App Key:", "baidu_appkey", 1
        )
        
        # 初始化 UI
        self.baidu_config.pack(fill=tk.X, padx=20, pady=10)
    
    def _create_api_config_entry(self, parent, label_text, setting_key, 
                                 row, default=""):
        """创建 API 配置输入框"""
        tk.Label(
            parent, text=label_text, 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=15, 
            anchor=tk.E
        ).grid(row=row, column=0, pady=10, padx=20)
        
        var = tk.StringVar(
            value=self.temp_settings.get(setting_key, default)
        )
        entry = tk.Entry(
            parent, 
            textvariable=var, 
            width=45,
            font=("Microsoft YaHei", 11),
            bg="#f8f9fa",
            fg="#495057",
            relief="solid",
            borderwidth=1,
            highlightbackground="#ced4da"
        )
        entry.grid(row=row, column=1, pady=10, padx=(0, 20))
        entry.bind(
            "<KeyRelease>", 
            lambda e: self._update_temp_setting(setting_key, var.get())
        )
    

    

    
    def _show_translation_tts_settings(self):
        """显示翻译与朗读设置"""
        # 标题 - 统一样式
        title_frame = tk.Frame(self.right_content, bg="#f8f9fa", height=45)
        title_frame.pack(fill=tk.X, padx=20, pady=10)
        title = tk.Label(
            title_frame, 
            text="翻译与朗读设置", 
            font=("Microsoft YaHei", 14, "bold"), 
            bg="#f8f9fa", fg="#212529"
        )
        title.pack(anchor=tk.W, padx=20, pady=12)
        
        # 内容区 - 记录引用，统一边距
        content_frame = tk.Frame(
            self.right_content, bg="white", padx=40, pady=25
        )
        content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_sections["translation_tts"] = content_frame
        
        # 翻译选项分组 - 统一样式，使用LabelFrame分组
        translation_options_frame = tk.LabelFrame(
            content_frame, 
            text="翻译选项", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        translation_options_frame.pack(fill=tk.X, pady=15)
        
        # 翻译既复制原文
        copy_source_var = tk.BooleanVar(
            value=self.temp_settings.get("copy_source_on_translate", False)
        )
        tk.Checkbutton(
            translation_options_frame, text="翻译既复制原文", variable=copy_source_var,
            font=("Microsoft YaHei", 11),
            bg="white",
            fg="#495057",
            command=lambda: self._update_temp_setting(
                "copy_source_on_translate", copy_source_var.get()
            )
        ).pack(anchor=tk.W, pady=8)
        
        # 翻译既复制译文
        copy_target_var = tk.BooleanVar(
            value=self.temp_settings.get("copy_target_on_translate", True)
        )
        tk.Checkbutton(
            translation_options_frame, text="翻译既复制译文", variable=copy_target_var,
            font=("Microsoft YaHei", 11),
            bg="white",
            fg="#495057",
            command=lambda: self._update_temp_setting(
                "copy_target_on_translate", copy_target_var.get()
            )
        ).pack(anchor=tk.W, pady=8)
        
        # 翻译既阅读原文
        read_source_var = tk.BooleanVar(
            value=self.temp_settings.get("read_source_on_translate", False)
        )
        tk.Checkbutton(
            translation_options_frame, text="翻译既阅读原文", variable=read_source_var,
            font=("Microsoft YaHei", 11),
            bg="white",
            fg="#495057",
            command=lambda: self._update_temp_setting(
                "read_source_on_translate", read_source_var.get()
            )
        ).pack(anchor=tk.W, pady=8)
        
        # 翻译既阅读译文
        read_target_var = tk.BooleanVar(
            value=self.temp_settings.get("read_target_on_translate", False)
        )
        tk.Checkbutton(
            translation_options_frame, text="翻译既阅读译文", variable=read_target_var,
            font=("Microsoft YaHei", 11),
            bg="white",
            fg="#495057",
            command=lambda: self._update_temp_setting(
                "read_target_on_translate", read_target_var.get()
            )
        ).pack(anchor=tk.W, pady=8)
        
        # 翻译输入最大值设置 - 统一样式
        max_input_frame = tk.LabelFrame(
            content_frame, 
            text="翻译输入设置", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        max_input_frame.pack(fill=tk.X, pady=15)
        
        max_length_var = tk.IntVar(
            value=self.temp_settings.get("max_input_length", 200)
        )
        
        # 标签和滑块布局
        slider_frame = tk.Frame(max_input_frame, bg="white")
        slider_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(
            slider_frame, text="翻译输入最大值:", 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=18, 
            anchor=tk.E
        ).grid(row=0, column=0, pady=5, padx=(0, 15))
        
        scale = tk.Scale(
            slider_frame, 
            from_=50, 
            to=500, 
            orient=tk.HORIZONTAL, 
            variable=max_length_var,
            font=("Microsoft YaHei", 10),
            bg="white",
            length=300,
            command=lambda v: self._update_temp_setting(
                "max_input_length", max_length_var.get()
            )
        )
        scale.grid(row=0, column=1, pady=5, sticky=tk.W)
        
        max_length_label = tk.Label(
            slider_frame, 
            text=f"{max_length_var.get()} 字符", 
            font=("Microsoft YaHei", 11), 
            bg="white",
            fg="#495057",
            width=12,
            anchor=tk.CENTER,
            relief="solid",
            borderwidth=1,
            highlightbackground="#ced4da"
        )
        max_length_label.grid(row=0, column=2, pady=5, padx=(15, 0))
        
        # 语音朗读分组 - 统一样式，使用LabelFrame分组
        tts_frame = tk.LabelFrame(
            content_frame, 
            text="语音朗读设置", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        tts_frame.pack(fill=tk.X, pady=15)
        
        # TTS 启用开关 - 统一样式
        tts_enabled_var = tk.BooleanVar(
            value=self.temp_settings.get("tts_enabled", True)
        )
        tts_check = tk.Checkbutton(
            tts_frame, 
            text="启用语音朗读功能", 
            variable=tts_enabled_var,
            font=("Microsoft YaHei", 11),
            bg="white",
            fg="#495057",
            command=lambda: self._update_temp_setting(
                "tts_enabled", tts_enabled_var.get()
            )
        )
        tts_check.pack(anchor=tk.W, pady=10)
        
        # 语速设置 - 统一样式
        rate_var = tk.IntVar(
            value=self.temp_settings.get("tts_rate", 150)
        )
        
        rate_frame = tk.Frame(tts_frame, bg="white")
        rate_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(
            rate_frame, 
            text="朗读语速:", 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=18, 
            anchor=tk.E
        ).grid(row=0, column=0, pady=5, padx=(0, 15))
        
        rate_scale = tk.Scale(
            rate_frame, 
            from_=50, 
            to=300, 
            orient=tk.HORIZONTAL, 
            variable=rate_var,
            font=("Microsoft YaHei", 10),
            bg="white",
            length=300,
            command=lambda v: self._update_temp_setting(
                "tts_rate", rate_var.get()
            )
        )
        rate_scale.grid(row=0, column=1, padx=10, pady=5, sticky=tk.W)
        
        rate_label = tk.Label(
            rate_frame, 
            text=f"{rate_var.get()}", 
            font=("Microsoft YaHei", 11), 
            bg="white",
            fg="#495057",
            width=12,
            anchor=tk.CENTER
        )
        rate_label.grid(row=0, column=2, padx=15, pady=5)
        
        # 音量设置 - 统一样式
        volume_var = tk.DoubleVar(
            value=self.temp_settings.get("tts_volume", 1.0)
        )
        
        volume_frame = tk.Frame(tts_frame, bg="white")
        volume_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(
            volume_frame, 
            text="朗读音量:", 
            font=("Microsoft YaHei", 11), 
            bg="white", 
            fg="#495057",
            width=18, 
            anchor=tk.E
        ).grid(row=0, column=0, pady=5, padx=(0, 15))
        
        volume_scale = tk.Scale(
            volume_frame, 
            from_=0.0, 
            to=1.0, 
            resolution=0.1, 
            orient=tk.HORIZONTAL, 
            variable=volume_var,
            font=("Microsoft YaHei", 10),
            bg="white",
            length=300,
            command=lambda v: self._update_temp_setting(
                "tts_volume", round(volume_var.get(), 1)
            )
        )
        volume_scale.grid(row=0, column=1, padx=10, pady=5, sticky=tk.W)
        
        volume_label = tk.Label(
            volume_frame, 
            text=f"{round(volume_var.get(), 1)}", 
            font=("Microsoft YaHei", 11), 
            bg="white",
            fg="#495057",
            width=12,
            anchor=tk.CENTER
        )
        volume_label.grid(row=0, column=2, padx=15, pady=5)
        
        # 测试语音朗读 - 统一样式
        def test_tts():
            """测试语音朗读"""
            try:
                import pyttsx3
                import importlib
                importlib.reload(pyttsx3)
                
                engine = pyttsx3.init(driverName='sapi5')
                engine.setProperty('rate', rate_var.get())
                engine.setProperty('volume', volume_var.get())
                engine.say("这是一个语音朗读测试")
                engine.runAndWait()
            except Exception as e:
                print(f"测试语音朗读失败: {e}")
        
        test_frame = tk.Frame(tts_frame, bg="white")
        test_frame.pack(fill=tk.X, pady=20)
        
        test_btn = tk.Button(
            test_frame,
            text="测试语音朗读",
            font=("Microsoft YaHei", 11, "bold"),
            bg="#007bff",
            fg="white",
            relief="flat",
            padx=30,
            pady=12,
            command=test_tts,
            activebackground="#0056b3",
            cursor="hand2"
        )
        test_btn.pack()
        
        # 提示信息 - 统一样式
        tip_frame = tk.Frame(content_frame, bg="white")
        tip_frame.pack(fill=tk.X, pady=20, padx=20)
        tip = tk.Label(
            tip_frame, 
            text="提示：语音朗读功能支持中英文自动识别，可根据文本语言选择合适的语音。\n如果语音朗读无法使用，请确保已安装 pyttsx3 库和系统语音引擎。", 
            font=("Microsoft YaHei", 10), 
            fg="#6c757d", 
            bg="white", 
            justify=tk.LEFT,
            wraplength=700
        )
        tip.pack(pady=5)
    
    def _show_advanced_settings(self):
        """显示高级设置"""
        # 标题 - 统一样式
        title_frame = tk.Frame(self.right_content, bg="#f8f9fa", height=45)
        title_frame.pack(fill=tk.X, padx=20, pady=10)
        title = tk.Label(
            title_frame, 
            text="高级设置", 
            font=("Microsoft YaHei", 14, "bold"), 
            bg="#f8f9fa", fg="#212529"
        )
        title.pack(anchor=tk.W, padx=20, pady=12)
        
        # 内容区 - 记录引用，统一边距
        content_frame = tk.Frame(
            self.right_content, bg="white", padx=40, pady=25
        )
        content_frame.pack(fill=tk.BOTH, expand=True)
        self.content_sections["advanced"] = content_frame
        
        # 设置管理 - 统一样式，使用LabelFrame分组
        manage_frame = tk.LabelFrame(
            content_frame, 
            text="设置管理", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        manage_frame.pack(fill=tk.X, pady=15)
        
        info_text = (
            "在这里您可以管理所有设置项，包括导入、导出和恢复默认设置。"
        )
        info_label = tk.Label(
            manage_frame, 
            text=info_text, 
            font=("Microsoft YaHei", 10), 
            fg="#6c757d", 
            bg="white", 
            justify=tk.LEFT
        )
        info_label.pack(pady=10)
        
        # 按钮组 - 统一样式
        btn_frame = tk.Frame(manage_frame, bg="white")
        btn_frame.pack(pady=15)
        
        buttons = [
            ("导入设置", self._import_settings, "#007bff"),
            ("导出设置", self._export_settings, "#28a745"),
            ("恢复默认设置", self._reset_to_default, "#fd7e14")
        ]
        
        for text, command, bg_color in buttons:
            btn = tk.Button(
                btn_frame, text=text, command=command,
                bg=bg_color, 
                fg="white", 
                font=("Microsoft YaHei", 11),
                width=12, 
                height=2, 
                relief="flat",
                activebackground=self._darker_color(bg_color),
                cursor="hand2"
            )
            btn.pack(side=tk.LEFT, padx=10)
        
        # 历史记录管理 - 统一样式，使用LabelFrame分组
        history_frame = tk.LabelFrame(
            content_frame, 
            text="历史记录管理", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        history_frame.pack(fill=tk.X, pady=15)
        
        history_info = (
            "查看和管理您的翻译历史记录，包括收藏功能。"
        )
        history_label = tk.Label(
            history_frame, 
            text=history_info,
            font=("Microsoft YaHei", 10),
            fg="#6c757d", 
            bg="white", 
            justify=tk.LEFT
        )
        history_label.pack(pady=10)
        
        history_btn_frame = tk.Frame(history_frame, bg="white")
        history_btn_frame.pack(pady=15)
        
        def open_history():
            # 关闭设置窗口
            self.window.destroy()
            # 打开历史窗口
            self.parent.open_history()
        
        history_btn = tk.Button(
            history_btn_frame,
            text="查看历史记录",
            command=open_history,
            bg="#007bff", 
            fg="white",
            font=("Microsoft YaHei", 11),
            width=15, 
            height=2, 
            relief="flat",
            activebackground=self._darker_color("#007bff"),
            cursor="hand2"
        )
        history_btn.pack()
        
        # 当前设置信息 - 统一样式，使用LabelFrame分组
        info_frame = tk.LabelFrame(
            content_frame, 
            text="当前设置信息", 
            font=("Microsoft YaHei", 12),
            bg="white", 
            fg="#495057",
            padx=20,
            pady=20
        )
        info_frame.pack(fill=tk.BOTH, expand=True, pady=15)
        
        translate_mode = self.temp_settings.get("translate_mode", "baidu")
        summary = (
            f"翻译方式：网络 API\n"
            f"当前 API: {translate_mode}\n"
            f"快捷键：{self.temp_settings.get('wake_key', 'F2')}\n"
            f"透明度：{int(self.temp_settings.get('opacity', 0.5) * 100)}%\n"
            f"背景颜色：{self.temp_settings.get('bg_color', 'lightblue')}"
        )
        
        summary_label = tk.Label(
            info_frame, 
            text=summary, 
            font=("Microsoft YaHei", 11), 
            fg="#495057", 
            bg="white", 
            justify=tk.LEFT
        )
        summary_label.pack(pady=10)
    
    def _update_temp_setting(self, key: str, value):
        """更新临时设置"""
        self.temp_settings[key] = value
    
    def _import_settings(self):
        """导入设置"""
        file_path = filedialog.askopenfilename(
            title="选择设置文件",
            filetypes=[("JSON 文件", "*.json"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                if self.settings_manager.import_settings(file_path):
                    self.settings = self.settings_manager.settings.to_dict()
                    self.temp_settings = self.settings.copy()
                    messagebox.showinfo(
                        "成功", 
                        "设置导入成功！\n请重启应用以应用所有更改。"
                    )
                else:
                    raise ValueError("导入失败")
            except Exception as e:
                messagebox.showerror("错误", f"导入设置失败：{str(e)}")
    
    def _export_settings(self):
        """导出设置"""
        file_path = filedialog.asksaveasfilename(
            title="保存设置文件",
            defaultextension=".json",
            filetypes=[("JSON 文件", "*.json"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                if self.settings_manager.export_settings(file_path):
                    messagebox.showinfo(
                        "成功", f"设置已导出到:\n{file_path}"
                    )
                else:
                    raise ValueError("导出失败")
            except Exception as e:
                messagebox.showerror("错误", f"导出设置失败：{str(e)}")
    
    def _reset_to_default(self):
        """恢复默认设置"""
        result = messagebox.askyesno(
            "确认", 
            "确定要恢复所有设置为默认值吗？\n此操作不可撤销！"
        )
        
        if result:
            self.settings_manager.reset_to_default()
            self.settings = self.settings_manager.settings.to_dict()
            self.temp_settings = self.settings.copy()
            self._apply_all_settings()
            messagebox.showinfo("成功", "已恢复默认设置！")
    
    def _apply_all_settings(self):
        """应用所有设置"""
        # 处理百度 API 配置（只保留appid和appkey）
        baidu_config = {}
        
        # 分离 API 配置和其他配置
        other_settings = {}
        for key, value in self.temp_settings.items():
            if key.startswith("baidu_"):
                # 处理百度 API 配置
                config_key = key.replace("baidu_", "")
                # 只保留appid和appkey，endpoint和path使用默认值
                if config_key in ["appid", "appkey"]:
                    baidu_config[config_key] = value
            else:
                other_settings[key] = value
        
        # 更新其他设置（移除translate_mode的特殊处理，因为现在只有百度翻译一种方式）
        for key, value in other_settings.items():
            if hasattr(self.settings_manager.settings, key):
                setattr(self.settings_manager.settings, key, value)
        
        # 更新百度 API 配置
        if baidu_config:
            from models import ApiConfig
            # 从当前配置获取固定的endpoint和path
            current_config = self.settings_manager.settings.baidu
            baidu_config["endpoint"] = current_config.endpoint
            baidu_config["path"] = current_config.path
            self.settings_manager.settings.baidu = ApiConfig(**baidu_config)
        
        self.settings_manager.save()
        
        # 应用外观设置
        try:
            # 获取原文和翻译区的背景颜色设置
            source_bg_color = self.temp_settings.get("source_bg_color", '#E3F2FD')
            translated_bg_color = self.temp_settings.get("translated_bg_color", '#E8F5E9')
            
            # 更新原文区域颜色
            if hasattr(self.parent, 'selected_text'):
                self.parent.selected_text.configure(bg=source_bg_color)
            if hasattr(self.parent, 'selected_text_frame'):
                self.parent.selected_text_frame.configure(bg=source_bg_color)
            
            # 更新翻译区域颜色
            if hasattr(self.parent, 'translation_text'):
                self.parent.translation_text.configure(bg=translated_bg_color)
            if hasattr(self.parent, 'translation_frame'):
                self.parent.translation_frame.configure(bg=translated_bg_color)
            
            # 更新模型状态标签颜色
    
        except Exception as e:
            print(f"应用外观设置失败：{e}")
        
        # 应用字体设置
        try:
            font_family = self.temp_settings.get("font", "Arial")
            font_bold = self.temp_settings.get("font_bold", False)
            font = (
                font_family, 9,
                "bold" if font_bold else "normal"
            )
            self.parent.selected_text.configure(font=font)
            self.parent.translation_text.configure(font=font)
        except Exception:
            pass
        
        # 应用 TTS 设置
        try:
            tts_rate = self.temp_settings.get("tts_rate", 150)
            tts_volume = self.temp_settings.get("tts_volume", 1.0)
            self.parent.translator.set_tts_rate(tts_rate)
            self.parent.translator.set_tts_volume(tts_volume)
        except Exception as e:
            print(f"应用 TTS 设置失败：{e}")
        
        # 应用翻译窗口透明度
        try:
            trans_opacity_val = self.temp_settings.get("translation_opacity", 85)
            trans_opacity_float = max(0.3, min(1.0, trans_opacity_val / 100.0))
            if hasattr(self.parent, 'window_manager') and self.parent.window_manager:
                self.parent.window_manager.set_all_translations_opacity(trans_opacity_float)
        except Exception as e:
            print(f"应用翻译透明度设置失败：{e}")
        
        # 如果翻译模式改变，更新设置
        new_translate_mode = self.settings_manager.settings.translate_mode
        
        # 应用显示原文设置到所有已打开的翻译窗口
        try:
            show_source = self.settings_manager.get("show_source", True)
            if hasattr(self.parent, 'window_manager') and self.parent.window_manager:
                self.parent.window_manager.set_all_windows_source_visible(show_source)
        except Exception as e:
            print(f"应用显示原文设置失败：{e}")
        
        # 重启快捷键监听
        self.parent.restart_shortcut_listener()
    
    def _save_and_close(self):
        """保存并关闭"""
        self._apply_all_settings()
        self.window.destroy()
    
    def _on_close(self):
        """关闭窗口"""
        self.window.destroy()
