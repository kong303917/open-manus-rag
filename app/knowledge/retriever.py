"""基于 BM25 的轻量级知识库检索器。

设计要点：
1. 启动时按 ## 标题或 ===== 分隔线将 knowledge/*.txt 切成 chunk
2. 用 rank_bm25.BM25Okapi 建索引（中英文混合分词：英文小写词项 + 中文 bigram + 单字）
3. 按 query 检索 top-k，并用 tiktoken 控制 token 预算
4. 单例 + 懒加载 + 目录 mtime 热更新
5. rank_bm25 / tiktoken 不可用时优雅退化
"""

import re
import threading
from pathlib import Path
from typing import List, Optional, Tuple

from app.logger import logger

try:
    # 优先用 BM25Plus：其 idf = log((N+1)/n) 对 n>=1 恒为正，
    # 不会像 BM25Okapi 的 log((N-n+0.5)/(n+0.5)) 在小语料（如 N=2, n=1）下退化为 0。
    from rank_bm25 import BM25Plus as _BM25

    _BM25_AVAILABLE = True
    _BM25_NAME = "BM25Plus"
except ImportError:  # pragma: no cover
    try:
        from rank_bm25 import BM25Okapi as _BM25

        _BM25_AVAILABLE = True
        _BM25_NAME = "BM25Okapi"
    except ImportError:  # pragma: no cover
        _BM25_AVAILABLE = False
        _BM25_NAME = "off"
        logger.warning("rank_bm25 未安装，知识库检索将退化为 token overlap")

try:
    import tiktoken

    _ENC = tiktoken.get_encoding("cl100k_base")
except Exception:  # pragma: no cover
    _ENC = None


# 匹配 CJK 汉字
_CJK_RANGE = re.compile(r"[\u4e00-\u9fff]")
# 形如 ===== 的分隔线
_SEP_PATTERN = re.compile(r"^={5,}\s*$")


def _tokenize(text: str) -> List[str]:
    """简单中英文分词：英文/数字小写词项 + 中文 bigram + 中文单字。

    不依赖 jieba，对 mixed 中英文（URL 代码 + 中文描述）够用。
    """
    text = text.lower()
    tokens: List[str] = re.findall(r"[a-z0-9]+", text)  # 英文/数字/URL 代码
    cjk_chars = _CJK_RANGE.findall(text)
    # 中文 bigram
    for i in range(len(cjk_chars) - 1):
        tokens.append(cjk_chars[i] + cjk_chars[i + 1])
    # 单字兜底，避免短查询漏召
    tokens.extend(cjk_chars)
    return tokens


def _count_tokens(text: str) -> int:
    """估算 token 数，优先用 tiktoken。"""
    if _ENC is not None:
        try:
            return len(_ENC.encode(text))
        except Exception:
            pass
    # 退化估算：1 字符 ≈ 1 token（中文偏保守，英文偏高）
    return len(text)


def _overlap_scores(q_tokens: List[str], chunks_tokenized: List[List[str]]) -> List[float]:
    """token overlap 兜底打分：query 与 chunk 的 token 交集大小。

    用于 BM25 退化（小语料 idf=0）或不可用时的 fallback。
    """
    q_set = set(q_tokens)
    return [float(len(q_set & set(ct))) for ct in chunks_tokenized]


def _split_chunks(content: str, source_name: str) -> List[Tuple[str, str]]:
    """将单个知识文件切成 (title, body) 块。

    切分优先级：
    1. markdown `## ` 标题
    2. `=====` 分隔线
    3. 整文件作为一块
    """
    lines = content.splitlines()

    # 1) ## 标题切分
    header_idxs = [i for i, ln in enumerate(lines) if ln.lstrip().startswith("## ")]
    if header_idxs:
        header_idxs.append(len(lines))
        chunks: List[Tuple[str, str]] = []
        for k in range(len(header_idxs) - 1):
            start, end = header_idxs[k], header_idxs[k + 1]
            title = lines[start].strip().lstrip("#").strip() or f"{source_name}#{k}"
            body = "\n".join(lines[start:end]).strip()
            if body:
                chunks.append((title, body))
        return chunks

    # 2) ====== 分隔线切分
    sep_idxs = [i for i, ln in enumerate(lines) if _SEP_PATTERN.match(ln.strip())]
    if sep_idxs:
        chunks = []
        prev = 0
        sep_boundaries = sep_idxs + [len(lines)]
        for idx in sep_boundaries:
            block_lines = lines[prev:idx]
            block = "\n".join(block_lines).strip()
            if block:
                first = next(
                    (
                        ln
                        for ln in block_lines
                        if ln.strip() and not _SEP_PATTERN.match(ln.strip())
                    ),
                    source_name,
                )
                title = first.strip().lstrip("#").strip() or f"{source_name}#{len(chunks)}"
                chunks.append((title, block))
            prev = idx + 1
        return chunks

    # 3) 整文件一块
    if content.strip():
        return [(source_name, content.strip())]
    return []


