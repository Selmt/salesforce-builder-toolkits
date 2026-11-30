#!/usr/bin/env python3
"""Generate narration with the ElevenLabs text-to-speech API (v3 models).

Needs ELEVENLABS_API_KEY in the environment. Never commit the key.
Usage: python3 scripts/tts.py --input script.md --output narration.mp3 --voice-id <id> --model eleven_v3
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128"
V3_MODELS = ("eleven_v3", "eleven_v3_conversational")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate an MP3 with ElevenLabs.")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="Narration text.")
    src.add_argument("--input", type=Path, help="UTF-8 narration file.")
    p.add_argument("--output", type=Path, required=True, help="Destination MP3.")
    p.add_argument("--voice-id", required=True, help="ElevenLabs voice id (audition at least two).")
    p.add_argument("--model", choices=V3_MODELS, default="eleven_v3")
    p.add_argument("--language", default="en")
    p.add_argument("--stability", type=float, default=0.5)
    p.add_argument("--similarity-boost", type=float, default=0.75)
    p.add_argument("--style", type=float, default=0.0)
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--seed", type=int)
    p.add_argument("--timeout", type=float, default=300)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("Set ELEVENLABS_API_KEY in your environment.")
    text = args.text if args.text is not None else args.input.read_text(encoding="utf-8")
    text = text.strip()
    if not text:
        raise SystemExit("Narration text cannot be empty.")
    body = {
        "text": text,
        "model_id": args.model,
        "language_code": args.language,
        "voice_settings": {
            "stability": args.stability,
            "similarity_boost": args.similarity_boost,
            "style": args.style,
            "speed": args.speed,
        },
    }
    if args.seed is not None:
        body["seed"] = args.seed
    req = urllib.request.Request(
        API.format(voice_id=args.voice_id),
        data=json.dumps(body).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=args.timeout) as resp:
            audio = resp.read()
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"ElevenLabs returned {exc.code}: {exc.read().decode(errors='replace')[:300]}")
    if not audio:
        raise SystemExit("The service returned no audio.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(audio)
    print(f"Wrote {len(audio):,} bytes to {args.output}")


if __name__ == "__main__":
    main()
