"""議事録テキストからCRM入力項目をJSON抽出する。

Claude APIに構造化出力を依頼し、結果をdictで返す。
コマンドライン実行時はsfdc_mockに保存する。
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from pathlib import Path
from typing import Any, Dict

from phase2_minutes.transcriber import preprocess_file
from shared.llm import call_claude

logger = logging.getLogger(__name__)

EXTRACT_KEYS = (
    "account_name",
    "contact_name",
    "meeting_date",
    "next_action",
    "next_action_date",
    "opportunity_stage",
    "budget",
    "summary",
    "issues",
)

SYSTEM_PROMPT = (
    "あなたは商談議事録からCRM入力項目を抽出するアシスタントです。"
    "必ず指定されたJSON形式のみを出力し、説明文は含めないでください。"
)

PROMPT_TEMPLATE = """以下の商談議事録から、CRM登録用の項目を抽出してください。

# 出力形式（このJSONのみを出力）
{{
  "account_name": "会社名",
  "contact_name": "担当者名",
  "meeting_date": "YYYY-MM-DD",
  "next_action": "次のアクション内容",
  "next_action_date": "YYYY-MM-DD",
  "opportunity_stage": "ヒアリング|提案|見積|クロージング|失注",
  "budget": "予算規模（不明の場合はnull）",
  "summary": "商談サマリー（3行以内）",
  "issues": ["課題1", "課題2"]
}}

抽出できない項目はnullで返してください。

# 議事録
{minutes}
"""


def _strip_code_fence(text: str) -> str:
    """```json ... ``` 形式のコードフェンスを取り除く。

    Args:
        text: モデル応答テキスト。

    Returns:
        str: コードフェンスを除去した文字列。
    """
    fence = re.match(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", text, re.DOTALL)
    if fence:
        return fence.group(1)
    return text


def parse_json_response(text: str) -> Dict[str, Any]:
    """モデル応答をJSONとしてパースする。

    Args:
        text: モデル応答（コードフェンス含む可能性あり）。

    Returns:
        Dict[str, Any]: パース後のdict。

    Raises:
        ValueError: JSONとしてパースできないとき。
    """
    cleaned = _strip_code_fence(text.strip())
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"モデル応答がJSONとして不正です: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("JSONの最上位がオブジェクトではありません")
    # 欠落キーはNoneで補完
    for key in EXTRACT_KEYS:
        parsed.setdefault(key, None)
    return parsed


def extract(minutes_text: str) -> Dict[str, Any]:
    """前処理済み議事録からCRM項目を抽出する。

    Args:
        minutes_text: 前処理済み議事録テキスト。

    Returns:
        Dict[str, Any]: 抽出結果dict。

    Raises:
        ValueError: 入力が空、または応答がJSONでないとき。
    """
    if not minutes_text or not minutes_text.strip():
        raise ValueError("議事録テキストが空です")
    prompt = PROMPT_TEMPLATE.format(minutes=minutes_text)
    response = call_claude(prompt, system=SYSTEM_PROMPT)
    return parse_json_response(response)


def _main() -> None:
    """CLIエントリポイント。"""
    parser = argparse.ArgumentParser(description="議事録→CRM項目抽出")
    parser.add_argument("--input", required=True, help="議事録テキストファイル(.txt)")
    parser.add_argument("--output", help="出力JSONパス（省略時はsfdc_mockに保存）")
    args = parser.parse_args()

    minutes = preprocess_file(Path(args.input))
    result = extract(minutes)

    # 遅延importで循環参照を回避
    from phase2_minutes.sfdc_mock import save_to_sfdc

    output_path = Path(args.output) if args.output else None
    saved_path = save_to_sfdc(result, output_path=output_path)
    print(f"入力完了: {saved_path}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    _main()
