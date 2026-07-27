#!/usr/bin/env python3
"""
make_from_photos.py — pull photos/videos straight out of Apple Photos (by album, person,
keyword, or date range) and build a montage in one step. No manual exporting.

Uses `osxphotos`, which reads the Apple Photos library including the ALBUM names and the
PERSON/face names Photos already tagged. Nothing leaves the machine.

One-time setup:
    pip3 install osxphotos
    (the first run will ask macOS for permission to read Photos — click OK)

Examples:
    # Everything in an album
    python3 make_from_photos.py --album "Kauai 2026" --target 60

    # Every photo/video of a person (uses Photos' own face tags)
    python3 make_from_photos.py --person "Grandma" --music song.mp3

    # A date range, vertical for phone
    python3 make_from_photos.py --from-date 2026-06-01 --to-date 2026-06-30 --vertical

All the montage options pass straight through: --music --out --vertical --target
--photo-secs --clip-secs.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile


def die(msg):
    print(f"\n[photos] ERROR: {msg}\n", file=sys.stderr)
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    # Photos filters (at least one required)
    ap.add_argument("--album")
    ap.add_argument("--person")
    ap.add_argument("--keyword")
    ap.add_argument("--from-date", help="YYYY-MM-DD")
    ap.add_argument("--to-date", help="YYYY-MM-DD")
    ap.add_argument("--dest", help="Keep the exported files in this folder (default: temp, deleted after)")
    # Montage pass-through
    ap.add_argument("--music")
    ap.add_argument("--out")
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--target", type=float)
    ap.add_argument("--photo-secs", type=float)
    ap.add_argument("--clip-secs", type=float)
    args = ap.parse_args()

    if not shutil.which("osxphotos"):
        die("osxphotos isn't installed.\n"
            "  Install it once with:  pip3 install osxphotos\n"
            "  The first run will ask macOS for permission to read Photos — click OK.")

    if not any([args.album, args.person, args.keyword, args.from_date, args.to_date]):
        die("Tell me what to pull: --album \"Name\", --person \"Name\", --keyword \"x\", "
            "or --from-date/--to-date.")

    keep = bool(args.dest)
    dest = args.dest or tempfile.mkdtemp(prefix="photos_export_")
    os.makedirs(dest, exist_ok=True)

    # Prefix filenames with capture date so the montage orders chronologically.
    cmd = ["osxphotos", "export", dest,
           "--filename", "{created.strftime,%Y%m%d_%H%M%S}_{original_name}"]
    if args.album:
        cmd += ["--album", args.album]
    if args.person:
        cmd += ["--person", args.person]
    if args.keyword:
        cmd += ["--keyword", args.keyword]
    if args.from_date:
        cmd += ["--from-date", args.from_date]
    if args.to_date:
        cmd += ["--to-date", args.to_date]

    print(f"[photos] pulling from Apple Photos into {dest} ...")
    if subprocess.run(cmd).returncode != 0:
        die("osxphotos export failed. Double-check the exact album/person name (it must match "
            "Photos), and that you granted Photos permission.")

    files = [f for f in os.listdir(dest) if not f.startswith(".")]
    if not files:
        die("No matching photos or videos found. Check the exact album/person name in Photos.")
    print(f"[photos] got {len(files)} items — building the montage...")

    here = os.path.dirname(os.path.abspath(__file__))
    m = ["python3", os.path.join(here, "montage.py"), dest, "--sort", "name"]
    if args.music:
        m += ["--music", args.music]
    if args.out:
        m += ["--out", args.out]
    if args.vertical:
        m += ["--vertical"]
    if args.target:
        m += ["--target", str(args.target)]
    if args.photo_secs:
        m += ["--photo-secs", str(args.photo_secs)]
    if args.clip_secs:
        m += ["--clip-secs", str(args.clip_secs)]

    rc = subprocess.run(m).returncode

    if not keep:
        shutil.rmtree(dest, ignore_errors=True)
    else:
        print(f"[photos] exported files kept in: {dest}")
    sys.exit(rc)


if __name__ == "__main__":
    main()
