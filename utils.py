"""
工具函数和 Windows API 封装模块
提供通用工具函数和 Windows 系统级操作
"""
import ctypes
import os
import sys
from ctypes import wintypes, Structure, POINTER, byref
from typing import Optional, Tuple, List


def resource_path(relative_path: str) -> str:
    """获取资源文件的绝对路径，兼容 PyInstaller 打包环境"""
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.abspath(".")
    return os.path.join(base, relative_path)


class MONITORINFO(Structure):
    """MONITORINFO 结构体"""
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


class User32:
    """封装 Windows API 相关函数"""
    
    # 加载 user32.dll
    _user32 = ctypes.windll.user32
    
    # 定义常量
    EM_GETSEL = 0x00B0
    EM_GETLINE = 0x00C4
    EM_LINELENGTH = 0x00C1
    
    @classmethod
    def get_foreground_window(cls) -> wintypes.HWND:
        """
        获取前景窗口
        
        Returns:
            前景窗口句柄
        """
        cls._user32.GetForegroundWindow.restype = wintypes.HWND
        return cls._user32.GetForegroundWindow()
    
    @classmethod
    def get_window_text(cls, hwnd: wintypes.HWND) -> str:
        """
        获取窗口文本
        
        Args:
            hwnd: 窗口句柄
            
        Returns:
            窗口文本
        """
        length = cls._user32.GetWindowTextLengthW(hwnd)
        buffer = ctypes.create_unicode_buffer(length + 1)
        cls._user32.GetWindowTextW(hwnd, buffer, length + 1)
        return buffer.value
    
    @classmethod
    def get_class_name(cls, hwnd: wintypes.HWND) -> str:
        """
        获取窗口类名
        
        Args:
            hwnd: 窗口句柄
            
        Returns:
            窗口类名
        """
        buffer = ctypes.create_unicode_buffer(256)
        cls._user32.GetClassNameW(hwnd, buffer, 256)
        return buffer.value
    
    @classmethod
    def send_message(cls, hwnd: wintypes.HWND, msg: int, 
                     wparam: int = 0, lparam: int = 0) -> int:
        """
        发送窗口消息
        
        Args:
            hwnd: 窗口句柄
            msg: 消息类型
            wparam: wParam 参数
            lparam: lParam 参数
            
        Returns:
            消息处理结果
        """
        cls._user32.SendMessageW.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
        ]
        cls._user32.SendMessageW.restype = wintypes.LPARAM
        return cls._user32.SendMessageW(hwnd, msg, wparam, lparam)
    
    @classmethod
    def get_selected_text(cls, hwnd: wintypes.HWND) -> str:
        """
        获取选中文本（适用于支持 EM_GETSEL 消息的控件）
        
        Args:
            hwnd: 窗口句柄
            
        Returns:
            选中的文本，如果失败返回空字符串
        """
        try:
            # 获取选择范围
            sel = cls.send_message(hwnd, cls.EM_GETSEL, 0, 0)
            start = sel & 0xFFFF
            end = (sel >> 16) & 0xFFFF
            
            if start == end:  # 没有选择任何文本
                return ""
            
            # 计算选中的字符数
            length = end - start
            if length <= 0:
                return ""
            
            # 创建缓冲区
            buffer = ctypes.create_unicode_buffer(length + 1)
            
            # 读取选中文本
            # 注意：EM_GETLINE 只能获取一行文本，这里简化处理
            line = cls.send_message(hwnd, cls.EM_GETLINE, start, ctypes.byref(buffer))
            return buffer.value[:min(length, line)]
        except Exception:
            return ""
    
    @classmethod
    def get_selected_text_generic(cls) -> str:
        """
        通用获取选中文本的方法，不依赖模拟Ctrl+C
        支持多种窗口类型，包括文本编辑器、浏览器、办公软件等
        
        Returns:
            选中的文本，如果失败返回空字符串
        """
        try:
            # 获取当前线程的GUI信息
            gui_thread_info = cls.GUITHREADINFO()
            gui_thread_info.cbSize = ctypes.sizeof(cls.GUITHREADINFO)
            
            # 获取当前活动线程的GUI信息
            if not cls._user32.GetGUIThreadInfo(0, ctypes.byref(gui_thread_info)):
                return ""
            
            # 获取当前焦点窗口
            focus_hwnd = gui_thread_info.hwndFocus
            if not focus_hwnd:
                return ""
            
            # 尝试使用标准方法获取选中文本
            selected_text = cls.get_selected_text(focus_hwnd)
            if selected_text:
                return selected_text
            
            # 尝试使用WM_GETTEXT获取整个文本，然后尝试获取选中范围
            # 注意：这只适用于某些特定窗口类型
            text_length = cls._user32.GetWindowTextLengthW(focus_hwnd)
            if text_length > 0:
                buffer = ctypes.create_unicode_buffer(text_length + 1)
                cls._user32.GetWindowTextW(focus_hwnd, buffer, text_length + 1)
                
                # 对于支持EM_GETSEL的窗口，尝试获取选择范围
                try:
                    sel = cls.send_message(focus_hwnd, cls.EM_GETSEL, 0, 0)
                    start = sel & 0xFFFF
                    end = (sel >> 16) & 0xFFFF
                    if start != end and end <= text_length:
                        return buffer.value[start:end]
                except Exception:
                    pass
            
            # 尝试使用GetClipboardData直接获取选中文本（如果已复制到剪贴板）
            if cls._user32.IsClipboardFormatAvailable(cls.CF_UNICODETEXT):
                if cls._user32.OpenClipboard(None):
                    try:
                        hclip = cls._user32.GetClipboardData(cls.CF_UNICODETEXT)
                        if hclip:
                            return ctypes.wstring_at(hclip)
                    except Exception:
                        pass
                    finally:
                        cls._user32.CloseClipboard()
            
            return ""
        except Exception:
            return ""
    
    @classmethod
    def get_screen_size(cls) -> Tuple[int, int]:
        """
        获取主屏幕尺寸
        
        Returns:
            (宽度，高度) 元组
        """
        width = cls._user32.GetSystemMetrics(0)
        height = cls._user32.GetSystemMetrics(1)
        return width, height
    
    @classmethod
    def get_monitor_info(cls, hmonitor) -> MONITORINFO:
        """
        获取显示器信息
        
        Args:
            hmonitor: 显示器句柄
            
        Returns:
            MONITORINFO 结构体
        """
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        cls._user32.GetMonitorInfoA(hmonitor, ctypes.byref(mi))
        return mi
    
    @classmethod
    def get_monitors(cls) -> List[Tuple[int, int, int, int]]:
        """
        获取所有显示器的信息
        
        Returns:
            列表，每个元素为 (left, top, right, bottom) 表示显示器的工作区域
        """
        monitors = []
        
        def callback(hmonitor, hdc, lprcMonitor, lparam):
            mi = cls.get_monitor_info(hmonitor)
            # 使用工作区域（rcWork）
            monitors.append((
                mi.rcWork.left,
                mi.rcWork.top,
                mi.rcWork.right,
                mi.rcWork.bottom
            ))
            return True  # 继续枚举
        
        MONITORENUMPROC = ctypes.WINFUNCTYPE(
            wintypes.BOOL,
            wintypes.HMONITOR,
            wintypes.HDC,
            POINTER(wintypes.RECT),
            wintypes.LPARAM
        )
        
        cls._user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(callback), 0)
        return monitors
    
    @classmethod
    def get_monitor_for_point(cls, x: int, y: int) -> Tuple[int, int, int, int]:
        """
        获取指定点所在的显示器
        
        Args:
            x: X 坐标
            y: Y 坐标
            
        Returns:
            (left, top, right, bottom) 显示器工作区域
        """
        monitors = cls.get_monitors()
        for monitor in monitors:
            left, top, right, bottom = monitor
            if left <= x < right and top <= y < bottom:
                return monitor
        
        # 如果点不在任何显示器上，返回主显示器
        return monitors[0] if monitors else (0, 0, *cls.get_screen_size())
    
    @classmethod
    def get_cursor_pos(cls) -> Tuple[int, int]:
        """
        获取鼠标光标位置
        
        Returns:
            (x, y) 坐标元组
        """
        point = wintypes.POINT()
        cls._user32.GetCursorPos(ctypes.byref(point))
        return point.x, point.y
    
    @classmethod
    def get_key_state(cls, key_code: int) -> bool:
        """
        获取按键状态
        
        Args:
            key_code: 虚拟键码
            
        Returns:
            按键是否被按下
        """
        state = cls._user32.GetAsyncKeyState(key_code)
        return state & 0x8000 != 0


