"""
功能模式管理器模块
负责管理划词翻译和截图翻译的功能模式互斥关系
"""
from enum import Enum
from typing import Callable, List, Optional


class FunctionMode(Enum):
    """功能模式枚举"""
    NONE = "none"  # 无功能激活
    WORD_TRANSLATION = "word_translation"  # 划词翻译模式
    SCREENSHOT_TRANSLATION = "screenshot_translation"  # 截图翻译模式


class FunctionModeManager:
    """
    功能模式管理器（单例模式）
    
    负责管理当前激活的功能模式，实现功能模式互斥逻辑
    """
    
    _instance: Optional['FunctionModeManager'] = None
    
    def __new__(cls):
        """单例模式：确保只有一个实例"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化功能模式管理器"""
        if not hasattr(self, '_initialized'):
            self.current_mode: FunctionMode = FunctionMode.NONE
            self.mode_change_callbacks: List[Callable[[FunctionMode, FunctionMode], None]] = []
            self._initialized = True
            print(f"功能模式管理器初始化完成，当前模式：{self.current_mode.value}")
    
    def switch_to_mode(self, new_mode: FunctionMode) -> bool:
        """
        切换到新模式
        
        Args:
            new_mode: 新的功能模式
            
        Returns:
            切换是否成功
        """
        # 如果新模式与当前模式相同，不做任何操作
        if new_mode == self.current_mode:
            print(f"模式切换失败：已经是 {new_mode.value} 模式")
            return False
        
        # 如果当前模式不是NONE，需要先退出当前模式
        if self.current_mode != FunctionMode.NONE:
            print(f"退出当前模式：{self.current_mode.value}")
        
        # 切换到新模式
        old_mode = self.current_mode
        self.current_mode = new_mode
        
        print(f"模式切换成功：{old_mode.value} -> {new_mode.value}")
        
        # 触发所有回调函数
        self._notify_mode_change(old_mode, new_mode)
        
        return True
    
    def register_mode_change_callback(self, callback: Callable[[FunctionMode, FunctionMode], None]):
        """
        注册模式切换回调
        
        Args:
            callback: 回调函数，参数为(旧模式, 新模式)
        """
        if callback not in self.mode_change_callbacks:
            self.mode_change_callbacks.append(callback)
            print(f"已注册模式切换回调，当前共有 {len(self.mode_change_callbacks)} 个回调")
    
    def unregister_mode_change_callback(self, callback: Callable[[FunctionMode, FunctionMode], None]):
        """
        注销模式切换回调
        
        Args:
            callback: 要注销的回调函数
        """
        if callback in self.mode_change_callbacks:
            self.mode_change_callbacks.remove(callback)
            print(f"已注销模式切换回调，当前共有 {len(self.mode_change_callbacks)} 个回调")
    
    def get_current_mode(self) -> FunctionMode:
        """
        获取当前模式
        
        Returns:
            当前的功能模式
        """
        return self.current_mode
    
    def is_none_mode(self) -> bool:
        """
        检查是否为无功能模式
        
        Returns:
            是否为NONE模式
        """
        return self.current_mode == FunctionMode.NONE
    
    def is_word_translation_mode(self) -> bool:
        """
        检查是否为划词翻译模式
        
        Returns:
            是否为划词翻译模式
        """
        return self.current_mode == FunctionMode.WORD_TRANSLATION
    
    def is_screenshot_translation_mode(self) -> bool:
        """
        检查是否为截图翻译模式
        
        Returns:
            是否为截图翻译模式
        """
        return self.current_mode == FunctionMode.SCREENSHOT_TRANSLATION
    
    def reset_to_none(self):
        """重置为无功能模式"""
        if self.current_mode != FunctionMode.NONE:
            self.switch_to_mode(FunctionMode.NONE)
    
    def _notify_mode_change(self, old_mode: FunctionMode, new_mode: FunctionMode):
        """
        通知所有回调函数模式已切换
        
        Args:
            old_mode: 旧模式
            new_mode: 新模式
        """
        for callback in self.mode_change_callbacks:
            try:
                callback(old_mode, new_mode)
            except Exception as e:
                print(f"模式切换回调执行失败：{e}")
    
    @classmethod
    def reset_instance(cls):
        """重置单例实例（用于测试或重新初始化）"""
        if cls._instance is not None:
            cls._instance.current_mode = FunctionMode.NONE
            cls._instance.mode_change_callbacks.clear()
            cls._instance = None
            print("功能模式管理器实例已重置")


# 便捷函数
def get_mode_manager() -> FunctionModeManager:
    """
    获取功能模式管理器实例
    
    Returns:
        FunctionModeManager 实例
    """
    return FunctionModeManager()


if __name__ == "__main__":
    # 测试代码
    print("=== 功能模式管理器测试 ===")
    
    # 获取管理器实例
    manager = FunctionModeManager()
    
    # 注册回调
    def on_mode_change(old_mode: FunctionMode, new_mode: FunctionMode):
        print(f"回调触发：{old_mode.value} -> {new_mode.value}")
    
    manager.register_mode_change_callback(on_mode_change)
    
    # 测试模式切换
    print("\n测试 1: 切换到划词翻译模式")
    manager.switch_to_mode(FunctionMode.WORD_TRANSLATION)
    
    print("\n测试 2: 切换到截图翻译模式（应该失败，因为当前是划词翻译模式）")
    success = manager.switch_to_mode(FunctionMode.SCREENSHOT_TRANSLATION)
    print(f"切换结果：{'成功' if success else '失败'}")
    
    print("\n测试 3: 先切换到NONE模式")
    manager.switch_to_mode(FunctionMode.NONE)
    
    print("\n测试 4: 切换到截图翻译模式")
    manager.switch_to_mode(FunctionMode.SCREENSHOT_TRANSLATION)
    
    print("\n测试 5: 重置为NONE模式")
    manager.reset_to_none()
    
    print("\n测试 6: 检查模式状态")
    print(f"是否为NONE模式：{manager.is_none_mode()}")
    print(f"是否为划词翻译模式：{manager.is_word_translation_mode()}")
    print(f"是否为截图翻译模式：{manager.is_screenshot_translation_mode()}")
    
    # 重置实例
    FunctionModeManager.reset_instance()
    
    print("\n=== 测试完成 ===")
