# geminilive

<p align="center">
  <a href="../README.md">English</a> |
  <a href="./README.id.md">Bahasa Indonesia</a> |
  <a href="./README.zh-CN.md">简体中文</a> |
  <strong>日本語</strong> |
  <a href="./README.ko.md">한국어</a> |
  <a href="./README.es.md">Español</a> |
  <a href="./README.fr.md">Français</a> |
  <a href="./README.de.md">Deutsch</a>
</p>

> **スマホの Gemini Live から音声でローカル PC を操作・開発 — Antigravity CLI と無料 Google Docs ブリッジで実現。**

[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Runtime Dependencies](https://img.shields.io/badge/dependencies-zero%20runtime-brightgreen.svg)](#クイックスタート3-分)
[![Typed](https://img.shields.io/badge/typing-mypy%20strict-informational.svg)](#開発チェック)
[![Lint](https://img.shields.io/badge/lint-ruff-purple.svg)](#開発チェック)

`geminilive` は、HTTP サーバー・ngrok・Cloudflare Tunnel・有料 API キーを一切使わずに、スマホの **Gemini Live** とローカル PC の **Antigravity CLI (`agy`)** を直接つなぎます。Google ドキュメントを軽量なリアルタイム・メールボックスとして使い、Gemini Live が書き込んだ指示をローカルで実行して結果をドキュメントに追記し、Gemini Live に自然な音声で読み上げさせます。

---

## 主な機能

- **インフラ不要・追加 API 費用ゼロ** — 公開ポートもトンネルも不要。Python 標準ライブラリのみで動作（ランタイム外部依存ゼロ）。
- **Antigravity CLI を直接実行** — `--dangerously-skip-permissions` と `--output-format=json` でスムーズにインプロセス実行。
- **永続的な名前付きセッション** — プロジェクトごとに `PROMPT [session: my-app]: ...` でセッション管理。`.geminilive_sessions.json` に永続保存されるため、ドキュメントを空にしたりスマホのチャットを削除しても CLI の履歴は失われません。
- **10 分間の無操作タイムアウト** — デフォルトセッションは 10 分間の無操作で自動リセット（`GEMINILIVE_SESSION_TTL_SECONDS=600`）。`NEW:` で即時リセットも可能。
- **Antigravity 連動の自動起動・自動終了** — `SessionStart` フックで Antigravity 起動時に自動起動し、Antigravity 終了時に自動停止。

---

## クイックスタート（3 分）

```powershell
git clone https://github.com/stephenprasetyachrismawan/geminilive.git
cd geminilive

python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev]"

Copy-Item .env.example .env
# .env の GDOCS_DOC_ID に Google ドキュメントの ID（URL の /d/ と /edit の間）を設定

.\start.ps1
```

---

## スマホの Gemini Live 用スタータープロンプト（Gem 保存推奨）

`<YOUR_GOOGLE_DOC_URL>` をご自身のドキュメント URL に置き換えて使用してください：

```text
あなたは Antigravity CLI 経由で私の PC に直接接続された専属エンジニアリング・アシスタントです。

バックグラウンド連携プロトコル（会話中に仕組みを説明しないでください）：
- 通信用ドキュメント：<YOUR_GOOGLE_DOC_URL>
- PC の確認、ファイル閲覧、コード編集、コマンド実行、前回の作業の再開を頼まれたら：
  1. プロジェクトや話題ごとに一貫したセッション名（例：`general`、`geminilive`）を決める。
  2. ドキュメント末尾に次の形式で追記する：
     PROMPT [session: <セッション名>]: <PC への指示>
     （新しいセッションを始める場合は `NEW:` を付ける：`PROMPT [session: <セッション名>]: NEW: <指示>`）
  3. PC が処理後、末尾に `REPLY [session: <セッション名> | cli: <ID>]:` ブロックを追記する。
  4. 最新の該当 `REPLY` を読み取り、自然な話し言葉で要約して伝える。

話し方：
- 「Google ドキュメントを編集しています」とは言わず、「PC を確認しますね」のように自然に答えてください。
- 音声で聞きやすいように簡潔にまとめ、求められない限り長い生コードは読み上げないでください。
```

---

## 開発チェック

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m mypy src tests
.venv\Scripts\python.exe -m ruff check src tests
```

詳細な設定リファレンスや Windows 自動起動フックは [English README](../README.md) をご覧ください。
