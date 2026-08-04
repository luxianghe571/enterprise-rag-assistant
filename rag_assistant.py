# -*- coding: utf-8 -*-
"""
RAG问答链与Agent模块（LCEL编排）
功能：
  1. 基于LCEL的RAG检索增强生成链
  2. 带自定义工具的Agent智能问答
  3. 智能路由：先检索知识库，无相关内容时自主调用工具
  4. 全程使用管道符|、RunnableLambda编排，禁止使用旧版Chain
"""

import os
from typing import Dict, List, Any, Optional
from langchain_core.runnables import (
    RunnableLambda,
    RunnablePassthrough,
    RunnableParallel,
    RunnableBranch,
)
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain.agents import create_agent

# 导入自定义模块
from vector_store import VectorStoreManager
from custom_tools import get_all_tools
from memory import get_memory_manager, create_memory_runnable, create_save_memory_runnable
from database import get_db_instance


# ==================== 配置加载 ====================

def load_config() -> Dict[str, str]:
    """
    加载配置信息
    :return: 配置字典
    """
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    return {
        "llm_model": os.getenv("LLM_MODEL_NAME", "deepseek-chat"),
        "embedding_provider": os.getenv("EMBEDDING_PROVIDER", "huggingface"),
        "embedding_model": os.getenv("EMBEDDING_MODEL_NAME", "BAAI/bge-small-zh-v1.5"),
        "api_base": os.getenv("OPENAI_API_BASE", "https://api.deepseek.com/v1"),
        "api_key": os.getenv("OPENAI_API_KEY", ""),
        "chroma_persist_dir": os.getenv("CHROMA_PERSIST_DIR", "./db/chroma"),
        "sqlite_db_path": os.getenv("SQLITE_DB_PATH", "./db/chat_history.db"),
    }


# ==================== 核心组件初始化 ====================

