"""
翻译缓存模块
实现 LRU 缓存策略，支持内存缓存和 SQLite 持久化缓存
"""
import os
import sqlite3
import threading
import time
import json
from typing import Optional, Dict, Any, List, Tuple
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime


@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    value: str
    created_at: float
    last_accessed: float
    access_count: int
    source_lang: str
    target_lang: str
    model_config: str  # 模型配置标识


class MemoryLRUCache:
    """
    内存 LRU 缓存
    使用 OrderedDict 实现高效的 LRU 淘汰策略
    """
    
    def __init__(self, max_size: int = 1000):
        """
        初始化内存 LRU 缓存
        
        Args:
            max_size: 最大缓存条目数，默认 1000 条
        """
        self.max_size = max_size
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.lock = threading.RLock()
        self.hits = 0
        self.misses = 0
    
    def get(self, key: str) -> Optional[CacheEntry]:
        """
        获取缓存条目
        
        Args:
            key: 缓存键
            
        Returns:
            CacheEntry 对象，如果不存在则返回 None
        """
        with self.lock:
            if key not in self.cache:
                self.misses += 1
                return None
            
            # 更新访问时间和访问计数，并移到末尾（最近使用）
            entry = self.cache[key]
            entry.last_accessed = time.time()
            entry.access_count += 1
            self.cache.move_to_end(key)
            self.hits += 1
            return entry
    
    def put(self, key: str, entry: CacheEntry) -> None:
        """
        添加或更新缓存条目
        
        Args:
            key: 缓存键
            entry: 缓存条目
        """
        with self.lock:
            if key in self.cache:
                # 更新现有条目
                self.cache[key] = entry
                self.cache.move_to_end(key)
            else:
                # 添加新条目
                if len(self.cache) >= self.max_size:
                    # LRU 淘汰：删除最久未使用的条目
                    self.cache.popitem(last=False)
                self.cache[key] = entry
    
    def remove(self, key: str) -> bool:
        """
        删除缓存条目
        
        Args:
            key: 缓存键
            
        Returns:
            是否删除成功
        """
        with self.lock:
            if key in self.cache:
                del self.cache[key]
                return True
            return False
    
    def clear(self) -> None:
        """清空缓存"""
        with self.lock:
            self.cache.clear()
            self.hits = 0
            self.misses = 0
    
    def size(self) -> int:
        """获取缓存大小"""
        with self.lock:
            return len(self.cache)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        with self.lock:
            total = self.hits + self.misses
            hit_rate = (self.hits / total * 100) if total > 0 else 0
            return {
                "size": len(self.cache),
                "max_size": self.max_size,
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": f"{hit_rate:.2f}%"
            }
    
    def get_all_keys(self) -> List[str]:
        """获取所有缓存键"""
        with self.lock:
            return list(self.cache.keys())
    
    def remove_expired(self, max_age_seconds: int) -> int:
        """
        删除过期的缓存条目
        
        Args:
            max_age_seconds: 最大存活时间（秒）
            
        Returns:
            删除的条目数量
        """
        with self.lock:
            current_time = time.time()
            expired_keys = []
            
            for key, entry in self.cache.items():
                if current_time - entry.created_at > max_age_seconds:
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self.cache[key]
            
            return len(expired_keys)


