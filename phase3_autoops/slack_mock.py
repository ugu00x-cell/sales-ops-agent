"""Slack APIのモック。

実際のSlack送受信の代わりに、コンソールへ整形表示する。
本番では Slack Bolt / WebClient 経由の実装に差し替える。
"""

from __future__ import annotations

import logging
from typing import Dict, List

from phase3_autoops.classifier import classify
from phase3_autoops.responder import build_reply

logger = logging.getLogger(__name__)


def receive_and_respond(message: str) -> Dict[str, str]:
    """受信メッセージを分類→返信生成→コンソール表示する。

    Args:
        message: 受信メッセージ本文。

    Returns:
        Dict[str, str]: {"category", "confidence", "reply"} を含むdict。

    Raises:
        ValueError: messageが空のとき。
    """
    if not message or not message.strip():
        raise ValueError("受信メッセージが空です")

    classification = classify(message)
    reply = build_reply(classification["category"], message)

    print("=" * 60)
    print(f"[Slack mock] 受信:\n{message}")
    print("-" * 60)
    print(f"分類: {classification['category']} (confidence={classification['confidence']})")
    print("-" * 60)
    print(f"返信:\n{reply}")
    print("=" * 60)

    return {
        "category": classification["category"],
        "confidence": classification["confidence"],
        "reply": reply,
    }


def batch_process(messages: List[str]) -> List[Dict[str, str]]:
    """複数メッセージをまとめて処理する。

    Args:
        messages: 受信メッセージのリスト。

    Returns:
        List[Dict[str, str]]: 各処理結果のリスト。
    """
    results: List[Dict[str, str]] = []
    for msg in messages:
        try:
            results.append(receive_and_respond(msg))
        except Exception as exc:
            logger.error("メッセージ処理失敗: %s", exc)
            results.append({"category": "error", "confidence": "low", "reply": str(exc)})
    return results
