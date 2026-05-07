"""
翻译历史管理模块
负责翻译历史的存储、查询、收藏等功能
使用 SQLite 数据库进行数据持久化
"""
import sqlite3
import threading
import time
from datetime import datetime
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass
from contextlib import contextmanager


@dataclass
class HistoryRecord:
    """历史记录数据类"""
    id: int  # 数据库 ID
    source_text: str  # 原文
    translated_text: str  # 译文
    source_lang: str  # 源语言
    target_lang: str  # 目标语言
    created_at: float  # 创建时间戳
    is_favorite: bool = False  # 是否收藏
    translate_mode: str = "local"  # 翻译方式
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "source_text": self.source_text,
            "translated_text": self.translated_text,
            "source_lang": self.source_lang,
            "target_lang": self.target_lang,
            "created_at": self.created_at,
            "is_favorite": self.is_favorite,
            "translate_mode": self.translate_mode
        }
    
    @classmethod
    def from_row(cls, row: tuple) -> 'HistoryRecord':
        """从数据库行创建对象"""
        return cls(
            id=row[0],
            source_text=row[1],
            translated_text=row[2],
            source_lang=row[3],
            target_lang=row[4],
            created_at=row[5],
            is_favorite=bool(row[6]),
            translate_mode=row[7] if len(row) > 7 else "local"
        )


