# Montage

Make a montage video from a folder of photos and videos, right on your Mac. Add music,
crossfades, and a slow zoom on photos. Runs locally with **ffmpeg** — no accounts, no keys,
nothing uploaded anywhere.

You talk to Claude Code in plain English ("make a montage of the photos in this folder") and
it does the rest.

## Setup (one time, ~5 min)
See **[INSTALL.md](INSTALL.md)** — the short version:
1. `brew install ffmpeg`
2. Put this `montage` folder in `~/.claude/skills/montage`
3. Open Claude Code and say: *"Make a montage of the photos in ~/Pictures/Trip with music."*

## What it does
- Photos + videos in, one finished `.mp4` out
- Works from a **folder**, or straight from **Apple Photos** — just name an album ("my Kauai
  album") or a person ("Grandma") and it pulls them for you (optional, needs `osxphotos`)
- Handles iPhone HEIC photos automatically
- Slow "Ken Burns" zoom on photos, crossfades between everything
- Lays a music bed under it (drop an `.mp3` in `music/`, or see `music/README.md` for free tracks)
- Picks a natural length on its own, or say "about a minute" and it hits it
- Vertical (phone) or horizontal (TV) — just ask

## Optional: a custom AI song with lyrics
Only if you want it, and only this part needs an account/key. See the "custom song" section of
**[INSTALL.md](INSTALL.md)**. Your key stays on your machine.

---
Built by Brody. Questions → text him.
