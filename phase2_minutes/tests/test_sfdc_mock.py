"""sfdc_mock.pyのテスト。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from phase2_minutes import sfdc_mock


def test_save_to_sfdc_with_explicit_path(tmp_path: Path) -> None:
    """指定パスに保存できる（正常系1）。"""
    record = {"account_name": "X社", "summary": "OK"}
    out = tmp_path / "rec.json"
    saved = sfdc_mock.save_to_sfdc(record, output_path=out)
    assert saved == out
    assert json.loads(out.read_text(encoding="utf-8"))["account_name"] == "X社"


def test_save_to_sfdc_creates_parent_dirs(tmp_path: Path) -> None:
    """親ディレクトリが無くても作成される（正常系2）。"""
    out = tmp_path / "nested" / "deep" / "rec.json"
    sfdc_mock.save_to_sfdc({"account_name": "Y社"}, output_path=out)
    assert out.exists()


def test_save_to_sfdc_invalid_record() -> None:
    """非dictはValueError（異常系1）。"""
    with pytest.raises(ValueError):
        sfdc_mock.save_to_sfdc("not a dict")  # type: ignore[arg-type]


def test_save_to_sfdc_unicode_preserved(tmp_path: Path) -> None:
    """日本語が ensure_ascii=False で保存される（境界値）。"""
    out = tmp_path / "u.json"
    sfdc_mock.save_to_sfdc({"summary": "日本語要約"}, output_path=out)
    raw = out.read_text(encoding="utf-8")
    assert "日本語要約" in raw


def test_save_to_sfdc_default_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """output_path省略時はPHASE2_OUTPUT_DIRに保存される（異常系2：未指定動作確認）。"""
    monkeypatch.setattr(sfdc_mock, "PHASE2_OUTPUT_DIR", tmp_path)
    saved = sfdc_mock.save_to_sfdc({"account_name": "Z社"})
    assert saved.parent == tmp_path
    assert saved.name.startswith("sfdc_")
    assert saved.name.endswith("_Z社.json")
