# -*- coding: utf-8 -*-
"""
SQLite数据库模块
功能：持久化存储用户历史提问记录，支持增/查完整读写操作
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional


class ChatHistoryDB:
    """对话历史数据库管理类"""

    def __init__(self, db_path: str = "./db/chat_history.db"):
        """
        初始化数据库连接
        :param db_path: SQLite数据库文件路径
        """
        self.db_path = db_path
        # 确保数据库目录存在
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
        # 初始化数据表
        self._init_table()

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 设置行工厂，使结果可通过列名访问
        return conn

    def _init_table(self):
        """初始化数据表结构"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            # 创建对话历史表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    user_question TEXT NOT NULL,
                    ai_answer TEXT NOT NULL,
                    source_type TEXT DEFAULT 'unknown',
                    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            # 创建索引，加速按session_id查询
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_chat_history_session_id 
                ON chat_history(session_id)
            ''')
            conn.commit()
        finally:
            conn.close()

    def add_chat_record(
        self,
        session_id: str,
        user_question: str,
        ai_answer: str,
        source_type: str = "unknown"
    ) -> int:
        """
        添加一条对话记录
        :param session_id: 会话ID
        :param user_question: 用户问题
        :param ai_answer: AI回答
        :param source_type: 答案来源类型（rag/tool/llm）
        :return: 新记录的ID
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO chat_history (session_id, user_question, ai_answer, source_type, create_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (session_id, user_question, ai_answer, source_type, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_chat_history(self, session_id: str, limit: int = 50) -> List[Dict]:
        """
        查询指定会话的历史记录
        :param session_id: 会话ID
        :param limit: 返回记录数量限制
        :return: 对话记录列表，按时间升序排列
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, session_id, user_question, ai_answer, source_type, create_time
                FROM chat_history
                WHERE session_id = ?
                ORDER BY create_time ASC
                LIMIT ?
            ''', (session_id, limit))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_all_sessions(self) -> List[Dict]:
        """
        获取所有会话列表（按最后消息时间排序）
        :return: 会话列表
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT 
                    session_id,
                    COUNT(*) as message_count,
                    MAX(create_time) as last_message_time
                FROM chat_history
                GROUP BY session_id
                ORDER BY last_message_time DESC
            ''')
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def delete_session(self, session_id: str) -> bool:
        """
        删除指定会话的所有记录
        :param session_id: 会话ID
        :return: 是否删除成功
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM chat_history WHERE session_id = ?', (session_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def get_recent_questions(self, limit: int = 10) -> List[Dict]:
        """
        获取最近的提问记录
        :param limit: 返回数量限制
        :return: 最近的提问记录列表
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, session_id, user_question, ai_answer, source_type, create_time
                FROM chat_history
                ORDER BY create_time DESC
                LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()


# 单例模式：全局数据库实例
_db_instance: Optional[ChatHistoryDB] = None


def get_db_instance(db_path: str = "./db/chat_history.db") -> ChatHistoryDB:
    """
    获取数据库单例实例
    :param db_path: 数据库文件路径
    :return: ChatHistoryDB实例
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = ChatHistoryDB(db_path)
    return _db_instance
