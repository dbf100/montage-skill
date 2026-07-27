---
name: montage
description: Turn a folder of photos and videos (like an iPhone album exported to a folder) into a montage video with music. Pure ffmpeg, runs locally, no accounts needed. Use when the user says "make a montage", "make a video of these photos", "put these clips together", "make a slideshow with music", or points at a folder of photos/videos and wants a movie out of it. Optional add-on: generate a CUSTOM song with lyrics via the user's own kie.ai/Suno API key when they say "make it with custom lyrics" or "write a song for it".
---

# Montage

Turn a folder of photos + video clips into a finished montage video with a music bed.
Built on ffmpeg. Runs entirely on this machine. The core needs no API key and no account.

## When to use
- "Make a montage of these photos/videos"
- "Put these clips together into a video with music"
- "Make a slideshow of the trip"
- "Make it vertical for my phone" / "make it for the TV"
- "Make it with a custom song about ___" (optional add-on, see below)

## How it works
The user points at a folder (usually an album exported from Apple Photos / iPhone).
`scripts/montage.py` normalizes every photo and clip, adds a slow Ken Burns zoom to stills,
stitches everything with crossfades, lays a music bed under it, and opens the result.

iPhone HEIC photos are handled automatically (converted with macOS `sips`).

## Prerequisites (one time)
- **ffmpeg** must be installed: `brew install ffmpeg` (that's the only real setup).
- Check with: `ffmpeg -version`

## The core command
```bash
python3 scripts/montage.py "<folder>" [options]
```

Common options:
- `--music "<file.mp3>"` — specific track. If omitted, uses the first track in `music/`.
- `--vertical` — 1080x1920 for phone; default is 1920x1080 for TV/computer.
- `--photo-secs 3.5` — seconds per photo.
- `--clip-secs 6` — max seconds kept from each video.
- `--transition 0.7` — crossfade length.
- `--sort date|name` — order by file date (default) or filename.
- `--no-kenburns` — turn off the slow zoom on photos.

### How to run it for the user
1. Ask which folder (or take the path they gave you). If they exported from Apple Photos,
   the folder of exported originals is what you want.
2. If `music/` has no tracks AND they didn't pass `--music`, tell them the montage will be
   silent, and offer two fixes: (a) drop an .mp3 into `music/` (see `music/README.md` for
   free sources), or (b) the custom-song add-on below.
3. Run the command. It renders and opens the .mp4 automatically on macOS.
4. If they want changes ("slower", "shorter clips", "vertical", "different song"), adjust the
   flags and re-run — it's cheap.

## Music
Default source is the `music/` folder. Drop any `.mp3`/`.m4a`/`.wav` in there and it's used
automatically. See `music/README.md` for where to get free, royalty-free tracks, or the user
can use their own music. No key needed for any of this.

## Optional add-on: custom song with lyrics (needs the user's OWN API key)
Only when the user asks for a **custom song** ("make it with custom lyrics", "write a song
about our trip", "generate music for it"):

1. **Check for a key.** `scripts/make_song.py` reads `KIE_API_KEY` from the environment or a
   `.env` file next to this skill. If it's missing, walk the user through setup:
   - Go to **https://kie.ai**, make an account, add a little credit, copy the API key.
     (Alternatively they can use Suno's own API. kie.ai is the simpler wrapper.)
   - Create a file named `.env` in this skill's folder with one line:
     `KIE_API_KEY=their_key_here`
   - This key is theirs alone. It is never committed and never shared. `.env` is gitignored.
2. **Generate the song:**
   ```bash
   python3 scripts/make_song.py --desc "upbeat acoustic song about a family beach trip" --out song.mp3
   ```
   Or with real lyrics: `--lyrics-file lyrics.txt --style "warm folk" --title "Kauai 2026"`.
   Or an instrumental bed: `--instrumental`.
3. **Feed it to the montage:**
   ```bash
   python3 scripts/montage.py "<folder>" --music song.mp3
   ```

If the kie.ai call fails with an unexpected response, fetch the current kie.ai Suno API docs
and adjust the payload/poll fields in `make_song.py` — it prints the raw server response on
failure to make that easy.

## Guardrails
- Never hardcode an API key into any file. Keys live only in the user's local `.env`.
- The core montage never needs a key — reach for the add-on only when they ask for a custom song.
- Cropping is "cover" (fills the frame). Portrait photos in a landscape montage lose a little
  top/bottom; suggest `--vertical` if the source is mostly phone-portrait shots.
