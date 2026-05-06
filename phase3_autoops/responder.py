"""分類結果に応じた自動返信文を生成するモジュール。

各カテゴリに対応するテンプレート方針をシステムプロンプトに渡し、
Claude APIで本文をパーソナライズ生成する。
"""

from __future__ import annotations

import logging
from typing import Dict, Final

from phase3_autoops.classifier import CATEGORIES
from shared.llm import call_claude

logger = logging.getLogger(__name__)

# 各カテゴリの返信方針
TEMPLATE_POLICIES: Final[Dict[str, str]] = {
    "quote_request": (
        "見積依頼への一次返信。担当者より1営業日以内に正式見積を連絡する旨を伝える。"
    ),
    "delivery_inquiry": (
        "納期確認への返信。現在の納期目安を伝える（具体納期が不明なら担当者から追って連絡する旨を補足）。"
    ),
    "contract_update": (
        "契約更新への返信。更新手続きの資料を送付する旨を伝え、希望時期を確認する。"
    ),
    "complaint": (
        "クレーム対応の返信。誠実な謝罪文を冒頭に置き、即時調査と担当部門エスカレーション通知を含める。"
    ),
    "other": (
        "汎用返信。内容を確認のうえ担当者から別途連絡する旨を簡潔に伝える。"
    ),
}

ESCALATION_NOTE: Final[str] = (
    "[内部通知] このメッセージはクレームに分類されました。担当部門へのエスカレーションを推奨します。"
)

SYSTEM_PROMPT_TEMPLATE = (
    "あなたは営業事務の自動返信担当です。\n"
    "次の方針に従って、丁寧で簡潔な日本語のビジネスメール返信を作成してください。\n"
    "方針: {policy}\n"
    "署名や宛名のプレースホルダは使わず、本文のみを300字以内で出力してください。"
)


def build_reply(category: str, original_text: str) -> str:
    """カテゴリと元メッセージから返信本文を生成する。

    Args:
        category: 分類済みカテゴリ。
        original_text: 元の受信メッセージ。

    Returns:
        str: 自動生成された返信本文。クレーム時は内部通知が末尾に付く。

    Raises:
        ValueError: categoryが未知、または original_text が空のとき。
    """
    if category not in CATEGORIES:
        raise ValueError(f"未知のカテゴリ: {category}")
    if not original_text or not original_text.strip():
        raise ValueError("元メッセージが空です")

    policy = TEMPLATE_POLICIES[category]
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(policy=policy)
    prompt = f"# 受信メッセージ\n{original_text}\n\n# 返信本文を作成してください。"
    reply = call_claude(prompt, system=system_prompt)

    if category == "complaint":
        reply = f"{reply}\n\n{ESCALATION_NOTE}"
    return reply