class SQLitePersistentCache:
    """
    SQLite 持久化缓存
    支持缓存过期管理和 LRU 淘汰策略
    """
    
    def __init__(self, db_path: str, max_size: int = 10000):
        """
        初始化 SQLite 持久化缓存
        
        Args:
            db_path: 数据库文件路径
            max_size: 最大缓存条目数，默认 10000 条
        """
        self.db_path = db_path
        self.max_size = max_size
        self.lock = threading.RLock()
        
        # 确保数据库目录存在
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
        
        # 初始化数据库
        self._init_database()
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_database(self) -> None:
        """初始化数据库表结构"""
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                
                # 创建缓存表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS translation_cache (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL,
                        created_at REAL NOT NULL,
                        last_accessed REAL NOT NULL,
                        access_count INTEGER DEFAULT 0,
                        source_lang TEXT NOT NULL,
                        target_lang TEXT NOT NULL,
                        model_config TEXT NOT NULL
                    )
                """)
                
                # 创建索引以优化查询
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_last_accessed 
                    ON translation_cache(last_accessed)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_created_at 
                    ON translation_cache(created_at)
                """)
                
                conn.commit()
            finally:
                conn.close()
    
    def get(self, key: str) -> Optional[CacheEntry]:
        """
        获取缓存条目
        
        Args:
            key: 缓存键
            
        Returns:
            CacheEntry 对象，如果不存在则返回 None
        """
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                
                # 查询缓存条目
                cursor.execute("""
                    SELECT key, value, created_at, last_accessed, 
                           access_count, source_lang, target_lang, model_config
                    FROM translation_cache
                    WHERE key = ?
                """, (key,))
                
                row = cursor.fetchone()
                if row is None:
                    return None
                
                # 更新访问时间和访问计数
                current_time = time.time()
                cursor.execute("""
                    UPDATE translation_cache
                    SET last_accessed = ?, access_count = access_count + 1
                    WHERE key = ?
                """, (current_time, key))
                
                conn.commit()
                
                return CacheEntry(
                    key=row['key'],
                    value=row['value'],
                    created_at=row['created_at'],
                    last_accessed=current_time,
                    access_count=row['access_count'] + 1,
                    source_lang=row['source_lang'],
                    target_lang=row['target_lang'],
                    model_config=row['model_config']
                )
            finally:
                conn.close()
    
    def put(self, key: str, entry: CacheEntry) -> None:
        """
        添加或更新缓存条目
        
        Args:
            key: 缓存键
            entry: 缓存条目
        """
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                
                # 检查是否已存在
                cursor.execute("SELECT 1 FROM translation_cache WHERE key = ?", (key,))
                exists = cursor.fetchone() is not None
                
                if exists:
                    # 更新现有条目
                    cursor.execute("""
                        UPDATE translation_cache
                        SET value = ?, created_at = ?, last_accessed = ?,
                            access_count = ?, source_lang = ?, target_lang = ?,
                            model_config = ?
                        WHERE key = ?
                    """, (
                        entry.value, entry.created_at, entry.last_accessed,
                        entry.access_count, entry.source_lang, entry.target_lang,
                        entry.model_config, key
                    ))
                else:
                    # 检查是否需要淘汰
                    cursor.execute("SELECT COUNT(*) as cnt FROM translation_cache")
                    count = cursor.fetchone()['cnt']
                    
                    if count >= self.max_size:
                        # LRU 淘汰：删除最久未使用的条目
                        cursor.execute("""
                            DELETE FROM translation_cache
                            WHERE key = (
                                SELECT key FROM translation_cache
                                ORDER BY last_accessed ASC
                                LIMIT 1
                            )
                        """)
                    
                    # 插入新条目
                    cursor.execute("""
                        INSERT OR REPLACE INTO translation_cache
                        (key, value, created_at, last_accessed, access_count,
                         source_lang, target_lang, model_config)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        entry.key, entry.value, entry.created_at,
                        entry.last_accessed, entry.access_count,
                        entry.source_lang, entry.target_lang, entry.model_config
                    ))
                
                conn.commit()
            finally:
                conn.close()
    
    def remove(self, key: str) -> bool:
        """
        删除缓存条目
        
        Args:
            key: 缓存键
            
        Returns:
            是否删除成功
        """
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM translation_cache WHERE key = ?", (key,))
                conn.commit()
                return cursor.rowcount > 0
            finally:
                conn.close()
    
    def clear(self) -> None:
        """清空缓存"""
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM translation_cache")
                conn.commit()
            finally:
                conn.close()
    
    def size(self) -> int:
        """获取缓存大小"""
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) as cnt FROM translation_cache")
                return cursor.fetchone()['cnt']
            finally:
                conn.close()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                
                # 获取总数
                cursor.execute("SELECT COUNT(*) as cnt FROM translation_cache")
                total = cursor.fetchone()['cnt']
                
                # 获取平均访问次数
                cursor.execute("""
                    SELECT AVG(access_count) as avg_access FROM translation_cache
                """)
                avg_access = cursor.fetchone()['avg_access'] or 0
                
                # 获取最早和最新的缓存时间
                cursor.execute("""
                    SELECT MIN(created_at) as min_time, MAX(created_at) as max_time
                    FROM translation_cache
                """)
                time_range = cursor.fetchone()
                
                return {
                    "size": total,
                    "max_size": self.max_size,
                    "avg_access_count": f"{avg_access:.2f}",
                    "oldest_entry": datetime.fromtimestamp(time_range['min_time']).strftime('%Y-%m-%d %H:%M:%S') if time_range['min_time'] else "N/A",
                    "newest_entry": datetime.fromtimestamp(time_range['max_time']).strftime('%Y-%m-%d %H:%M:%S') if time_range['max_time'] else "N/A",
                    "db_path": self.db_path,
                    "db_size_mb": f"{os.path.getsize(self.db_path) / 1024 / 1024:.2f}" if os.path.exists(self.db_path) else "0"
                }
            finally:
                conn.close()
    
    def remove_expired(self, max_age_seconds: int) -> int:
        """
        删除过期的缓存条目
        
        Args:
            max_age_seconds: 最大存活时间（秒）
            
        Returns:
            删除的条目数量
        """
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                current_time = time.time()
                cutoff_time = current_time - max_age_seconds
                
                cursor.execute("""
                    DELETE FROM translation_cache
                    WHERE created_at < ?
                """, (cutoff_time,))
                
                conn.commit()
                return cursor.rowcount
            finally:
                conn.close()
    
    def remove_least_used(self, count: int = 100) -> int:
        """
        删除最少使用的缓存条目
        
        Args:
            count: 要删除的条目数量
            
        Returns:
            实际删除的条目数量
        """
        with self.lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                
                cursor.execute("""
                    DELETE FROM translation_cache
                    WHERE key IN (
                        SELECT key FROM translation_cache
                        ORDER BY access_count ASC, last_accessed ASC
                        LIMIT ?
                    )
                """, (count,))
                
                conn.commit()
                return cursor.rowcount
            finally:
                conn.close()


class TranslationCache:
    """
    翻译缓存管理器
    组合内存缓存和持久化缓存，提供统一的缓存接口
    """
    
    def __init__(
        self,
        db_path: Optional[str] = None,
        memory_max_size: int = 1000,
        persistent_max_size: int = 10000,
        enable_persistent: bool = True,
        cache_ttl_hours: int = 24  # 缓存 TTL，默认 24 小时
    ):
        """
        初始化翻译缓存管理器
        
        Args:
            db_path: SQLite 数据库路径，如果为 None 则只使用内存缓存
            memory_max_size: 内存缓存最大条目数
            persistent_max_size: 持久化缓存最大条目数
            enable_persistent: 是否启用持久化缓存
            cache_ttl_hours: 缓存存活时间（小时）
        """
        # 内存缓存
        self.memory_cache = MemoryLRUCache(max_size=memory_max_size)
        
        # 持久化缓存
        self.enable_persistent = enable_persistent
        if enable_persistent and db_path:
            self.persistent_cache = SQLitePersistentCache(
                db_path=db_path,
                max_size=persistent_max_size
            )
        else:
            self.persistent_cache = None
            self.enable_persistent = False
        
        self.cache_ttl_seconds = cache_ttl_hours * 3600
        self.lock = threading.RLock()
        
        # 缓存统计
        self.total_requests = 0
        self.cache_hits = 0
    
    def _generate_key(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        model_config: str
    ) -> str:
        """
        生成缓存键
        
        Args:
            text: 原文
            source_lang: 源语言
            target_lang: 目标语言
            model_config: 模型配置
            
        Returns:
            缓存键
        """
        import hashlib
        key_data = f"{text}|{source_lang}|{target_lang}|{model_config}"
        return hashlib.sha256(key_data.encode('utf-8')).hexdigest()
    
    def get(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        model_config: str
    ) -> Optional[str]:
        """
        获取翻译缓存
        
        Args:
            text: 原文
            source_lang: 源语言
            target_lang: 目标语言
            model_config: 模型配置
            
        Returns:
            缓存的翻译结果，如果未命中则返回 None
        """
        with self.lock:
            self.total_requests += 1
            
            key = self._generate_key(text, source_lang, target_lang, model_config)
            
            # 先查内存缓存
            entry = self.memory_cache.get(key)
            if entry:
                self.cache_hits += 1
                return entry.value
            
            # 再查持久化缓存
            if self.enable_persistent and self.persistent_cache:
                entry = self.persistent_cache.get(key)
                if entry:
                    self.cache_hits += 1
                    # 回写到内存缓存
                    self.memory_cache.put(key, entry)
                    return entry.value
            
            return None
    
    def put(
        self,
        text: str,
        translation: str,
        source_lang: str,
        target_lang: str,
        model_config: str
    ) -> None:
        """
        添加翻译缓存
        
        Args:
            text: 原文
            translation: 翻译结果
            source_lang: 源语言
            target_lang: 目标语言
            model_config: 模型配置
        """
        with self.lock:
            key = self._generate_key(text, source_lang, target_lang, model_config)
            current_time = time.time()
            
            entry = CacheEntry(
                key=key,
                value=translation,
                created_at=current_time,
                last_accessed=current_time,
                access_count=1,
                source_lang=source_lang,
                target_lang=target_lang,
                model_config=model_config
            )
            
            # 写入内存缓存
            self.memory_cache.put(key, entry)
            
            # 写入持久化缓存
            if self.enable_persistent and self.persistent_cache:
                self.persistent_cache.put(key, entry)
    
    def clear(self) -> None:
        """清空所有缓存"""
        with self.lock:
            self.memory_cache.clear()
            if self.persistent_cache:
                self.persistent_cache.clear()
            self.total_requests = 0
            self.cache_hits = 0
    
    def cleanup_expired(self) -> int:
        """
        清理过期的缓存条目
        
        Returns:
            清理的条目数量
        """
        removed_count = 0
        
        # 清理内存缓存
        removed_count += self.memory_cache.remove_expired(self.cache_ttl_seconds)
        
        # 清理持久化缓存
        if self.persistent_cache:
            removed_count += self.persistent_cache.remove_expired(self.cache_ttl_seconds)
        
        return removed_count
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        with self.lock:
            hit_rate = (
                self.cache_hits / self.total_requests * 100
                if self.total_requests > 0 else 0
            )
            
            stats = {
                "total_requests": self.total_requests,
                "cache_hits": self.cache_hits,
                "hit_rate": f"{hit_rate:.2f}%",
                "memory_cache": self.memory_cache.get_stats(),
                "persistent_cache": None
            }
            
            if self.enable_persistent and self.persistent_cache:
                stats["persistent_cache"] = self.persistent_cache.get_stats()
            
            return stats
    
    def get_cache_size(self) -> int:
        """获取缓存总条目数"""
        with self.lock:
            total = self.memory_cache.size()
            if self.persistent_cache:
                total += self.persistent_cache.size()
            return total


# 全局缓存实例（延迟初始化）
_translation_cache: Optional[TranslationCache] = None
_cache_lock = threading.Lock()


def get_translation_cache(
    db_path: Optional[str] = None,
    memory_max_size: int = 1000,
    persistent_max_size: int = 10000,
    enable_persistent: bool = True,
    cache_ttl_hours: int = 24
) -> TranslationCache:
    """
    获取全局翻译缓存实例
    
    Args:
        db_path: SQLite 数据库路径
        memory_max_size: 内存缓存最大条目数
        persistent_max_size: 持久化缓存最大条目数
        enable_persistent: 是否启用持久化缓存
        cache_ttl_hours: 缓存存活时间（小时）
        
    Returns:
        TranslationCache 实例
    """
    global _translation_cache
    
    with _cache_lock:
        if _translation_cache is None:
            # 如果没有指定 db_path，使用默认路径
            if db_path is None:
                db_path = os.path.join(
                    os.path.dirname(__file__),
                    'cache',
                    'translation_cache.db'
                )
            
            _translation_cache = TranslationCache(
                db_path=db_path,
                memory_max_size=memory_max_size,
                persistent_max_size=persistent_max_size,
                enable_persistent=enable_persistent,
                cache_ttl_hours=cache_ttl_hours
            )
            
            print(f"翻译缓存已初始化")
            print(f"  - 内存缓存最大容量：{memory_max_size} 条")
            print(f"  - 持久化缓存最大容量：{persistent_max_size} 条")
            print(f"  - 缓存 TTL: {cache_ttl_hours} 小时")
            if enable_persistent:
                print(f"  - 数据库路径：{db_path}")
        
        return _translation_cache


def reset_cache():
    """重置全局缓存实例（用于测试）"""
    global _translation_cache
    with _cache_lock:
        _translation_cache = None
