# Sales Ops Agent

AI agentを活用した営業事務効率化システム。HubSpot・GSuite・Slack・Zoomを使う営業チームの事務作業をClaude APIで自動化する3 Phase構成のPoC。

## 概要

| Phase | 機能 | 主要ファイル |
|-------|------|-------------|
| Phase 1 | 社内規定・商品知識のRAGチャットbot | `phase1_rag/` |
| Phase 2 | Zoom議事録 → Salesforce自動入力 | `phase2_minutes/` |
| Phase 3 | 営業外事務（メール/Slack）の自動分類＋返信 | `phase3_autoops/` |

すべてClaude API（`claude-opus-4-7`）を共通クライアント (`shared/llm.py`) 経由で呼び出し、外部SaaS連携はモック実装。

## 前提ツールとの接続方針

| ツール | 用途 | 本リポジトリでの扱い |
|--------|------|----------------------|
| HubSpot | 顧客・案件管理 | モック（Phase 2のJSON出力で代替） |
| GSuite | カレンダー・メール | モック（将来Gmail API連携を想定） |
| Slack | 受信メッセージ・通知 | `phase3_autoops/slack_mock.py` でコンソール出力 |
| Zoom | 議事録テキスト | `phase2_minutes/data/*.txt` をローカル投入 |
| Salesforce | CRM入力先 | `phase2_minutes/sfdc_mock.py` でJSONファイル保存 |

