"""社内ドキュメントをChromaDBに取り込むスクリプト。

phase1_rag/data/sample_docs/ 配下の Markdown を読み込み、
チャンク分割→埋め込み→ChromaDBへ登録する。
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List

import chromadb
from chromadb.utils import embedding_functions

from shared.config import (
    CHROMA_COLLECTION,
    CHROMA_DB_DIR,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    EMBEDDING_MODEL,
    PHASE1_DOCS_DIR,
)

logger = logging.getLogger(__name__)


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """テキストを固定長チャンクに分割する。

    Args:
        text: 分割対象テキスト。
        size: チャンクサイズ（文字数）。
        overlap: 隣接チャンク間のオーバーラップ文字数。

    Returns:
        List[str]: 分割後のチャンク一覧。

    Raises:
        ValueError: size <= 0 または overlap >= size のとき。
    """
    if size <= 0:
        raise ValueError("size は1以上を指定してください")
    if overlap >= size:
        raise ValueError("overlap は size 未満を指定してください")
    if not text:
        return []

    chunks: List[str] = []
    step = size - overlap
    for start in range(0, len(text), step):
        chunk = text[start : start + size]
        if chunk:
            chunks.append(chunk)
        if start + size >= len(text):
            break
    return chunks


def load_documents(docs_dir: Path) -> List[tuple[str, str]]:
    """ディレクトリ内のMarkdownを読み込む。

    Args:
        docs_dir: 取り込み対象ディレクトリ。

    Returns:
        List[tuple[str, str]]: (ファイル名, 内容) のリスト。

    Raises:
        FileNotFoundError: ディレクトリが存在しないとき。
    """
    if not docs_dir.exists():
        raise FileNotFoundError(f"ドキュメントディレクトリがありません: {docs_dir}")
    docs: List[tuple[str, str]] = []
    for md_path in sorted(docs_dir.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        docs.append((md_path.name, text))
    return docs


def build_collection(persist_dir: Path = CHROMA_DB_DIR):
    """ChromaDBコレクションを取得（無ければ作成）する。

    Args:
        persist_dir: 永続化ディレクトリ。

    Returns:
        Collection: ChromaDBコレクション。
    """
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL
    )
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION, embedding_function=embed_fn
    )


def ingest(docs_dir: Path = PHASE1_DOCS_DIR) -> int:
    """ドキュメントを取り込み、登録チャンク数を返す。

    Args:
        docs_dir: 取り込み対象ディレクトリ。

    Returns:
        int: 登録されたチャンク数。
    """
    collection = build_collection()
    docs = load_documents(docs_dir)
    ids: List[str] = []
    contents: List[str] = []
    metadatas: List[dict] = []
    for filename, text in docs:
        for idx, chunk in enumerate(chunk_text(text)):
            ids.append(f"{filename}::chunk{idx}")
            contents.append(chunk)
            metadatas.append({"source": filename, "chunk_index": idx})
    if ids:
        # 既存IDの重複登録を避けるためupsertを使用
        collection.upsert(ids=ids, documents=contents, metadatas=metadatas)
    logger.info("取り込み完了：%d件", len(ids))
    return len(ids)


if __name__ == "__main__":
    count = ingest()
    print(f"取り込み完了：{count}件")
