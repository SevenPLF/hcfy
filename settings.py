"""
设置管理模块
负责设置的加载、保存、导入、导出等功能
"""
import json
import os
import threading
from typing import Optional, Callable
from models import Settings, ApiConfig, TranslateMode


class SettingsManager:
    """设置管理器类"""
    
    def __init__(self, settings_file: str = "settings.json"):
        """
        初始化设置管理器
        
        Args:
            settings_file: 设置文件路径
        """
        self.settings_file = settings_file
        self.settings = Settings()
        self._lock = threading.RLock()  # 线程锁（可重入）
        self._callbacks = []  # 设置变更回调函数列表
    
    def load(self) -> bool:
        """
        从文件加载设置
        
        Returns:
            是否加载成功
        """
        try:
            if os.path.exists(self.settings_file):
                # 检查文件是否为空
                if os.path.getsize(self.settings_file) == 0:
                    # 文件为空，删除并重新创建
                    os.remove(self.settings_file)
                    return False
                
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    saved_settings = json.load(f)
                
                # 更新设置
                self.settings = Settings.from_dict(saved_settings)
                return True
            return False
        except json.JSONDecodeError:
            # JSON 格式错误，备份错误文件并使用默认设置
            print(f"设置文件格式错误，使用默认设置")
            try:
                # 备份错误文件
                import shutil
                backup_file = f"{self.settings_file}.backup"
                shutil.copy(self.settings_file, backup_file)
                print(f"已备份错误文件到：{backup_file}")
            except:
                pass
            return False
        except Exception as e:
            print(f"加载设置失败：{e}")
            return False
    
    def save(self) -> bool:
        """
        保存设置到文件
        
        Returns:
            是否保存成功
        """
        try:
            with self._lock:  # 确保线程安全
                with open(self.settings_file, 'w', encoding='utf-8') as f:
                    json.dump(self.settings.to_dict(), f, indent=4, ensure_ascii=False)
                # 触发回调
                self._notify_callbacks()
                return True
        except Exception as e:
            print(f"保存设置失败：{e}")
            return False
    
    def update(self, **kwargs):
        """
        更新设置项
        
        Args:
            **kwargs: 要更新的设置项键值对
        """
        with self._lock:
            for key, value in kwargs.items():
                if hasattr(self.settings, key):
                    # 特殊处理 translate_mode，从字符串转换为枚举
                    if key == "translate_mode" and isinstance(value, str):
                        try:
                            value = TranslateMode(value)
                        except ValueError:
                            value = TranslateMode.BAIDU
                    setattr(self.settings, key, value)
    
    def get(self, key: str, default=None):
        """
        获取设置项
        
        Args:
            key: 设置项名称
            default: 默认值
            
        Returns:
            设置项的值
        """
        with self._lock:
            return getattr(self.settings, key, default)
    
    def set(self, key: str, value, save: bool = True):
        """
        设置设置项
        
        Args:
            key: 设置项名称
            value: 设置项的值
            save: 是否立即保存
        """
        with self._lock:
            if hasattr(self.settings, key):
                # 特殊处理 translate_mode，从字符串转换为枚举
                if key == "translate_mode" and isinstance(value, str):
                    try:
                        value = TranslateMode(value)
                    except ValueError:
                        value = TranslateMode.BAIDU
                setattr(self.settings, key, value)
                if save:
                    self.save()
    
    def add_callback(self, callback: Callable):
        """
        添加设置变更回调函数
        
        Args:
            callback: 回调函数，无参数
        """
        self._callbacks.append(callback)
    
    def remove_callback(self, callback: Callable):
        """
        移除设置变更回调函数
        
        Args:
            callback: 要移除的回调函数
        """
        if callback in self._callbacks:
            self._callbacks.remove(callback)
    
    def _notify_callbacks(self):
        """通知所有回调函数"""
        for callback in self._callbacks:
            try:
                callback()
            except Exception as e:
                print(f"回调函数执行失败：{e}")
    
    def import_settings(self, file_path: str) -> bool:
        """
        导入设置文件
        
        Args:
            file_path: 设置文件路径
            
        Returns:
            是否导入成功
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                imported_settings = json.load(f)
            
            if not isinstance(imported_settings, dict):
                raise ValueError("无效的设置文件格式")
            
            # 合并设置
            self.settings = Settings.from_dict({**self.settings.to_dict(), **imported_settings})
            self.save()
            return True
        except Exception as e:
            print(f"导入设置失败：{e}")
            return False
    
    def export_settings(self, file_path: str) -> bool:
        """
        导出设置到文件
        
        Args:
            file_path: 导出文件路径
            
        Returns:
            是否导出成功
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.settings.to_dict(), f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"导出设置失败：{e}")
            return False
    
    def reset_to_default(self):
        """恢复默认设置"""
        with self._lock:
            self.settings = Settings()
            self.save()
    
    def get_baidu_config(self) -> ApiConfig:
        """获取百度 API 配置"""
        with self._lock:
            return self.settings.baidu
    

    

