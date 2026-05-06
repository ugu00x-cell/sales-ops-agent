"""transcriber.pyのテスト。"""

from __future__ import annotations

from pathlib import Path

import pytest

from phase2_minutes import transcriber


def test_preprocess_removes_timestamp_and_speaker() -> None:
    """タイムスタンプと話者ラベルを除去する（正常系1）。"""
    text = "[00:01:05] 山田：本日はありがとうございます。"
    result = transcriber.preprocess(text)
    assert result == "本日はありがとうございます。"


def test_preprocess_handles_multiple_lines() -> None:
    """複数行＋空行除去（正常系2）。"""
    text = "[00:00:01] 田中：はじめまして。\n\n[00:01:00] 山田: よろしくです。"
    result = transcriber.preprocess(text)
    assert result == "はじめまして。\nよろしくです。"


def test_preprocess_empty_string() -> None:
    """空文字列は空文字を返す（境界値）。"""
    assert transcriber.preprocess("") == ""


def test_preprocess_no_metadata() -> None:
    """ラベル無しテキストはそのまま（異常系1：想定外フォーマット）。"""
    text = "コロンも話者もない普通の文章です。"
    result = transcriber.preprocess(text)
    assert result == "コロンも話者もない普通の文章です。"


def test_preprocess_file_missing(tmp_path: Path) -> None:
    """存在しないファイルはFileNotFoundError（異常系2）。"""
    with pytest.raises(FileNotFoundError):
        transcriber.preprocess_file(tmp_path / "missing.txt")


def test_preprocess_file_reads(tmp_path: Path) -> None:
    """ファイル読み込みと前処理が動く（統合）。"""
    p = tmp_path / "m.txt"
    p.write_text("[00:00:10] A：hi\n[00:00:20] B：bye", encoding="utf-8")
    result = transcriber.preprocess_file(p)
    assert result == "hi\nbye"
