"""
TTS 语音朗读模块
封装 pyttsx3 引擎，支持多语言朗读、语速、音量调节
"""
import threading
import queue
from typing import Optional, Callable
import pyttsx3


class TTSEngine:
    """TTS 引擎封装类"""
    
    def __init__(self):
        """初始化 TTS 引擎"""
        self._engine = None
        self._engine_lock = threading.Lock()
        self._is_playing = False
        self._stop_flag = False
        self._queue = queue.Queue()
        self._worker_thread = None
        self._running = False
        
        # 默认设置
        self._rate = 150  # 语速
        self._volume = 1.0  # 音量 (0.0-1.0)
        self._voice = None  # 语音 ID
        
        self._init_engine()
    
    def _init_engine(self):
        """初始化 pyttsx3 引擎"""
        try:
            with self._engine_lock:
                self._engine = pyttsx3.init()
                self._load_settings()
        except Exception as e:
            print(f"TTS 引擎初始化失败：{e}")
            self._engine = None
    
    def _load_settings(self):
        """加载 TTS 设置"""
        if self._engine is None:
            return
        
        try:
            # 设置语速
            self._engine.setProperty('rate', self._rate)
            
            # 设置音量
            self._engine.setProperty('volume', self._volume)
            
            # 设置语音
            if self._voice:
                self._engine.setProperty('voice', self._voice)
        except Exception as e:
            print(f"加载 TTS 设置失败：{e}")
    
    def _start_worker(self):
        """启动工作线程"""
        if self._worker_thread is None or not self._worker_thread.is_alive():
            self._running = True
            self._worker_thread = threading.Thread(target=self._worker, daemon=True)
            self._worker_thread.start()
    
    def _worker(self):
        """工作线程，处理朗读队列"""
        while self._running:
            try:
                # 从队列获取任务
                task = self._queue.get(timeout=0.5)
                if task is None:
                    break
                
                text, callback = task
                self._speak_sync(text)
                
                if callback:
                    callback()
                    
                self._queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"TTS 朗读失败：{e}")
    
    def _speak_sync(self, text: str):
        """同步朗读文本（每次创建新引擎，确保可靠性）"""
        if not text:
            return
        
        engine = None
        try:
            self._is_playing = True
            self._stop_flag = False
            
            # 关键：每次都创建新的引擎实例
            engine = pyttsx3.init()
            
            # 设置参数
            engine.setProperty('rate', self._rate)
            engine.setProperty('volume', self._volume)
            
            # 检测文本语言并选择合适的语音
            self._select_voice_for_text_with_engine(engine, text)
            
            # 朗读
            engine.say(text)
            print(f"  → 引擎已创建，开始朗读...")
            engine.runAndWait()
            print(f"  → 朗读完成")
            
        except Exception as e:
            print(f"TTS 朗读失败：{e}")
        finally:
            self._is_playing = False
            
            # 关键：清理引擎
            if engine:
                try:
                    engine.stop()
                    engine.quit()
                except:
                    pass
                engine = None
    
    def _select_voice_for_text_with_engine(self, engine, text: str):
        """根据文本语言选择合适的语音（用于新创建的引擎）"""
        if engine is None:
            return
        
        # 检测是否包含中文
        has_chinese = any(0x4e00 <= ord(c) <= 0x9fff for c in text)
        
        # 获取所有可用语音
        voices = engine.getProperty('voices')
        if not voices:
            return
        
        # 尝试找到合适的语音
        if has_chinese:
            # 优先选择中文语音
            for voice in voices:
                if hasattr(voice, 'languages') and 'zh' in str(voice.languages).lower():
                    engine.setProperty('voice', voice.id)
                    return
                elif 'chinese' in str(voice.name).lower() or 'zh' in str(voice.name).lower():
                    engine.setProperty('voice', voice.id)
                    return
            
            # 如果没有中文语音，使用第一个语音
            engine.setProperty('voice', voices[0].id)
        else:
            # 英文文本，优先选择英文语音
            for voice in voices:
                if hasattr(voice, 'languages') and 'en' in str(voice.languages).lower():
                    engine.setProperty('voice', voice.id)
                    return
                elif 'english' in str(voice.name).lower() or 'en' in str(voice.name).lower():
                    engine.setProperty('voice', voice.id)
                    return
            
            # 如果没有英文语音，使用第一个语音
            engine.setProperty('voice', voices[0].id)
    
    def _select_voice_for_text(self, text: str):
        """根据文本语言选择合适的语音"""
        if self._engine is None:
            return
        
        # 检测是否包含中文
        has_chinese = any(0x4e00 <= ord(c) <= 0x9fff for c in text)
        
        # 获取所有可用语音
        voices = self._engine.getProperty('voices')
        if not voices:
            return
        
        # 尝试找到合适的语音
        if has_chinese:
            # 优先选择中文语音
            for voice in voices:
                if hasattr(voice, 'languages') and 'zh' in str(voice.languages).lower():
                    self._engine.setProperty('voice', voice.id)
                    return
                elif 'chinese' in str(voice.name).lower() or 'zh' in str(voice.name).lower():
                    self._engine.setProperty('voice', voice.id)
                    return
            
            # 如果没有中文语音，尝试使用支持多语言的语音
            for voice in voices:
                if 'mandarin' in str(voice.name).lower():
                    self._engine.setProperty('voice', voice.id)
                    return
        else:
            # 英文文本，选择英文语音
            for voice in voices:
                if hasattr(voice, 'languages') and 'en' in str(voice.languages).lower():
                    self._engine.setProperty('voice', voice.id)
                    return
                elif 'english' in str(voice.name).lower():
                    self._engine.setProperty('voice', voice.id)
                    return
        
        # 如果没找到特定语言语音，使用默认语音
        if voices:
            self._engine.setProperty('voice', voices[0].id)
    
    def speak(self, text: str, callback: Optional[Callable[[], None]] = None):
        """
        异步朗读文本
        
        Args:
            text: 要朗读的文本
            callback: 朗读完成后的回调函数
        """
        if not text or self._engine is None:
            if callback:
                callback()
            return
        
        # 停止当前朗读
        self.stop()
        
        # 添加到队列
        self._start_worker()
        self._queue.put((text, callback))
    
    def stop(self):
        """停止当前朗读"""
        self._stop_flag = True
        try:
            with self._engine_lock:
                if self._engine and self._is_playing:
                    self._engine.stop()
        except Exception:
            pass
        self._is_playing = False
        
        # 清空队列
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
    
    def set_rate(self, rate: int):
        """
        设置语速
        
        Args:
            rate: 语速值，范围通常为 50-300，默认 150
        """
        self._rate = max(50, min(300, rate))
        if self._engine:
            with self._engine_lock:
                self._engine.setProperty('rate', self._rate)
    
    def set_volume(self, volume: float):
        """
        设置音量
        
        Args:
            volume: 音量值，范围 0.0-1.0，默认 1.0
        """
        self._volume = max(0.0, min(1.0, volume))
        if self._engine:
            with self._engine_lock:
                self._engine.setProperty('volume', self._volume)
    
    def set_voice(self, voice_id: str):
        """
        设置语音
        
        Args:
            voice_id: 语音 ID
        """
        self._voice = voice_id
        if self._engine:
            with self._engine_lock:
                self._engine.setProperty('voice', voice_id)
    
    def get_available_voices(self):
        """
        获取所有可用语音列表
        
        Returns:
            语音信息列表，每个元素为 (id, name, languages) 元组
        """
        if self._engine is None:
            return []
        
        voices = self._engine.getProperty('voices')
        if not voices:
            return []
        
        result = []
        for voice in voices:
            voice_info = {
                'id': voice.id,
                'name': getattr(voice, 'name', 'Unknown'),
                'languages': getattr(voice, 'languages', []),
                'gender': getattr(voice, 'gender', 'Unknown')
            }
            result.append(voice_info)
        
        return result
    
    def get_current_rate(self) -> int:
        """获取当前语速"""
        return self._rate
    
    def get_current_volume(self) -> float:
        """获取当前音量"""
        return self._volume
    
    def is_playing(self) -> bool:
        """检查是否正在朗读"""
        return self._is_playing
    
    def cleanup(self):
        """清理资源"""
        self._running = False
        self.stop()
        if self._worker_thread and self._worker_thread.is_alive():
            self._queue.put(None)
            self._worker_thread.join(timeout=2.0)
        
        with self._engine_lock:
            if self._engine:
                try:
                    self._engine.stop()
                    self._engine.quit()
                except Exception:
                    pass
                self._engine = None


