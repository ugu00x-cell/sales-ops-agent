"""chatbot.pyのテスト（Chroma/Claude APIはモック化）。"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from phase1_rag import chatbot


def _fake_collection(docs, sources):
    """query結果を返すモックコレクションを作る。"""
    fake = MagicMock()
    fake.query.return_value = {
        "documents": [docs],
        "metadatas": [[{"source": s} for s in sources]],
    }
    return fake


def test_search_context_returns_docs_and_sources() -> None:
    """検索結果のチャンクと参照名を取り出せる（正常系1）。"""
    fake = _fake_collection(["chunk-A", "chunk-B"], ["a.md", "b.md"])
    with patch.object(chatbot, "build_collection", return_value=fake):
        docs, sources = chatbot.search_context("質問")
    assert docs == ["chunk-A", "chunk-B"]
    assert sources == ["a.md", "b.md"]


def test_search_context_empty_question() -> None:
    """空文字は ValueError（異常系1）。"""
    with pytest.raises(ValueError):
        chatbot.search_context("   ")


def test_build_prompt_contains_context_and_question() -> None:
    """プロンプトに参考資料と質問が含まれる（正常系2）。"""
    prompt = chatbot.build_prompt("Q?", ["ctx1", "ctx2"])
    assert "Q?" in prompt
    assert "ctx1" in prompt
    assert "ctx2" in prompt


def test_build_prompt_no_context() -> None:
    """参考資料が空でもプロンプトが生成される（境界値）。"""
    prompt = chatbot.build_prompt("Q?", [])
    assert "関連資料なし" in prompt


def test_answer_dedupes_sources() -> None:
    """answer()が参照ドキュメントを重複排除する（正常系・統合モック）。"""
    fake = _fake_collection(["c1", "c2", "c3"], ["a.md", "a.md", "b.md"])
    with patch.object(chatbot, "build_collection", return_value=fake), patch.object(
        chatbot, "call_claude", return_value="回答テキスト"
    ) as mock_llm:
        reply, sources = chatbot.answer("質問X")
    assert reply == "回答テキスト"
    assert sources == ["a.md", "b.md"]
    mock_llm.assert_called_once()


def test_answer_propagates_llm_error() -> None:
    """LLM呼び出しの例外がそのまま伝播する（異常系2）。"""
    fake = _fake_collection(["c1"], ["a.md"])
    with patch.object(chatbot, "build_collection", return_value=fake), patch.object(
        chatbot, "call_claude", side_effect=RuntimeError("api down")
    ):
        with pytest.raises(RuntimeError):
            chatbot.answer("質問")
