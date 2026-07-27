#!/usr/bin/env python3
"""
make_song.py — OPTIONAL add-on. Generate a custom song (music + lyrics) with kie.ai's
Suno API, then hand the file back to the montage.

This is the ONLY part that needs an API key, and it uses YOUR OWN key — never a shared one.
The key is read from the environment or a local .env file. It is NEVER stored in this repo.

Set it up once (see INSTALL.md):
    1. Make a free account at https://kie.ai  (or use Suno directly)
    2. Copy your API key
    3. Put it in a file called `.env` next to this skill:  KIE_API_KEY=your_key_here

Usage:
    python3 make_song.py --desc "upbeat acoustic song about a family beach trip" --out song.mp3
    python3 make_song.py --lyrics-file lyrics.txt --style "warm folk" --title "Kauai 2026" --out song.mp3
    python3 make_song.py --desc "..." --instrumental --out bed.mp3

NOTE FOR CLAUDE: kie.ai occasionally revises its Suno endpoint/field names. If a call fails
with an unexpected response shape, fetch the current kie.ai Suno API docs and adjust the
payload/poll fields — the raw server response is printed on failure to make that easy.
"""

import argparse
import json
import os
import sys
import time

try:
    import requests
except ImportError:
    print("[make_song] Missing dependency. Run: pip3 install requests", file=sys.stderr)
    sys.exit(1)

GENERATE_URL = os.environ.get("KIE_SUNO_GENERATE_URL", "https://api.kie.ai/api/v1/generate")
POLL_URL = os.environ.get("KIE_SUNO_POLL_URL", "https://api.kie.ai/api/v1/generate/record-info")


def die(msg, extra=None):
    print(f"\n[make_song] ERROR: {msg}", file=sys.stderr)
    if extra:
        print(extra, file=sys.stderr)
    sys.exit(1)


def load_key():
    key = os.environ.get("KIE_API_KEY") or os.environ.get("SUNO_API_KEY")
    if key:
        return key.strip()
    # look for a .env next to the skill root
    here = os.path.dirname(os.path.abspath(__file__))
    for env_path in (os.path.join(here, "..", ".env"), os.path.join(here, ".env")):
        if os.path.exists(env_path):
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("KIE_API_KEY=") or line.startswith("SUNO_API_KEY="):
                        return line.split("=", 1)[1].strip().strip('"\'')
    die("No API key found.\n"
        "  Create a file named `.env` next to this skill with this line:\n"
        "      KIE_API_KEY=your_key_here\n"
        "  Get a key at https://kie.ai (see INSTALL.md).")


def find_audio_url(obj):
    """Walk any nested response and return the first thing that looks like an audio URL."""
    if isinstance(obj, str):
        low = obj.lower()
        if low.startswith("http") and (".mp3" in low or ".m4a" in low or ".wav" in low or "audio" in low):
            return obj
        return None
    if isinstance(obj, dict):
        # try common keys first for a clean hit
        for k in ("audioUrl", "audio_url", "url", "streamAudioUrl", "sourceAudioUrl"):
            v = obj.get(k)
            if isinstance(v, str) and v.lower().startswith("http"):
                return v
        for v in obj.values():
            hit = find_audio_url(v)
            if hit:
                return hit
    if isinstance(obj, list):
        for v in obj:
            hit = find_audio_url(v)
            if hit:
                return hit
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desc", help="Plain description of the song you want")
    ap.add_argument("--lyrics-file", help="Path to a text file of custom lyrics")
    ap.add_argument("--style", default="", help="Musical style, e.g. 'warm acoustic folk'")
    ap.add_argument("--title", default="Montage Song")
    ap.add_argument("--instrumental", action="store_true", help="No vocals/lyrics")
    ap.add_argument("--model", default=os.environ.get("KIE_SUNO_MODEL", "V4_5"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if not args.desc and not args.lyrics_file and not args.instrumental:
        die("Give me something to work with: --desc, --lyrics-file, or --instrumental.")

    key = load_key()

    prompt = args.desc or ""
    if args.lyrics_file:
        with open(args.lyrics_file, encoding="utf-8") as f:
            prompt = f.read().strip()

    custom_mode = bool(args.lyrics_file or args.style)
    payload = {
        "prompt": prompt,
        "customMode": custom_mode,
        "instrumental": bool(args.instrumental),
        "model": args.model,
        "title": args.title,
    }
    if args.style:
        payload["style"] = args.style

    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}

    print(f"[make_song] requesting song from kie.ai ({args.model})...")
    try:
        r = requests.post(GENERATE_URL, headers=headers, json=payload, timeout=30)
        data = r.json()
    except Exception as e:
        die(f"generate request failed: {e}",
            r.text if 'r' in dir() and hasattr(r, 'text') else None)

    if r.status_code >= 400:
        die(f"kie.ai returned HTTP {r.status_code}", json.dumps(data, indent=2))

    task_id = (data.get("data") or {}).get("taskId") or data.get("taskId")
    if not task_id:
        die("No taskId in response — the API shape may have changed.",
            json.dumps(data, indent=2))

    print(f"[make_song] task {task_id} — generating (this takes ~1-3 min)...")
    audio_url = None
    for attempt in range(90):
        time.sleep(5)
        try:
            pr = requests.get(POLL_URL, headers=headers, params={"taskId": task_id}, timeout=20)
            pdata = pr.json()
        except Exception as e:
            print(f"  poll {attempt+1}: {e}")
            continue
        d = pdata.get("data") or {}
        status = (d.get("status") or d.get("state") or "").lower()
        print(f"  poll {attempt+1}: {status or 'working'}")
        if status in ("fail", "failed", "error"):
            die("kie.ai reported the job failed.", json.dumps(pdata, indent=2))
        audio_url = find_audio_url(pdata)
        if audio_url and status in ("success", "complete", "completed", "first", ""):
            # a URL that resolves is our finish signal; some models stream a preview first
            if status in ("success", "complete", "completed"):
                break
        if audio_url and attempt >= 3:
            break
    if not audio_url:
        die("Timed out without an audio URL. Run again, or check kie.ai credits/status.")

    print(f"[make_song] downloading: {audio_url}")
    resp = requests.get(audio_url, timeout=120)
    resp.raise_for_status()
    with open(args.out, "wb") as f:
        f.write(resp.content)
    print(f"[make_song] DONE: {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
