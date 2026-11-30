# geminilive

<p align="center">
  <a href="../README.md">English</a> |
  <a href="./README.id.md">Bahasa Indonesia</a> |
  <a href="./README.zh-CN.md">简体中文</a> |
  <a href="./README.ja.md">日本語</a> |
  <a href="./README.ko.md">한국어</a> |
  <strong>Español</strong> |
  <a href="./README.fr.md">Français</a> |
  <a href="./README.de.md">Deutsch</a>
</p>

> **Controla tu computadora local y desarrolla proyectos por voz desde Gemini Live en tu teléfono — impulsado por Antigravity CLI y un puente gratuito con Google Docs.**

[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Runtime Dependencies](https://img.shields.io/badge/dependencies-zero%20runtime-brightgreen.svg)](#inicio-rápido-3-minutos)
[![Typed](https://img.shields.io/badge/typing-mypy%20strict-informational.svg)](#desarrollo)
[![Lint](https://img.shields.io/badge/lint-ruff-purple.svg)](#desarrollo)

`geminilive` conecta **Gemini Live en tu teléfono** directamente con **Antigravity CLI (`agy`)** en tu PC local sin servidor HTTP, ngrok, Cloudflare Tunnel ni claves API de pago adicionales. Tu documento de Google Docs funciona como un buzón en tiempo real: Gemini Live escribe instrucciones estructuradas, `geminilive` las ejecuta localmente sin bloqueos de permisos y agrega la respuesta para que Gemini Live la lea en voz alta de forma natural.

---

## Características Principales

- **Cero Infraestructura y Cero Costos de API** — Sin puertos públicos, sin túneles y sin dependencias externas en tiempo de ejecución (solo biblioteca estándar de Python).
- **Ejecución Directa de Antigravity CLI** — Ejecuta `agy` directamente con `--dangerously-skip-permissions` y `--output-format=json`.
- **Sesiones Nombradas Persistentes** — Etiqueta prompts por proyecto (`PROMPT [session: mi-app]: ...`). El historial se guarda permanentemente en `.geminilive_sessions.json`, incluso si limpias el documento o borras el chat en tu teléfono.
- **Reinicio Automático tras 10 Minutos de Inactividad** — Las sesiones predeterminadas se reinician tras 10 minutos (`GEMINILIVE_SESSION_TTL_SECONDS=600`), o al instante usando `NEW:`.
- **Inicio y Cierre Automático con Antigravity** — Hook opcional `SessionStart` que inicia un único proceso oculto al abrir Antigravity y lo cierra al salir.

---

## Inicio Rápido (3 Minutos)

```powershell
git clone https://github.com/stephenprasetyachrismawan/geminilive.git
cd geminilive

python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev]"

Copy-Item .env.example .env
# Edita .env y coloca tu GDOCS_DOC_ID (el ID entre /d/ y /edit en la URL del documento)

.\start.ps1
```

---

## Prompt Inicial para Gemini Live (Guárdalo como Gem)

Reemplaza `<YOUR_GOOGLE_DOC_URL>` con el enlace de tu documento:

```text
Eres mi asistente personal de ingeniería conectado directamente a mi computadora (mediante Antigravity CLI).

Protocolo de puente en segundo plano (NO menciones estos pasos técnicos al hablar):
- Canal de comunicación: <YOUR_GOOGLE_DOC_URL>
- Cuando te pida revisar mi computadora, explorar archivos/proyectos, editar código o ejecutar comandos:
  1. Elige un nombre de sesión consistente para el tema/proyecto (ej. `general`, `geminilive`).
  2. Añade al final del documento:
     PROMPT [session: <nombre-sesion>]: <instrucción completa>
     (Para iniciar una sesión nueva limpia, usa `NEW:`, ej. `PROMPT [session: <nombre-sesion>]: NEW: <instrucción>`.)
  3. Mi computadora procesará la orden y añadirá `REPLY [session: <nombre-sesion> | cli: <id>]:`.
  4. Lee el último bloque `REPLY` y resúmelo de forma natural para voz.
```

---

## Desarrollo

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m mypy src tests
.venv\Scripts\python.exe -m ruff check src tests
```

Consulta la configuración completa y los hooks de Windows en el [README en inglés](../README.md).
