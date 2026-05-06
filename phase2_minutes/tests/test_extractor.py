"""extractor.pyのテスト（Claude APIはモック）。"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from phase2_minutes import extractor


VALID_JSON = """{
  "account_name": "ABC商事",
  "contact_name": "田中",
  "meeting_date": "2026-05-01",
  "next_action": "提案書送付",
  "next_action_date": "2026-05-08",
  "opportunity_stage": "提案",
  "budget": "150万円",
  "summary": "新CRM導入の提案。",
  "issues": ["属人化", "進捗可視化"]
}"""


def test_parse_json_response_plain() -> None:
    """素のJSON文字列をパースできる（正常系1）。"""
    result = extractor.parse_json_response(VALID_JSON)
    assert result["account_name"] == "ABC商事"
    assert result["issues"] == ["属人化", "進捗可視化"]


def test_parse_json_response_with_code_fence() -> None:
    """```json ... ``` で囲まれていてもパースできる（正常系2）。"""
    fenced = f"```json\n{VALID_JSON}\n```"
    result = extractor.parse_json_response(fenced)
    assert result["contact_name"] == "田中"


def test_parse_json_response_invalid() -> None:
    """JSONとして不正な文字列はValueError（異常系1）。"""
    with pytest.raises(ValueError):
        extractor.parse_json_response("これはJSONではない")


def test_parse_json_response_not_object() -> None:
    """配列など非オブジェクトはValueError（異常系2）。"""
    with pytest.raises(ValueError):
        extractor.parse_json_response("[1, 2, 3]")


def test_parse_json_response_fills_missing_keys() -> None:
    """欠落キーがNoneで補完される（境界値）。"""
    result = extractor.parse_json_response('{"account_name": "X社"}')
    assert result["account_name"] == "X社"
    assert result["budget"] is None
    assert result["issues"] is None


def test_extract_calls_llm_and_parses() -> None:
    """extract()がLLMを呼びJSONをパースする（統合・モック）。"""
    with patch.object(extractor, "call_claude", return_value=VALID_JSON) as mock_llm:
        result = extractor.extract("商談議事録テキスト")
    mock_llm.assert_called_once()
    assert result["opportunity_stage"] == "提案"


def test_extract_empty_input_raises() -> None:
    """空入力はValueError（異常系）。"""
    with pytest.raises(ValueError):
        extractor.extract("   ")
