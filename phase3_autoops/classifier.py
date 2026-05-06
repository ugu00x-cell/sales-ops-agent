"""受信メール・Slackメッセージのカテゴリ分類モジュール。

Claude APIでテキストを5カテゴリに分類し、確信度も併せて返す。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Dict, Final

from shared.llm import call_claude

logger = logging.getLogger(__name__)

CATEGORIES: Final[tuple[str, ...]] = (
    "quote_request",
    "delivery_inquiry",
    "contract_update",
    "complaint",
    "other",
)

CONFIDENCE_LEVELS: Final[tuple[str, ...]] = ("high", "medium", "low")

SYSTEM_PROMPT = (
    "あなたは営業事務メッセージの分類アシスタントです。"
    "必ず指定されたJSON形式のみを出力し、説明文は含めないでください。"
)

PROMPT_TEMPLATE = """以下のテキストを次のいずれかのカテゴリに分類してください。

カテゴリ：
- quote_request（見積依頼）
- delivery_inquiry（納期確認）
- contract_update（契約更新）
- complaint（クレーム）
- other（その他）

# 出力形式（このJSONのみを出力）
{{"category": "カテゴリ名", "confidence": "high|medium|low"}}

# テキスト
{text}
"""


def _strip_code_fence(text: str) -> str:
    """```json``` フェンスを除去する。"""
    fence = re.match(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", text, re.DOTALL)
    return fence.group(1) if fence else text


def parse_response(text: str) -> Dict[str, str]:
    """モデル応答をパースして category / confidence を返す。

    Args:
        text: モデル応答文字列。

    Returns:
        Dict[str, str]: {"category": ..., "confidence": ...}

    Raises:
        ValueError: JSONとして不正、または値が想定外のとき。
    """
    cleaned = _strip_code_fence(text.strip())
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"分類応答がJSONとして不正です: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("JSONの最上位がオブジェクトではありません")
    category = data.get("category")
    confidence = data.get("confidence", "low")
    if category not in CATEGORIES:
        raise ValueError(f"未知のカテゴリ: {category}")
    if confidence not in CONFIDENCE_LEVELS:
        # 想定外の確信度は low に丸める（ロバスト性確保）
        logger.warning("未知のconfidence値を low に変換: %s", confidence)
        confidence = "low"
    return {"category": category, "confidence": confidence}


def classify(text: str) -> Dict[str, str]:
    """テキストを分類する。

    Args:
        text: 分類対象テキスト。

    Returns:
        Dict[str, str]: {"category": ..., "confidence": ...}

    Raises:
        ValueError: 入力が空、または応答がJSONでないとき。
    """
    if not text or not text.strip():
        raise ValueError("分類対象テキストが空です")
    prompt = PROMPT_TEMPLATE.format(text=text)
    response = call_claude(prompt, system=SYSTEM_PROMPT)
    return parse_response(response)
