"""RAGチャットbot（CLI）。

ChromaDBから関連チャンクをTop-K検索し、
Claude APIで回答を生成する。
"""

from __future__ import annotations

import logging
from typing import List, Tuple

from phase1_rag.ingest import build_collection
from shared.config import TOP_K
from shared.llm import call_claude

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "あなたは営業チームのアシスタントです。\n"
    "提供された社内規定・商品知識をもとに質問に答えてください。\n"
    "資料にない内容は「資料に記載がありません」と答えてください。"
)


def search_context(question: str, top_k: int = TOP_K) -> Tuple[List[str], List[str]]:
    """質問に近いチャンクをChromaDBから取得する。

    Args:
        question: 質問テキスト。
        top_k: 取得件数。

    Returns:
        Tuple[List[str], List[str]]: (チャンク本文一覧, 参照ファイル名一覧)。

    Raises:
        ValueError: questionが空のとき。
    """
    if not question or not question.strip():
        raise ValueError("質問テキストが空です")
    collection = build_collection()
    result = collection.query(query_texts=[question], n_results=top_k)
    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    sources = [m.get("source", "unknown") for m in metas]
    return docs, sources


def build_prompt(question: str, contexts: List[str]) -> str:
    """検索結果と質問を結合してプロンプトを生成する。

    Args:
        question: 質問テキスト。
        contexts: 関連チャンク。

    Returns:
        str: 組み立て済みプロンプト。
    """
    context_block = "\n\n---\n\n".join(contexts) if contexts else "（関連資料なし）"
    return (
        f"# 参考資料\n{context_block}\n\n"
        f"# 質問\n{question}\n\n"
        "# 回答（資料に基づいて簡潔に）"
    )


def answer(question: str, top_k: int = TOP_K) -> Tuple[str, List[str]]:
    """質問に対して回答と参照ドキュメント名を返す。

    Args:
        question: 質問テキスト。
        top_k: 検索件数。

    Returns:
        Tuple[str, List[str]]: (回答テキスト, ユニークな参照ファイル名).
    """
    contexts, sources = search_context(question, top_k=top_k)
    prompt = build_prompt(question, contexts)
    reply = call_claude(prompt, system=SYSTEM_PROMPT)
    # 重複除去しつつ順序維持
    unique_sources = list(dict.fromkeys(sources))
    return reply, unique_sources


def _run_cli() -> None:
    """対話CLIループ。'exit'で終了。"""
    print("RAGチャットbotへようこそ。終了は 'exit' と入力してください。")
    while True:
        try:
            question = input("\n質問> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n終了します。")
            break
        if question.lower() in {"exit", "quit"}:
            print("終了します。")
            break
        if not question:
            continue
        try:
            reply, sources = answer(question)
        except Exception as exc:
            logger.error("回答生成失敗: %s", exc)
            print(f"エラーが発生しました: {exc}")
            continue
        print(f"\n回答:\n{reply}")
        print(f"\n参照ドキュメント: {', '.join(sources) if sources else '(なし)'}")


if __name__ == "__main__":
    _run_cli()
