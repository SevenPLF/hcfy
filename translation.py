"""
翻译功能模块
负责网络 API 翻译
"""
import os
import threading
import time
import random
from hashlib import md5
from typing import Optional, Callable, Dict
import requests
from models import TranslateMode, TranslationResult
from history import HistoryManager
from tts import get_tts_engine, stop_speaking
from cache import get_translation_cache, TranslationCache


def has_chinese_char(text: str) -> bool:
    """
    检查文本中是否包含中文字符
    
    Args:
        text: 要检查的文本
        
    Returns:
        bool: 是否包含中文字符
    """
    return any(0x4e00 <= ord(c) <= 0x9fff for c in text)


class Translator:
    """翻译器类"""
    
    def __init__(
        self,
        settings_manager,
        history_manager: Optional[HistoryManager] = None,
        cache_enabled: bool = True,
        cache_memory_size: int = 1000,
        cache_persistent_size: int = 10000,
        cache_ttl_hours: int = 24
    ):
        """
        初始化翻译器
        
        Args:
            settings_manager: 设置管理器实例
            history_manager: 历史管理器实例（可选）
            cache_enabled: 是否启用缓存
            cache_memory_size: 内存缓存大小
            cache_persistent_size: 持久化缓存大小
            cache_ttl_hours: 缓存存活时间（小时）
        """
        self.settings_manager = settings_manager
        self.history_manager = history_manager
        
        # TTS 相关
        self.tts_engine = get_tts_engine()
        self._last_source_text = ""
        self._last_translation = ""
        
        # 翻译缓存
        self.cache_enabled = cache_enabled
        if cache_enabled:
            self.translation_cache: Optional[TranslationCache] = get_translation_cache(
                memory_max_size=cache_memory_size,
                persistent_max_size=cache_persistent_size,
                cache_ttl_hours=cache_ttl_hours
            )
        else:
            self.translation_cache = None
    
    def translate(self, text: str, callback: Optional[Callable[[TranslationResult], None]] = None):
        """
        翻译文本（异步）
        
        Args:
            text: 要翻译的文本
            callback: 翻译结果回调函数
        """
        threading.Thread(
            target=self._translate_sync,
            args=(text, callback),
            daemon=True
        ).start()
    
    def _translate_sync(self, text: str, callback: Optional[Callable[[TranslationResult], None]] = None):
        """
        翻译文本（同步）
        
        Args:
            text: 要翻译的文本
            callback: 翻译结果回调函数
            
        Returns:
            TranslationResult 对象
        """
        try:
            # 直接使用百度翻译，不再处理其他翻译方式
            result = self._translate_baidu(text, TranslateMode.BAIDU.value)
        except Exception as e:
            result = TranslationResult(
                success=False,
                text="",
                error=f"翻译失败：{str(e)}"
            )
        
        # 保存翻译历史（仅成功的翻译）
        if result.success and self.history_manager:
            self._save_to_history(result, text, TranslateMode.BAIDU)
        
        if callback:
            callback(result)
        
        return result
    
    def _save_to_history(self, result: TranslationResult, source_text: str, translate_mode: str):
        """
        保存翻译记录到历史
        
        Args:
            result: 翻译结果
            source_text: 原文
            translate_mode: 翻译方式
        """
        try:
            # 确保 translate_mode 是字符串类型
            if hasattr(translate_mode, 'value'):
                translate_mode_str = translate_mode.value
            else:
                translate_mode_str = str(translate_mode)
            
            self.history_manager.add_record(
                source_text=source_text,
                translated_text=result.text,
                source_lang=result.source_lang or "",
                target_lang=result.target_lang or "",
                translate_mode=translate_mode_str
            )
        except Exception as e:
            print(f"保存翻译历史失败：{e}")
    
    def _translate_baidu(self, text: str, translate_mode_value: str) -> TranslationResult:
        """
        使用百度翻译 API 翻译文本
        
        Args:
            text: 要翻译的文本
            
        Returns:
            TranslationResult 对象
        """
        if not text:
            return TranslationResult(success=True, text="")
        
        # 检查缓存
        if self.cache_enabled and self.translation_cache:
            # 使用翻译方式和文本作为缓存键
            cached_result = self.translation_cache.get(
                text=text,
                source_lang="auto",
                target_lang="auto",
                model_config=translate_mode_value
            )
            if cached_result:
                return TranslationResult(
                    success=True,
                    text=cached_result,
                    source_lang="auto",
                    target_lang="auto",
                    from_cache=True
                )
        
        try:
            from urllib.parse import quote
            import hashlib
            import random
            
            # 获取百度 API 配置（只使用appid和appkey，endpoint和path使用固定值）
            baidu_config = self.settings_manager.get_baidu_config()
            appid = baidu_config.appid
            appkey = baidu_config.appkey
            endpoint = "http://api.fanyi.baidu.com"  # 固定值
            path = "/api/trans/vip/translate"  # 固定值
            
            if not appid or not appkey:
                return TranslationResult(
                    success=False,
                    text="",
                    error="百度翻译 API 配置不完整，请检查 appid 和 appkey"
                )
            
            # 检测语言
            is_chinese = has_chinese_char(text)
            from_lang = "zh" if is_chinese else "en"
            to_lang = "en" if is_chinese else "zh"
            
            # 生成签名
            salt = str(random.randint(10000, 99999))
            sign_str = appid + text + salt + appkey
            sign = hashlib.md5(sign_str.encode()).hexdigest()
            
            # 构建请求 URL
            url = f"{endpoint}{path}?q={quote(text)}&from={from_lang}&to={to_lang}&appid={appid}&salt={salt}&sign={sign}"
            
            # 发送请求
            response = requests.get(url, timeout=5)
            result = response.json()
            
            if "error_code" in result:
                return TranslationResult(
                    success=False,
                    text="",
                    error=f"百度翻译 API 错误：{result.get('error_msg', '未知错误')}"
                )
            
            translated_text = result["trans_result"][0]["dst"]
            
            # 保存到缓存
            if self.cache_enabled and self.translation_cache:
                self.translation_cache.put(
                    text=text,
                    translation=translated_text,
                    source_lang=from_lang,
                    target_lang=to_lang,
                    model_config=translate_mode_value
                )
            
            return TranslationResult(
                success=True,
                text=translated_text,
                source_lang=from_lang,
                target_lang=to_lang
            )
            
        except Exception as e:
            return TranslationResult(
                success=False,
                text="",
                error=f"百度翻译失败：{str(e)}"
            )
    

    
    def speak_source_text(self, text: str):
        """
        朗读原文
        
        Args:
            text: 要朗读的原文
        """
        if not text:
            return
        self._last_source_text = text
        if self.tts_engine:
            self.tts_engine.speak(text)
    
    def speak_translation(self, text: str):
        """
        朗读翻译
        
        Args:
            text: 要朗读的翻译
        """
        if not text:
            return
        self._last_translation = text
        if self.tts_engine:
            self.tts_engine.speak(text)
    
    def speak_both(self, source_text: str, translation: str, delay: float = 0.5):
        """
        朗读全部
        
        Args:
            source_text: 原文
            translation: 翻译
            delay: 朗读间隔时间（秒）
        """
        self._last_source_text = source_text
        self._last_translation = translation
        
        def speak_sequence():
            if self.tts_engine:
                self.tts_engine.speak(source_text)
                time.sleep(delay)
                self.tts_engine.speak(translation)
        
        threading.Thread(target=speak_sequence, daemon=True).start()
    
    def stop_speaking(self):
        """
        停止朗读
        """
        stop_speaking()
    
    def set_tts_rate(self, rate: int):
        """
        设置 TTS 语速
        
        Args:
            rate: 语速，范围 50-300，默认 150
        """
        if self.tts_engine:
            self.tts_engine.set_rate(rate)
    
    def set_tts_volume(self, volume: float):
        """
        设置 TTS 音量
        
        Args:
            volume: 音量，范围 0.0-1.0，默认 1.0
        """
        if self.tts_engine:
            self.tts_engine.set_volume(volume)
