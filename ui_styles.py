"""
UI样式管理模块
负责加载、管理和提供UI样式配置
"""
import json
import os
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ColorPalette:
    """颜色调色板"""
    primary_main: str = "#2196F3"
    primary_light: str = "#64B5F6"
    primary_dark: str = "#1976D2"
    
    secondary_main: str = "#4CAF50"
    secondary_light: str = "#81C784"
    secondary_dark: str = "#388E3C"
    
    error_main: str = "#F44336"
    error_light: str = "#EF5350"
    error_dark: str = "#D32F2F"
    
    warning_main: str = "#FF9800"
    warning_light: str = "#FFB74D"
    warning_dark: str = "#F57C00"
    
    success_main: str = "#4CAF50"
    success_light: str = "#81C784"
    success_dark: str = "#388E3C"
    
    # 文本区域颜色
    source_bg: str = "#E3F2FD"
    source_fg: str = "#0D47A1"
    source_border: str = "#90CAF9"
    
    translated_bg: str = "#E8F5E9"
    translated_fg: str = "#1B5E20"
    translated_border: str = "#A5D6A7"


@dataclass
class TypographyConfig:
    """字体配置"""
    font_family_primary: str = "Microsoft YaHei"
    font_family_secondary: str = "SimHei"
    font_family_fallback: str = "Arial"
    
    font_size_xs: int = 10
    font_size_sm: int = 11
    font_size_md: int = 12
    font_size_lg: int = 14
    font_size_xl: int = 16
    font_size_xxl: int = 18
    font_size_title: int = 20


@dataclass
class ScreenshotOverlayStyle:
    """截图遮罩窗口样式"""
    # 遮罩样式
    overlay_color: str = "#000000"
    overlay_opacity: float = 0.5
    
    # 选择框样式
    selection_border_color: str = "#2196F3"
    selection_border_width: int = 2
    selection_corner_size: int = 12
    selection_corner_color: str = "#2196F3"
    
    # 尺寸显示样式
    size_display_bg_color: str = "#2196F3"
    size_display_text_color: str = "#FFFFFF"
    size_display_font_size: int = 12
    size_display_padding_x: int = 8
    size_display_padding_y: int = 4
    size_display_border_radius: int = 4
    
    # 提示文字样式
    hint_text: str = "按住鼠标左键拖动选择区域，ESC取消"
    hint_text_color: str = "#FFFFFF"
    hint_bg_color: str = "rgba(0, 0, 0, 0.7)"
    hint_font_size: int = 14
    
    # 十字线样式
    crosshair_enabled: bool = True
    crosshair_color: str = "#FFFFFF"
    crosshair_width: int = 1
    crosshair_opacity: float = 0.8
    
    # 最小选择尺寸
    min_selection_size: int = 20


@dataclass
class TranslationWindowStyle:
    """翻译结果窗口样式"""
    # 窗口样式
    window_opacity: float = 0.95
    window_border_radius: int = 8
    window_min_width: int = 300
    window_max_width: int = 500
    window_min_height: int = 100
    window_max_height: int = 500
    
    # 原文区域样式
    source_bg_color: str = "#E3F2FD"
    source_text_color: str = "#0D47A1"
    source_font_size: int = 12
    source_padding_x: int = 10
    source_padding_y: int = 8
    source_border_color: str = "#90CAF9"
    
    # 译文区域样式
    translated_bg_color: str = "#E8F5E9"
    translated_text_color: str = "#1B5E20"
    translated_font_size: int = 12
    translated_padding_x: int = 10
    translated_padding_y: int = 8
    translated_border_color: str = "#A5D6A7"
    
    # 按钮栏样式
    button_bar_bg_color: str = "#FAFAFA"
    button_bar_height: int = 36
    button_size: int = 24
    button_color: str = "#616161"
    button_hover_color: str = "#2196F3"
    button_gap: int = 8


