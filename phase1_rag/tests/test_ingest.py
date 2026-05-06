"""ingest.pyのテスト（Chroma/SentenceTransformerはモック化）。"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from phase1_rag import ingest


# --- chunk_text の正常系・異常系・境界値 -----------------------------------


def test_chunk_text_normal_short() -> None:
    """size未満の入力は1チャンクで返る（正常系1）。"""
    chunks = ingest.chunk_text("あいうえお", size=10, overlap=2)
    assert chunks == ["あいうえお"]


def test_chunk_text_normal_with_overlap() -> None:
    """オーバーラップが効いていることを確認（正常系2）。"""
    text = "0123456789ABCDE"  # 15文字
    chunks = ingest.chunk_text(text, size=10, overlap=3)
    # step=7。0..10, 7..15(=ABCDE..残り) 末尾は短くなる
    assert chunks[0] == "0123456789"
    assert chunks[1].startswith("789")


def test_chunk_text_invalid_size() -> None:
    """size<=0 は ValueError（異常系1）。"""
    with pytest.raises(ValueError):
        ingest.chunk_text("abc", size=0, overlap=0)


def test_chunk_text_invalid_overlap() -> None:
    """overlap >= size は ValueError（異常系2）。"""
    with pytest.raises(ValueError):
        ingest.chunk_text("abc", size=5, overlap=5)


def test_chunk_text_empty() -> None:
    """空文字は空リスト（境界値）。"""
    assert ingest.chunk_text("") == []


# --- load_documents -------------------------------------------------------


def test_load_documents_reads_markdown(tmp_path: Path) -> None:
    """Markdownファイルを読めること（正常系）。"""
    (tmp_path / "a.md").write_text("# A", encoding="utf-8")
    (tmp_path / "b.md").write_text("# B", encoding="utf-8")
    docs = ingest.load_documents(tmp_path)
    names = [n for n, _ in docs]
    assert names == ["a.md", "b.md"]


def test_load_documents_missing_dir(tmp_path: Path) -> None:
    """存在しないディレクトリは FileNotFoundError（異常系）。"""
    with pytest.raises(FileNotFoundError):
        ingest.load_documents(tmp_path / "nope")


# --- ingest（Chromaをモック化） -------------------------------------------


def test_ingest_calls_upsert(tmp_path: Path) -> None:
    """ingestがチャンクを生成しupsertを呼ぶこと（正常系・モック）。"""
    # サンプルファイル準備
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "x.md").write_text("a" * 600, encoding="utf-8")  # 2チャンク想定

    fake_collection = MagicMock()
    with patch.object(ingest, "build_collection", return_value=fake_collection):
        count = ingest.ingest(docs_dir=docs_dir)

    assert count >= 1
    fake_collection.upsert.assert_called_once()
    kwargs = fake_collection.upsert.call_args.kwargs
    assert len(kwargs["ids"]) == count
    assert all(s.startswith("x.md::chunk") for s in kwargs["ids"])
