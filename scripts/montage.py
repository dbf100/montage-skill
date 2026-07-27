#!/usr/bin/env python3
"""
montage.py — turn a folder of photos + videos into a montage video with a music bed.

Pure ffmpeg. No API keys. No cloud. Nothing leaves the machine.

Usage:
    python3 montage.py <folder> [options]

Options:
    --out PATH          Output file (default: <folder>/montage.mp4)
    --music PATH        Music file to lay under the montage.
                        If omitted, uses the first track found in ../music/.
                        If none exist, renders silent (with a warning).
    --photo-secs N      Seconds each photo is on screen (default: 3.5)
    --clip-secs N       Max seconds kept from each video clip (default: 6)
    --transition N      Crossfade length in seconds (default: 0.7)
    --vertical          Render 1080x1920 (phone/reels) instead of 1920x1080.
    --sort {name,date}  Order items by filename or file date (default: date)
    --no-kenburns       Disable the slow zoom on photos.
    --keep              Keep the temp working files (for debugging).

Handles iPhone HEIC photos automatically (converts via macOS `sips`).
"""

import argparse
import os
import subprocess
import sys
import tempfile
import shutil
import glob

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff", ".bmp", ".gif"}
VIDEO_EXTS = {".mov", ".mp4", ".m4v", ".avi", ".mkv", ".webm"}


def die(msg):
    print(f"\n[montage] ERROR: {msg}\n", file=sys.stderr)
    sys.exit(1)


def have(cmd):
    return shutil.which(cmd) is not None


def run(cmd, quiet=True):
    """Run a command, return CompletedProcess. Raises on failure with ffmpeg tail."""
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        tail = "\n".join(res.stderr.strip().splitlines()[-12:])
        raise RuntimeError(f"command failed: {' '.join(cmd[:3])} ...\n{tail}")
    return res


def probe_duration(path):
    try:
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", path],
            capture_output=True, text=True)
        return float(res.stdout.strip())
    except Exception:
        return 0.0


def convert_heic(path, workdir):
    """iPhone HEIC -> jpg using macOS sips (built in, no install)."""
    out = os.path.join(workdir, "heic_" + os.path.splitext(os.path.basename(path))[0] + ".jpg")
    if not have("sips"):
        die("This folder has HEIC photos and `sips` isn't available (macOS only). "
            "Convert them to JPG first, or run on a Mac.")
    run(["sips", "-s", "format", "jpeg", path, "--out", out])
    return out


def gather(folder, sort_mode, exclude=None):
    exclude = exclude or set()
    items = []
    for name in os.listdir(folder):
        p = os.path.join(folder, name)
        if not os.path.isfile(p):
            continue
        if name.startswith("."):
            continue
        # never ingest our own output (default is montage.mp4 in the same folder)
        if os.path.abspath(p) in exclude or name.lower().startswith("montage") and name.lower().endswith(".mp4"):
            continue
        ext = os.path.splitext(name)[1].lower()
        if ext in IMAGE_EXTS:
            items.append(("image", p))
        elif ext in VIDEO_EXTS:
            items.append(("video", p))
    if sort_mode == "name":
        items.sort(key=lambda t: os.path.basename(t[1]).lower())
    else:  # date
        items.sort(key=lambda t: os.path.getmtime(t[1]))
    return items


def normalize_item(kind, src, idx, W, H, photo_secs, clip_secs, kenburns, workdir):
    """Render one photo/video into a standardized segment. Returns (path, duration)."""
    out = os.path.join(workdir, f"seg_{idx:04d}.mp4")

    if kind == "image":
        real_src = src
        if os.path.splitext(src)[1].lower() in (".heic", ".heif"):
            real_src = convert_heic(src, workdir)
        dur = photo_secs
        frames = max(1, int(round(dur * 30)))
        if kenburns:
            # pre-scale to 2x + cover-crop, then a slow zoom rendered at target size
            vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,"
                  f"crop={W*2}:{H*2},"
                  f"zoompan=z='min(zoom+0.0012,1.15)':d={frames}:"
                  f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':fps=30:s={W}x{H},"
                  f"setsar=1,format=yuv420p")
        else:
            vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                  f"crop={W}:{H},setsar=1,format=yuv420p")
        run(["ffmpeg", "-y", "-loop", "1", "-t", f"{dur}", "-i", real_src,
             "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "medium",
             "-pix_fmt", "yuv420p", "-an", out])
        return out, dur

    else:  # video
        src_dur = probe_duration(src)
        dur = min(clip_secs, src_dur) if src_dur > 0 else clip_secs
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H},fps=30,setsar=1,format=yuv420p")
        run(["ffmpeg", "-y", "-t", f"{dur}", "-i", src,
             "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "medium",
             "-pix_fmt", "yuv420p", "-an", out])
        return out, dur