@dataclass
class LoadingAnimationStyle:
    """加载动画样式"""
    # OCR加载动画
    ocr_text: str = "OCR识别中..."
    ocr_color: str = "#2196F3"
    ocr_size: int = 32
    ocr_animation_duration_ms: int = 1000
    
    # 翻译加载动画
    translation_text: str = "翻译中..."
    translation_color: str = "#4CAF50"
    translation_size: int = 32
    translation_animation_duration_ms: int = 800
    
    # 通用样式
    bg_color: str = "rgba(255, 255, 255, 0.95)"
    text_color: str = "#424242"
    font_size: int = 12
    padding: int = 16
    border_radius: int = 8
    
    # 进度条样式
    progress_bar_enabled: bool = True
    progress_bar_height: int = 4
    progress_bar_color: str = "#2196F3"
    progress_bar_bg_color: str = "#E0E0E0"


@dataclass
class ToastStyle:
    """提示框样式"""
    # 容器样式
    bg_color: str = "#323232"
    text_color: str = "#FFFFFF"
    font_size: int = 14
    padding_x: int = 20
    padding_y: int = 12
    border_radius: int = 8
    opacity: float = 0.95
    
    # 动画时长
    fade_in_duration_ms: int = 200
    display_duration_ms: int = 1500
    fade_out_duration_ms: int = 200


@dataclass
class ErrorToastStyle:
    """错误提示样式"""
    # 容器样式
    bg_color: str = "#FFFFFF"
    border_color: str = "#FFCDD2"
    border_radius: int = 8
    padding: int = 16
    min_width: int = 280
    max_width: int = 400
    
    # 标题样式
    title_color: str = "#C62828"
    title_font_size: int = 14
    
    # 消息样式
    message_color: str = "#616161"
    message_font_size: int = 12
    
    # 图标样式
    icon_size: int = 40
    icon_bg_color: str = "#FFEBEE"
    
    # 按钮样式
    button_bg_color: str = "#F44336"
    button_text_color: str = "#FFFFFF"
    button_hover_bg_color: str = "#D32F2F"


@dataclass
class IconConfig:
    """图标配置"""
    size_sm: int = 16
    size_md: int = 24
    size_lg: int = 32
    size_xl: int = 48
    
    color_default: str = "#616161"
    color_primary: str = "#2196F3"
    color_secondary: str = "#4CAF50"
    color_error: str = "#F44336"
    color_warning: str = "#FF9800"
    color_success: str = "#4CAF50"
    color_disabled: str = "#BDBDBD"


