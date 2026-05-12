"""
截图管理器模块
负责管理截图模式状态、创建遮罩窗口、处理区域选择和截图
"""
import threading
from typing import Optional, Callable
from PIL import ImageGrab, Image
from screenshot_overlay import ScreenshotOverlay
from function_mode import FunctionMode, FunctionModeManager


class ScreenshotManager:
    """
    截图管理器类
    
    负责管理截图模式的整个流程：
    1. 启动截图模式
    2. 显示遮罩窗口
    3. 处理区域选择与编辑（拖拽/缩放/标注）
    4. 贴图：截取编辑后的图像并创建贴图窗口
    """
    
    def __init__(self, 
                 settings_manager,
                 on_screenshot_captured: Optional[Callable[[Image.Image, int, int], None]] = None,
                 root_window=None):
        """
        初始化截图管理器
        
        Args:
            settings_manager: 设置管理器实例
            on_screenshot_captured: 截图完成回调，参数为(截图图像对象, x, y)
            root_window: 主Tkinter窗口，用于在主线程中显示截图窗口
        """
        self.settings_manager = settings_manager
        self.on_screenshot_captured = on_screenshot_captured
        self.root_window = root_window

        self.mode_manager = FunctionModeManager()

        self.overlay_window: Optional[ScreenshotOverlay] = None

        self.is_active = False

        print("截图管理器初始化完成")

    def start_screenshot_mode(self):
        """
        启动截图模式
        
        切换到截图翻译模式，显示遮罩窗口
        """
        if self.is_active:
            print("截图模式已经激活")
            return

        self.mode_manager.reset_to_none()

        if not self.mode_manager.switch_to_mode(FunctionMode.SCREENSHOT_TRANSLATION):
            print("无法切换到截图翻译模式")
            return

        self.is_active = True

        self._show_overlay()

        print("截图模式已启动")

    def stop_screenshot_mode(self):
        """
        停止截图模式
        
        隐藏遮罩窗口，重置为无功能模式
        """
        self.is_active = False

        if self.overlay_window:
            try:
                self.overlay_window.hide()
            except:
                pass
            self.overlay_window = None

        self.mode_manager.reset_to_none()

        print("截图模式已停止")

    def capture_region(self, x: int, y: int, width: int, height: int) -> Optional[Image.Image]:
        """
        截取指定区域的屏幕图像
        
        Args:
            x: 起始X坐标
            y: 起始Y坐标
            width: 宽度
            height: 高度
            
        Returns:
            截图图像对象，失败返回None
        """
        try:
            screenshot = ImageGrab.grab(bbox=(x, y, x + width, y + height))
            print(f"截图成功：({x}, {y}) {width}x{height}")
            return screenshot
        except Exception as e:
            print(f"截图失败：{e}")
            return None

    def _show_overlay(self):
        """显示遮罩窗口"""
        try:
            overlay_opacity = self.settings_manager.get("screenshot_overlay_opacity", 0.3)
            selection_color = self.settings_manager.get("screenshot_selection_color", "#2196F3")
            selection_width = self.settings_manager.get("screenshot_selection_width", 2)
            min_selection_size = self.settings_manager.get("screenshot_min_selection_size", 20)

            self.overlay_window = ScreenshotOverlay(
                on_pin_callback=self._on_pin,
                overlay_opacity=overlay_opacity,
                selection_color=selection_color,
                selection_width=selection_width,
                min_selection_size=min_selection_size
            )

            self.overlay_window.show()

            if self.is_active:
                self.stop_screenshot_mode()

        except Exception as e:
            print(f"显示遮罩窗口失败：{e}")
            self.stop_screenshot_mode()

    def _on_pin(self, x: int, y: int, width: int, height: int):
        """
        贴图回调：编辑器中的"贴图"按钮被点击
        
        截取编辑后的区域，触发回调创建贴图窗口
        
        Args:
            x: 起始X坐标
            y: 起始Y坐标
            width: 宽度
            height: 高度
        """
        print(f"贴图：({x}, {y}) {width}x{height}")

        screenshot = self.capture_region(x, y, width, height)

        self.stop_screenshot_mode()

        if screenshot and self.on_screenshot_captured:
            try:
                self.on_screenshot_captured(screenshot, x, y)
            except Exception as e:
                print(f"截图回调执行失败：{e}")

    def is_screenshot_mode_active(self) -> bool:
        """
        检查截图模式是否激活
        
        Returns:
            截图模式是否激活
        """
        return self.is_active


if __name__ == "__main__":
    # 测试代码
    print("=== 截图管理器测试 ===")
    
    # 模拟设置管理器
    class MockSettingsManager:
        def get(self, key, default=None):
            defaults = {
                "screenshot_overlay_opacity": 0.3,
                "screenshot_selection_color": "#2196F3",
                "screenshot_selection_width": 2,
                "screenshot_min_selection_size": 20
            }
            return defaults.get(key, default)
    
    def on_screenshot_captured(screenshot: Image.Image):
        print(f"截图已捕获：{screenshot.size}")
        # 保存截图
        screenshot.save("test_screenshot.png")
        print("截图已保存为 test_screenshot.png")
    
    settings_manager = MockSettingsManager()
    screenshot_manager = ScreenshotManager(
        settings_manager=settings_manager,
        on_screenshot_captured=on_screenshot_captured
    )
    
    print("\n启动截图模式...")
    print("提示：按ESC取消，拖动鼠标选择区域")
    screenshot_manager.start_screenshot_mode()
    
    print("\n=== 测试完成 ===")
