# Leuce & Mintha Discord Bot

A modular Discord character chatbot for Leuce and Mintha from Aether Gazer. It keeps their separate speaker modes while adopting the reliability patterns used in the Hades Discord Bot: ordered provider failover, bounded per-user/per-channel memory, operational status, and automated tests.

## Commands

    lm!duo <message>      Leuce and Mintha together
    lm!leuce <message>    Leuce-focused reply
    lm!mintha <message>   Mintha-focused reply
    lm!chat <message>     Duo alias
    lm!ask <message>      Duo alias
    lm!reset              Clear your memory in this channel
    lm!memory             Show memory counts
    lm!ping               Discord latency
    lm!status             Provider and runtime status
    lm!help               Command list

The bot also responds to a real Discord mention, a direct message, and a reply to one of its messages. A mention without a question receives a short greeting. Message Content Intent must be enabled in the Discord Developer Portal.

## AI provider order

1. GEMINI_MODEL — defaults to gemini-3.5-flash-lite.
2. GEMINI_FALLBACK_MODELS — defaults to gemini-3.1-flash-lite.
3. Groq — final fallback when GROQ_API_KEY is configured; defaults to llama-3.3-70b-versatile.

A missing Groq key does not prevent startup. It means the bot can use the Gemini model chain but has no third provider if Gemini is unavailable. Set GROQ_API_KEY in Render to enable the final fallback. The dashboard and lm!status show the last successful model and fallback counters.

## Conversation and reliability

- Memory is separated by Discord user and channel.
- Conversation sessions serialize turns so simultaneous messages do not reorder a chat's history.
- Failed AI calls are not committed to memory.
- History is bounded, expires after MEMORY_TTL_SECONDS, and is pruned periodically.
- Requests are concurrency-limited, queued with a timeout, and protected by a per-user cooldown.
- Bot mentions are disabled in replies to avoid accidental ping storms.
- The local lore snapshot is source-linked and deliberately limited. It does not claim to provide live banners, current game data, or unverified character details.

## Runtime dashboard

The Render service exposes:
- / — runtime dashboard
- /api/status — JSON status and provider metrics
- /health — process/liveness health check
- /ready — Discord readiness (503 until the gateway is ready)

The dashboard displays Discord readiness, connected server count, uptime, last successful AI model, request totals, failures, active conversations, and Gemini/Groq fallback counts. It does not display message contents, user IDs, or API keys.

## Local setup

Use Python 3.12.10 or another compatible Python 3.12 release.

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

Copy .env.example to .env, then set DISCORD_TOKEN and GEMINI_API_KEY. GROQ_API_KEY is optional but recommended for a final fallback. Never commit real credentials.

Start the bot with:

    python main.py

## Render deployment

The repository includes render.yaml for a free Render web service. Configure the required DISCORD_TOKEN and GEMINI_API_KEY secrets in Render. Add GROQ_API_KEY to enable Groq failover. The service uses /health for its health check and deploys after GitHub checks pass.

Build command: pip install -r requirements.txt
Start command: python main.py

## Tests

    python -m pip install -r requirements.txt pytest
    python -m compileall -q .
    python -m pytest -q tests/unit

GitHub Actions runs compilation and unit tests on pushes and pull requests targeting main.

## Project structure

    main.py
    leuce_mintha_bot/
    ├── ai/providers/       Gemini, Groq, and ordered provider router
    ├── knowledge/          Source-tracked duo lore snapshot
    ├── static/             Runtime dashboard assets
    ├── bot.py              Discord lifecycle, events, and commands
    ├── chat.py             Queueing and turn orchestration
    ├── config.py           Validated runtime settings
    ├── gemini_client.py    Prompt construction and provider entry point
    ├── memory.py           Bounded asynchronous conversation memory
    ├── persona.py          Duo and individual speaker instructions
    ├── utils.py            Cooldowns, mention handling, message splitting
    └── web.py              Dashboard, health, and status endpoints

    tests/unit/             Provider, memory, lore, persona, and utility tests
