"""Salesforce APIのモック実装。

実際のAPI呼び出しの代わりに、抽出結果をJSONファイルに保存する。
本番ではこのモジュールを Salesforce REST API 連携版に差し替える。
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from shared.config import PHASE2_OUTPUT_DIR

logger = logging.getLogger(__name__)


def save_to_sfdc(
    record: Dict[str, Any], output_path: Optional[Path] = None
) -> Path:
    """抽出結果をJSONファイルに保存する（Salesforce入力モック）。

    Args:
        record: 抽出済みCRM項目dict。
        output_path: 出力先パス。省略時は output ディレクトリに自動命名。

    Returns:
        Path: 保存先パス。

    Raises:
        ValueError: recordがdict型でないとき。
    """
    if not isinstance(record, dict):
        raise ValueError("recordはdictである必要があります")

    if output_path is None:
        PHASE2_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        account = (record.get("account_name") or "unknown").replace("/", "_")
        output_path = PHASE2_OUTPUT_DIR / f"sfdc_{timestamp}_{account}.json"
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    output_path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    logger.info("Salesforceモック入力完了: %s", output_path)
    print(f"[SFDC mock] 入力完了: {output_path}")
    return output_path
