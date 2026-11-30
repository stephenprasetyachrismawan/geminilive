# geminilive

<p align="center">
  <a href="../README.md">English</a> |
  <strong>Bahasa Indonesia</strong> |
  <a href="./README.zh-CN.md">简体中文</a> |
  <a href="./README.ja.md">日本語</a> |
  <a href="./README.ko.md">한국어</a> |
  <a href="./README.es.md">Español</a> |
  <a href="./README.fr.md">Français</a> |
  <a href="./README.de.md">Deutsch</a>
</p>

> **Kontrol komputer lokal dan bangun proyek lewat suara dari Gemini Live di HP — ditenagai Antigravity CLI dan jembatan Google Docs gratis.**

[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Runtime Dependencies](https://img.shields.io/badge/dependencies-zero%20runtime-brightgreen.svg)](#mulai-cepat-3-menit)
[![Typed](https://img.shields.io/badge/typing-mypy%20strict-informational.svg)](#pengembangan)
[![Lint](https://img.shields.io/badge/lint-ruff-purple.svg)](#pengembangan)

`geminilive` menghubungkan **Gemini Live di HP Anda** langsung ke **Antigravity CLI (`agy`)** di komputer lokal tanpa perlu server HTTP, ngrok, Cloudflare Tunnel, atau API key berbayar tambahan. Dokumen Google Docs Anda berfungsi sebagai *mailbox* real-time yang ringan: Gemini Live menuliskan perintah terstruktur, `geminilive` mengeksekusinya secara lokal dengan *permission bypass* aktif, lalu menuliskan jawabannya kembali agar dibacakan secara alami oleh Gemini Live.

---

## Fitur Utama

- **Tanpa Infrastruktur & Tanpa Biaya API Tambahan** — Tidak perlu membuka port publik, tanpa tunnel, dan nol dependency runtime eksternal (murni Python standard library).
- **Eksekusi Langsung Antigravity CLI** — Menjalankan `agy` secara langsung (*in-process*) dengan `--dangerously-skip-permissions` dan `--output-format=json`.
- **Sesi Bernama & Permanen** — Tandai prompt per proyek (`PROMPT [session: aplikasi-saya]: ...`). Mapping sesi disimpan permanen di PC (`.geminilive_sessions.json`), sehingga mengosongkan Google Docs atau menghapus chat di HP tidak akan menghilangkan riwayat percakapan Antigravity CLI Anda.
- **Reset Otomatis 10 Menit Tidak Aktif** — Sesi default otomatis reset dan memulai chat baru setelah 10 menit tidak aktif (`GEMINILIVE_SESSION_TTL_SECONDS=600`), atau langsung dengan `NEW:`.
- **Otomatis Hidup & Mati Bersama Antigravity** — Hook `SessionStart` opsional menyalakan 1 watcher tersembunyi saat Antigravity dibuka dan otomatis berhenti saat Antigravity ditutup.

---

## Arsitektur

```mermaid
flowchart LR
    Phone["📱 Gemini Live (HP)"] -->|"1. Menulis PROMPT [session: ...]"| Doc["📄 Google Doc (Mailbox)"]
    Doc -->|"2. Polling tiap 2 detik via gdocs"| Bridge["⚡ geminilive Bridge (PC)"]
    Bridge -->|"3. Eksekusi --dangerously-skip-permissions"| CLI["🤖 Antigravity CLI (agy)"]
    Bridge <-->|"Registri Sesi Permanen"| Store[("💾 .geminilive_sessions.json")]
    CLI -->|"4. Output JSON"| Bridge
    Bridge -->|"5. Menulis REPLY [session | cli]"| Doc
    Doc -->|"6. Membacakan REPLY"| Phone
```

---

## Prasyarat

- **Python 3.14+**
- **Antigravity** terpasang dengan CLI `agy` tersedia di `PATH`
- **Plugin Google Docs (`gdocs`)** terpasang dan sudah login di Antigravity
- Satu **Google Doc** pribadi yang dapat diakses dari HP (Gemini Live) dan komputer Anda

---

## Mulai Cepat (3 Menit)

### 1. Clone & Siapkan Virtual Environment

```powershell
git clone https://github.com/stephenprasetyachrismawan/geminilive.git
cd geminilive

python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

### 2. Konfigurasi `.env`

Salin `.env.example` menjadi `.env` dan isi ID Google Doc Anda (bagian antara `/d/` dan `/edit` pada URL dokumen):

```powershell
Copy-Item .env.example .env
```

Isi `.env`:

```dotenv
GDOCS_DOC_ID=<ID_GOOGLE_DOC_ANDA>
GDOCS_POLL_SECONDS=2
GEMINILIVE_SESSION_TTL_SECONDS=600
GEMINILIVE_AGY_BIN=agy
GEMINILIVE_CLI_TIMEOUT_SECONDS=120
GEMINILIVE_DISABLE_SLASH_COMMANDS=true
```

### 3. Jalankan Watcher

```powershell
.\start.ps1
```

Atau jalankan langsung:

```powershell
.venv\Scripts\python.exe -m geminilive.main
```

---

## Cara Pakai dengan Gemini Live di HP

Untuk pengalaman terbaik, simpan prompt berikut sebagai **Gem** (atau tempel di awal percakapan Gemini / Gemini Live) dan ganti `<URL_GOOGLE_DOC_ANDA>` dengan link dokumen Anda:

```text
Kamu adalah asisten pribadi dan partner engineering saya yang terhubung langsung ke komputer kerja saya (melalui Antigravity CLI).

Protokol jembatan latar belakang (JANGAN diceritakan berulang saat berbicara):
- Saluran komunikasi: <URL_GOOGLE_DOC_ANDA>
- Setiap kali saya meminta mengecek komputer, melihat proyek/file, menulis atau mengedit kode, menjalankan perintah, atau melanjutkan pekerjaan sebelumnya:
  1. Tentukan nama sesi yang konsisten sesuai topik/proyek (misal: `general`, `geminilive`, atau nama aplikasi).
  2. Tambahkan di bagian paling bawah dokumen dengan format persis:
     PROMPT [session: <nama-sesi>]: <instruksi lengkap untuk komputer saya>
     (Untuk memulai sesi baru yang bersih pada topik tersebut, awali dengan `NEW:`, misal: `PROMPT [session: <nama-sesi>]: NEW: <instruksi>`.)
  3. Komputer saya akan memprosesnya dan menulis balasan:
     REPLY [session: <nama-sesi> | cli: <id>]:
     <hasil>
     ---
  4. Baca blok `REPLY` terbaru yang sesuai dan sampaikan hasilnya secara alami.

Gaya komunikasi:
- Berbicaralah alami dan ringkas seperti asisten pribadi di depan komputer saya.
- Jangan bilang "saya sedang mengedit Google Docs" atau "saya menambahkan baris PROMPT". Cukup katakan "Oke, saya cek di komputer dulu ya..." atau "Siap, sedang saya jalankan."
- Rangkum hasil untuk percakapan suara; hindari membacakan kode panjang atau path mentah kecuali diminta.
- Semua file proyek dan history sesi tersimpan permanen di PC meskipun isi dokumen dikosongkan.
```

---

## Referensi Protokol

| Penanda di Google Doc | Perilaku |
| --- | --- |
| `PROMPT: <teks>` | Menjalankan `<teks>` pada sesi default aktif (juga menerima `QUERY:`, `CMD:`, `TANYA:`). |
| `PROMPT [session: app-saya]: <teks>` | Menjalankan `<teks>` pada sesi bernama permanen `app-saya`, otomatis melanjutkan `cli_conversation_id` tersimpan meskipun PC restart atau dokumen dikosongkan. |
| `PROMPT [session: app-saya]: NEW: <teks>` | Mereset `app-saya` dan memulai percakapan Antigravity CLI baru (juga menerima `BARU:`). |
| `REPLY [session: ... \| cli: ...]:` | Ditambahkan otomatis oleh `geminilive` beserta output CLI dan identitas sesi. |

---

## Otomatis Hidup & Mati Bersama Antigravity (Windows)

Tambahkan konfigurasi `SessionStart` hook di `~/.gemini/config/hooks.json`:

```json
{
  "geminilive-gdocs-watcher": {
    "SessionStart": [
      {
        "type": "command",
        "command": "powershell -NoProfile -ExecutionPolicy Bypass -File \"C:\\path\\to\\geminilive\\scripts\\ensure_watcher.ps1\"",
        "timeout": 10
      }
    ]
  }
}
```

- Anti-dobel (mengecek `.geminilive_watcher.pid`).
- Berjalan tersembunyi dengan `--watch-process Antigravity.exe` sehingga otomatis berhenti saat Antigravity ditutup.

---

## Referensi Konfigurasi

| Variabel | Wajib | Default | Deskripsi |
| --- | --- | --- | --- |
| `GDOCS_DOC_ID` | Ya | — | ID dokumen Google Docs (di antara `/d/` dan `/edit`) |
| `GDOCS_POLL_SECONDS` | Tidak | `2.0` | Interval polling dalam detik |
| `GEMINILIVE_SESSION_TTL_SECONDS` | Tidak | `600` | Batas waktu idle (detik) sebelum sesi default direset |
| `GEMINILIVE_AGY_BIN` | Tidak | `agy` | Nama atau path penuh binary Antigravity CLI |
| `GEMINILIVE_CLI_WORKDIR` | Tidak | *(folder aktif)* | Direktori kerja opsional untuk proses `agy` |
| `GEMINILIVE_CLI_TIMEOUT_SECONDS` | Tidak | `120` | Batas waktu eksekusi (detik) per perintah CLI |
| `GEMINILIVE_DISABLE_SLASH_COMMANDS` | Tidak | `true` | Meneruskan `--disable-slash-commands` ke `agy` |

---

## Keamanan & Privasi

- **Pastikan Google Doc Anda bersifat privat** (hanya dapat diakses akun Google Anda sendiri).
- File lokal sensitif (`.env`, `.geminilive_sessions.json`, `.geminilive_watcher.pid`, `.geminilive_watcher.log`) sudah dikecualikan di `.gitignore`.
- `agy` dan `gdocs` dijalankan tanpa shell untuk mencegah *shell injection*.

---

## Pengembangan

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m mypy src tests
.venv\Scripts\python.exe -m ruff check src tests
```