class HistoryManager:
    """翻译历史管理器类"""
    
    def __init__(self, db_file: str = "translation_history.db"):
        """
        初始化历史管理器
        
        Args:
            db_file: SQLite 数据库文件路径
        """
        self.db_file = db_file
        self._lock = threading.Lock()  # 线程锁
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = sqlite3.connect(self.db_file, timeout=30.0)
        conn.row_factory = sqlite3.Row  # 支持字典访问
        try:
            yield conn
        finally:
            conn.close()
    
    def _init_database(self):
        """初始化数据库表结构"""
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # 创建历史记录表
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS translation_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        source_text TEXT NOT NULL,
                        translated_text TEXT NOT NULL,
                        source_lang TEXT,
                        target_lang TEXT,
                        created_at REAL NOT NULL,
                        is_favorite INTEGER DEFAULT 0,
                        translate_mode TEXT DEFAULT 'local'
                    )
                """)
                
                # 创建索引以加速查询
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_created_at 
                    ON translation_history (created_at DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_is_favorite 
                    ON translation_history (is_favorite)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_source_text 
                    ON translation_history (source_text)
                """)
                
                conn.commit()
    
    def add_record(self, source_text: str, translated_text: str,
                   source_lang: str = "", target_lang: str = "",
                   translate_mode: str = "local") -> int:
        """
        添加翻译历史记录
        
        Args:
            source_text: 原文
            translated_text: 译文
            source_lang: 源语言
            target_lang: 目标语言
            translate_mode: 翻译方式
            
        Returns:
            新记录的 ID
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                created_at = time.time()
                
                cursor.execute("""
                    INSERT INTO translation_history 
                    (source_text, translated_text, source_lang, target_lang, 
                     created_at, is_favorite, translate_mode)
                    VALUES (?, ?, ?, ?, ?, 0, ?)
                """, (source_text, translated_text, source_lang, target_lang, 
                      created_at, translate_mode))
                
                conn.commit()
                return cursor.lastrowid
    
    def get_record(self, record_id: int) -> Optional[HistoryRecord]:
        """
        获取单条历史记录
        
        Args:
            record_id: 记录 ID
            
        Returns:
            HistoryRecord 对象，如果不存在则返回 None
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, source_text, translated_text, source_lang, 
                           target_lang, created_at, is_favorite, translate_mode
                    FROM translation_history
                    WHERE id = ?
                """, (record_id,))
                
                row = cursor.fetchone()
                return HistoryRecord.from_row(row) if row else None
    
    def get_all_records(self, limit: int = 100, offset: int = 0) -> List[HistoryRecord]:
        """
        获取所有历史记录（分页）
        
        Args:
            limit: 每页数量
            offset: 偏移量
            
        Returns:
            HistoryRecord 对象列表
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, source_text, translated_text, source_lang, 
                           target_lang, created_at, is_favorite, translate_mode
                    FROM translation_history
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                """, (limit, offset))
                
                return [HistoryRecord.from_row(row) for row in cursor.fetchall()]
    
    def get_favorites(self, limit: int = 100, offset: int = 0) -> List[HistoryRecord]:
        """
        获取所有收藏记录（分页）
        
        Args:
            limit: 每页数量
            offset: 偏移量
            
        Returns:
            HistoryRecord 对象列表
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, source_text, translated_text, source_lang, 
                           target_lang, created_at, is_favorite, translate_mode
                    FROM translation_history
                    WHERE is_favorite = 1
                    ORDER BY created_at DESC
                    LIMIT ? OFFSET ?
                """, (limit, offset))
                
                return [HistoryRecord.from_row(row) for row in cursor.fetchall()]
    
    def search_records(self, keyword: str, limit: int = 100) -> List[HistoryRecord]:
        """
        搜索历史记录（支持原文和译文）
        
        Args:
            keyword: 搜索关键词
            limit: 返回数量限制
            
        Returns:
            HistoryRecord 对象列表
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                search_pattern = f"%{keyword}%"
                
                cursor.execute("""
                    SELECT id, source_text, translated_text, source_lang, 
                           target_lang, created_at, is_favorite, translate_mode
                    FROM translation_history
                    WHERE source_text LIKE ? OR translated_text LIKE ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (search_pattern, search_pattern, limit))
                
                return [HistoryRecord.from_row(row) for row in cursor.fetchall()]
    
    def update_favorite(self, record_id: int, is_favorite: bool) -> bool:
        """
        更新收藏状态
        
        Args:
            record_id: 记录 ID
            is_favorite: 是否收藏
            
        Returns:
            是否更新成功
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE translation_history
                    SET is_favorite = ?
                    WHERE id = ?
                """, (1 if is_favorite else 0, record_id))
                
                conn.commit()
                return cursor.rowcount > 0
    
    def toggle_favorite(self, record_id: int) -> Optional[bool]:
        """
        切换收藏状态
        
        Args:
            record_id: 记录 ID
            
        Returns:
            新的收藏状态，如果记录不存在则返回 None
        """
        record = self.get_record(record_id)
        if record is None:
            return None
        
        new_state = not record.is_favorite
        self.update_favorite(record_id, new_state)
        return new_state
    
    def delete_record(self, record_id: int) -> bool:
        """
        删除单条历史记录
        
        Args:
            record_id: 记录 ID
            
        Returns:
            是否删除成功
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM translation_history
                    WHERE id = ?
                """, (record_id,))
                
                conn.commit()
                return cursor.rowcount > 0
    
    def delete_records(self, record_ids: List[int]) -> int:
        """
        批量删除历史记录
        
        Args:
            record_ids: 记录 ID 列表
            
        Returns:
            删除的记录数量
        """
        if not record_ids:
            return 0
        
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                placeholders = ",".join("?" * len(record_ids))
                cursor.execute(f"""
                    DELETE FROM translation_history
                    WHERE id IN ({placeholders})
                """, record_ids)
                
                conn.commit()
                return cursor.rowcount
    
    def clear_all(self) -> int:
        """
        清空所有历史记录（不包括收藏）
        
        Returns:
            删除的记录数量
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM translation_history
                    WHERE is_favorite = 0
                """)
                
                conn.commit()
                return cursor.rowcount
    
    def clear_all_including_favorites(self) -> int:
        """
        清空所有历史记录（包括收藏）
        
        Returns:
            删除的记录数量
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM translation_history")
                
                conn.commit()
                return cursor.rowcount
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # 总记录数
                cursor.execute("SELECT COUNT(*) FROM translation_history")
                total_count = cursor.fetchone()[0]
                
                # 收藏记录数
                cursor.execute("SELECT COUNT(*) FROM translation_history WHERE is_favorite = 1")
                favorite_count = cursor.fetchone()[0]
                
                # 最早记录时间
                cursor.execute("SELECT MIN(created_at) FROM translation_history")
                row = cursor.fetchone()
                earliest_time = row[0] if row[0] else 0
                
                # 最近记录时间
                cursor.execute("SELECT MAX(created_at) FROM translation_history")
                row = cursor.fetchone()
                latest_time = row[0] if row[0] else 0
                
                return {
                    "total_count": total_count,
                    "favorite_count": favorite_count,
                    "earliest_record": earliest_time,
                    "latest_record": latest_time
                }
    
    def get_recent_records(self, days: int = 7, limit: int = 50) -> List[HistoryRecord]:
        """
        获取最近 N 天的记录
        
        Args:
            days: 天数
            limit: 返回数量限制
            
        Returns:
            HistoryRecord 对象列表
        """
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cutoff_time = time.time() - (days * 24 * 60 * 60)
                
                cursor.execute("""
                    SELECT id, source_text, translated_text, source_lang, 
                           target_lang, created_at, is_favorite, translate_mode
                    FROM translation_history
                    WHERE created_at >= ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (cutoff_time, limit))
                
                return [HistoryRecord.from_row(row) for row in cursor.fetchall()]
    
    def export_to_json(self, include_favorites: bool = True) -> List[Dict[str, Any]]:
        """
        导出历史记录为 JSON 格式
        
        Args:
            include_favorites: 是否包括收藏记录
            
        Returns:
            字典列表
        """
        if include_favorites:
            records = self.get_all_records(limit=10000)
        else:
            # 获取所有非收藏记录
            with self._lock:
                with self._get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT id, source_text, translated_text, source_lang, 
                               target_lang, created_at, is_favorite, translate_mode
                        FROM translation_history
                        WHERE is_favorite = 0
                        ORDER BY created_at DESC
                        LIMIT 10000
                    """)
                    records = [HistoryRecord.from_row(row) for row in cursor.fetchall()]
        
        return [record.to_dict() for record in records]
