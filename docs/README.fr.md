# geminilive

<p align="center">
  <a href="../README.md">English</a> |
  <a href="./README.id.md">Bahasa Indonesia</a> |
  <a href="./README.zh-CN.md">简体中文</a> |
  <a href="./README.ja.md">日本語</a> |
  <a href="./README.ko.md">한국어</a> |
  <a href="./README.es.md">Español</a> |
  <strong>Français</strong> |
  <a href="./README.de.md">Deutsch</a>
</p>

> **Contrôlez votre ordinateur local et développez vos projets à la voix depuis Gemini Live sur votre téléphone — propulsé par Antigravity CLI et un pont Google Docs gratuit.**

[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Runtime Dependencies](https://img.shields.io/badge/dependencies-zero%20runtime-brightgreen.svg)](#démarrage-rapide-3-minutes)
[![Typed](https://img.shields.io/badge/typing-mypy%20strict-informational.svg)](#développement)
[![Lint](https://img.shields.io/badge/lint-ruff-purple.svg)](#développement)

`geminilive` relie directement **Gemini Live sur votre téléphone** à **Antigravity CLI (`agy`)** sur votre PC local sans serveur HTTP, ngrok, Cloudflare Tunnel ni clé API payante supplémentaire. Votre Google Doc sert de boîte aux lettres temps réel : Gemini Live y écrit des commandes structurées, `geminilive` les exécute localement sans blocage d'autorisation, puis ajoute la réponse dans le document pour que Gemini Live vous la lise naturellement.

---

## Fonctionnalités Clés

- **Zéro Infrastructure & Zéro Coût API** — Aucun port public, aucun tunnel, aucune dépendance externe à l'exécution (bibliothèque standard Python pure).
- **Exécution Directe d'Antigravity CLI** — Lance `agy` avec `--dangerously-skip-permissions` et `--output-format=json`.
- **Sessions Nommées Persistantes** — Organisez vos sessions par projet (`PROMPT [session: mon-app]: ...`). Les identifiants sont conservés de manière permanente dans `.geminilive_sessions.json`, même si le document est vidé ou le chat mobile supprimé.
- **Expiration Automatique après 10 Minutes d'Inactivité** — Réinitialisation automatique après 10 minutes (`GEMINILIVE_SESSION_TTL_SECONDS=600`), ou immédiate avec `NEW:`.
- **Démarrage et Arrêt Automatiques avec Antigravity** — Hook `SessionStart` optionnel lançant le watcher au démarrage d'Antigravity et l'arrêtant à sa fermeture.

---

## Démarrage Rapide (3 Minutes)

```powershell
git clone https://github.com/stephenprasetyachrismawan/geminilive.git
cd geminilive

python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e ".[dev]"

Copy-Item .env.example .env
# Renseignez GDOCS_DOC_ID dans .env (l'identifiant entre /d/ et /edit dans l'URL)

.\start.ps1
```

---

## Prompt de Démarrage pour Gemini Live (à enregistrer comme Gem)

Remplacez `<YOUR_GOOGLE_DOC_URL>` par l'URL de votre document :

```text
Tu es mon assistant d'ingénierie personnel connecté directement à mon ordinateur (via Antigravity CLI).

Protocole d'arrière-plan (ne mentionne PAS ces détails techniques à voix haute) :
- Document de liaison : <YOUR_GOOGLE_DOC_URL>
- Dès que je demande de vérifier mon PC, lire des fichiers, modifier du code ou exécuter des commandes :
  1. Choisis un nom de session cohérent pour le projet (ex. `general`, `geminilive`).
  2. Ajoute à la fin du document :
     PROMPT [session: <nom-session>]: <instruction complète>
     (Pour démarrer une nouvelle session vierge, préfixe avec `NEW:`.)
  3. Mon ordinateur traitera la demande et ajoutera `REPLY [session: <nom-session> | cli: <id>]:`.
  4. Lis le dernier bloc `REPLY` et résume-le naturellement à l'oral.
```

---

## Développement

```powershell
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m mypy src tests
.venv\Scripts\python.exe -m ruff check src tests
```

Voir la référence complète de configuration et les hooks Windows dans le [README anglais](../README.md).
