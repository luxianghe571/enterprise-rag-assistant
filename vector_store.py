# -*- coding: utf-8 -*-
"""
文档处理与向量数据库模块
功能：支持PDF/TXT本地文档上传加载，自动文本分割、向量化并持久存入向量数据库
"""

import os
from typing import List, Optional
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma


def get_embedding_function(
    provider: str = "huggingface",
    model_name: str = "BAAI/bge-small-zh-v1.5",
    api_base: str = "",
    api_key: str = ""
):
    """
    获取嵌入函数（支持 HuggingFace 本地 / OpenAI 在线两种模式）
    :param provider: 嵌入提供方 huggingface / openai
    :param model_name: 模型名称
    :param api_base: API 基础地址（仅在线模式需要）
    :param api_key: API 密钥（仅在线模式需要）
    """
    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model=model_name,
            base_url=api_base,
            api_key=api_key,
        )
    else:
        from langchain_huggingface import HuggingFaceEmbeddings
        # 使用 modelscope 下载（国内访问快）
        model_kwargs = {"device": "cpu"}
        # 检查是否配置了 modelscope
        try:
            from modelscope import snapshot_download
            # 下载模型到本地缓存
            cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model_cache")
            os.makedirs(cache_dir, exist_ok=True)
            local_dir = os.path.join(cache_dir, model_name.replace("/", "_"))
            if not os.path.exists(os.path.join(local_dir, "modules.json")):
                print(f"正在从 ModelScope 下载模型: {model_name}")
                model_dir = snapshot_download(model_name, cache_dir=cache_dir)
                # 模型实际下载路径
                print(f"模型下载完成: {model_dir}")
            else:
                model_dir = local_dir
            return HuggingFaceEmbeddings(
                model_name=model_dir,
                model_kwargs=model_kwargs,
                encode_kwargs={"normalize_embeddings": True},
            )
        except ImportError:
            # 没有 modelscope 就直接用 HuggingFaceEmbeddings
            return HuggingFaceEmbeddings(
                model_name=model_name,
                model_kwargs=model_kwargs,
                encode_kwargs={"normalize_embeddings": True},
            )


class DocumentProcessor:
    """文档处理器：负责加载和分割文档"""

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50
    ):
        """
        初始化文档处理器
        :param chunk_size: 文本分块大小（字符数）
        :param chunk_overlap: 分块重叠大小（字符数）
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        # 初始化递归字符文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]
        )

    def load_document(self, file_path: str) -> List[Document]:
        """
        加载单个文档文件
        :param file_path: 文档文件路径
        :return: Document对象列表
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        file_ext = os.path.splitext(file_path)[1].lower()

        if file_ext == ".pdf":
            # PDF文档加载
            loader = PyPDFLoader(file_path)
            documents = loader.load()
        elif file_ext == ".txt":
            # TXT文档加载
            loader = TextLoader(file_path, encoding="utf-8")
            documents = loader.load()
        else:
            raise ValueError(f"不支持的文件格式: {file_ext}，仅支持PDF和TXT格式")

        return documents

    def load_documents(self, file_paths: List[str]) -> List[Document]:
        """
        批量加载多个文档文件
        :param file_paths: 文档文件路径列表
        :return: Document对象列表
        """
        all_documents = []
        for file_path in file_paths:
            try:
                docs = self.load_document(file_path)
                all_documents.extend(docs)
            except Exception as e:
                print(f"加载文件 {file_path} 失败: {str(e)}")
        return all_documents

    def split_documents(self, documents: List[Document]) -> List[Document]:
        """
        对文档进行分块处理
        :param documents: 原始文档列表
        :return: 分块后的文档列表
        """
        return self.text_splitter.split_documents(documents)

    def process_file(self, file_path: str) -> List[Document]:
        """
        处理单个文件：加载 + 分块
        :param file_path: 文件路径
        :return: 分块后的文档列表
        """
        documents = self.load_document(file_path)
        return self.split_documents(documents)


