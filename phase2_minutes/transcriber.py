"""議事録テキストの前処理モジュール。

Zoomの文字起こし出力から、話者ラベルとタイムスタンプを除去する。
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

# [HH:MM:SS] または (HH:MM:SS) 形式
_TIMESTAMP_RE = re.compile(r"[\[\(]\s*\d{1,2}:\d{2}(?::\d{2})?\s*[\]\)]")
# 行頭付近の話者ラベル（「氏名：」「氏名:」「氏名: 」全角・半角コロン）
_SPEAKER_RE = re.compile(r"^\s*[^\s:：]{1,20}[：:]\s*")


def _clean_line(line: str) -> str:
    """1行からタイムスタンプ・話者ラベルを除去する。

    Args:
        line: 元の1行。

    Returns:
        str: クリーニング後の文字列（先頭・末尾の空白除去）。
    """
    no_ts = _TIMESTAMP_RE.sub("", line)
    no_speaker = _SPEAKER_RE.sub("", no_ts.lstrip())
    return no_speaker.strip()


def preprocess(text: str) -> str:
    """議事録テキスト全体を前処理する。

    Args:
        text: 元の議事録テキスト。

    Returns:
        str: 話者・タイムスタンプ除去済みテキスト（空行は除去）。
    """
    if not text:
        return ""
    cleaned = [_clean_line(line) for line in text.splitlines()]
    return "\n".join(line for line in cleaned if line)


def preprocess_file(path: Path) -> str:
    """ファイルから読み込んで前処理する。

    Args:
        path: 議事録ファイル(.txt)。

    Returns:
        str: 前処理済みテキスト。

    Raises:
        FileNotFoundError: ファイルが存在しないとき。
    """
    if not path.exists():
        raise FileNotFoundError(f"議事録ファイルが見つかりません: {path}")
    text = path.read_text(encoding="utf-8")
    result = preprocess(text)
    logger.info("前処理完了: %s (%d文字)", path.name, len(result))
    return result
