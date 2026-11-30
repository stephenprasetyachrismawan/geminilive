# geminilive

Direct Google Docs bridge connecting **Gemini Live on your phone** to the local **Antigravity CLI (`agy`)** — no HTTP server, no Cloudflare Tunnel, and zero extra runtime dependencies.

## How It Works

1. From your phone (or Gemini Live), append a line starting with `PROMPT:` (or `TANYA:`, `QUERY:`, `CMD:`) to your Google Doc.
2. `geminilive` polls the document every 2 seconds via `gdocs`, runs the prompt directly in Antigravity CLI (`--dangerously-skip-permissions`), and preserves the same CLI chat session until 10 minutes of inactivity (or `PROMPT: NEW: ...`).
3. The answer is automatically appended under `REPLY:` at the bottom of the Google Doc for Gemini Live to read aloud.

## Configuration

Copy `.env.example` to `.env` and set `GDOCS_DOC_ID`:

```powershell
Copy-Item .env.example .env
```

## Running

```powershell
.\start.ps1
```

Or directly:

```powershell
.venv\Scripts\python.exe -m geminilive.main
```

## Development Checks

```powershell
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m mypy src tests
.venv\Scripts\python.exe -m ruff check src tests
```
