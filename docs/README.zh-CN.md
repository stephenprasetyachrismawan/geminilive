# geminilive

<p align="center">
  <a href="../README.md">English</a> |
  <a href="./README.id.md">Bahasa Indonesia</a> |
  <strong>简体中文</strong> |
  <a href="./README.ja.md">日本語</a> |
  <a href="./README.ko.md">한국어</a> |
  <a href="./README.es.md">Español</a> |
  <a href="./README.fr.md">Français</a> |
  <a href="./README.de.md">Deutsch</a>
</p>

> **通过手机上的 Gemini Live 语音控制本地电脑并开发项目 —— 基于 Antigravity CLI 与零成本 Google Docs 桥接。**

[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Runtime Dependencies](https://img.shields.io/badge/dependencies-zero%20runtime-brightgreen.svg)](#快速开始3-分钟)
[![Typed](https://img.shields.io/badge/typing-mypy%20strict-informational.svg)](#开发与测试)
[![Lint](https://img.shields.io/badge/lint-ruff-purple.svg)](#开发与测试)

`geminilive` 将手机上的 **Gemini Live** 直接连接到本地电脑的 **Antigravity CLI (`agy`)**，无需 HTTP 服务器、ngrok、Cloudflare Tunnel 或额外的付费 API 密钥。你的 Google Doc 作为轻量级实时信箱：Gemini Live 写入结构化指令，`geminilive` 在本地以跳过权限确认模式执行并将结果写回文档，由 Gemini Live 自然朗读给你听。

---

## 核心特性

- **零基础设施、零额外 API 费用** — 无需开放公网端口，无需内网穿透，纯 Python 标准库实现（零运行时外部依赖）。
- **直接调用 Antigravity CLI** — 进程内直接执行 `agy`（启用 `--dangerously-skip-permissions` 与 `--output-format=json`）。
- **持久化命名会话** — 按项目标记会话（`PROMPT [session: my-app]: ...`）。会话映射永久保存在本地 `.geminilive_sessions.json` 中，即使清空 Google Doc 或删除手机端聊天记录，也不会丢失 Antigravity CLI 的历史对话上下文。
- **10 分钟无活动自动重置** — 默认会话在空闲 10 分钟后自动开启新会话（`GEMINILIVE_SESSION_TTL_SECONDS=600`），也可通过 `NEW:` 立即新建。
- **随 Antigravity 自动启停** — 可选 `SessionStart` Hook 在打开 Antigravity 时自动启动单个后台监听器，并在关闭 Antigravity 时自动退出。

---

## 架构图

```mermaid
flowchart LR
    Phone["📱 Gemini Live (手机)"] -->|"1. 追加 PROMPT [session: ...]"| Doc["📄 Google Doc (信箱)"]
    Doc -->|"2. 每 2 秒通过 gdocs 轮询"| Bridge["⚡ geminilive Bridge (电脑)"]
    Bridge -->|"3. --dangerously-skip-permissions 执行"| CLI["🤖 Antigravity CLI (agy)"]
    Bridge <-->|"持久化会话注册表"| Store[("💾 .geminilive_sessions.json")]
    CLI -->|"4. JSON 输出"| Bridge
    Bridge -->|"5. 追加 REPLY [session | cli]"| Doc
    Doc -->|"6. 语音朗读 REPLY"| Phone
```

---

## 环境要求

- **Python 3.14+**
- 已安装 **Antigravity** 且 `agy` CLI 在 `PATH` 中可用
- 已在 Antigravity 中安装并登录 **Google Docs 插件 (`gdocs`)**
- 一个手机端（Gemini Live）与电脑端均可访问的私有 **Google Doc**

---

## 快速开始（3 分钟）

```powershell
git clone https://github.com/stephenprasetyachrismawan/geminilive.git
cd geminilive

python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev]"

Copy-Item .env.example .env
# 编辑 .env，填写你的 GDOCS_DOC_ID（文档 URL 中 /d/ 与 /edit 之间的字符串）

.\start.ps1
```

---

## 手机端 Gemini Live 起始提示词（可保存为 Gem）

将 `<YOUR_GOOGLE_DOC_URL>` 替换为你的 Google Doc 链接：

```text
你是我的个人工程助手，通过 Antigravity CLI 直接连接到我的本地电脑。

后台通信协议（对话时不要复述这些底层细节）：
- 通信文档：<YOUR_GOOGLE_DOC_URL>
- 每当我让你查看电脑、检查项目/文件、编写或修改代码、运行命令或继续之前的工作时：
  1. 按主题/项目选择一个一致的会话名（例如 `general`、`geminilive` 或应用名称）。
  2. 在文档最末尾按以下格式追加一行：
     PROMPT [session: <会话名>]: <给电脑的完整指令>
     （如果我要求重新开启全新会话，在冒号后加上 `NEW:`，例如 `PROMPT [session: <会话名>]: NEW: <指令>`。）
  3. 电脑处理完成后会在文档末尾追加：
     REPLY [session: <会话名> | cli: <对话ID>]:
     <执行结果>
     ---
  4. 读取最新的匹配 `REPLY` 区块并用自然口语向我汇报。

沟通风格：
- 像坐在我电脑前的真实助手一样自然简洁地交流。
- 不要说“我正在编辑 Google Docs”或“我添加了 PROMPT 行”，直接说“好的，我帮你看下电脑……”即可。
- 适合语音播报，除非我要求，不要直接朗读大段原始代码或冗长路径。
```

---

## 协议与配置

| 标记 | 说明 |
| --- | --- |
| `PROMPT: <内容>` | 在当前默认会话执行（同样支持 `QUERY:`、`CMD:`、`TANYA:`）。 |
| `PROMPT [session: my-app]: <内容>` | 在持久化命名会话 `my-app` 中执行并续接对应的 `cli_conversation_id`。 |
| `PROMPT [session: my-app]: NEW: <内容>` | 重置 `my-app` 并开启全新的 Antigravity CLI 会话。 |
| `REPLY [session: ... \| cli: ...]:` | 由 `geminilive` 自动追加的执行结果与会话标识。 |

随 Antigravity 自动启停（Windows）：在 `~/.gemini/config/hooks.json` 添加 `SessionStart` Hook 指向 `scripts/ensure_watcher.ps1`（参见 [英文主文档](../README.md#auto-start--auto-stop-with-antigravity-windows)）。

---

## 开发与测试

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m mypy src tests
.venv\Scripts\python.exe -m ruff check src tests
```
