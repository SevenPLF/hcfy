"""
数据模型和配置类模块
定义应用使用的数据结构和配置
"""
from dataclasses import dataclass, field
from typing import Dict, Optional
from enum import Enum


class TranslateMode(Enum):
    """翻译方式枚举"""
    BAIDU = "baidu"


@dataclass
class ApiConfig:
    """API 配置数据类"""
    appid: str = ""
    appkey: str = ""
    endpoint: str = ""
    path: str = ""


@dataclass
class Settings:
    """应用设置数据类"""
    # 窗口设置
    opacity: float = 0.9  # 透明度 50-100% (0.5-1.0)
    bg_color: str = "lightblue"
    wake_key: str = "F2"
    
    # 翻译窗口颜色设置
    source_bg_color: str = '#E3F2FD'  # 原文背景颜色
    translated_bg_color: str = '#E8F5E9'  # 译文背景颜色
    
    # 显示设置
    show_source: bool = True  # 是否显示原文
    
    # 字体设置
    font: str = "Arial"
    font_bold: bool = False
    
    # 翻译设置
    translate_mode: TranslateMode = TranslateMode.BAIDU
    copy_source_on_translate: bool = False  # 翻译既复制原文
    copy_target_on_translate: bool = True  # 翻译既复制译文
    read_source_on_translate: bool = False  # 翻译既阅读原文
    read_target_on_translate: bool = False  # 翻译既阅读译文
    max_input_length: int = 200
    
    # TTS 设置
    tts_enabled: bool = True
    tts_rate: int = 150  # 语速
    tts_volume: float = 1.0  # 音量
    tts_auto_speak: bool = False  # 是否自动朗读翻译结果
    
    # 截图设置
    screenshot_enabled: bool = True
    screenshot_hotkey: str = "F3"
    screenshot_overlay_opacity: float = 0.3
    sticker_save_dir: str = "StickerFile"
    screenshot_copy_to_clipboard: bool = False
    
    # 翻译悬浮窗透明度设置 (30-100)
    translation_opacity: int = 85
    
    # API 配置
    baidu: ApiConfig = field(default_factory=ApiConfig)
    
    def __post_init__(self):
        """后处理，确保类型正确"""
        if isinstance(self.translate_mode, str):
            self.translate_mode = TranslateMode(self.translate_mode)
        if isinstance(self.baidu, dict):
            self.baidu = ApiConfig(**self.baidu)
    
    def to_dict(self) -> Dict:
        """
        转换为字典
        """
        # 处理translate_mode，确保无论它是枚举对象还是字符串都能正确转换
        translate_mode_value = self.translate_mode.value if hasattr(self.translate_mode, 'value') else self.translate_mode
        
        return {
            "opacity": self.opacity,
            "bg_color": self.bg_color,
            "wake_key": self.wake_key,
            "source_bg_color": self.source_bg_color,
            "translated_bg_color": self.translated_bg_color,
            "show_source": self.show_source,
            "font": self.font,
            "font_bold": self.font_bold,
            "translate_mode": translate_mode_value,
            "copy_source_on_translate": self.copy_source_on_translate,
            "copy_target_on_translate": self.copy_target_on_translate,
            "read_source_on_translate": self.read_source_on_translate,
            "read_target_on_translate": self.read_target_on_translate,
            "max_input_length": self.max_input_length,
            "tts_enabled": self.tts_enabled,
            "tts_rate": self.tts_rate,
            "tts_volume": self.tts_volume,
            "tts_auto_speak": self.tts_auto_speak,
            "baidu_appid": self.baidu.appid,
            "baidu_appkey": self.baidu.appkey,
            "sticker_save_dir": self.sticker_save_dir,
            "screenshot_hotkey": self.screenshot_hotkey,
            "screenshot_copy_to_clipboard": self.screenshot_copy_to_clipboard,
            "translation_opacity": self.translation_opacity,
            "screenshot_enabled": self.screenshot_enabled
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Settings':
        """从字典创建"""
        # 提取 API 配置 - 百度翻译配置，endpoint和path固定
        baidu_config = ApiConfig(
            appid=data.get("baidu_appid", ""),
            appkey=data.get("baidu_appkey", ""),
            endpoint="http://api.fanyi.baidu.com",  # 固定值
            path="/api/trans/vip/translate"  # 固定值
        )
        
        return cls(
            opacity=data.get("opacity", 0.5),
            bg_color=data.get("bg_color", "lightblue"),
            wake_key=data.get("wake_key", "F2"),
            source_bg_color=data.get("source_bg_color", '#E3F2FD'),
            translated_bg_color=data.get("translated_bg_color", '#E8F5E9'),
            show_source=data.get("show_source", True),
            font=data.get("font", "Arial"),
            font_bold=data.get("font_bold", False),
            translate_mode=TranslateMode.BAIDU,  # 固定为百度翻译
            copy_source_on_translate=data.get("copy_source_on_translate", False),
            copy_target_on_translate=data.get("copy_target_on_translate", True),
            read_source_on_translate=data.get("read_source_on_translate", False),
            read_target_on_translate=data.get("read_target_on_translate", False),
            max_input_length=data.get("max_input_length", 200),
            tts_enabled=data.get("tts_enabled", True),
            tts_rate=data.get("tts_rate", 150),
            tts_volume=data.get("tts_volume", 1.0),
            tts_auto_speak=data.get("tts_auto_speak", False),
            sticker_save_dir=data.get("sticker_save_dir", "StickerFile"),
            screenshot_hotkey=data.get("screenshot_hotkey", "F3"),
            screenshot_copy_to_clipboard=data.get("screenshot_copy_to_clipboard", False),
            translation_opacity=data.get("translation_opacity", 85),
            baidu=baidu_config
        )


@dataclass
class WindowState:
    """窗口状态数据类"""
    visible: bool = True
    running: bool = True
    dragging: bool = False
    resizing: bool = False
    resize_edge: Optional[str] = None
    drag_start_x: int = 0
    drag_start_y: int = 0
    window_start_x: int = 0
    window_start_y: int = 0
    animation_running: bool = False
    current_opacity: float = 0.5
    target_opacity: float = 0.5


@dataclass
class SelectionState:
    """选中内容状态数据类"""
    last_selected_text: str = ""
    last_selection_time: float = 0
    clipboard_backup: str = ""


@dataclass
class TranslationResult:
    """翻译结果数据类"""
    success: bool
    text: str
    error: Optional[str] = None
    source_lang: Optional[str] = None
    target_lang: Optional[str] = None
    from_cache: bool = False  # 是否来自缓存
