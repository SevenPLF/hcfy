"""
窗口管理器模块
负责协调小猫窗口和翻译窗口的生命周期与交互
提供统一的 API 接口
"""
import threading
import time
from typing import Optional, Callable
from cat_window import CatWindow
from translation_window import TranslationWindow
from utils import User32


class WindowManager:
    """
    窗口管理器类
    
    负责管理小猫窗口和翻译窗口的显示逻辑，包括：
    - 窗口显示/隐藏控制
    - 鼠标跟随功能
    - 窗口切换逻辑
    - 资源管理
    """
    
    _instance: Optional['WindowManager'] = None
    
    def __init__(self, 
                 cat_icon_path: str = "cat_icon.png",
                 translation_opacity: float = 0.9,
                 master=None,
                 settings_manager=None):
        """
        初始化窗口管理器
        
        Args:
            cat_icon_path: 小猫图标路径，默认为 "cat_icon.png"
            translation_opacity: 翻译窗口透明度，范围 0.0-1.0，默认为 0.9
            master: 主窗口引用，用于创建 Toplevel 窗口
            settings_manager: 设置管理器实例，用于获取配置
        
        Raises:
            Exception: 窗口创建失败时抛出异常
        """
        self.master = master
        self.settings_manager = settings_manager  # 保存设置管理器引用
        try:
            # 创建小猫窗口，传递 master 引用
            self.cat_window = CatWindow(cat_icon_path, master=self.master)
            
            # 翻译窗口列表（支持多个窗口同时存在）
            self.translation_windows = []
            
            # 状态标志
            self._running = False
            self._cat_visible = False
            
            # 鼠标跟随相关
            self._mouse_follow_thread: Optional[threading.Thread] = None
            self._mouse_follow_interval = 0.01  # 10ms
            
            # 回调函数
            self._on_cat_show: Optional[Callable] = None
            self._on_cat_hide: Optional[Callable] = None
            self._on_translation_show: Optional[Callable] = None
            self._on_translation_hide: Optional[Callable] = None
            
            # 键盘监听器引用
            self.keyboard_listener = None
            
            print("窗口管理器初始化成功")
            
        except Exception as e:
            print(f"窗口管理器初始化失败：{e}")
            raise
    
    @classmethod
    def get_instance(cls, 
                     cat_icon_path: str = "cat_icon.png",
                     translation_opacity: float = 0.9,
                     settings_manager=None) -> 'WindowManager':
        """
        获取窗口管理器单例实例
        
        Args:
            cat_icon_path: 小猫图标路径
            translation_opacity: 翻译窗口透明度
            settings_manager: 设置管理器实例，用于获取配置
        
        Returns:
            WindowManager 实例
        """
        if cls._instance is None:
            cls._instance = cls(cat_icon_path, translation_opacity, settings_manager=settings_manager)
        return cls._instance
    
    @classmethod
    def reset_instance(cls):
        """重置单例实例（用于重新初始化）"""
        if cls._instance is not None:
            cls._instance.cleanup()
            cls._instance = None
    
    # ========== 公共 API 方法 ==========
    
    def start(self):
        """
        启动窗口管理器
        
        启动鼠标跟随线程，使小猫窗口能够跟随鼠标移动
        """
        if self._running:
            print("窗口管理器已在运行中")
            return
        
        self._running = True
        
        # 启动鼠标跟随线程
        self._mouse_follow_thread = threading.Thread(
            target=self._mouse_follow_loop,
            daemon=True,
            name="MouseFollowThread"
        )
        self._mouse_follow_thread.start()
        
        print("窗口管理器已启动")
    
    def stop(self):
        """
        停止窗口管理器
        
        停止鼠标跟随线程，但不销毁窗口实例
        """
        if not self._running:
            return
        
        self._running = False
        
        # 等待线程退出
        if self._mouse_follow_thread and self._mouse_follow_thread.is_alive():
            self._mouse_follow_thread.join(timeout=0.5)
        
        print("窗口管理器已停止")
    
    def show_cat(self):
        """
        显示小猫窗口
        
        显示小猫图标窗口，不隐藏翻译窗口
        """
        if self._cat_visible:
            return
        
        # 显示小猫窗口
        self._cat_visible = True
        self.cat_window.show()
        
        # 激活鼠标选择监听
        if self.keyboard_listener:
            self.keyboard_listener.set_visible(True)
        
        print("小猫窗口已显示")
        
        # 触发回调
        if self._on_cat_show:
            self._on_cat_show()
    
    def hide_cat(self):
        """
        隐藏小猫窗口
        
        隐藏小猫图标窗口，不影响翻译窗口
        """
        if not self._cat_visible:
            return
        
        self._cat_visible = False
        self.cat_window.hide()
        
        # 关闭鼠标选择监听
        if self.keyboard_listener:
            self.keyboard_listener.set_visible(False)
        
        print("小猫窗口已隐藏")
        
        # 触发回调
        if self._on_cat_hide:
            self._on_cat_hide()
    
    def show_translation(self, 
                         x: Optional[int] = None, 
                         y: Optional[int] = None,
                         source_text: str = "", 
                         translated_text: str = ""):
        """
        显示翻译窗口（支持多个窗口同时存在）
        
        在指定位置创建新的翻译结果窗口，不隐藏小猫窗口
        
        Args:
            x: X 坐标，默认为当前鼠标位置
            y: Y 坐标，默认为当前鼠标位置
            source_text: 原文内容
            translated_text: 翻译后的文本
        
        Raises:
            ValueError: 当坐标值无效时
        """
        # 获取或验证坐标
        if x is None or y is None:
            cursor_x, cursor_y = User32.get_cursor_pos()
            if x is None:
                x = cursor_x
            if y is None:
                y = cursor_y
        
        # 验证坐标有效性
        if not isinstance(x, int) or not isinstance(y, int):
            raise ValueError("坐标必须是整数")
        
        # 获取透明度设置（使用专门的翻译窗口透明度 30-100%）
        raw_opacity = self.settings_manager.get("translation_opacity", 85) if hasattr(self, 'settings_manager') else 85
        opacity = max(0.3, min(1.0, raw_opacity / 100.0))
        
        # 获取颜色设置
        source_bg = self.settings_manager.get("source_bg_color", '#E3F2FD') if hasattr(self, 'settings_manager') else '#E3F2FD'
        trans_bg = self.settings_manager.get("translated_bg_color", '#E8F5E9') if hasattr(self, 'settings_manager') else '#E8F5E9'
        
        # 获取字体设置
        font_family = self.settings_manager.get("font", "Arial") if hasattr(self, 'settings_manager') else "Arial"
        font_bold = self.settings_manager.get("font_bold", False) if hasattr(self, 'settings_manager') else False
        
        # 获取是否显示原文设置
        show_source = self.settings_manager.get("show_source", True) if hasattr(self, 'settings_manager') else True
        
        # 创建新的翻译窗口
        from translation_window import TranslationWindow
        new_window = TranslationWindow(
            on_close_callback=lambda: self._on_translation_window_close(new_window),
            opacity=opacity,
            master=self.master,
            source_bg_color=source_bg,
            translated_bg_color=trans_bg,
            close_all_callback=self.hide_all_translations,
            font_family=font_family,
            font_bold=font_bold,
            show_source=show_source,
            set_all_source_visible_callback=self.set_all_windows_source_visible
        )
        
        # 添加到窗口列表
        self.translation_windows.append(new_window)
        
        # 设置内容并显示
        new_window.set_content(source_text, translated_text)
        new_window.show(x, y)
        
        # 隐藏小猫窗口（每次翻译时都隐藏）
        if self._cat_visible:
            self.hide_cat()
        
        print(f"翻译窗口已创建在 ({x}, {y})，当前共有 {len(self.translation_windows)} 个窗口，小猫窗口已隐藏")
        
        # 触发回调
        if self._on_translation_show:
            self._on_translation_show()
    
    def hide_translation(self):
        """
        隐藏所有翻译窗口
        
        隐藏所有翻译结果窗口，并自动显示小猫窗口
        """
        # 隐藏所有窗口
        for window in self.translation_windows:
            try:
                window.hide()
            except:
                pass
        
        # 清空列表
        self.translation_windows.clear()
        
        print("所有翻译窗口已隐藏")
        
        # 自动显示小猫窗口
        if not self._cat_visible:
            self.show_cat()
    
    def hide_all_translations(self):
        """
        关闭所有翻译窗口（供工具栏调用）
        """
        for window in self.translation_windows[:]:  # 复制列表避免迭代中修改
            try:
                window.close()
            except:
                pass
        
        self.translation_windows.clear()
        print("所有翻译窗口已关闭")
    
    def close_last_translation(self):
        """
        关闭最后一个（最上层的）翻译窗口（供 ESC 键调用）
        """
        if self.translation_windows:
            last_window = self.translation_windows[-1]
            try:
                last_window.close()
            except Exception as e:
                print(f"关闭最后一个翻译窗口失败：{e}")
    
    def hide_all(self):
        """
        隐藏所有窗口
        
        同时隐藏小猫窗口和翻译窗口
        """
        self.hide_cat()
        self.hide_translation()
        print("所有窗口已隐藏")
    
    def toggle_windows(self):
        """
        切换窗口显示状态
        
        如果小猫窗口可见则隐藏，否则显示小猫窗口
        常用于快捷键切换功能
        """
        if self._cat_visible:
            self.hide_cat()
        else:
            self.show_cat()
    
    def start_mouse_follow(self):
        """
        启动鼠标跟随线程
        
        启动后台线程使小猫窗口跟随鼠标移动
        如果线程已在运行，则不会重复启动
        """
        if self._mouse_follow_thread and self._mouse_follow_thread.is_alive():
            print("鼠标跟随线程已在运行")
            return
        
        if not self._running:
            self._running = True
        
        self._mouse_follow_thread = threading.Thread(
            target=self._mouse_follow_loop,
            daemon=True,
            name="MouseFollowThread"
        )
        self._mouse_follow_thread.start()
        
        print("鼠标跟随线程已启动")
    
    def stop_mouse_follow(self):
        """
        停止鼠标跟随线程
        
        停止后台线程，小猫窗口将不再跟随鼠标移动
        """
        if not (self._mouse_follow_thread and self._mouse_follow_thread.is_alive()):
            return
        
        self._running = False
        self._mouse_follow_thread.join(timeout=0.5)
        
        print("鼠标跟随线程已停止")
    
    def cleanup(self):
        """
        清理资源
        
        停止所有线程，销毁所有窗口，释放资源
        调用此方法后，窗口管理器将无法继续使用
        """
        print("开始清理窗口管理器资源...")
        
        # 停止管理器
        self.stop()
        
        # 隐藏所有窗口
        self.hide_all()
        
        # 销毁窗口
        try:
            self.cat_window.destroy()
        except Exception as e:
            print(f"销毁小猫窗口失败：{e}")
        
        try:
            self.translation_window.close()
        except Exception as e:
            print(f"销毁翻译窗口失败：{e}")
        
        # 重置单例
        if WindowManager._instance is self:
            WindowManager._instance = None
        
        print("窗口管理器资源已清理")
    
    # ========== 配置方法 ==========
    
    def set_cat_opacity(self, opacity: float):
        """
        设置小猫窗口透明度
        
        Args:
            opacity: 透明度值，范围 0.0-1.0，0.0 完全透明，1.0 完全不透明
        
        Raises:
            ValueError: 当透明度值超出范围时
        """
        if not 0.0 <= opacity <= 1.0:
            raise ValueError("透明度值必须在 0.0-1.0 范围内")
        
        self.cat_window.set_opacity(opacity)
        print(f"小猫窗口透明度已设置为 {opacity}")
    
    def set_translation_opacity(self, opacity: float):
        """
        设置翻译窗口透明度
        
        Args:
            opacity: 透明度值，范围 0.0-1.0，0.0 完全透明，1.0 完全不透明
        
        Raises:
            ValueError: 当透明度值超出范围时
        """
        if not 0.0 <= opacity <= 1.0:
            raise ValueError("透明度值必须在 0.0-1.0 范围内")
        
        for window in self.translation_windows:
            try:
                window.set_opacity(opacity)
            except:
                pass
        print(f"翻译窗口透明度已设置为 {opacity}")
    
    def set_all_translations_opacity(self, opacity: float):
        """
        设置所有翻译窗口的透明度

        Args:
            opacity: 透明度值，范围 0.0-1.0
        """
        for window in self.translation_windows:
            try:
                window.set_opacity(opacity)
            except:
                pass
        print(f"所有翻译窗口透明度已设置为 {opacity}")
    
    def set_cat_offset(self, offset_x: int, offset_y: int):
        """
        设置小猫窗口相对于鼠标的偏移量
        
        Args:
            offset_x: X 方向偏移量（像素）
            offset_y: Y 方向偏移量（像素）
        """
        self.cat_window.offset_x = offset_x
        self.cat_window.offset_y = offset_y
        print(f"小猫窗口偏移量已设置为 ({offset_x}, {offset_y})")
    
    # ========== 状态查询方法 ==========
    
    def is_cat_visible(self) -> bool:
        """
        检查小猫窗口是否可见
        
        Returns:
            bool: 小猫窗口是否可见
        """
        return self._cat_visible
    
    def is_translation_visible(self) -> bool:
        """
        检查是否有翻译窗口可见
        
        Returns:
            bool: 是否有翻译窗口可见
        """
        for window in self.translation_windows:
            if window.is_visible():
                return True
        return False
        
    def start_spinner(self):
        """
        开始旋转箭头动画
        在翻译过程中显示旋转箭头
        """
        if hasattr(self, 'cat_window') and self.cat_window:
            self.cat_window.start_rotation()
            
    def stop_spinner(self):
        """
        停止旋转箭头动画
        翻译完成后恢复显示小猫图标
        """
        if hasattr(self, 'cat_window') and self.cat_window:
            self.cat_window.stop_rotation()
    
    def get_translation_count(self) -> int:
        """
        获取翻译窗口数量
        
        Returns:
            int: 翻译窗口数量
        """
        return len(self.translation_windows)
    
    def set_all_windows_source_visible(self, visible: bool):
        """
        设置所有翻译窗口的原文显示状态
        
        Args:
            visible: 是否显示原文
        """
        for window in self.translation_windows:
            if hasattr(window, '_source_visible') and window._source_visible != visible:
                window._toggle_source_visibility()
        print(f"所有翻译窗口原文显示状态已设置为: {visible}")
    
    def is_running(self) -> bool:
        """
        检查窗口管理器是否正在运行
        
        Returns:
            bool: 窗口管理器是否运行中
        """
        return self._running
    
    # ========== 回调设置方法 ==========
    
    def set_on_cat_show(self, callback: Callable):
        """
        设置小猫窗口显示回调
        
        Args:
            callback: 回调函数，无参数
        """
        self._on_cat_show = callback
    
    def set_on_cat_hide(self, callback: Callable):
        """
        设置小猫窗口隐藏回调
        
        Args:
            callback: 回调函数，无参数
        """
        self._on_cat_hide = callback
    
    def set_on_translation_show(self, callback: Callable):
        """
        设置翻译窗口显示回调
        
        Args:
            callback: 回调函数，无参数
        """
        self._on_translation_show = callback
    
    def set_on_translation_hide(self, callback: Callable):
        """
        设置翻译窗口隐藏回调
        
        Args:
            callback: 回调函数，无参数
        """
        self._on_translation_hide = callback
    
    # ========== 内部方法 ==========
    
    def _mouse_follow_loop(self):
        """
        鼠标跟随循环
        
        在后台线程中运行，持续更新小猫窗口位置以跟随鼠标
        """
        while self._running:
            try:
                if self._cat_visible:
                    # 获取鼠标位置
                    x, y = User32.get_cursor_pos()
                    
                    # 更新小猫窗口位置
                    self.cat_window.follow_mouse()
                
                # 等待下次更新
                time.sleep(self._mouse_follow_interval)
                
            except Exception as e:
                print(f"鼠标跟随循环错误：{e}")
                time.sleep(0.1)  # 错误时延长等待时间
    
    def _on_translation_window_close(self, window):
        """
        翻译窗口关闭回调
        
        当某个翻译窗口被关闭时调用，从列表中移除
        
        Args:
            window: 关闭的窗口对象
        """
        # 从列表中移除
        if window in self.translation_windows:
            self.translation_windows.remove(window)
        
        # 悬浮窗关闭后小猫不需要自动显示
        # 只在所有窗口都关闭时也不显示小猫，由用户通过 F2 或托盘唤出
        
        print(f"翻译窗口已关闭，剩余 {len(self.translation_windows)} 个窗口")
        
        # 触发外部回调
        if self._on_translation_hide:
            self._on_translation_hide()
    
    def set_keyboard_listener(self, listener):
        """
        设置键盘监听器引用
        
        Args:
            listener: KeyboardMouseListener 实例
        """
        self.keyboard_listener = listener
    
    def show_message(self, message: str, duration: int = 3):
        """
        通过小猫窗口显示消息
        
        Args:
            message: 要显示的消息文本
            duration: 消息显示持续时间（秒），默认为 3 秒
        """
        # 确保小猫窗口可见
        if not self._cat_visible:
            self.show_cat()
        # 显示消息
        self.cat_window.show_message(message, duration)