def build_xfade(segments, transition, W, H, workdir):
    """Chain all normalized segments with crossfades into one silent video."""
    out = os.path.join(workdir, "montage_silent.mp4")
    if len(segments) == 1:
        shutil.copy(segments[0][0], out)
        return out, segments[0][1]

    inputs = []
    for path, _ in segments:
        inputs += ["-i", path]

    # Build the xfade filter chain, tracking cumulative offsets.
    filt = []
    prev = "[0:v]"
    acc = segments[0][1]
    for i in range(1, len(segments)):
        offset = max(0.0, acc - transition)
        out_lbl = f"[vx{i}]" if i < len(segments) - 1 else "[vout]"
        filt.append(
            f"{prev}[{i}:v]xfade=transition=fade:duration={transition}:offset={offset:.3f}{out_lbl}"
        )
        prev = out_lbl
        acc = acc + segments[i][1] - transition

    cmd = ["ffmpeg", "-y"] + inputs + [
        "-filter_complex", ";".join(filt),
        "-map", "[vout]", "-c:v", "libx264", "-preset", "medium",
        "-pix_fmt", "yuv420p", out]
    run(cmd)
    return out, acc


def add_music(silent, music, total, out, workdir):
    """Loop/trim music under the montage, fade it out at the end."""
    fade_start = max(0.0, total - 2.0)
    cmd = ["ffmpeg", "-y",
           "-i", silent,
           "-stream_loop", "-1", "-i", music,
           "-map", "0:v", "-map", "1:a",
           "-af", f"afade=t=out:st={fade_start:.2f}:d=2",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           "-shortest", out]
    run(cmd)


def pick_music(explicit):
    if explicit:
        if not os.path.exists(explicit):
            die(f"--music file not found: {explicit}")
        return explicit
    music_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music")
    tracks = []
    for ext in ("*.mp3", "*.m4a", "*.wav", "*.aac", "*.flac"):
        tracks += glob.glob(os.path.join(music_dir, ext))
    tracks = [t for t in tracks if os.path.basename(t).lower() != "readme.md"]
    return sorted(tracks)[0] if tracks else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--out")
    ap.add_argument("--music")
    ap.add_argument("--photo-secs", type=float, default=3.5)
    ap.add_argument("--clip-secs", type=float, default=6.0)
    ap.add_argument("--target", type=float,
                    help="Aim for roughly this total length in seconds (auto-spaces the photos).")
    ap.add_argument("--transition", type=float, default=0.7)
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--sort", choices=["name", "date"], default="date")
    ap.add_argument("--no-kenburns", action="store_true")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()

    if not have("ffmpeg") or not have("ffprobe"):
        die("ffmpeg/ffprobe not found. Install with: brew install ffmpeg")

    folder = os.path.abspath(os.path.expanduser(args.folder))
    if not os.path.isdir(folder):
        die(f"not a folder: {folder}")

    W, H = (1080, 1920) if args.vertical else (1920, 1080)
    out = os.path.abspath(os.path.expanduser(args.out)) if args.out else os.path.join(folder, "montage.mp4")

    items = gather(folder, args.sort, exclude={os.path.abspath(out)})
    if not items:
        die(f"no photos or videos found in {folder}")

    # --target: solve for per-photo seconds so the whole montage lands near the target length.
    if args.target:
        n_photos = sum(1 for k, _ in items if k == "image")
        sum_clips = sum(min(args.clip_secs, probe_duration(p) or args.clip_secs)
                        for k, p in items if k == "video")
        N = len(items)
        if n_photos:
            ps = (args.target - sum_clips + (N - 1) * args.transition) / n_photos
            args.photo_secs = max(1.5, min(10.0, ps))
            print(f"[montage] target ~{args.target:.0f}s -> {args.photo_secs:.1f}s per photo")
        else:
            print("[montage] --target ignored (all video, no photos to stretch)")
    workdir = tempfile.mkdtemp(prefix="montage_")

    print(f"[montage] {len(items)} items -> {os.path.basename(out)} ({W}x{H})")
    try:
        segments = []
        for i, (kind, src) in enumerate(items):
            print(f"  [{i+1}/{len(items)}] {kind}: {os.path.basename(src)}")
            seg = normalize_item(kind, src, i, W, H, args.photo_secs, args.clip_secs,
                                 not args.no_kenburns, workdir)
            segments.append(seg)

        print("[montage] stitching with crossfades...")
        silent, total = build_xfade(segments, args.transition, W, H, workdir)

        music = pick_music(args.music)
        if music:
            print(f"[montage] music bed: {os.path.basename(music)}")
            add_music(silent, music, total, out, workdir)
        else:
            print("[montage] WARNING: no music found — rendering silent. "
                  "Drop an .mp3 into montage/music/ or pass --music.")
            shutil.copy(silent, out)

        print(f"\n[montage] DONE ({total:.1f}s): {out}")
        if sys.platform == "darwin":
            subprocess.run(["open", out])
    finally:
        if not args.keep:
            shutil.rmtree(workdir, ignore_errors=True)
        else:
            print(f"[montage] temp files kept: {workdir}")


if __name__ == "__main__":
    main()
