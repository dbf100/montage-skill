---
name: montage
description: Turn photos and videos into a montage video with music. Works from a folder OR straight from Apple Photos (by album name, or by a person's name using Photos' face tags). Pure ffmpeg, runs locally, no accounts needed. Use when the user says "make a montage", "make a video of these photos", "make a video of my [album] album", "make a video of [person]", "put these clips together", "make a slideshow with music", or points at a folder of photos/videos. Optional add-on: generate a CUSTOM song with lyrics via the user's own kie.ai/Suno API key when they say "make it with custom lyrics" or "write a song for it".
---

# Montage

Turn a folder of photos + video clips into a finished montage video with a music bed.
Built on ffmpeg. Runs entirely on this machine. The core needs no API key and no account.

## When to use
- "Make a montage of these photos/videos" (a folder)
- "Make a video of my Kauai album" (straight from Apple Photos, by album)
- "Make a video of Grandma / the kids" (from Apple Photos, by person's face tag)
- "Make it about a minute long" (target length — see `--target`)
- "Put these clips together into a video with music"
- "Make it vertical for my phone" / "make it for the TV"
- "Make it with a custom song about ___" (optional add-on, see below)

## How it works
The user points at a folder (usually an album exported from Apple Photos / iPhone).
`scripts/montage.py` normalizes every photo and clip, adds a slow Ken Burns zoom to stills,
stitches everything with crossfades, lays a music bed under it, and opens the result.

iPhone HEIC photos are handled automatically (converted with macOS `sips`).

## Prerequisites (one time)
- **ffmpeg** must be installed: `brew install ffmpeg` (required for everything).
- **osxphotos** (optional, only for pulling straight from Apple Photos): `pip3 install osxphotos`.
  First run asks macOS for permission to read Photos — the user clicks OK.

## Two ways in

### A) From a folder — `montage.py`
Use when the user points at a folder, or has photos already sitting somewhere (Downloads,
AirDrop, a shared folder).
```bash
python3 scripts/montage.py "<folder>" [options]
```

### B) Straight from Apple Photos — `make_from_photos.py`  (preferred when they name an album or person)
No manual exporting. It reads Photos' own album names and face/person tags, pulls the
matching originals, and builds the montage in one step.
```bash
python3 scripts/make_from_photos.py --album "Kauai 2026" --target 60
python3 scripts/make_from_photos.py --person "Grandma" --music song.mp3
python3 scripts/make_from_photos.py --from-date 2026-06-01 --to-date 2026-06-30 --vertical
```
- Pick the filter from what the user said: `--album`, `--person`, `--keyword`, or a
  `--from-date`/`--to-date` range. The name must match Photos exactly.
- If `osxphotos` isn't installed, it prints the one-line install step — relay it and offer to
  run it. If a name returns nothing, the album/person name probably doesn't match — check
  spelling with the user.
- All the montage options below pass straight through.

Common options (both scripts):
- `--music "<file.mp3>"` — specific track. If omitted, uses the first track in `music/`.
- `--target 60` — aim for ~60 seconds total; it auto-spaces the photos to hit it.
- `--vertical` — 1080x1920 for phone; default is 1920x1080 for TV/computer.
- `--photo-secs 3.5` — seconds per photo (ignored if `--target` is set).
- `--clip-secs 6` — max seconds kept from each video.
- `--transition 0.7` — crossfade length. *(folder script)*
- `--sort date|name` — order by file date (default) or filename. *(folder script)*
- `--no-kenburns` — turn off the slow zoom on photos. *(folder script)*

### How to run it for the user
1. Figure out the source from what they said:
   - Named an **album** or a **person** ("my Kauai album", "videos of Grandma") → use
     `make_from_photos.py` (script B). This is the smooth path — no exporting.
   - Pointed at a **folder**, or photos are already sitting somewhere → use `montage.py` (script A).
2. **Length:** by default the length is just the sum of the content (~3.5s/photo + clips), so
   they don't have to specify anything. If they say "about a minute" / "keep it short" / "make
   it longer", pass `--target <seconds>` and it auto-spaces the photos to land there.
3. If `music/` has no tracks AND they didn't pass `--music`, tell them the montage will be
   silent, and offer: (a) drop an .mp3 into `music/` (see `music/README.md` for free sources),
   or (b) the custom-song add-on below.
4. Run the command. It renders and opens the .mp4 automatically on macOS.
5. If they want changes ("slower", "shorter clips", "vertical", "different song", "make it 30
   seconds"), adjust the flags and re-run — it's cheap.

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