# 便捷函数
def create_window_manager(cat_icon_path: str = "cat_icon.png",
                          translation_opacity: float = 0.9) -> WindowManager:
    """
    创建窗口管理器实例的便捷函数
    
    Args:
        cat_icon_path: 小猫图标路径
        translation_opacity: 翻译窗口透明度
    
    Returns:
        WindowManager 实例
    """
    return WindowManager.get_instance(cat_icon_path, translation_opacity)


if __name__ == "__main__":
    # 测试代码
    print("=== 窗口管理器测试 ===")
    
    # 创建窗口管理器
    wm = WindowManager()
    
    # 设置回调
    wm.set_on_cat_show(lambda: print("回调：小猫窗口显示"))
    wm.set_on_cat_hide(lambda: print("回调：小猫窗口隐藏"))
    wm.set_on_translation_show(lambda: print("回调：翻译窗口显示"))
    wm.set_on_translation_hide(lambda: print("回调：翻译窗口隐藏"))
    
    # 启动管理器
    wm.start()
    
    # 测试显示小猫窗口
    print("\n测试 1: 显示小猫窗口")
    wm.show_cat()
    
    # 等待 2 秒
    time.sleep(2)
    
    # 测试显示翻译窗口
    print("\n测试 2: 显示翻译窗口")
    wm.show_translation(
        x=500,
        y=300,
        source_text="这是一个测试原文",
        translated_text="This is a sample original text."
    )
    
    # 等待 3 秒
    time.sleep(3)
    
    # 测试隐藏所有窗口
    print("\n测试 3: 隐藏所有窗口")
    wm.hide_all()
    
    # 等待 1 秒
    time.sleep(1)
    
    # 测试切换窗口
    print("\n测试 4: 切换窗口")
    wm.toggle_windows()
    
    # 等待 2 秒
    time.sleep(2)
    
    # 清理资源
    print("\n测试结束，清理资源")
    wm.cleanup()
    
    print("=== 测试完成 ===")
