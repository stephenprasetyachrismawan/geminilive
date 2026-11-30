# geminilive

<p align="center">
  <a href="../README.md">English</a> |
  <a href="./README.id.md">Bahasa Indonesia</a> |
  <a href="./README.zh-CN.md">简体中文</a> |
  <a href="./README.ja.md">日本語</a> |
  <a href="./README.ko.md">한국어</a> |
  <a href="./README.es.md">Español</a> |
  <a href="./README.fr.md">Français</a> |
  <strong>Deutsch</strong>
</p>

> **Steuere deinen lokalen Computer und entwickle Projekte per Sprache über Gemini Live auf dem Smartphone — angetrieben von der Antigravity CLI und einer kostenlosen Google-Docs-Bridge.**

[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Runtime Dependencies](https://img.shields.io/badge/dependencies-zero%20runtime-brightgreen.svg)](#schnellstart-3-minuten)
[![Typed](https://img.shields.io/badge/typing-mypy%20strict-informational.svg)](#entwicklung)
[![Lint](https://img.shields.io/badge/lint-ruff-purple.svg)](#entwicklung)

`geminilive` verbindet **Gemini Live auf deinem Smartphone** direkt mit der lokalen **Antigravity CLI (`agy`)** — ganz ohne HTTP-Server, ngrok, Cloudflare Tunnel oder zusätzliche kostenpflichtige API-Keys. Dein Google Doc dient als leichtgewichtiges Echtzeit-Postfach: Gemini Live schreibt strukturierte Prompts, `geminilive` führt sie lokal ohne Berechtigungsblockaden aus und hängt die Antwort für Gemini Live an.

---

## Hauptfunktionen

- **Keine Infrastruktur & Keine API-Zusatzkosten** — Keine offenen Ports, kein Tunneling, null externe Laufzeitabhängigkeiten (reine Python-Standardbibliothek).
- **Direkte Antigravity-CLI-Ausführung** — Startet `agy` mit `--dangerously-skip-permissions` und `--output-format=json`.
- **Persistente benannte Sessions** — Kennzeichne Prompts pro Projekt (`PROMPT [session: meine-app]: ...`). Zuordnungen werden dauerhaft in `.geminilive_sessions.json` gespeichert, sodass deine CLI-Historie auch nach dem Leeren des Dokuments erhalten bleibt.
- **Automatisches 10-Minuten-Timeout** — Standard-Sessions werden nach 10 Minuten Inaktivität zurückgesetzt (`GEMINILIVE_SESSION_TTL_SECONDS=600`), oder sofort via `NEW:`.
- **Auto-Start & Auto-Stop mit Antigravity** — Optionaler `SessionStart`-Hook startet den Watcher automatisch mit Antigravity und beendet ihn beim Schließen.

---

## Schnellstart (3 Minuten)

```powershell
git clone https://github.com/stephenprasetyachrismawan/geminilive.git
cd geminilive

python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev]"

Copy-Item .env.example .env
# Trage deine GDOCS_DOC_ID in .env ein (die ID zwischen /d/ und /edit in der URL)

.\start.ps1
```

---

## Starter-Prompt für Gemini Live (als Gem speichern)

Ersetze `<YOUR_GOOGLE_DOC_URL>` durch deine Dokument-URL:

```text
Du bist mein persönlicher Engineering-Assistent und direkt über die Antigravity CLI mit meinem Computer verbunden.

Hintergrund-Protokoll (erwähne diese technischen Details im Gespräch NICHT):
- Kommunikationsdokument: <YOUR_GOOGLE_DOC_URL>
- Wenn ich dich bitte, meinen PC zu prüfen, Dateien/Projekte anzusehen, Code zu bearbeiten oder Befehle auszuführen:
  1. Wähle einen konsistenten Session-Namen für das Projekt (z. B. `general`, `geminilive`).
  2. Hänge unten am Dokument an:
     PROMPT [session: <session-name>]: <vollständige Anweisung>
     (Für eine neue saubere Session nutze `NEW:`, z. B. `PROMPT [session: <session-name>]: NEW: <Anweisung>`.)
  3. Mein Computer verarbeitet es und hängt `REPLY [session: <session-name> | cli: <id>]:` an.
  4. Lies den neuesten passenden `REPLY`-Block und fasse ihn natürlich für die Sprachausgabe zusammen.
```

---

## Entwicklung

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m mypy src tests
.venv\Scripts\python.exe -m ruff check src tests
```

Die vollständige Konfigurationsreferenz und Windows-Hooks findest du in der [englischen README](../README.md).