class RAGAssistant:
    """
    RAG智能问答助手主类
    集成RAG检索、Agent工具调用、对话记忆、历史记录存储
    全程使用LCEL编排工作流
    """

    def __init__(self, config: Optional[Dict[str, str]] = None):
        """
        初始化RAG助手
        :param config: 配置字典，为None时从环境变量加载
        """
        # 加载配置
        self.config = config or load_config()

        # 初始化LLM（DeepSeek兼容OpenAI API格式）
        self.llm = ChatOpenAI(
            model=self.config["llm_model"],
            temperature=0.2,
            base_url=self.config["api_base"],
            api_key=self.config["api_key"],
        )

        # 初始化向量数据库管理器
        self.vector_store = VectorStoreManager(
            persist_directory=self.config["chroma_persist_dir"],
            embedding_provider=self.config["embedding_provider"],
            embedding_model=self.config["embedding_model"],
            api_base=self.config["api_base"],
            api_key=self.config["api_key"],
        )

        # 初始化自定义工具
        self.tools = get_all_tools()

        # 初始化记忆管理器
        self.memory_manager = get_memory_manager(max_messages_per_session=20)

        # 初始化SQLite数据库
        self.db = get_db_instance(self.config["sqlite_db_path"])

        # 构建各功能链
        self._build_rag_chain()
        self._build_agent_chain()
        self._build_router_chain()
        self._build_full_chain()

    # ==================== RAG检索链构建 ====================

    def _build_rag_chain(self):
        """
        构建RAG检索增强生成链（LCEL方式）
        流程：用户问题 -> 检索相关文档 -> 生成回答
        """
        # RAG系统提示词
        rag_system_prompt = """你是一个专业的企业知识问答助手。
请基于以下提供的参考文档内容来回答用户的问题。

如果参考文档中包含答案，请根据文档内容准确、完整地回答问题。
如果参考文档中没有相关信息，请明确回答"知识库中未找到相关信息"，不要编造答案。

回答要求：
1. 语言简洁明了，重点突出
2. 尽量使用文档中的原文表述
3. 如有多个相关内容，请分点说明

参考文档：
{context}
"""

        # 创建RAG提示模板
        rag_prompt = ChatPromptTemplate.from_messages([
            ("system", rag_system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{question}")
        ])

        # 获取检索器
        retriever = self.vector_store.as_retriever(k=4)

        # 文档格式化函数
        def format_docs(docs) -> str:
            """将检索到的文档格式化为字符串"""
            return "\n\n---\n\n".join(doc.page_content for doc in docs)

        # ========== LCEL RAG链 ==========
        # 使用RunnableParallel并行执行：问题透传 + 上下文检索
        self.rag_chain = (
            RunnableParallel({
                "context": RunnableLambda(lambda x: x["question"]) | retriever | RunnableLambda(format_docs),
                "question": RunnableLambda(lambda x: x["question"]),
                "chat_history": RunnableLambda(lambda x: x.get("chat_history", [])),
            })
            | rag_prompt
            | self.llm
            | StrOutputParser()
        )

    # ==================== Agent链构建（LangChain 1.x 新版API） ====================

    def _build_agent_chain(self):
        """
        构建Agent工具调用链（LangChain 1.x 新版 create_agent API）
        基于LangGraph，原生支持工具调用，符合LCEL/Runnable协议
        """
        # Agent系统提示词
        agent_system_prompt = """你是一个智能企业知识问答助手。

你的主要职责：
1. 首先判断用户问题是否可以通过知识库回答
2. 如果知识库中没有相关信息，你可以使用提供的工具来获取信息
3. 如果问题与时间相关，使用time_query工具查询当前时间
4. 如果问题涉及数学计算，使用math_calculator工具进行计算
5. 如果问题既不在知识库中，也不需要工具，请用你自己的知识友好地回答

注意事项：
- 回答要准确、专业、友好
- 不要编造信息
- 对于需要工具的问题，请主动调用相应工具
"""

        # 使用LangChain 1.x的create_agent构建Agent
        # 返回的是CompiledStateGraph，支持.invoke()，符合Runnable协议
        self.agent_executor = create_agent(
            model=self.llm,
            tools=self.tools,
            system_prompt=agent_system_prompt,
            debug=False,
        )

        # 直接LLM回答链（备用，LCEL方式）
        direct_prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个智能企业知识问答助手。请用专业、友好的方式回答用户的问题。"),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{question}")
        ])
        self.direct_chain = direct_prompt | self.llm | StrOutputParser()

    # ==================== 路由链构建 ====================

    def _build_router_chain(self):
        """
        构建智能路由链（LCEL方式）
        流程：先检索知识库 -> 判断是否有相关内容 -> 有则用RAG回答，无则用Agent+工具回答
        """
        # 路由判断函数
        def route_based_on_retrieval(input_data: Dict[str, Any]) -> Dict[str, Any]:
            """
            根据检索结果决定走哪条路径
            :param input_data: 输入数据，包含question和检索结果
            :return: 路由结果
            """
            question = input_data["question"]
            chat_history = input_data.get("chat_history", [])
            docs = input_data.get("docs", [])

            # 判断是否检索到相关内容
            has_relevant_docs = len(docs) > 0

            return {
                "question": question,
                "chat_history": chat_history,
                "docs": docs,
                "has_relevant_docs": has_relevant_docs,
                "context": "\n\n---\n\n".join(doc.page_content for doc in docs) if docs else ""
            }

        # 检索器Runnable
        retriever = self.vector_store.as_retriever(k=4)

        # ========== 智能路由链（LCEL） ==========
        # 先并行获取检索结果和问题，再路由
        self.router_chain = (
            RunnableParallel({
                "question": RunnableLambda(lambda x: x["question"]),
                "chat_history": RunnableLambda(lambda x: x.get("chat_history", [])),
                "docs": RunnableLambda(lambda x: x["question"]) | retriever,
            })
            | RunnableLambda(route_based_on_retrieval)
        )

    # ==================== 完整问答链构建 ====================

    def _build_full_chain(self):
        """
        构建完整的问答链（LCEL方式）
        包含：记忆加载 -> 检索路由 -> RAG/Agent回答 -> 记忆保存 -> 历史存储
        """
        pass  # 完整逻辑在ask方法中实现，便于动态会话管理

    # ==================== 问答接口 ====================

    def ask(self, question: str, session_id: str = "default") -> Dict[str, Any]:
        """
        向助手提问（完整流程）

        :param question: 用户问题
        :param session_id: 会话ID，用于对话记忆
        :return: 回答结果字典，包含answer、source_type等信息
        """
        # 1. 获取对话历史
        chat_history = self.memory_manager.get_session_history(session_id)
        history_messages = chat_history.messages

        # 2. 先判断是否为明显的工具类问题，直接走Agent
        is_tool_question = self._is_tool_question(question)

        source_type = "unknown"
        answer = ""
        docs = []

        if is_tool_question:
            # 工具类问题，直接走Agent+工具链路
            answer, source_type = self._ask_agent(question, history_messages)
        else:
            # 非工具类问题，先走RAG检索
            retriever = self.vector_store.as_retriever(k=4)
            docs = retriever.invoke(question)
            has_relevant_docs = len(docs) > 0

            if has_relevant_docs:
                # 有相关文档，走RAG链路
                try:
                    rag_input = {
                        "question": question,
                        "chat_history": history_messages,
                    }
                    answer = self.rag_chain.invoke(rag_input)

                    # 检查是否真的从文档中获取到了答案
                    if "知识库中未找到相关信息" in answer or "未找到相关信息" in answer or "没有相关信息" in answer:
                        # 知识库没有，走Agent
                        answer, source_type = self._ask_agent(question, history_messages)
                    else:
                        source_type = "rag"
                except Exception as e:
                    # RAG出错，降级到Agent
                    print(f"RAG链执行出错: {e}")
                    answer, source_type = self._ask_agent(question, history_messages)
            else:
                # 无相关文档，走Agent+工具链路
                answer, source_type = self._ask_agent(question, history_messages)

        # 4. 保存对话记忆
        self.memory_manager.add_user_message(session_id, question)
        self.memory_manager.add_ai_message(session_id, answer)

        # 5. 持久化到SQLite数据库
        try:
            self.db.add_chat_record(
                session_id=session_id,
                user_question=question,
                ai_answer=answer,
                source_type=source_type
            )
        except Exception as e:
            print(f"保存历史记录失败: {e}")

        return {
            "answer": answer,
            "source_type": source_type,
            "related_docs": docs if has_relevant_docs else [],
            "session_id": session_id
        }

    def _is_tool_question(self, question: str) -> bool:
        """
        判断问题是否为明显的工具类问题（时间/计算）
        :param question: 用户问题
        :return: 是否为工具类问题
        """
        time_keywords = [
            "时间", "几点", "几号", "星期", "今天", "现在", "日期", "当前",
            "此刻", "几时", "多少号", "周几", "礼拜", "年月日", "时分秒"
        ]
        math_keywords = [
            "加", "减", "乘", "除", "计算", "等于", "多少", "+", "-", "*", "/",
            "平方", "立方", "根号", "百分比", "等于多少", "结果是", "运算"
        ]

        q = question.lower()

        # 时间类问题判断
        for kw in time_keywords:
            if kw in q:
                return True

        # 数学计算类问题判断（需要同时有数字和运算符/计算词）
        has_digit = any(c.isdigit() for c in q)
        has_math_kw = any(kw in q for kw in math_keywords)
        if has_digit and has_math_kw:
            return True

        return False

    def _ask_agent(self, question: str, chat_history: List[BaseMessage]) -> tuple:
        """
        通过Agent回答问题（带工具调用）
        LangChain 1.x 新版Agent使用messages格式输入输出
        :param question: 用户问题
        :param chat_history: 对话历史消息列表
        :return: (回答内容, 来源类型)
        """
        # 判断是否需要调用工具（用于来源标记）
        is_time_question = any(
            kw in question
            for kw in ["时间", "几点", "几号", "星期", "今天", "现在", "日期", "当前"]
        )
        is_math_question = any(
            kw in question
            for kw in ["加", "减", "乘", "除", "计算", "+", "-", "*", "/", "等于", "等于多少", "多少"]
        )

        try:
            # LangChain 1.x 新版Agent：输入为messages列表
            messages = list(chat_history) + [HumanMessage(content=question)]
            result = self.agent_executor.invoke({"messages": messages})

            # 从结果中提取最后一条AI消息的内容
            answer = result["messages"][-1].content

            # 判断来源类型
            if is_time_question:
                source_type = "tool_time"
            elif is_math_question:
                source_type = "tool_math"
            else:
                source_type = "llm"

            return answer, source_type

        except Exception as e:
            # Agent出错，降级到直接LLM回答
            print(f"Agent执行出错: {e}，降级到直接LLM回答")
            try:
                answer = self.direct_chain.invoke({
                    "question": question,
                    "chat_history": chat_history
                })
                return answer, "llm"
            except Exception as e2:
                return f"抱歉，处理您的问题时出现错误：{str(e)}", "error"

    # ==================== 文档管理接口 ====================

    def add_document(self, file_path: str) -> int:
        """
        添加文档到知识库
        :param file_path: 文档文件路径
        :return: 添加的文档块数量
        """
        from vector_store import DocumentProcessor
        processor = DocumentProcessor()
        return self.vector_store.add_file(file_path, processor)

    def get_knowledge_base_count(self) -> int:
        """
        获取知识库文档数量
        :return: 文档块数量
        """
        return self.vector_store.get_document_count()

    def clear_knowledge_base(self):
        """清空知识库"""
        self.vector_store.clear()

    # ==================== 历史记录接口 ====================

    def get_chat_history(self, session_id: str, limit: int = 50) -> List[Dict]:
        """
        获取会话历史记录
        :param session_id: 会话ID
        :param limit: 返回数量限制
        :return: 历史记录列表
        """
        return self.db.get_chat_history(session_id, limit)

    def get_all_sessions(self) -> List[Dict]:
        """获取所有会话列表"""
        return self.db.get_all_sessions()

    def clear_session_memory(self, session_id: str):
        """清空会话记忆（内存）"""
        self.memory_manager.clear_session(session_id)

    def delete_session(self, session_id: str) -> bool:
        """
        删除会话（包括数据库记录和内存记忆）
        :param session_id: 会话ID
        :return: 是否删除成功
        """
        self.memory_manager.delete_session(session_id)
        return self.db.delete_session(session_id)


# ==================== 便捷函数 ====================

def create_assistant(config: Optional[Dict[str, str]] = None) -> RAGAssistant:
    """
    创建RAG助手实例（便捷函数）
    :param config: 配置字典
    :return: RAGAssistant实例
    """
    return RAGAssistant(config)