class UIStyleManager:
    """UI样式管理器（单例模式）"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not UIStyleManager._initialized:
            self._styles: Dict[str, Any] = {}
            self._config_path: Optional[str] = None
            
            # 初始化样式对象
            self.colors = ColorPalette()
            self.typography = TypographyConfig()
            self.screenshot_overlay = ScreenshotOverlayStyle()
            self.translation_window = TranslationWindowStyle()
            self.loading_animation = LoadingAnimationStyle()
            self.toast = ToastStyle()
            self.error_toast = ErrorToastStyle()
            self.icons = IconConfig()
            
            UIStyleManager._initialized = True
    
    def load_from_file(self, config_path: str) -> bool:
        """
        从JSON文件加载样式配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            是否加载成功
        """
        try:
            if not os.path.exists(config_path):
                print(f"样式配置文件不存在: {config_path}")
                return False
            
            with open(config_path, 'r', encoding='utf-8') as f:
                self._styles = json.load(f)
            
            self._config_path = config_path
            self._apply_styles()
            return True
            
        except Exception as e:
            print(f"加载样式配置失败: {e}")
            return False
    
    def _apply_styles(self):
        """应用加载的样式配置到样式对象"""
        if not self._styles:
            return
        
        # 应用设计令牌
        tokens = self._styles.get('design_tokens', {})
        
        # 应用颜色
        colors = tokens.get('colors', {})
        primary = colors.get('primary', {})
        self.colors.primary_main = primary.get('main', self.colors.primary_main)
        self.colors.primary_light = primary.get('light', self.colors.primary_light)
        self.colors.primary_dark = primary.get('dark', self.colors.primary_dark)
        
        secondary = colors.get('secondary', {})
        self.colors.secondary_main = secondary.get('main', self.colors.secondary_main)
        self.colors.secondary_light = secondary.get('light', self.colors.secondary_light)
        self.colors.secondary_dark = secondary.get('dark', self.colors.secondary_dark)
        
        error = colors.get('error', {})
        self.colors.error_main = error.get('main', self.colors.error_main)
        self.colors.error_light = error.get('light', self.colors.error_light)
        self.colors.error_dark = error.get('dark', self.colors.error_dark)
        
        warning = colors.get('warning', {})
        self.colors.warning_main = warning.get('main', self.colors.warning_main)
        self.colors.warning_light = warning.get('light', self.colors.warning_light)
        self.colors.warning_dark = warning.get('dark', self.colors.warning_dark)
        
        success = colors.get('success', {})
        self.colors.success_main = success.get('main', self.colors.success_main)
        self.colors.success_light = success.get('light', self.colors.success_light)
        self.colors.success_dark = success.get('dark', self.colors.success_dark)
        
        source_text = colors.get('source_text', {})
        self.colors.source_bg = source_text.get('bg', self.colors.source_bg)
        self.colors.source_fg = source_text.get('fg', self.colors.source_fg)
        self.colors.source_border = source_text.get('border', self.colors.source_border)
        
        translated_text = colors.get('translated_text', {})
        self.colors.translated_bg = translated_text.get('bg', self.colors.translated_bg)
        self.colors.translated_fg = translated_text.get('fg', self.colors.translated_fg)
        self.colors.translated_border = translated_text.get('border', self.colors.translated_border)
        
        # 应用字体配置
        typography = tokens.get('typography', {})
        font_family = typography.get('font_family', {})
        self.typography.font_family_primary = font_family.get('primary', self.typography.font_family_primary)
        self.typography.font_family_secondary = font_family.get('secondary', self.typography.font_family_secondary)
        self.typography.font_family_fallback = font_family.get('fallback', self.typography.font_family_fallback)
        
        font_size = typography.get('font_size', {})
        self.typography.font_size_xs = font_size.get('xs', self.typography.font_size_xs)
        self.typography.font_size_sm = font_size.get('sm', self.typography.font_size_sm)
        self.typography.font_size_md = font_size.get('md', self.typography.font_size_md)
        self.typography.font_size_lg = font_size.get('lg', self.typography.font_size_lg)
        self.typography.font_size_xl = font_size.get('xl', self.typography.font_size_xl)
        self.typography.font_size_xxl = font_size.get('xxl', self.typography.font_size_xxl)
        self.typography.font_size_title = font_size.get('title', self.typography.font_size_title)
        
        # 应用截图遮罩样式
        overlay_config = self._styles.get('screenshot_overlay', {})
        overlay = overlay_config.get('overlay', {})
        self.screenshot_overlay.overlay_color = overlay.get('color', self.screenshot_overlay.overlay_color)
        self.screenshot_overlay.overlay_opacity = overlay.get('opacity', self.screenshot_overlay.overlay_opacity)
        
        selection = overlay_config.get('selection', {})
        self.screenshot_overlay.selection_border_color = selection.get('border_color', self.screenshot_overlay.selection_border_color)
        self.screenshot_overlay.selection_border_width = selection.get('border_width', self.screenshot_overlay.selection_border_width)
        self.screenshot_overlay.selection_corner_size = selection.get('corner_size', self.screenshot_overlay.selection_corner_size)
        self.screenshot_overlay.selection_corner_color = selection.get('corner_color', self.screenshot_overlay.selection_corner_color)
        
        size_display = overlay_config.get('size_display', {})
        self.screenshot_overlay.size_display_bg_color = size_display.get('bg_color', self.screenshot_overlay.size_display_bg_color)
        self.screenshot_overlay.size_display_text_color = size_display.get('text_color', self.screenshot_overlay.size_display_text_color)
        self.screenshot_overlay.size_display_font_size = size_display.get('font_size', self.screenshot_overlay.size_display_font_size)
        self.screenshot_overlay.size_display_padding_x = size_display.get('padding_x', self.screenshot_overlay.size_display_padding_x)
        self.screenshot_overlay.size_display_padding_y = size_display.get('padding_y', self.screenshot_overlay.size_display_padding_y)
        self.screenshot_overlay.size_display_border_radius = size_display.get('border_radius', self.screenshot_overlay.size_display_border_radius)
        
        hint = overlay_config.get('hint_text', {})
        self.screenshot_overlay.hint_text = hint.get('text', self.screenshot_overlay.hint_text)
        self.screenshot_overlay.hint_text_color = hint.get('text_color', self.screenshot_overlay.hint_text_color)
        self.screenshot_overlay.hint_bg_color = hint.get('bg_color', self.screenshot_overlay.hint_bg_color)
        self.screenshot_overlay.hint_font_size = hint.get('font_size', self.screenshot_overlay.hint_font_size)
        
        crosshair = overlay_config.get('crosshair', {})
        self.screenshot_overlay.crosshair_enabled = crosshair.get('enabled', self.screenshot_overlay.crosshair_enabled)
        self.screenshot_overlay.crosshair_color = crosshair.get('color', self.screenshot_overlay.crosshair_color)
        self.screenshot_overlay.crosshair_width = crosshair.get('width', self.screenshot_overlay.crosshair_width)
        self.screenshot_overlay.crosshair_opacity = crosshair.get('opacity', self.screenshot_overlay.crosshair_opacity)
        
        # 应用翻译窗口样式
        window_config = self._styles.get('translation_result_window', {})
        window = window_config.get('window', {})
        self.translation_window.window_opacity = window.get('opacity', self.translation_window.window_opacity)
        self.translation_window.window_border_radius = window.get('border_radius', self.translation_window.window_border_radius)
        self.translation_window.window_min_width = window.get('min_width', self.translation_window.window_min_width)
        self.translation_window.window_max_width = window.get('max_width', self.translation_window.window_max_width)
        self.translation_window.window_min_height = window.get('min_height', self.translation_window.window_min_height)
        self.translation_window.window_max_height = window.get('max_height', self.translation_window.window_max_height)
        
        source_area = window_config.get('source_area', {})
        source_content = source_area.get('content', {})
        self.translation_window.source_bg_color = source_content.get('bg_color', self.translation_window.source_bg_color)
        self.translation_window.source_text_color = source_content.get('text_color', self.translation_window.source_text_color)
        self.translation_window.source_font_size = source_content.get('font_size', self.translation_window.source_font_size)
        self.translation_window.source_padding_x = source_content.get('padding_x', self.translation_window.source_padding_x)
        self.translation_window.source_padding_y = source_content.get('padding_y', self.translation_window.source_padding_y)
        source_border = source_content.get('border', {})
        self.translation_window.source_border_color = source_border.get('color', self.translation_window.source_border_color)
        
        translated_area = window_config.get('translated_area', {})
        translated_content = translated_area.get('content', {})
        self.translation_window.translated_bg_color = translated_content.get('bg_color', self.translation_window.translated_bg_color)
        self.translation_window.translated_text_color = translated_content.get('text_color', self.translation_window.translated_text_color)
        self.translation_window.translated_font_size = translated_content.get('font_size', self.translation_window.translated_font_size)
        self.translation_window.translated_padding_x = translated_content.get('padding_x', self.translation_window.translated_padding_x)
        self.translation_window.translated_padding_y = translated_content.get('padding_y', self.translation_window.translated_padding_y)
        translated_border = translated_content.get('border', {})
        self.translation_window.translated_border_color = translated_border.get('color', self.translation_window.translated_border_color)
        
        button_bar = window_config.get('button_bar', {})
        self.translation_window.button_bar_bg_color = button_bar.get('bg_color', self.translation_window.button_bar_bg_color)
        self.translation_window.button_bar_height = button_bar.get('height', self.translation_window.button_bar_height)
        self.translation_window.button_size = button_bar.get('size', self.translation_window.button_size)
        buttons = button_bar.get('buttons', {})
        if buttons:
            first_button = list(buttons.values())[0] if buttons else {}
            self.translation_window.button_color = first_button.get('color', self.translation_window.button_color)
            self.translation_window.button_hover_color = first_button.get('hover_color', self.translation_window.button_hover_color)
        self.translation_window.button_gap = button_bar.get('gap', self.translation_window.button_gap)
        
        # 应用加载动画样式
        loading_config = self._styles.get('loading_animation', {})
        ocr_loading = loading_config.get('ocr_loading', {})
        self.loading_animation.ocr_text = ocr_loading.get('text', self.loading_animation.ocr_text)
        self.loading_animation.ocr_color = ocr_loading.get('color', self.loading_animation.ocr_color)
        self.loading_animation.ocr_size = ocr_loading.get('size', self.loading_animation.ocr_size)
        self.loading_animation.ocr_animation_duration_ms = ocr_loading.get('animation_duration_ms', self.loading_animation.ocr_animation_duration_ms)
        
        translation_loading = loading_config.get('translation_loading', {})
        self.loading_animation.translation_text = translation_loading.get('text', self.loading_animation.translation_text)
        self.loading_animation.translation_color = translation_loading.get('color', self.loading_animation.translation_color)
        self.loading_animation.translation_size = translation_loading.get('size', self.loading_animation.translation_size)
        self.loading_animation.translation_animation_duration_ms = translation_loading.get('animation_duration_ms', self.loading_animation.translation_animation_duration_ms)
        
        self.loading_animation.bg_color = ocr_loading.get('bg_color', self.loading_animation.bg_color)
        self.loading_animation.text_color = ocr_loading.get('text_color', self.loading_animation.text_color)
        self.loading_animation.font_size = ocr_loading.get('font_size', self.loading_animation.font_size)
        self.loading_animation.padding = ocr_loading.get('padding', self.loading_animation.padding)
        self.loading_animation.border_radius = ocr_loading.get('border_radius', self.loading_animation.border_radius)
        
        progress_bar = ocr_loading.get('progress_bar', {})
        self.loading_animation.progress_bar_enabled = progress_bar.get('enabled', self.loading_animation.progress_bar_enabled)
        self.loading_animation.progress_bar_height = progress_bar.get('height', self.loading_animation.progress_bar_height)
        self.loading_animation.progress_bar_color = progress_bar.get('color', self.loading_animation.progress_bar_color)
        self.loading_animation.progress_bar_bg_color = progress_bar.get('bg_color', self.loading_animation.progress_bar_bg_color)
        
        # 应用提示框样式
        toast_config = self._styles.get('mode_switch_toast', {})
        container = toast_config.get('container', {})
        self.toast.bg_color = container.get('bg_color', self.toast.bg_color)
        self.toast.opacity = container.get('opacity', self.toast.opacity)
        self.toast.border_radius = container.get('border_radius', self.toast.border_radius)
        self.toast.padding_x = container.get('padding_x', self.toast.padding_x)
        self.toast.padding_y = container.get('padding_y', self.toast.padding_y)
        
        content = toast_config.get('content', {})
        self.toast.text_color = content.get('text_color', self.toast.text_color)
        self.toast.font_size = content.get('font_size', self.toast.font_size)
        
        animation = toast_config.get('animation', {})
        self.toast.fade_in_duration_ms = animation.get('fade_in_duration_ms', self.toast.fade_in_duration_ms)
        self.toast.display_duration_ms = animation.get('display_duration_ms', self.toast.display_duration_ms)
        self.toast.fade_out_duration_ms = animation.get('fade_out_duration_ms', self.toast.fade_out_duration_ms)
        
        # 应用错误提示样式
        error_config = self._styles.get('error_toast', {})
        error_container = error_config.get('container', {})
        self.error_toast.bg_color = error_container.get('bg_color', self.error_toast.bg_color)
        self.error_toast.border_color = error_container.get('border_color', self.error_toast.border_color)
        self.error_toast.border_radius = error_container.get('border_radius', self.error_toast.border_radius)
        self.error_toast.padding = error_container.get('padding', self.error_toast.padding)
        self.error_toast.min_width = error_container.get('min_width', self.error_toast.min_width)
        self.error_toast.max_width = error_container.get('max_width', self.error_toast.max_width)
        
        title = error_config.get('title', {})
        self.error_toast.title_color = title.get('text_color', self.error_toast.title_color)
        self.error_toast.title_font_size = title.get('font_size', self.error_toast.title_font_size)
        
        message = error_config.get('message', {})
        self.error_toast.message_color = message.get('text_color', self.error_toast.message_color)
        self.error_toast.message_font_size = message.get('font_size', self.error_toast.message_font_size)
        
        icon_area = error_config.get('icon_area', {})
        self.error_toast.icon_size = icon_area.get('size', self.error_toast.icon_size)
        self.error_toast.icon_bg_color = icon_area.get('bg_color', self.error_toast.icon_bg_color)
        
        action_button = error_config.get('action_button', {})
        self.error_toast.button_bg_color = action_button.get('bg_color', self.error_toast.button_bg_color)
        self.error_toast.button_text_color = action_button.get('text_color', self.error_toast.button_text_color)
        self.error_toast.button_hover_bg_color = action_button.get('hover_bg_color', self.error_toast.button_hover_bg_color)
        
        # 应用图标配置
        icons_config = self._styles.get('icons', {})
        size = icons_config.get('size', {})
        self.icons.size_sm = size.get('sm', self.icons.size_sm)
        self.icons.size_md = size.get('md', self.icons.size_md)
        self.icons.size_lg = size.get('lg', self.icons.size_lg)
        self.icons.size_xl = size.get('xl', self.icons.size_xl)
        
        color = icons_config.get('color', {})
        self.icons.color_default = color.get('default', self.icons.color_default)
        self.icons.color_primary = color.get('primary', self.icons.color_primary)
        self.icons.color_secondary = color.get('secondary', self.icons.color_secondary)
        self.icons.color_error = color.get('error', self.icons.color_error)
        self.icons.color_warning = color.get('warning', self.icons.color_warning)
        self.icons.color_success = color.get('success', self.icons.color_success)
        self.icons.color_disabled = color.get('disabled', self.icons.color_disabled)
    
    def get_style(self, path: str, default: Any = None) -> Any:
        """
        获取样式值
        
        Args:
            path: 样式路径，如 "screenshot_overlay.overlay.opacity"
            default: 默认值
            
        Returns:
            样式值
        """
        keys = path.split('.')
        value = self._styles
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_icon_path(self, icon_name: str) -> str:
        """
        获取图标文件路径
        
        Args:
            icon_name: 图标名称（不含扩展名）
            
        Returns:
            图标文件绝对路径
        """
        # 获取项目根目录
        project_root = Path(__file__).parent.parent
        icon_path = project_root / "resources" / "icons" / f"{icon_name}.svg"
        return str(icon_path)
    
    def get_font_tuple(self, size: int = 12, bold: bool = False) -> tuple:
        """
        获取字体元组（用于Tkinter）
        
        Args:
            size: 字体大小
            bold: 是否粗体
            
        Returns:
            字体元组 (font_family, size, weight)
        """
        weight = "bold" if bold else "normal"
        return (self.typography.font_family_primary, size, weight)


# 全局样式管理器实例
_style_manager: Optional[UIStyleManager] = None


def get_style_manager() -> UIStyleManager:
    """获取全局样式管理器实例"""
    global _style_manager
    if _style_manager is None:
        _style_manager = UIStyleManager()
    return _style_manager


def init_styles(config_path: Optional[str] = None) -> UIStyleManager:
    """
    初始化样式管理器
    
    Args:
        config_path: 配置文件路径，如果为None则使用默认路径
        
    Returns:
        样式管理器实例
    """
    global _style_manager
    _style_manager = get_style_manager()
    
    if config_path is None:
        # 使用默认配置路径
        project_root = Path(__file__).parent.parent
        config_path = str(project_root / "resources" / "styles" / "ui_styles.json")
    
    _style_manager.load_from_file(config_path)
    return _style_manager


# 使用示例
if __name__ == "__main__":
    # 初始化样式管理器
    manager = init_styles()
    
    # 打印样式信息
    print("=== 颜色调色板 ===")
    print(f"主色: {manager.colors.primary_main}")
    print(f"原文背景: {manager.colors.source_bg}")
    print(f"译文背景: {manager.colors.translated_bg}")
    
    print("\n=== 截图遮罩样式 ===")
    print(f"遮罩透明度: {manager.screenshot_overlay.overlay_opacity}")
    print(f"选择框颜色: {manager.screenshot_overlay.selection_border_color}")
    print(f"最小选择尺寸: {manager.screenshot_overlay.min_selection_size}")
    
    print("\n=== 翻译窗口样式 ===")
    print(f"窗口透明度: {manager.translation_window.window_opacity}")
    print(f"按钮大小: {manager.translation_window.button_size}")
    
    print("\n=== 图标路径 ===")
    print(f"截图图标: {manager.get_icon_path('screenshot')}")
    print(f"OCR图标: {manager.get_icon_path('ocr')}")