本番運用時は各SaaSのAPIキー取得後にモジュールを差し替える前提。詳細は[本番環境への移行ガイド](#本番環境への移行ガイド)を参照。

## ディレクトリ構成

```
sales-ops-agent/
├── phase1_rag/
│   ├── ingest.py          # ChromaDB取り込み
│   ├── chatbot.py         # CLI対話
│   ├── data/sample_docs/  # 合成サンプル5本（就業規則・製品カタログ等）
│   └── tests/
├── phase2_minutes/
│   ├── transcriber.py     # 話者・タイムスタンプ除去
│   ├── extractor.py       # CRM項目JSON抽出
│   ├── sfdc_mock.py       # Salesforceモック
│   ├── data/              # サンプル議事録3件
│   └── tests/
├── phase3_autoops/
│   ├── classifier.py      # 5カテゴリ分類
│   ├── responder.py       # 自動返信生成
│   ├── slack_mock.py      # Slackモック
│   └── tests/
├── shared/
│   ├── llm.py             # Claude API共通クライアント
│   └── config.py          # 定数一元管理
├── demo/
│   └── app.py             # Streamlit統合UI
├── .env.example
├── .gitignore
├── conftest.py            # pytest設定
└── requirements.txt
```

## セットアップ手順

### 1. 仮想環境（任意・推奨）

```bash
py -m venv .venv
.venv\Scripts\activate    # Windows
# source .venv/bin/activate  # macOS/Linux
```

### 2. 依存関係インストール

```bash
pip install -r requirements.txt
```

### 3. 環境変数

```bash
cp .env.example .env
# .env を編集して ANTHROPIC_API_KEY をセット
```

## 実行方法

### Phase 1（RAGチャットbot）

**重要**: 必ず最初に `ingest.py` を実行してChromaDBを構築してください。`chatbot.py` は構築済みDBを参照します。

```bash
# 1. ドキュメント取り込み（初回のみ／資料更新時）
py -m phase1_rag.ingest

# 2. CLI対話
py -m phase1_rag.chatbot
```

### Phase 2（議事録 → Salesforce抽出）

```bash
py -m phase2_minutes.extractor --input phase2_minutes/data/meeting_closing.txt
```

抽出結果は標準出力に表示され、`phase2_minutes/data/output/sfdc_<timestamp>_<会社名>.json` に保存されます。

サンプル議事録は3パターン用意：
- `meeting_proposal.txt` — 製品提案フェーズ
- `meeting_followup.txt` — フォローアップフェーズ
- `meeting_closing.txt` — クロージング寸前

### Phase 3（自動返信）

Pythonから直接利用：
```python
from phase3_autoops.slack_mock import receive_and_respond
receive_and_respond("お見積をお願いします。30名分でいくらになりますか？")
```

### Streamlitデモの起動

```bash
streamlit run demo/app.py
```

ブラウザが開き、3タブ（社内QAチャット／議事録処理／自動返信）を切り替えて試せます。

### テスト実行

```bash
py -m pytest -v
```

全Phaseの正常系2・異常系2・境界値1を含む50件のテストが実行されます。Claude API・ChromaDBはすべてモック化されているため、APIキー無しでも実行可能です。

## 本番環境への移行ガイド

### Salesforce連携

`phase2_minutes/sfdc_mock.py` の `save_to_sfdc()` を `simple-salesforce` 等で実装に差し替え：

```python
from simple_salesforce import Salesforce
sf = Salesforce(username=..., password=..., security_token=...)
sf.Opportunity.create({...})
```

### Slack連携

`phase3_autoops/slack_mock.py` の `receive_and_respond()` を Slack Bolt で書き換え：

```python
from slack_bolt import App
app = App(token=os.environ["SLACK_BOT_TOKEN"])

@app.event("message")
def handle_message(event, say):
    result = process(event["text"])
    say(result["reply"])
```

### HubSpot / GSuite / Zoom

- HubSpot: `hubspot-api-client` で Contact/Deal API
- GSuite: `google-api-python-client` で Gmail / Calendar API
- Zoom: Zoom Recording API でtranscript.vttを取得 → `transcriber.preprocess()` に投入

いずれも `.env` にAPIキー追加 → `shared/config.py` に定数追加 → 各モックモジュールを実APIクライアントに置換、という同じ流れで対応できる。

## 今後の展望

- **n8n / Zapier 連携**: 各Phaseのスクリプトを Webhook化し、n8nのワークフローから呼ぶ。Zoom録画完了→自動文字起こし→Phase 2抽出→Salesforce登録、を完全自動化。
- **Phase 1 文書同期**: Notion/Google Driveの変更を検知して `ingest.py` を自動再実行（cron／GitHub Actions）。
- **Phase 3 学習機能**: 担当者が修正した返信を学習データとして蓄積し、`SmartReply` 風のパーソナライズへ拡張。
- **モニタリング**: 各PhaseのClaude API利用トークン数をログに記録し、月次コストを可視化。

## 注意事項

- APIキーは `.env` 経由でのみ読み込み（ハードコード禁止）
- 外部SaaS連携はすべてモック実装（実APIキー取得後に差し替え）
- Phase 1は `ingest.py` を先に実行しないと `chatbot.py` が動作しない
- 全テストは Claude API・ChromaDB をモック化してあり、実費は発生しない

## 次のステップ（TODO）

ポートフォリオ・副業案件への展開を見据えた今後のタスク：

- [ ] 実APIキーで Phase 1〜3 の動作確認（`ingest.py` → `chatbot.py` → extractor → slack_mock）
- [ ] Streamlit UI のスクリーンショット取得 → README へ画像追加
- [ ] Zenn記事化（製造業×Pythonの観点で「営業事務AI自動化」の解説）
- [ ] LinkedIn / クラウドワークスのプロフィールに実装例として追記
- [ ] 副業案件の提案資料に直近の実装例として本リポジトリURLを掲載
- [ ] n8nワークフローとの統合PoC（Zoom録画完了→自動文字起こし→Phase 2抽出→Salesforce登録の完全自動化）
- [ ] Phase 1の文書同期自動化（Notion / Google Drive変更検知 → ingest再実行）
- [ ] Claude API 月次トークン利用量ロギング（コスト可視化ダッシュボード）

## ライセンス

未指定（個人ポートフォリオ用途）。商用利用・引用の際はリポジトリオーナーまでお問い合わせください。