# 全局 TTS 引擎实例
_tts_engine: Optional[TTSEngine] = None
_engine_lock = threading.Lock()


def get_tts_engine() -> Optional[TTSEngine]:
    """获取全局 TTS 引擎实例"""
    global _tts_engine
    with _engine_lock:
        if _tts_engine is None:
            try:
                _tts_engine = TTSEngine()
            except Exception as e:
                print(f"创建 TTS 引擎失败：{e}")
                return None
        return _tts_engine


def cleanup_tts_engine():
    """清理全局 TTS 引擎"""
    global _tts_engine
    with _engine_lock:
        if _tts_engine:
            _tts_engine.cleanup()
            _tts_engine = None


def speak_text(text: str, callback: Optional[Callable[[], None]] = None):
    """
    便捷函数：朗读文本
    
    Args:
        text: 要朗读的文本
        callback: 朗读完成后的回调函数
    """
    engine = get_tts_engine()
    if engine:
        engine.speak(text, callback)


def stop_speaking():
    """停止当前朗读"""
    engine = get_tts_engine()
    if engine:
        engine.stop()


def set_tts_rate(rate: int):
    """设置语速"""
    engine = get_tts_engine()
    if engine:
        engine.set_rate(rate)


def set_tts_volume(volume: float):
    """设置音量"""
    engine = get_tts_engine()
    if engine:
        engine.set_volume(volume)


def get_available_voices():
    """获取所有可用语音"""
    engine = get_tts_engine()
    if engine:
        return engine.get_available_voices()
    return []