def has_chinese_char(text: str) -> bool:
    """
    检测文本是否包含中文字符
    
    Args:
        text: 要检测的文本
        
    Returns:
        是否包含中文字符
    """
    return any(0x4e00 <= ord(c) <= 0x9fff for c in text)


def clamp(value: float, min_value: float, max_value: float) -> float:
    """
    限制值在指定范围内
    
    Args:
        value: 要限制的值
        min_value: 最小值
        max_value: 最大值
        
    Returns:
        限制后的值
    """
    return max(min_value, min(value, max_value))


def smooth_step(current: float, target: float, step: float = 0.1) -> float:
    """
    平滑过渡到目标值
    
    Args:
        current: 当前值
        target: 目标值
        step: 步长
        
    Returns:
        过渡后的值
    """
    if current < target:
        return min(current + step, target)
    else:
        return max(current - step, target)


def calculate_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    """
    计算两点之间的距离
    
    Args:
        x1, y1: 第一个点的坐标
        x2, y2: 第二个点的坐标
        
    Returns:
        距离
    """
    return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5


def limit_text_length(text: str, max_length: int, suffix: str = "...") -> str:
    """
    限制文本长度
    
    Args:
        text: 要限制的文本
        max_length: 最大长度
        suffix: 超出时添加的后缀
        
    Returns:
        限制后的文本
    """
    if len(text) <= max_length:
        return text
    return text[:max_length] + suffix
