"""
小猫图标窗口模块
负责显示状态指示器小猫图标
"""
import tkinter as tk
import os
import time
from typing import Optional
import ctypes
from ctypes import POINTER, c_ulong


class CatWindow:
    """小猫图标窗口类"""
    
    def __init__(self, icon_path: str = "cat_icon.png", master=None):
        """
        初始化小猫窗口
        
        Args:
            icon_path: 小猫图标图片路径
            master: 父窗口（可选，默认为 None，会创建自己的 Tk 实例）
        """
        # 创建窗口 - 使用 Toplevel 而不是 Tk，避免多个 Tk 实例冲突
        if master is None:
            self.root = tk.Tk()
        else:
            self.root = tk.Toplevel(master)
        self.root.title("划词翻译 - 状态指示器")
        
        # 固定窗口大小为 27x27 像素
        self.window_size = 27
        self.root.geometry(f"{self.window_size}x{self.window_size}")
        
        # 设置窗口属性
        self.root.overrideredirect(True)  # 无边框
        self.root.attributes("-topmost", True)  # 置顶
        
        # 设置窗口完全透明
        self.root.attributes("-alpha", 1.0)  # 整体透明度
        self.root.attributes("-transparentcolor", "white")  # 将白色设为透明色
        
        # 初始隐藏窗口
        self.root.withdraw()
        
        # 加载图标
        self.icon_path = icon_path
        self.icon_image = None
        self._load_icon()
        
        # 状态
        self.visible = False
        self.running = True
        
        # 偏移量（鼠标右上角，向右偏移 3px，向上偏移 10px - 上移）
        self.offset_x = 3
        self.offset_y = -10
        
        # 消息显示功能
        self.message_label = None
        self.message_visible = False
        self.message_timer = None
        self._create_message_label()
    

    

    
    def _load_icon(self):
        """加载小猫图标（使用emoji替代Canvas绘制，支持不同状态）"""
        try:
            # 创建一个框架来容纳图标
            self.icon_frame = tk.Frame(self.root, bg="white")
            self.icon_frame.pack(fill=tk.BOTH, expand=True)
            
            # 小猫图标
            self.icon_label = tk.Label(
                self.icon_frame,
                text="🐱",
                font=(
                    "Segoe UI Emoji", 16
                ),
                bg="white"  # 白色背景，稍后设为透明
            )
            self.icon_label.pack(fill=tk.BOTH, expand=True)
            
            # 旋转箭头（初始隐藏）
            self.spinner_label = tk.Label(
                self.icon_frame,
                text="⟳",  # 旋转箭头emoji
                font=(
                    "Segoe UI Emoji", 16
                ),
                bg="white"  # 白色背景，稍后设为透明
            )
            # 初始隐藏旋转箭头
            self.spinner_label.pack(fill=tk.BOTH, expand=True)
            self.spinner_label.lower()
            
            # 添加旋转动画支持
            self.rotating = False
            self.rotation_angle = 0
        except Exception as e:
            print(f"创建小猫图标失败：{e}")
    
    def show(self):
        """显示窗口"""
        if not self.visible:
            self.visible = True
            
            # 获取鼠标位置
            x = self.root.winfo_pointerx()
            y = self.root.winfo_pointery()
            
            # 应用偏移（鼠标右上角，向右偏移 3px，向上偏移 3px）
            new_x = x + self.offset_x
            new_y = y + self.offset_y
            
            # 恢复窗口显示
            self.root.deiconify()
            
            # 设置位置
            self.root.geometry(f"+{new_x}+{new_y}")
    
    def hide(self):
        """隐藏窗口"""
        if self.visible:
            self.visible = False
            # 隐藏窗口
            self.root.withdraw()
    
    def follow_mouse(self):
        """
        跟随鼠标移动
        """
        if self.visible:
            # 获取鼠标位置
            x = self.root.winfo_pointerx()
            y = self.root.winfo_pointery()
            
            # 应用偏移
            new_x = x + self.offset_x
            new_y = y + self.offset_y
            
            # 更新窗口位置
            self.root.geometry(f"+{new_x}+{new_y}")
    
    def set_opacity(self, opacity: float):
        """
        设置透明度
        
        Args:
            opacity: 透明度值（0.0-1.0）
        """
        opacity = max(0.0, min(1.0, opacity))
        self.root.attributes("-alpha", opacity)
    
    def is_visible(self) -> bool:
        """检查窗口是否可见
        
        Returns:
            窗口是否可见
        """
        return self.visible
    
    def _create_message_label(self):
        """
        创建消息显示标签
        标签位于小猫窗口下方，用于显示提示信息
        """
        try:
            # 确保消息标签只创建一次
            if not hasattr(self, 'message_label') or self.message_label is None:
                self.message_label = tk.Label(
                    self.root,
                    text="",
                    font=(
                        "Microsoft YaHei", 9
                    ),
                    bg="#FFFAF0",  # 米白色背景
                    fg="#333333",  # 深灰色文字
                    padx=5,
                    pady=2,
                    relief="solid",
                    bd=1,
                    highlightthickness=0
                )
                
                # 初始隐藏消息标签
                self.message_label.lower()
                self.message_label.place(x=0, y=self.window_size, width=100, height=20)
        except Exception as e:
            print(f"创建消息标签失败：{e}")
            # 确保 message_label 不是 None
            if not hasattr(self, 'message_label'):
                self.message_label = None
    
    def show_message(self, message: str, duration: int = 3):
        """
        在小猫窗口下方显示消息
        
        Args:
            message: 要显示的消息文本
            duration: 消息显示持续时间（秒），默认为 3 秒
        """
        # 确保小猫窗口可见
        if not self.visible:
            self.show()
        
        # 确保消息标签已创建
        self._create_message_label()
        
        # 如果消息标签创建失败，直接返回
        if not hasattr(self, 'message_label') or self.message_label is None:
            print(f"无法显示消息：{message}，因为消息标签未创建成功")
            return
        
        # 避免短时间内重复显示相同消息
        if hasattr(self, '_last_message') and self._last_message == message:
            return
        self._last_message = message
        
        try:
            # 更新消息文本和样式
            self.message_label.config(
                text=message,
                bg="#F5F5F5",  # 浅灰色背景
                fg="#333333",  # 深灰色文字
                font=(
                    "Microsoft YaHei", 9
                ),
                padx=5,
                pady=2,
                relief="solid",
                bd=1,
                highlightthickness=0
            )
            
            # 调整标签宽度以适应文本
            self.message_label.update_idletasks()
            text_width = self.message_label.winfo_reqwidth()
            # 设置最小宽度为 100px
            label_width = max(text_width + 10, 100)
            
            # 显示消息标签
            self.message_visible = True
            self.message_label.lift()
            self.message_label.place(x=-(label_width - self.window_size) // 2, y=self.window_size, width=label_width, height=22)
            
            # 取消之前的计时器
            if hasattr(self, 'message_timer') and self.message_timer:
                self.root.after_cancel(self.message_timer)
            
            # 设置新的计时器，自动隐藏消息
            self.message_timer = self.root.after(duration * 1000, self.hide_message)
        except Exception as e:
            print(f"显示消息时发生错误：{e}")
    
    def hide_message(self):
        """
        隐藏消息标签
        """
        self.message_visible = False
        if hasattr(self, 'message_label'):
            self.message_label.lower()
        
        # 取消计时器
        if hasattr(self, 'message_timer') and self.message_timer:
            self.root.after_cancel(self.message_timer)
            self.message_timer = None
        
        # 清除最后消息记录
        if hasattr(self, '_last_message'):
            delattr(self, '_last_message')
    
    def start_rotation(self):
        """开始旋转箭头动画"""
        if not self.rotating:
            self.rotating = True
            # 显示旋转箭头，隐藏小猫图标
            self.spinner_label.lift()
            self.icon_label.lower()
            self._animate_rotation()

    def stop_rotation(self):
        """停止旋转箭头动画"""
        self.rotating = False
        # 显示小猫图标，隐藏旋转箭头
        self.icon_label.lift()
        self.spinner_label.lower()

    def _animate_rotation(self):
        """旋转动画函数"""
        if self.rotating:
            # 旋转箭头（这里使用不同的旋转箭头emoji来模拟旋转效果）
            rotation_emojis = ["⟳", "⟲", "⟳", "⟲"]
            self.rotation_angle = (self.rotation_angle + 1) % len(rotation_emojis)
            self.spinner_label.config(text=rotation_emojis[self.rotation_angle])
            # 持续动画
            self.root.after(200, self._animate_rotation)

    def destroy(self):
        """销毁窗口"""
        self.running = False
        self.hide_message()
        self.root.destroy()


if __name__ == "__main__":
    # 测试代码
    cat_window = CatWindow()
    cat_window.show()
    
    # 测试透明度
    cat_window.set_opacity(0.8)
    
    # 测试跟随鼠标
    def update_position():
        if cat_window.visible:
            cat_window.follow_mouse()
        cat_window.root.after(50, update_position)
    
    update_position()
    
    cat_window.root.mainloop()