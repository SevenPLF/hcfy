"""
键盘鼠标监听模块
负责全局键盘快捷键和鼠标选择监听
"""
import threading
import time
import ctypes
from typing import Optional, Callable
import keyboard
import pyperclip


class KeyboardMouseListener:
    """键盘鼠标监听器类"""
    
    def __init__(self, 
                 shortcut: str = "F2",
                 on_shortcut_pressed: Optional[Callable] = None,
                 on_selection_changed: Optional[Callable[[str], None]] = None):
        """
        初始化监听器
        
        Args:
            shortcut: 快捷键
            on_shortcut_pressed: 快捷键按下回调
            on_selection_changed: 选中内容变化回调
        """
        self.shortcut = shortcut
        self.on_shortcut_pressed = on_shortcut_pressed
        self.on_selection_changed = on_selection_changed
        
        self.running = False
        self.visible = True  # 悬浮窗是否可见
        
        self._keyboard_thread: Optional[threading.Thread] = None
        self._selection_thread: Optional[threading.Thread] = None
        
        # 鼠标选择状态
        self._left_button_state = False
        self._left_press_time = 0
        self._left_press_x = 0
        self._left_press_y = 0
        self._last_click_time = 0
        self._last_click_x = 0
        self._last_click_y = 0
        
        # 双击检测参数
        self._double_click_threshold = 0.6  # 秒，增加容错性
        self._double_click_distance = 15  # 像素，增加容错性
        
        # 剪贴板备份
        self._clipboard_backup = ""
    
    def start(self):
        """启动监听线程"""
        self.running = True
        
        # 启动键盘监听线程
        self._keyboard_thread = threading.Thread(
            target=self._listen_keyboard,
            daemon=True
        )
        self._keyboard_thread.start()
        
        # 启动鼠标选择监听线程
        self._selection_thread = threading.Thread(
            target=self._listen_mouse_selection,
            daemon=True
        )
        self._selection_thread.start()
    
    def stop(self):
        """停止监听线程"""
        self.running = False
        time.sleep(0.1)  # 等待线程退出
    
    def restart(self):
        """重启监听线程"""
        self.stop()
        self.running = True
        self.start()
    
    def set_shortcut(self, shortcut: str):
        """
        设置新的快捷键
        
        Args:
            shortcut: 新快捷键
        """
        self.shortcut = shortcut
    
    def set_visible(self, visible: bool):
        """
        设置可见状态
        
        Args:
            visible: 是否可见
        """
        self.visible = visible
    
    def _listen_keyboard(self):
        """
        键盘监听线程函数
        使用动态热键监听，支持实时更新快捷键
        """
        current_shortcut = None
        
        while self.running:
            try:
                # 检查快捷键是否变化
                if self.shortcut != current_shortcut:
                    # 移除旧的热键监听
                    if current_shortcut:
                        keyboard.remove_hotkey(current_shortcut)
                    
                    # 添加新的热键监听
                    def on_hotkey_pressed():
                        if self.on_shortcut_pressed:
                            # 修复：直接回调，由调用者处理显示/隐藏逻辑
                            self.on_shortcut_pressed()
                    
                    keyboard.add_hotkey(self.shortcut, on_hotkey_pressed)
                    current_shortcut = self.shortcut
                
                # 短暂延迟，降低CPU占用
                time.sleep(0.1)
                
            except Exception as e:
                # 忽略键盘监听错误，继续运行
                print(f"键盘监听错误：{e}")
                time.sleep(0.5)
    
    def _listen_mouse_selection(self):
        """鼠标选择监听线程函数"""
        while self.running:
            try:
                # 检查悬浮窗是否可见，只有可见时才处理鼠标选择
                if not self.visible:
                    time.sleep(0.2)
                    continue
                
                # 检查鼠标左键是否按下
                left_button = ctypes.windll.user32.GetAsyncKeyState(0x01)
                is_pressed = left_button & 0x8000 != 0
                
                # 检测左键按下事件（状态变化：未按下→按下）
                if is_pressed and not self._left_button_state:
                    self._handle_mouse_down()
                
                # 检测左键释放事件（状态变化：按下→未按下）
                elif not is_pressed and self._left_button_state:
                    self._handle_mouse_up()
                
                # 更新左键状态
                self._left_button_state = is_pressed
                
                # 每 100 毫秒检查一次
                time.sleep(0.1)
                
            except Exception as e:
                print(f"鼠标监听错误：{e}")
                time.sleep(0.1)
    
    def _handle_mouse_down(self):
        """处理鼠标按下事件"""
        # 记录按下时间和位置
        self._left_press_time = time.time()
        # 创建POINT结构来存储鼠标位置
        class POINT(ctypes.Structure):
            _fields_ = [('x', ctypes.c_long), ('y', ctypes.c_long)]
        
        point = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
        self._left_press_x = point.x
        self._left_press_y = point.y
    
    def _handle_mouse_up(self):
        """处理鼠标释放事件"""
        # 获取释放时间和位置
        release_time = time.time()
        # 创建POINT结构来存储鼠标位置
        class POINT(ctypes.Structure):
            _fields_ = [('x', ctypes.c_long), ('y', ctypes.c_long)]
        
        point = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
        release_x = point.x
        release_y = point.y
        
        # 计算按下持续时间和移动距离
        press_duration = release_time - self._left_press_time
        move_distance = self._calculate_distance(
            release_x, release_y, 
            self._left_press_x, self._left_press_y
        )
        
        # 判断操作类型
        should_get_content = False
        
        # 1. 拖动选择：移动距离超过 5 像素
        if move_distance > 5:
            should_get_content = True
        
        # 2. 双击选择
        else:
            time_since_last_click = release_time - self._last_click_time
            distance_from_last_click = self._calculate_distance(
                release_x, release_y,
                self._last_click_x, self._last_click_y
            )
            
            # 增强双击检测：允许更大的时间和距离容错
            if (time_since_last_click < self._double_click_threshold and 
                distance_from_last_click < self._double_click_distance):
                should_get_content = True
            
            # 额外检查：如果是双击，尝试获取选中文本
            # 有些应用中双击选择不会产生明显的拖动距离，需要特殊处理
            if time_since_last_click < self._double_click_threshold:
                # 尝试获取选中文本
                should_get_content = True
        
        if should_get_content:
            self._get_selection_content()
        
        # 更新上一次点击的时间和位置
        self._last_click_time = release_time
        self._last_click_x = release_x
        self._last_click_y = release_y
    
    def _calculate_distance(self, x1: int, y1: int, x2: int, y2: int) -> float:
        """计算两点之间的距离"""
        return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    
    def _get_selection_content(self):
        """
        获取选中内容
        增强版：使用Windows API直接获取选中文本，避免模拟Ctrl+C
        """
        try:
            # 短暂等待，确保选择完成（双击选择需要更长时间）
            time.sleep(0.08)
            
            # 使用Windows API直接获取选中文本，不依赖模拟Ctrl+C
            from utils import User32
            selected_text = User32.get_selected_text_generic()
            
            # 如果Windows API方法失败，尝试使用剪贴板方法作为备选
            if not selected_text.strip():
                # 备份当前剪贴板内容
                original_clipboard = pyperclip.paste()
                
                try:
                    # 模拟Ctrl+C作为备选方案
                    keyboard.press_and_release('ctrl+c')
                    time.sleep(0.06)
                    
                    # 获取选中内容
                    selected_text = pyperclip.paste()
                finally:
                    # 恢复剪贴板内容，增加容错处理
                    try:
                        pyperclip.copy(original_clipboard)
                    except:
                        pass
            
            # 检查选中内容是否有效
            stripped_text = selected_text.strip() if selected_text else ""
            
            if self.on_selection_changed:
                if stripped_text:
                    self.on_selection_changed(selected_text)
                else:
                    self.on_selection_changed("")
                    
        except Exception as e:
            print(f"获取选中内容失败：{e}")
            if self.on_selection_changed:
                # 即使出错，也尝试通知回调，避免翻译功能完全失效
                try:
                    self.on_selection_changed("")
                except:
                    pass