class VectorStoreManager:
    """向量数据库管理器：负责向量存储的创建、检索和管理"""

    def __init__(
        self,
        persist_directory: str = "./db/chroma",
        embedding_provider: str = "huggingface",
        embedding_model: str = "BAAI/bge-small-zh-v1.5",
        api_base: str = "",
        api_key: str = ""
    ):
        """
        初始化向量数据库管理器
        :param persist_directory: 向量数据库持久化目录
        :param embedding_provider: 嵌入提供方 huggingface / openai
        :param embedding_model: 嵌入模型名称
        :param api_base: API基础地址（仅在线模式需要）
        :param api_key: API密钥（仅在线模式需要）
        """
        self.persist_directory = persist_directory
        self.embedding_provider = embedding_provider
        self.embedding_model = embedding_model
        self.api_base = api_base
        self.api_key = api_key

        # 确保持久化目录存在
        os.makedirs(persist_directory, exist_ok=True)

        # 初始化嵌入函数（支持本地/在线两种模式）
        self.embeddings = get_embedding_function(
            provider=embedding_provider,
            model_name=embedding_model,
            api_base=api_base,
            api_key=api_key,
        )

        # 向量存储实例（延迟初始化）
        self._vectorstore: Optional[Chroma] = None

    def _get_vectorstore(self) -> Chroma:
        """获取或初始化向量存储实例"""
        if self._vectorstore is None:
            # 检查是否已有持久化的向量库
            if os.path.exists(os.path.join(self.persist_directory, "chroma.sqlite3")):
                # 加载已有的向量库
                self._vectorstore = Chroma(
                    persist_directory=self.persist_directory,
                    embedding_function=self.embeddings
                )
            else:
                # 创建新的向量库（空库）
                self._vectorstore = Chroma(
                    persist_directory=self.persist_directory,
                    embedding_function=self.embeddings
                )
        return self._vectorstore

    def add_documents(self, documents: List[Document]) -> int:
        """
        向向量数据库添加文档
        :param documents: 文档列表
        :return: 添加的文档数量
        """
        if not documents:
            return 0

        vectorstore = self._get_vectorstore()
        # 批量添加文档到向量库
        vectorstore.add_documents(documents)
        return len(documents)

    def add_file(self, file_path: str, processor: Optional[DocumentProcessor] = None) -> int:
        """
        处理并添加单个文件到向量数据库
        :param file_path: 文件路径
        :param processor: 文档处理器（可选，默认新建）
        :return: 添加的文档块数量
        """
        if processor is None:
            processor = DocumentProcessor()

        # 加载并分割文档
        chunks = processor.process_file(file_path)

        if not chunks:
            return 0

        # 添加到向量数据库
        return self.add_documents(chunks)

    def similarity_search(
        self,
        query: str,
        k: int = 4
    ) -> List[Document]:
        """
        相似度检索
        :param query: 查询文本
        :param k: 返回结果数量
        :return: 相关文档列表
        """
        vectorstore = self._get_vectorstore()
        return vectorstore.similarity_search(query, k=k)

    def similarity_search_with_score(
        self,
        query: str,
        k: int = 4
    ) -> List[tuple]:
        """
        带分数的相似度检索
        :param query: 查询文本
        :param k: 返回结果数量
        :return: (文档, 分数) 元组列表
        """
        vectorstore = self._get_vectorstore()
        return vectorstore.similarity_search_with_score(query, k=k)

    def as_retriever(self, k: int = 4):
        """
        获取检索器对象（用于LCEL链）
        :param k: 检索返回数量
        :return: 向量检索器
        """
        vectorstore = self._get_vectorstore()
        return vectorstore.as_retriever(search_kwargs={"k": k})

    def get_document_count(self) -> int:
        """
        获取向量库中的文档数量
        :return: 文档数量
        """
        vectorstore = self._get_vectorstore()
        try:
            return len(vectorstore.get()["ids"])
        except Exception:
            return 0

    def clear(self):
        """清空向量数据库"""
        import shutil
        if os.path.exists(self.persist_directory):
            shutil.rmtree(self.persist_directory)
            os.makedirs(self.persist_directory, exist_ok=True)
        self._vectorstore = None
