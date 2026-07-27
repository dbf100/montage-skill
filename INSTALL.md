# Install (one time, ~5 minutes)

This makes montage videos from your photos and videos, right on your Mac. Nothing gets
uploaded anywhere. You talk to Claude Code in plain English and it does the rest.

## 1. Install ffmpeg (the video engine)
Open the Terminal app and paste this, then press Return:
```
brew install ffmpeg
```
(If it says `brew: command not found`, install Homebrew first from https://brew.sh, then run
the line above.)

## 2. Put this skill where Claude Code can find it
Copy the whole `montage` folder into your Claude Code skills folder:
```
~/.claude/skills/montage
```
If you got this as a zip, unzip it and drag the `montage` folder into `~/.claude/skills/`.

## 3. Use it
Open Claude Code and just say what you want, for example:
> Make a montage of the photos in ~/Pictures/Kauai with some music.

Claude will run it and open the finished video.

### Getting photos out of Apple Photos
In the Photos app: select the photos/videos → **File → Export → Export Originals** → pick a
folder. Point the montage at that folder.

### Music
Drop any `.mp3` into the `montage/music/` folder and it gets used automatically. Free tracks:
see `music/README.md`. Or just tell Claude "make it silent" and add music later.

## Optional: custom AI songs with lyrics (only if you want it)
This is the one feature that needs an account and a key. It writes an original song about
your video.
1. Make an account at **https://kie.ai**, add a few dollars of credit, copy your API key.
2. In the `montage` folder, make a copy of `.env.example`, name it `.env`, and paste your key:
   ```
   KIE_API_KEY=your_key_here
   ```
3. Then tell Claude: "make it with a custom song about our beach trip."

Your key stays on your machine and is never shared. Everything else works without it.
