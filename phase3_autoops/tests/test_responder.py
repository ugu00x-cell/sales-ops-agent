"""responder.pyのテスト（Claude APIはモック）。"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from phase3_autoops import responder


def test_build_reply_quote_request() -> None:
    """見積依頼への返信が生成される（正常系1）。"""
    with patch.object(responder, "call_claude", return_value="ご依頼ありがとうございます。1営業日以内にご連絡します。"):
        reply = responder.build_reply("quote_request", "御見積をお願いします")
    assert "1営業日" in reply
    assert "[内部通知]" not in reply  # クレーム以外には内部通知が付かない


def test_build_reply_complaint_appends_escalation() -> None:
    """クレーム返信にはエスカレーション通知が付く（正常系2）。"""
    with patch.object(responder, "call_claude", return_value="ご不便をおかけし申し訳ございません。"):
        reply = responder.build_reply("complaint", "サービスが使えない")
    assert "申し訳" in reply
    assert "[内部通知]" in reply


def test_build_reply_unknown_category() -> None:
    """未知カテゴリはValueError（異常系1）。"""
    with pytest.raises(ValueError):
        responder.build_reply("unknown", "本文")


def test_build_reply_empty_text() -> None:
    """元メッセージ空はValueError（異常系2）。"""
    with pytest.raises(ValueError):
        responder.build_reply("other", "")


def test_build_reply_other_category() -> None:
    """otherカテゴリでも返信が生成される（境界値）。"""
    with patch.object(responder, "call_claude", return_value="担当者よりご連絡します。"):
        reply = responder.build_reply("other", "ご質問があります")
    assert "担当者" in reply


def test_build_reply_passes_policy_in_system_prompt() -> None:
    """system promptにカテゴリ方針が含まれる（統合）。"""
    with patch.object(responder, "call_claude", return_value="返信本文") as mock_llm:
        responder.build_reply("delivery_inquiry", "納期は？")
    system_arg = mock_llm.call_args.kwargs.get("system") or mock_llm.call_args.args[1]
    assert "納期" in system_arg
