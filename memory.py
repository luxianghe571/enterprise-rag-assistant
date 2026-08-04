# -*- coding: utf-8 -*-
"""
对话记忆管理模块
功能：搭载对话记忆组件，记住用户前文提问、上下文偏好信息
使用LangChain的Runnable接口，完全兼容LCEL编排
"""

from typing import List, Dict, Optional, Any
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.runnables import RunnableLambda, Runnable
from pydantic import BaseModel, Field


class InMemoryChatHistory(BaseChatMessageHistory):
    """
    内存中的对话历史记录
    实现BaseChatMessageHistory接口，可用于LCEL链路
    """

    def __init__(self, max_messages: int = 20):
        """
        初始化内存对话历史
        :param max_messages: 最大保存消息数（防止上下文过长）
        """
        super().__init__()
        self._messages: List[BaseMessage] = []
        self.max_messages = max_messages

    @property
    def messages(self) -> List[BaseMessage]:
        """获取所有消息"""
        return self._messages

    def add_message(self, message: BaseMessage) -> None:
        """
        添加一条消息
        :param message: 消息对象
        """
        self._messages.append(message)
        # 超过最大数量时，保留最近的消息
        if len(self._messages) > self.max_messages:
            self._messages = self._messages[-self.max_messages:]

    def add_user_message(self, message: str) -> None:
        """
        添加用户消息
        :param message: 用户消息文本
        """
        self.add_message(HumanMessage(content=message))

    def add_ai_message(self, message: str) -> None:
        """
        添加AI消息
        :param message: AI消息文本
        """
        self.add_message(AIMessage(content=message))

    def clear(self) -> None:
        """清空所有消息"""
        self._messages = []

    def get_messages_as_list(self) -> List[Dict[str, str]]:
        """
        将消息转换为字典列表（方便序列化和展示）
        :return: 消息字典列表
        """
        result = []
        for msg in self._messages:
            if isinstance(msg, HumanMessage):
                result.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                result.append({"role": "assistant", "content": msg.content})
            elif isinstance(msg, SystemMessage):
                result.append({"role": "system", "content": msg.content})
        return result

    def format_for_prompt(self) -> str:
        """
        格式化对话历史为提示词字符串
        :return: 格式化的对话历史字符串
        """
        parts = []
        for msg in self._messages:
            if isinstance(msg, HumanMessage):
                parts.append(f"用户: {msg.content}")
            elif isinstance(msg, AIMessage):
                parts.append(f"助手: {msg.content}")
        return "\n".join(parts)


class SessionMemoryManager:
    """
    会话记忆管理器
    支持多会话管理，每个会话有独立的对话历史
    """

    def __init__(self, max_messages_per_session: int = 20):
        """
        初始化会话记忆管理器
        :param max_messages_per_session: 每个会话的最大消息数
        """
        self._sessions: Dict[str, InMemoryChatHistory] = {}
        self.max_messages_per_session = max_messages_per_session

    def get_session_history(self, session_id: str) -> InMemoryChatHistory:
        """
        获取指定会话的历史记录
        :param session_id: 会话ID
        :return: 对话历史对象
        """
        if session_id not in self._sessions:
            self._sessions[session_id] = InMemoryChatHistory(
                max_messages=self.max_messages_per_session
            )
        return self._sessions[session_id]

    def add_user_message(self, session_id: str, message: str) -> None:
        """
        给指定会话添加用户消息
        :param session_id: 会话ID
        :param message: 用户消息
        """
        history = self.get_session_history(session_id)
        history.add_user_message(message)

    def add_ai_message(self, session_id: str, message: str) -> None:
        """
        给指定会话添加AI消息
        :param session_id: 会话ID
        :param message: AI消息
        """
        history = self.get_session_history(session_id)
        history.add_ai_message(message)

    def clear_session(self, session_id: str) -> None:
        """
        清空指定会话的历史记录
        :param session_id: 会话ID
        """
        if session_id in self._sessions:
            self._sessions[session_id].clear()

    def get_all_sessions(self) -> List[str]:
        """
        获取所有会话ID列表
        :return: 会话ID列表
        """
        return list(self._sessions.keys())

    def delete_session(self, session_id: str) -> None:
        """
        删除指定会话
        :param session_id: 会话ID
        """
        if session_id in self._sessions:
            del self._sessions[session_id]


# ==================== 用于LCEL的记忆组件 ====================

def create_memory_runnable(session_id: str, memory_manager: SessionMemoryManager) -> Runnable:
    """
    创建一个可用于LCEL管道的记忆Runnable
    用于在链中获取对话历史

    :param session_id: 会话ID
    :param memory_manager: 会话记忆管理器
    :return: Runnable对象，输入为dict，输出添加了chat_history字段
    """

    def add_history_to_input(input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        将对话历史添加到输入数据中
        :param input_data: 输入数据字典
        :return: 添加了chat_history的输入数据
        """
        history = memory_manager.get_session_history(session_id)
        # 确保是字典类型
        if not isinstance(input_data, dict):
            input_data = {"input": input_data}
        # 添加格式化的对话历史
        input_data["chat_history"] = history.messages
        input_data["chat_history_str"] = history.format_for_prompt()
        return input_data

    return RunnableLambda(add_history_to_input)


def create_save_memory_runnable(session_id: str, memory_manager: SessionMemoryManager) -> Runnable:
    """
    创建保存对话记忆的Runnable
    用于在链执行完毕后保存对话

    :param session_id: 会话ID
    :param memory_manager: 会话记忆管理器
    :return: Runnable对象，输入包含用户问题和AI回答
    """

    def save_memory(output_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        保存对话记忆
        :param output_data: 输出数据，包含question和answer
        :return: 原始输出数据（透传）
        """
        question = output_data.get("question", "")
        answer = output_data.get("answer", "")

        if question:
            memory_manager.add_user_message(session_id, question)
        if answer:
            memory_manager.add_ai_message(session_id, answer)

        return output_data

    return RunnableLambda(save_memory)


# 全局记忆管理器单例
_memory_manager_instance: Optional[SessionMemoryManager] = None


def get_memory_manager(max_messages_per_session: int = 20) -> SessionMemoryManager:
    """
    获取全局记忆管理器单例
    :param max_messages_per_session: 每个会话最大消息数
    :return: 会话记忆管理器
    """
    global _memory_manager_instance
    if _memory_manager_instance is None:
        _memory_manager_instance = SessionMemoryManager(max_messages_per_session)
    return _memory_manager_instance
