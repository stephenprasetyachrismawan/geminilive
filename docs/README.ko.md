# geminilive

<p align="center">
  <a href="../README.md">English</a> |
  <a href="./README.id.md">Bahasa Indonesia</a> |
  <a href="./README.zh-CN.md">简体中文</a> |
  <a href="./README.ja.md">日本語</a> |
  <strong>한국어</strong> |
  <a href="./README.es.md">Español</a> |
  <a href="./README.fr.md">Français</a> |
  <a href="./README.de.md">Deutsch</a>
</p>

> **휴대폰의 Gemini Live 음성으로 로컬 PC를 제어하고 프로젝트를 개발하세요 — Antigravity CLI와 무료 Google Docs 브리지 기반.**

[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Runtime Dependencies](https://img.shields.io/badge/dependencies-zero%20runtime-brightgreen.svg)](#빠른-시작-3분)
[![Typed](https://img.shields.io/badge/typing-mypy%20strict-informational.svg)](#개발-및-테스트)
[![Lint](https://img.shields.io/badge/lint-ruff-purple.svg)](#개발-및-테스트)

`geminilive`는 HTTP 서버, ngrok, Cloudflare Tunnel 또는 별도의 유료 API 키 없이 휴대폰의 **Gemini Live**를 로컬 PC의 **Antigravity CLI (`agy`)**에 직접 연결합니다. Google 문서가 실시간 메일박스 역할을 하며, Gemini Live가 작성한 명령을 PC에서 실행하고 결과를 문서에 기록해 Gemini Live가 자연스럽게 읽어줍니다.

---

## 주요 기능

- **인프라 및 추가 API 비용 제로** — 포트 개방, 터널링, 외부 런타임 패키지 의존성 없음 (순수 Python 표준 라이브러리).
- **Antigravity CLI 직접 실행** — `--dangerously-skip-permissions` 및 `--output-format=json`으로 중단 없이 즉시 실행.
- **영구적인 이름 지정 세션** — 프로젝트별로 `PROMPT [session: my-app]: ...` 형식으로 세션을 구분하며 `.geminilive_sessions.json`에 영구 저장됩니다. 문서를 비우거나 모바일 채팅을 삭제해도 CLI 대화 기록이 유지됩니다.
- **10분 비활성 자동 초기화** — 기본 세션은 10분간 활동이 없으면 자동 초기화되며(`GEMINILIVE_SESSION_TTL_SECONDS=600`), `NEW:`로 즉시 새 세션을 시작할 수 있습니다.
- **Antigravity 연동 자동 시작/종료** — `SessionStart` 훅을 통해 Antigravity 실행 시 자동 시작되고 종료 시 자동 중단됩니다.

---

## 빠른 시작 (3분)

```powershell
git clone https://github.com/stephenprasetyachrismawan/geminilive.git
cd geminilive

python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev]"

Copy-Item .env.example .env
# .env 파일의 GDOCS_DOC_ID에 Google 문서 ID(/d/와 /edit 사이의 문자열)를 입력하세요

.\start.ps1
```

---

## 모바일 Gemini Live용 시작 프롬프트 (Gem 저장 권장)

`<YOUR_GOOGLE_DOC_URL>`을 본인 문서 주소로 변경해 사용하세요:

```text
당신은 Antigravity CLI를 통해 제 PC에 직접 연결된 개인 엔지니어링 비서입니다.

백그라운드 연동 프로토콜(대화 중 기술적 과정을 언급하지 마세요):
- 통신 문서: <YOUR_GOOGLE_DOC_URL>
- 제가 PC 확인, 파일 조회, 코드 작성/수정, 명령 실행 또는 이전 작업 재개를 요청하면:
  1. 프로젝트나 주제에 맞는 일관된 세션 이름을 정합니다(예: `general`, `geminilive`).
  2. 문서 맨 아래에 다음 형식으로 추가합니다:
     PROMPT [session: <세션명>]: <PC에 전달할 전체 지시>
     (새 세션 시작 시 `NEW:` 추가: `PROMPT [session: <세션명>]: NEW: <지시>`)
  3. PC가 처리 후 맨 아래에 `REPLY [session: <세션명> | cli: <ID>]:` 블록을 기록합니다.
  4. 최신 `REPLY`를 읽고 자연스러운 구어체로 요약해 답해주세요.
```

---

## 개발 및 테스트

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m mypy src tests
.venv\Scripts\python.exe -m ruff check src tests
```

자세한 설정 및 Windows 자동 실행 훅은 [English README](../README.md)를 참고하세요.