class KnowledgeRetriever:
    """单例知识库检索器：懒加载 + 目录 mtime 热更新。"""

    _instance: Optional["KnowledgeRetriever"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst._initialized = False
                    cls._instance = inst
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._knowledge_dir: Path = Path(__file__).parent.parent.parent / "knowledge"
        self._chunks: List[Tuple[str, str, str]] = []  # (source, title, body)
        self._tokenized: List[List[str]] = []
        self._bm25 = None
        self._dir_signature: float = 0.0  # 目录+文件 mtime 指纹
        self._initialized = True

    def _current_signature(self, files: List[Path]) -> float:
        """计算目录 + 所有知识文件 mtime 的指纹。"""
        try:
            sig = self._knowledge_dir.stat().st_mtime
            for f in files:
                sig = max(sig, f.stat().st_mtime)
            return sig
        except OSError as e:
            logger.warning(f"读取知识库目录 stat 失败: {e}")
            return self._dir_signature  # 保持现状

    def _maybe_reload(self) -> None:
        """目录或文件 mtime 变化时重建索引。"""
        if not self._knowledge_dir.exists():
            if self._chunks:
                logger.info(f"知识库目录已移除: {self._knowledge_dir}")
                self._chunks.clear()
                self._tokenized.clear()
                self._bm25 = None
                self._dir_signature = 0.0
            return

        files = sorted(
            list(self._knowledge_dir.glob("*.txt"))
            + list(self._knowledge_dir.glob("*.md"))
        )
        sig = self._current_signature(files)
        if self._bm25 is not None and sig == self._dir_signature:
            return  # 缓存有效

        # 重新加载
        chunks: List[Tuple[str, str, str]] = []
        for file_path in files:
            try:
                raw = file_path.read_text(encoding="utf-8").strip()
            except Exception as e:
                logger.warning(f"读取知识文件失败 {file_path}: {e}")
                continue
            if not raw:
                continue
            for title, body in _split_chunks(raw, file_path.name):
                chunks.append((file_path.name, title, body))

        self._chunks = chunks
        self._tokenized = [_tokenize(f"{title} {body}") for _, title, body in chunks]
        self._bm25 = _BM25(self._tokenized) if (_BM25_AVAILABLE and self._tokenized) else None
        self._dir_signature = sig
        logger.info(
            f"知识库已加载：{len(chunks)} 个片段（来自 {len(files)} 个文件，"
            f"BM25={_BM25_NAME if self._bm25 is not None else 'off'}）"
        )

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        max_tokens: int = 2000,
    ) -> List[Tuple[str, str, str]]:
        """按 query 检索 top-k 片段，受 max_tokens 预算约束。

        Returns:
            [(source, title, body), ...]
        """
        self._maybe_reload()
        if not self._chunks or not query.strip():
            return []

        q_tokens = _tokenize(query)
        if not q_tokens:
            return []

        if self._bm25 is not None:
            scores = self._bm25.get_scores(q_tokens)
            # 小语料下 BM25 idf 可能整体偏低甚至全 0（BM25Okapi 的已知问题），
            # 用 token overlap 兜底，确保有匹配的片段能被召回。
            if not any(s > 0 for s in scores):
                scores = _overlap_scores(q_tokens, self._tokenized)
            ranked = sorted(zip(scores, self._chunks), key=lambda x: x[0], reverse=True)
            # 过滤完全无匹配的片段
            ranked = [(s, c) for s, c in ranked if s > 0]
        else:
            # 无 BM25 时直接用 overlap
            scores = _overlap_scores(q_tokens, self._tokenized)
            ranked = sorted(zip(scores, self._chunks), key=lambda x: x[0], reverse=True)
            ranked = [(s, c) for s, c in ranked if s > 0]

        results: List[Tuple[str, str, str]] = []
        used_tokens = 0
        # 多取一倍候选以备 token 截断
        for _, chunk in ranked[: top_k * 2]:
            _, _, body = chunk
            chunk_tokens = _count_tokens(body)
            if used_tokens + chunk_tokens > max_tokens and results:
                break
            results.append(chunk)
            used_tokens += chunk_tokens
            if len(results) >= top_k:
                break
        return results

    def format_context(
        self,
        query: str,
        top_k: int = 3,
        max_tokens: int = 2000,
    ) -> str:
        """检索并格式化为可注入 prompt 的字符串。无结果返回空串。"""
        results = self.retrieve(query, top_k=top_k, max_tokens=max_tokens)
        if not results:
            return ""
        parts = [
            f"\n--- [{source}] {title} ---\n{body}"
            for source, title, body in results
        ]
        return (
            "\n\n=== 知识库参考（按相关性检索） ===\n"
            "以下是与当前任务可能相关的处理方法，请按需参考：\n"
            + "".join(parts)
            + "\n=== 知识库结束 ===\n"
        )


# 模块级单例
_retriever = KnowledgeRetriever()


def format_knowledge_context(query: str, top_k: int = 3, max_tokens: int = 2000) -> str:
    """对外暴露的检索接口：按 query 返回格式化的知识库上下文。"""
    return _retriever.format_context(query, top_k=top_k, max_tokens=max_tokens)
