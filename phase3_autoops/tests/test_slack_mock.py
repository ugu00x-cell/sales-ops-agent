"""slack_mock.pyのテスト（classify/build_replyはモック）。"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from phase3_autoops import slack_mock


def test_receive_and_respond_returns_dict(capsys: pytest.CaptureFixture) -> None:
    """分類結果と返信を含むdictを返す（正常系1）。"""
    with patch.object(
        slack_mock, "classify", return_value={"category": "quote_request", "confidence": "high"}
    ), patch.object(slack_mock, "build_reply", return_value="返信文"):
        result = slack_mock.receive_and_respond("見積お願いします")
    assert result["category"] == "quote_request"
    assert result["reply"] == "返信文"
    captured = capsys.readouterr()
    assert "見積お願いします" in captured.out
    assert "quote_request" in captured.out


def test_receive_and_respond_empty() -> None:
    """空メッセージはValueError（異常系1）。"""
    with pytest.raises(ValueError):
        slack_mock.receive_and_respond("   ")


def test_batch_process_handles_multiple() -> None:
    """複数メッセージを順次処理する（正常系2）。"""
    with patch.object(
        slack_mock, "classify", return_value={"category": "other", "confidence": "low"}
    ), patch.object(slack_mock, "build_reply", return_value="OK"):
        results = slack_mock.batch_process(["msg1", "msg2", "msg3"])
    assert len(results) == 3
    assert all(r["category"] == "other" for r in results)


def test_batch_process_continues_on_error() -> None:
    """1件失敗しても次のメッセージを処理する（異常系2）。"""
    def fake_classify(text: str):
        if "bad" in text:
            raise RuntimeError("API error")
        return {"category": "other", "confidence": "low"}

    with patch.object(slack_mock, "classify", side_effect=fake_classify), patch.object(
        slack_mock, "build_reply", return_value="OK"
    ):
        results = slack_mock.batch_process(["good msg", "bad msg", "good msg2"])

    assert len(results) == 3
    assert results[0]["category"] == "other"
    assert results[1]["category"] == "error"
    assert results[2]["category"] == "other"


def test_batch_process_empty_list() -> None:
    """空リストは空結果（境界値）。"""
    assert slack_mock.batch_process([]) == []
