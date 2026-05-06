"""classifier.pyのテスト（Claude APIはモック）。"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from phase3_autoops import classifier


def test_parse_response_valid() -> None:
    """正しいJSONをパース（正常系1）。"""
    result = classifier.parse_response('{"category": "quote_request", "confidence": "high"}')
    assert result == {"category": "quote_request", "confidence": "high"}


def test_parse_response_with_code_fence() -> None:
    """コードフェンス付きでもパース（正常系2）。"""
    text = '```json\n{"category": "complaint", "confidence": "medium"}\n```'
    result = classifier.parse_response(text)
    assert result["category"] == "complaint"


def test_parse_response_invalid_json() -> None:
    """不正JSONはValueError（異常系1）。"""
    with pytest.raises(ValueError):
        classifier.parse_response("not json")


def test_parse_response_unknown_category() -> None:
    """未知カテゴリはValueError（異常系2）。"""
    with pytest.raises(ValueError):
        classifier.parse_response('{"category": "spam", "confidence": "high"}')


def test_parse_response_unknown_confidence_falls_back() -> None:
    """未知のconfidenceはlowに丸まる（境界値）。"""
    result = classifier.parse_response('{"category": "other", "confidence": "ultra"}')
    assert result["confidence"] == "low"


def test_classify_calls_llm() -> None:
    """classify()がLLMを呼ぶ（統合・モック）。"""
    fake = '{"category": "delivery_inquiry", "confidence": "high"}'
    with patch.object(classifier, "call_claude", return_value=fake) as mock_llm:
        result = classifier.classify("納期はいつですか")
    mock_llm.assert_called_once()
    assert result["category"] == "delivery_inquiry"


def test_classify_empty_input() -> None:
    """空入力はValueError（異常系）。"""
    with pytest.raises(ValueError):
        classifier.classify("")
