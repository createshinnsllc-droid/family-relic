# Family Relic v0.1

> You talk. Family Relic preserves it forever.

AI-powered legacy story generator. Voice or text in — polished, emotionally resonant story out.
Runs entirely on your local machine. Free at the core. No cloud. No accounts.

## Quick Start

```bash
cd ~/Desktop/family-relic

# From text
python3 family_relic.py --text "My grandmother used to wake up at 4am every Sunday to bake her sourdough. She said the secret was in the waiting." --name "Grandma Rose — The Sourdough Secret"

# From audio
python3 family_relic.py --audio recording.m4a --name "Dad — The Lesson About Money"

# List your vault
python3 family_relic.py --list
```

## Requirements
- Qwen running on port 1238 (already running on your stack)
- Whisper for audio: `pip install openai-whisper` (optional — text works without it)

## Vault
All pieces saved to `./vault/` as dated markdown files.

## Roadmap
- v0.1: CLI (this)
- v0.2: Web UI (Flask)
- v0.3: Shareable links + PDF export
- v1.0: Hosted premium tier ($9/mo)
