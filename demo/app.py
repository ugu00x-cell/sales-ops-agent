"""Streamlit統合デモアプリ。

3つのPhaseをタブで切り替えて試せる。
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

# プロジェクトルートをimport pathに追加（Streamlit直起動用）
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from phase1_rag.chatbot import answer  # noqa: E402
from phase2_minutes.extractor import extract  # noqa: E402
from phase2_minutes.transcriber import preprocess  # noqa: E402
from phase3_autoops.classifier import classify  # noqa: E402
from phase3_autoops.responder import build_reply  # noqa: E402

logger = logging.getLogger(__name__)

st.set_page_config(page_title="Sales Ops Agent Demo", layout="wide")
st.title("営業事務AIエージェント デモ")
st.caption("Phase 1〜3の機能を1つのUIで試せます。")

tab1, tab2, tab3 = st.tabs(["社内QAチャット", "議事録処理", "自動返信"])


# --- タブ1：社内QAチャット ---------------------------------------------------

with tab1:
    st.header("社内規定・商品知識への質問")
    st.write("ChromaDBから関連資料を検索し、Claude APIで回答します。")
    question = st.text_input("質問を入力してください", key="rag_q")
    if st.button("質問する", key="rag_btn") and question:
        with st.spinner("検索・回答生成中..."):
            try:
                reply, sources = answer(question)
                st.success("回答")
                st.write(reply)
                st.caption(f"参照ドキュメント: {', '.join(sources) if sources else '(なし)'}")
            except Exception as exc:
                st.error(f"エラー: {exc}")


# --- タブ2：議事録処理 -------------------------------------------------------

with tab2:
    st.header("議事録→CRM項目抽出")
    st.write("Zoom文字起こしテキストを貼り付けてください。前処理→Claude APIでJSON抽出します。")
    minutes_text = st.text_area("議事録テキスト", height=300, key="minutes_text")
    if st.button("抽出する", key="extract_btn") and minutes_text:
        with st.spinner("前処理・抽出中..."):
            try:
                cleaned = preprocess(minutes_text)
                with st.expander("前処理結果（話者・タイムスタンプ除去後）"):
                    st.text(cleaned)
                result = extract(cleaned)
                st.success("抽出結果（JSON）")
                st.json(result)
                st.download_button(
                    "JSONダウンロード",
                    data=json.dumps(result, ensure_ascii=False, indent=2),
                    file_name="extracted.json",
                    mime="application/json",
                )
            except Exception as exc:
                st.error(f"エラー: {exc}")


# --- タブ3：自動返信 ---------------------------------------------------------

with tab3:
    st.header("受信メッセージの分類＋自動返信")
    st.write("メール・Slackメッセージ本文を入力してください。")
    incoming = st.text_area("受信メッセージ", height=200, key="incoming_text")
    if st.button("分類＋返信生成", key="reply_btn") and incoming:
        with st.spinner("分類・返信生成中..."):
            try:
                classification = classify(incoming)
                col1, col2 = st.columns(2)
                col1.metric("カテゴリ", classification["category"])
                col2.metric("確信度", classification["confidence"])
                reply = build_reply(classification["category"], incoming)
                st.success("自動生成された返信")
                st.write(reply)
            except Exception as exc:
                st.error(f"エラー: {exc}")

st.divider()
st.caption("※ HubSpot / GSuite / Slack / Zoom / Salesforce はモック実装です。本番接続は各APIキー取得後に差し替えてください。")
