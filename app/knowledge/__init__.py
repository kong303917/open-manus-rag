"""知识库检索模块：基于 BM25 的轻量级 RAG 检索。"""

from app.knowledge.retriever import KnowledgeRetriever, format_knowledge_context

__all__ = ["KnowledgeRetriever", "format_knowledge_context"]
