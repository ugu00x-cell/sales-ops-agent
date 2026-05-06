"""Claude API共通クライアント。

全Phaseから利用するシンプルなラッパー。
API呼び出しは単発で完結するため、コネクション管理は不要。
"""

import logging
import os
from typing import Optional

from anthropic import Anthropic
from dotenv import load_dotenv

from shared.config import DEFAULT_MODEL, MAX_TOKENS

# ログ設定（プロジェクト共通フォーマット）
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("app.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def _build_client() -> Anthropic:
    """APIキーを.envから読み込んでAnthropicクライアントを生成する。

    Returns:
        Anthropic: 認証済みクライアント。

    Raises:
        RuntimeError: APIキーが未設定のとき。
    """
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEYが設定されていません。.envを確認してください。"
        )
    return Anthropic(api_key=api_key)


def call_claude(
    prompt: str,
    system: Optional[str] = None,
    model: str = DEFAULT_MODEL,
    max_tokens: int = MAX_TOKENS,
) -> str:
    """Claude APIを呼び出してテキストを取得する。

    Args:
        prompt: ユーザープロンプト。
        system: システムプロンプト（任意）。
        model: 使用モデルID。
        max_tokens: 最大トークン数。

    Returns:
        str: モデルの応答テキスト。

    Raises:
        RuntimeError: API呼び出しに失敗したとき。
    """
    client = _build_client()
    try:
        kwargs = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system
        response = client.messages.create(**kwargs)
        # contentブロックからtextのみ結合（tool_useは想定しない）
        text_parts = [b.text for b in response.content if hasattr(b, "text")]
        return "".join(text_parts).strip()
    except Exception as exc:
        logger.error("Claude API呼び出し失敗: %s", exc)
        raise RuntimeError(f"Claude API error: {exc}") from exc
