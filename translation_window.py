"""翻译结果窗口模块

提供一个独立的翻译结果显示窗口，支持自适应大小、颜色区分、智能定位等功能。
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional, Callable
import queue
import threading


class TranslationWindow:
    """翻译结果窗口类"""
    
    # 类级别的 TTS 管理组件
    _tts_queue = None  # 朗读队列
    _tts_worker_thread = None  # 工作线程
    _tts_engine = None  # TTS 引擎单例
    _tts_engine_lock = threading.Lock()  # 引擎访问锁
    _is_speaking = False  # 是否正在朗读
    _last_speak_time = 0.0  # 记录上次朗读时间
    
    def __init__(self, on_close_callback: Optional[Callable] = None, 
                 opacity: float = 0.9, master=None,
                 source_bg_color: str = '#E3F2FD',
                 translated_bg_color: str = '#E8F5E9',
                 close_all_callback: Optional[Callable] = None,
                 font_family: str = 'Microsoft YaHei',
                 font_bold: bool = False):
        """
        初始化翻译窗口
        
        Args:
            on_close_callback: 关闭时的回调函数
            opacity: 窗口透明度，默认为 0.9 (50-100%)
            master: 父窗口
            source_bg_color: 原文背景颜色
            translated_bg_color: 译文背景颜色
            close_all_callback: 关闭所有窗口的回调函数
            font_family: 字体名称
            font_bold: 是否粗体
        """
        # 创建窗口 - 使用 Toplevel 而不是 Tk，避免多个 Tk 实例冲突
        if master is None:
            self._root = tk.Tk()
        else:
            self._root = tk.Toplevel(master)
        self._on_close_callback = on_close_callback
        self._opacity = opacity
        self._source_bg_color = source_bg_color
        self._translated_bg_color = translated_bg_color
        self._close_all_callback = close_all_callback
        self._font_family = font_family
        self._font_bold = font_bold
        self._font = (self._font_family, 10, "bold" if self._font_bold else "normal")
        
        # 鼠标位置跟踪
        self._mouse_in_window = False
        self._mouse_in_toolbar = False
        
        # 设置窗口属性
        self._setup_window()
        
        # 创建界面元素
        self._create_widgets()
        
        # 绑定事件
        self._bind_events()
        
        # 初始状态为隐藏
        self._visible = False
        self._root.withdraw()
        
        # 工具栏引用
        self._toolbar = None
        
        # 初始化 TTS 系统（只初始化一次）
        self._init_tts_system()
    
    def _init_tts_system(self):
        """初始化 TTS 系统（队列、工作线程）"""
        # 初始化队列
        if TranslationWindow._tts_queue is None:
            TranslationWindow._tts_queue = queue.Queue()
        
        # 启动工作线程
        if TranslationWindow._tts_worker_thread is None:
            with TranslationWindow._tts_engine_lock:
                if TranslationWindow._tts_worker_thread is None:
                    self._start_tts_worker()
    
    def _create_tts_engine(self):
        """创建 TTS 引擎实例（每次都重新导入并使用 sapi5 驱动）"""
        try:
            # 关键修复：每次都重新导入 pyttsx3，确保完全重置
            import pyttsx3
            import importlib
            importlib.reload(pyttsx3)
            
            # 显式指定 sapi5 驱动
            engine = pyttsx3.init(driverName='sapi5')
            # 设置语速和音量
            engine.setProperty('rate', 150)  # 语速
            engine.setProperty('volume', 1.0)  # 音量（0.0-1.0）
            return engine
        except Exception as e:
            print(f"创建 TTS 引擎失败：{e}")
            return None
    
    def _start_tts_worker(self):
        """启动 TTS 工作线程（单例模式）"""
        def worker():
            """TTS 工作线程，处理队列中的朗读请求"""
            import time
            while True:
                try:
                    # 从队列中获取文本
                    text = TranslationWindow._tts_queue.get()
                    if text is None:  # 退出信号
                        break
                    
                    # 标记开始朗读
                    TranslationWindow._is_speaking = True
                    
                    # 使用共享引擎执行朗读
                    self._speak_with_engine(text)
                    
                    # 更新上次朗读时间
                    TranslationWindow._last_speak_time = time.time()
                    TranslationWindow._is_speaking = False
                    
                    # 标记任务完成
                    TranslationWindow._tts_queue.task_done()
                    
                except Exception as e:
                        print(f"TTS 工作线程错误：{e}")
                        TranslationWindow._is_speaking = False
        
        TranslationWindow._tts_worker_thread = threading.Thread(target=worker, daemon=True)
        TranslationWindow._tts_worker_thread.start()
        print("TTS 工作线程已启动")
    
    def _setup_window(self):
        """设置窗口基本属性"""
        # 移除标题栏
        self._root.overrideredirect(True)
        
        # 设置窗口置顶
        self._root.wm_attributes("-topmost", True)
        
        # 设置窗口透明度
        self._root.wm_attributes("-alpha", self._opacity)
        
        # 设置窗口背景色（用于无内容时的背景）
        self._root.configure(bg='#ffffff')
    
    def _create_widgets(self):
        """创建界面组件"""
        # 主框架（移除边框）
        self._main_frame = tk.Frame(
            self._root,
            bg='#ffffff',
            relief='flat',
            bd=0
        )
        self._main_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # 源文本标签（使用配置的颜色）
        self._source_label = tk.Label(
            self._main_frame,
            text="",
            wraplength=480,  # 设置换行长度
            justify=tk.LEFT,
            anchor=tk.NW,
            bg=self._source_bg_color,  # 可配置的原文背景
            fg='#0D47A1',  # 深蓝色字体
            font=self._font,  # 使用配置的字体
            padx=10,
            pady=5
        )
        self._source_label.pack(fill=tk.X, padx=5, pady=(5, 0))
        
        # 分隔线
        self._separator = tk.Frame(self._main_frame, height=2, bg='#CCCCCC')
        self._separator.pack(fill=tk.X, padx=5, pady=5)
        
        # 翻译文本标签（使用配置的颜色）
        self._translated_label = tk.Label(
            self._main_frame,
            text="",
            wraplength=480,  # 设置换行长度
            justify=tk.LEFT,
            anchor=tk.NW,
            bg=self._translated_bg_color,  # 可配置的译文背景
            fg='#1B5E20',  # 深绿色字体
            font=self._font,  # 使用配置的字体
            padx=10,
            pady=5
        )
        self._translated_label.pack(fill=tk.X, padx=5, pady=(0, 5))
        
        # 创建工具栏框架（初始隐藏）
        self._create_toolbar()
        
        # 创建右键菜单
        self._create_context_menu()
    
    def _create_toolbar(self):
        """创建工具栏"""
        # 创建透明背景的工具栏（使用与窗口背景相同的颜色）
        self._toolbar_frame = tk.Frame(self._main_frame, bg='#ffffff', bd=0, highlightthickness=0, relief='flat')
        self._toolbar_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=2, pady=2)
        
        # 按钮配置列表
        button_configs = [
            {"icon": "📋", "command": self._copy_source, "tooltip": "复制原文"},
            {"icon": "📋", "command": self._copy_translation, "tooltip": "复制译文"},
            {"icon": "🔊", "command": self._speak_source, "tooltip": "朗读原文"},
            {"icon": "🔊", "command": self._speak_translation, "tooltip": "朗读译文"},
            {"icon": "❌", "command": self.close, "tooltip": "关闭"}
        ]
        
        # 创建左侧按钮
        for config in button_configs[:4]:
            btn = tk.Button(
                self._toolbar_frame,
                text=config["icon"],
                command=config["command"],
                bg='#ffffff',
                font=('Segoe UI Emoji', 10),
                cursor='hand2',
                relief='flat',
                bd=0,
                width=2,
                height=1,
                highlightthickness=0,
                activebackground='#f8f8f8',
                activeforeground='#333333',
                foreground='#333333',
                highlightbackground='#ffffff',
                highlightcolor='#ffffff'
            )
            btn.pack(side=tk.LEFT, padx=2, pady=1)
            
            # 绑定工具提示事件
            btn.bind("<Enter>", lambda e, t=config["tooltip"]: self._show_tooltip(e, t))
            btn.bind("<Leave>", self._hide_tooltip)
            
            # 绑定工具栏事件
            btn.bind("<Enter>", self._on_toolbar_enter, add="+")
            btn.bind("<Leave>", self._on_toolbar_leave, add="+")
        
        # 创建关闭按钮
        close_btn = tk.Button(
            self._toolbar_frame,
            text="❌",
            command=self.close,
            bg='#ffffff',
            font=('Segoe UI Emoji', 10),
            cursor='hand2',
            relief='flat',
            bd=0,
            width=2,
            height=1,
            highlightthickness=0,
            activebackground='#f8f8f8',
            activeforeground='#333333',
            foreground='#333333',
            highlightbackground='#ffffff',
            highlightcolor='#ffffff'
        )
        close_btn.pack(side=tk.RIGHT, padx=2, pady=1)
        close_btn.bind("<Enter>", lambda e: self._show_tooltip(e, "关闭"))
        close_btn.bind("<Leave>", self._hide_tooltip)
        close_btn.bind("<Enter>", self._on_toolbar_enter, add="+")
        close_btn.bind("<Leave>", self._on_toolbar_leave, add="+")
        
        # 关闭所有按钮
        if self._close_all_callback:
            close_all_btn = tk.Button(
                self._toolbar_frame,
                text="🗑",
                command=self._close_all,
                bg='#ffffff',
                font=('Segoe UI Emoji', 10),
                cursor='hand2',
                relief='flat',
                bd=0,
                width=2,
                height=1,
                highlightthickness=0,
                activebackground='#f8f8f8',
                activeforeground='#333333',
                foreground='#333333',
                highlightbackground='#ffffff',
                highlightcolor='#ffffff'
            )
            close_all_btn.pack(side=tk.RIGHT, padx=2, pady=1)
            close_all_btn.bind("<Enter>", lambda e: self._show_tooltip(e, "关闭所有"))
            close_all_btn.bind("<Leave>", self._hide_tooltip)
            close_all_btn.bind("<Enter>", self._on_toolbar_enter, add="+")
            close_all_btn.bind("<Leave>", self._on_toolbar_leave, add="+")
        
        # 为工具栏绑定 Enter/Leave 事件
        self._toolbar_frame.bind("<Enter>", self._on_toolbar_enter)
        self._toolbar_frame.bind("<Leave>", self._on_toolbar_leave)
        
        # 初始隐藏工具栏
        self._hide_toolbar()
        
        # 工具提示相关
        self._tooltip = None
        self._tooltip_text = None
    
    def _show_tooltip(self, event, text):
        """显示工具提示"""
        # 创建工具提示窗口
        if self._tooltip is None:
            self._tooltip = tk.Toplevel(self._root)
            self._tooltip.overrideredirect(True)  # 无边框
            self._tooltip.attributes("-topmost", True)  # 置顶
            self._tooltip.attributes("-alpha", 0.9)  # 透明度
            
            # 创建提示文本标签
            self._tooltip_text = tk.Label(self._tooltip, 
                                         text=text, 
                                         bg="#333333", 
                                         fg="white", 
                                         font=('Microsoft YaHei', 8),
                                         padx=5, 
                                         pady=2,
                                         relief="solid",
                                         bd=1,
                                         anchor="n")
            self._tooltip_text.pack(fill=tk.BOTH, expand=True)
        else:
            # 更新提示文本
            self._tooltip_text.config(text=text)
        
        # 计算提示位置（鼠标右侧上方）
        x = event.widget.winfo_rootx() + event.widget.winfo_width() + 5
        y = event.widget.winfo_rooty() - 5
        
        # 显示提示
        self._tooltip.geometry(f"+{x}+{y}")
        self._tooltip.deiconify()
    
    def _hide_tooltip(self, event=None):
        """隐藏工具提示"""
        if self._tooltip is not None:
            self._tooltip.withdraw()
    
    def _create_context_menu(self):
        """创建右键菜单"""
        self._context_menu = tk.Menu(self._root, tearoff=0)
        self._context_menu.add_command(label="关闭", command=self.close)
        self._context_menu.add_separator()
        self._context_menu.add_command(label="复制译文", command=self._copy_translation)
    
    def _get_engine(self):
        """获取 TTS 引擎（不再使用共享引擎，返回 None）"""
        return None
    
    def _recover_engine(self):
        """恢复 TTS 引擎（不再需要，因为每次都创建新引擎）"""
        print("恢复 TTS 引擎：不再需要，每次都创建新引擎")
    
    def _copy_source(self):
        """复制原文到剪贴板"""
        text = self._source_label.cget("text")
        if text:
            self._root.clipboard_clear()
            self._root.clipboard_append(text)
    
    def _copy_translation(self):
        """复制译文到剪贴板"""
        text = self._translated_label.cget("text")
        if text:
            self._root.clipboard_clear()
            self._root.clipboard_append(text)
    
    def _speak_source(self):
        """朗读原文（在独立线程中运行）"""
        text = self._source_label.cget("text")
        if text:
            self._speak_text(text)
    
    def _speak_translation(self):
        """朗读译文（在独立线程中运行）"""
        text = self._translated_label.cget("text")
        if text:
            self._speak_text(text)
    
    def _speak_with_engine(self, text: str):
        """使用每次创建的新引擎朗读文本（在工作线程中调用）"""
        import time
        
        # 关键：每次朗读都创建新引擎
        # 这是解决 Windows SAPI 下 pyttsx3 多次调用问题的最佳方案
        engine = None
        try:
            start_time = time.time()
            print(f"开始朗读：{text[:20]}...")
            
            # 每次都创建新引擎
            engine = self._create_tts_engine()
            if not engine:
                print(f"  → 引擎创建失败！")
                return
            
            # 使用新引擎朗读
            engine.say(text)
            print(f"  → runAndWait() 开始...")
            engine.runAndWait()
            
            elapsed = time.time() - start_time
            print(f"  → 朗读完成，耗时：{elapsed:.2f}秒")
            
        except Exception as e:
            elapsed = time.time() - start_time if 'start_time' in locals() else 0
            print(f"  → 朗读失败：{e}，耗时：{elapsed:.2f}秒")
        finally:
            # 确保引擎资源被释放
            if engine:
                try:
                    engine.stop()
                    del engine
                except Exception:
                    pass
    
    def _speak_text(self, text: str):
        """将文本添加到朗读队列"""
        print(f"准备朗读：{text[:20]}...")
        
        # 检查是否正在朗读
        if TranslationWindow._is_speaking:
            print("  → 正在朗读中，添加到队列等待")
        
        # 将文本添加到队列，由工作线程按顺序处理
        if TranslationWindow._tts_queue is not None:
            TranslationWindow._tts_queue.put(text)
            print("  → 已添加到朗读队列")
        else:
            print("  → 错误：TTS 队列未初始化")
    
    def _close_all(self):
        """关闭所有翻译窗口"""
        if self._close_all_callback:
            self._close_all_callback()
    
    def _show_toolbar(self):
        """显示工具栏"""
        if self._toolbar_frame and not self._toolbar_frame.winfo_ismapped():
            # 使用 pack 显示工具栏，side=BOTTOM 确保在底部
            self._toolbar_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=2, pady=2)
            self._toolbar_frame.lift()  # 提升到最上层
    
    def _hide_toolbar(self):
        """隐藏工具栏"""
        if self._toolbar_frame and self._toolbar_frame.winfo_ismapped():
            self._toolbar_frame.pack_forget()
    
    def _show_context_menu(self, event):
        """显示右键菜单"""
        try:
            self._context_menu.post(event.x_root, event.y_root)
        except Exception as e:
            print(f"显示右键菜单失败：{e}")
    
    def _bind_events(self):
        """
        绑定事件处理器
        """
        # 双击关闭窗口
        self._root.bind("<Double-Button-1>", lambda e: self.close())
        self._main_frame.bind("<Double-Button-1>", lambda e: self.close())
        self._source_label.bind("<Double-Button-1>", lambda e: self.close())
        self._translated_label.bind("<Double-Button-1>", lambda e: self.close())
        
        # 右键显示菜单
        self._root.bind("<Button-3>", self._show_context_menu)
        self._main_frame.bind("<Button-3>", self._show_context_menu)
        self._source_label.bind("<Button-3>", self._show_context_menu)
        self._translated_label.bind("<Button-3>", self._show_context_menu)
        
        # 拖动功能
        self._main_frame.bind("<Button-1>", self._on_drag_start)
        self._main_frame.bind("<B1-Motion>", self._on_dragging)
        self._source_label.bind("<Button-1>", self._on_drag_start)
        self._source_label.bind("<B1-Motion>", self._on_dragging)
        self._translated_label.bind("<Button-1>", self._on_drag_start)
        self._translated_label.bind("<B1-Motion>", self._on_dragging)
        
        # 鼠标进入/离开展示工具栏
        self._main_frame.bind("<Enter>", self._on_mouse_enter)
        self._main_frame.bind("<Leave>", self._on_mouse_leave)
        self._source_label.bind("<Enter>", self._on_mouse_enter)
        self._source_label.bind("<Leave>", self._on_mouse_leave)
        self._translated_label.bind("<Enter>", self._on_mouse_enter)
        self._translated_label.bind("<Leave>", self._on_mouse_leave)
        
        # 鼠标样式
        self._main_frame.bind("<Enter>", lambda e: self._root.config(cursor="fleur"))
        self._main_frame.bind("<Leave>", lambda e: self._root.config(cursor=""))
        
        # 键盘事件 - 按下ESC或Delete键关闭当前窗口
        self._root.bind("<Escape>", lambda e: self.close())
        self._root.bind("<Delete>", lambda e: self.close())
        
        # 鼠标点击窗口时，将窗口置顶，确保键盘事件能正确触发
        def on_window_focus(event):
            self._root.lift()  # 窗口置顶
        
        self._main_frame.bind("<Button-1>", on_window_focus, add="+")
        self._source_label.bind("<Button-1>", on_window_focus, add="+")
        self._translated_label.bind("<Button-1>", on_window_focus, add="+")
    
    def _on_mouse_enter(self, event=None):
        """鼠标进入窗口"""
        self._mouse_in_window = True
        self._show_toolbar()
    
    def _on_mouse_leave(self, event=None):
        """鼠标离开窗口"""
        self._mouse_in_window = False
        # 延迟检查，给鼠标移动到工具栏的时间
        self._root.after(100, self._check_mouse_position)
    
    def _on_toolbar_enter(self, event=None):
        """鼠标进入工具栏"""
        self._mouse_in_toolbar = True
        # 确保工具栏显示
        self._show_toolbar()
    
    def _on_toolbar_leave(self, event=None):
        """鼠标离开工具栏"""
        self._mouse_in_toolbar = False
        # 延迟检查，给鼠标移动回窗口的时间
        self._root.after(100, self._check_mouse_position)
    
    def _check_mouse_position(self):
        """检查鼠标位置，决定是否隐藏工具栏"""
        # 只有当鼠标既不在窗口内也不在工具栏内时才隐藏
        if not self._mouse_in_window and not self._mouse_in_toolbar:
            self._hide_toolbar()
    
    def _on_drag_start(self, event):
        """拖动开始"""
        self._drag_start_x = event.x_root
        self._drag_start_y = event.y_root
        self._window_start_x = self._root.winfo_x()
        self._window_start_y = self._root.winfo_y()
    
    def _on_dragging(self, event):
        """拖动中"""
        dx = event.x_root - self._drag_start_x
        dy = event.y_root - self._drag_start_y
        new_x = self._window_start_x + dx
        new_y = self._window_start_y + dy
        self._root.geometry(f"+{new_x}+{new_y}")
    
    def show(self, x: int, y: int):
        """在指定位置显示窗口
        
        Args:
            x: X 坐标
            y: Y 坐标
        """
        try:
            # 检查窗口是否已被销毁
            if not hasattr(self, '_root') or self._root is None:
                print("翻译窗口已被销毁，无法显示")
                return
            
            # 更新窗口内容以计算所需尺寸
            self._root.update_idletasks()
            
            # 获取窗口所需尺寸
            req_width = self._root.winfo_reqwidth()
            req_height = self._root.winfo_reqheight()
            
            # 计算最大允许尺寸
            screen_width = self._root.winfo_screenwidth()
            screen_height = self._root.winfo_screenheight()
            
            # 限制窗口最大宽度
            max_width = min(500, screen_width - 20)
            if req_width > max_width:
                req_width = max_width
                # 重新调整标签的wraplength以适应新宽度
                self._source_label.config(wraplength=max_width - 20)
                self._translated_label.config(wraplength=max_width - 20)
                self._root.update_idletasks()
                req_height = self._root.winfo_reqheight()
            
            # 限制窗口最大高度
            max_height = min(500, screen_height - 20)
            if req_height > max_height:
                req_height = max_height
            
            # 调整窗口大小
            self._root.geometry(f"{req_width}x{req_height}")
            
            # 计算窗口位置，确保不超出屏幕边界
            final_x = max(0, min(x, screen_width - req_width))
            final_y = max(0, min(y, screen_height - req_height))
            
            # 设置窗口位置
            self._root.geometry(f"+{final_x}+{final_y}")
            
            # 显示窗口
            self._root.deiconify()
            self._visible = True
            
        except Exception as e:
            print(f"显示翻译窗口时发生错误: {e}")
    
    def hide(self):
        """隐藏窗口"""
        try:
            # 检查窗口是否已被销毁
            if not hasattr(self, '_root') or self._root is None:
                return
            self._root.withdraw()
            self._visible = False
        except Exception as e:
            print(f"隐藏翻译窗口时发生错误：{e}")
    
    def set_content(self, source_text: str, translated_text: str):
        """设置翻译内容
        
        Args:
            source_text: 源文本
            translated_text: 翻译后的文本
        """
        try:
            # 检查窗口是否已被销毁
            if not hasattr(self, '_root') or self._root is None:
                print("翻译窗口已被销毁，无法设置内容")
                return
            
            # 更新源文本和翻译文本
            self._source_label.config(text=source_text)
            self._translated_label.config(text=translated_text)
            
            # 更新界面以应用更改
            self._root.update_idletasks()
            
            # 如果窗口当前可见，调整大小以适应新内容
            if self._visible:
                self._adjust_size()
                
        except Exception as e:
            print(f"设置翻译内容时发生错误: {e}")
    
    def _adjust_size(self):
        """调整窗口大小以适应内容"""
        try:
            # 更新窗口内容以计算所需尺寸
            self._root.update_idletasks()
            
            # 获取窗口所需尺寸
            req_width = self._root.winfo_reqwidth()
            req_height = self._root.winfo_reqheight()
            
            # 计算最大允许尺寸
            screen_width = self._root.winfo_screenwidth()
            screen_height = self._root.winfo_screenheight()
            
            # 限制窗口最大宽度
            max_width = min(500, screen_width - 20)
            if req_width > max_width:
                req_width = max_width
                # 重新调整标签的wraplength以适应新宽度
                self._source_label.config(wraplength=max_width - 20)
                self._translated_label.config(wraplength=max_width - 20)
                self._root.update_idletasks()
                req_height = self._root.winfo_reqheight()
            
            # 限制窗口最大高度
            max_height = min(500, screen_height - 20)
            if req_height > max_height:
                req_height = max_height
            
            # 调整窗口大小
            current_width = self._root.winfo_width()
            current_height = self._root.winfo_height()
            
            if req_width != current_width or req_height != current_height:
                self._root.geometry(f"{req_width}x{req_height}")
                
        except Exception as e:
            print(f"调整窗口大小时发生错误: {e}")
    
    def close(self):
        """关闭窗口"""
        try:
            self.hide()
            if self._on_close_callback:
                self._on_close_callback()
            self._root.destroy()
            self._visible = False
        except Exception as e:
            print(f"关闭翻译窗口时发生错误: {e}")

    def cleanup_tts(self):
        """清理 TTS 资源"""
        if TranslationWindow._tts_worker_thread and TranslationWindow._tts_queue:
            # 发送退出信号
            TranslationWindow._tts_queue.put(None)
        
        # 停止并清理引擎
        with TranslationWindow._tts_engine_lock:
            if TranslationWindow._tts_engine:
                try:
                    TranslationWindow._tts_engine.stop()
                    TranslationWindow._tts_engine = None
                    print("TTS 引擎已清理")
                except Exception as e:
                    print(f"清理 TTS 引擎时出错：{e}")

    @classmethod
    def cleanup_all(cls):
        """清理所有 TTS 资源（类方法）"""
        if cls._tts_worker_thread and cls._tts_queue:
            # 发送退出信号
            cls._tts_queue.put(None)
        
        # 停止并清理引擎
        with cls._tts_engine_lock:
            if cls._tts_engine:
                try:
                    cls._tts_engine.stop()
                    cls._tts_engine = None
                    print("TTS 引擎已清理")
                except Exception as e:
                    print(f"清理 TTS 引擎时出错：{e}")

    def is_visible(self) -> bool:
        """检查窗口是否可见
        
        Returns:
            bool: 窗口是否可见
        """
        try:
            return self._visible and self._root.winfo_viewable()
        except:
            return False
    
    def set_opacity(self, opacity: float):
        """设置窗口透明度
        
        Args:
            opacity: 透明度值 (0.0-1.0)
        """
        try:
            self._opacity = max(0.0, min(1.0, opacity))  # 限制在0.0-1.0范围内
            self._root.wm_attributes("-alpha", self._opacity)
        except Exception as e:
            print(f"设置窗口透明度时发生错误: {e}")
    
    @property
    def opacity(self) -> float:
        """获取当前透明度"""
        return self._opacity


def demo():
    """演示函数"""
    def on_close():
        print("翻译窗口已关闭")
    
    window = TranslationWindow(on_close_callback=on_close)
    window.set_content(
        "这是一个示例原文。",
        "This is a sample original text."
    )
    
    # 在屏幕中央显示
    screen_width = window._root.winfo_screenwidth()
    screen_height = window._root.winfo_screenheight()
    center_x = screen_width // 2
    center_y = screen_height // 2
    
    window.show(center_x, center_y)
    
    # 保持程序运行
    try:
        window._root.mainloop()
    except KeyboardInterrupt:
        window.close()


if __name__ == "__main__":
    demo()