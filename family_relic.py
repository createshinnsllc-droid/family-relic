#!/usr/bin/env python3
"""
Family Relic v0.1 — Legacy Story Generator
Usage:
  python3 family_relic.py --audio grandma.m4a --name "Grandma Rose Story"
  python3 family_relic.py --text "My father always said..." --name "Dad Wisdom"
  python3 family_relic.py --list
"""
import os, sys, json, argparse, time, hashlib, subprocess
import requests
from dotenv import load_dotenv

load_dotenv("/Users/tydroelite/.hermes/.env")

VAULT_DIR   = os.path.join(os.path.dirname(__file__), "vault")
QWEN_URL    = "http://127.0.0.1:1238/v1/chat/completions"
WHISPER_CMD = ["python3", "-m", "whisper"]

def strip_thinking(text):
    """Extract clean output from Qwen3 responses, removing reasoning chain."""
    # If </think> exists, take everything AFTER it (the clean final answer)
    if "</think>" in text:
        after = text.split("</think>", 1)[1].strip()
        if len(after) > 50:   # sanity check — there's real content
            return after
    # Fallback: strip any <think>...</think> blocks inline
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    return text.strip()


os.makedirs(VAULT_DIR, exist_ok=True)


def transcribe_audio(audio_path):
    """Transcribe audio using Whisper CLI (local, free)."""
    print("[1/3] Transcribing audio with Whisper...")
    try:
        result = subprocess.run(
            ["whisper", audio_path, "--model", "base", "--output_format", "txt",
             "--output_dir", "/tmp/family_relic_whisper"],
            capture_output=True, text=True, timeout=300
        )
        if result.returncode != 0:
            print("  Whisper error:", result.stderr[:200])
            return None
        # Read the output txt file
        base = os.path.splitext(os.path.basename(audio_path))[0]
        txt_path = f"/tmp/family_relic_whisper/{base}.txt"
        if os.path.exists(txt_path):
            return open(txt_path).read().strip()
        return None
    except FileNotFoundError:
        print("  Whisper not installed. Install: pip install openai-whisper")
        print("  Falling back: paste transcript manually with --text")
        return None
    except Exception as e:
        print("  Transcription error:", e)
        return None


def enhance_story(raw_text, name):
    """Use Qwen 27B to transform raw text into a polished legacy piece."""
    print("[2/3] Enhancing story with Qwen 27B...")

    prompt = f"""You are a master storyteller and oral historian preserving a family legacy.

RAW MEMORY / TRANSCRIPT:
{raw_text}

PIECE NAME: {name}

TASK: Transform this raw text into a polished, emotionally resonant legacy piece that will be
treasured for generations. Preserve every specific detail, name, and event from the original.
Do not invent details. Enhance the voice, rhythm, and emotional texture.

Write in first person if the original is first person. Keep it authentic — not overly formal.
Aim for 300-600 words. Make the reader feel like they are sitting across from the storyteller.

OUTPUT FORMAT:
# {name}

[The story here]

---
*Preserved [DATE] — Family Relic*
"""
    for _attempt in range(3):
        try:
            resp = requests.post(QWEN_URL, json={
                "model": "local",
                "messages": [
                    {"role": "system", "content": "You are a master storyteller preserving family legacies. Every word matters. Preserve all specific details exactly as given."},
                    {"role": "user", "content": "/no_think\n\n" + prompt}
                ],
                "temperature": 0.7,
                "max_tokens": 1024
            }, timeout=600)
            resp.raise_for_status()
            raw = resp.json()["choices"][0]["message"]["content"]
            return strip_thinking(raw)
        except Exception as e:
            print(f"  Qwen attempt {_attempt+1}/3 failed: {e}")
            if _attempt < 2:
                print("  Retrying in 20s (GPU may be busy with factory)...")
                time.sleep(20)
    return None


def save_piece(name, enhanced_text, raw_text):
    """Save the enhanced legacy piece to the vault."""
    slug = name.lower().replace(" ", "-").replace("/", "-")[:60]
    slug = "".join(c for c in slug if c.isalnum() or c == "-")
    date = time.strftime("%Y%m%d")
    uid  = hashlib.md5((name + date).encode()).hexdigest()[:6]
    filename = f"{date}-{slug}-{uid}.md"
    filepath = os.path.join(VAULT_DIR, filename)

    # Add metadata header
    full_content = f"""---
name: {name}
date: {time.strftime("%Y-%m-%d")}
uid: {uid}
status: preserved
---

{enhanced_text}

---
## Raw Source
<details>
<summary>Original transcript / text</summary>

{raw_text}

</details>
"""
    with open(filepath, "w") as f:
        f.write(full_content)

    # Update vault index
    index_path = os.path.join(VAULT_DIR, "index.json")
    index = json.load(open(index_path)) if os.path.exists(index_path) else {"pieces": []}
    index["pieces"].append({
        "name": name, "file": filename, "date": time.strftime("%Y-%m-%d"),
        "uid": uid, "words": len(enhanced_text.split())
    })
    with open(index_path, "w") as f:
        json.dump(index, f, indent=2)

    return filepath


def list_vault():
    """List all preserved pieces in the vault."""
    index_path = os.path.join(VAULT_DIR, "index.json")
    if not os.path.exists(index_path):
        print("Vault is empty. Start with: python3 family_relic.py --text 'Your story' --name 'Story Name'")
        return
    index = json.load(open(index_path))
    pieces = index.get("pieces", [])
    if not pieces:
        print("No pieces yet.")
        return
    print(f"\n== FAMILY RELIC VAULT ({len(pieces)} pieces) ==")
    for p in sorted(pieces, key=lambda x: x["date"], reverse=True):
        print(f"  {p['date']}  {p['name']}  ({p.get('words',0)} words)  [{p['uid']}]")
    print()


def main():
    parser = argparse.ArgumentParser(description="Family Relic — Preserve family stories forever.")
    parser.add_argument("--audio", help="Path to audio file (.m4a, .mp3, .wav)")
    parser.add_argument("--text",  help="Raw text or memory to preserve")
    parser.add_argument("--name",  help="Name for this piece (e.g. 'Grandma Rose Chicken Story')")
    parser.add_argument("--list",  action="store_true", help="List all preserved pieces")
    args = parser.parse_args()

    if args.list:
        list_vault()
        return

    if not args.name:
        print("ERROR: --name is required")
        sys.exit(1)

    raw_text = None

    if args.audio:
        raw_text = transcribe_audio(args.audio)
        if not raw_text:
            print("Transcription failed. Use --text to provide the content manually.")
            sys.exit(1)
    elif args.text:
        raw_text = args.text
    else:
        print("Provide --audio or --text")
        sys.exit(1)

    print(f"  Source text: {len(raw_text.split())} words")

    enhanced = enhance_story(raw_text, args.name)
    if not enhanced:
        print("Enhancement failed. Check that Qwen is running on port 1238.")
        sys.exit(1)

    filepath = save_piece(args.name, enhanced, raw_text)
    print(f"[3/3] Preserved to vault: {filepath}")
    print(f"  Words: {len(enhanced.split())}")
    print()
    print("== PREVIEW ==")
    print(enhanced[:500] + ("..." if len(enhanced) > 500 else ""))
    print()
    print(f"Full piece: {filepath}")


if __name__ == "__main__":
    main()
