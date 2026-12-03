#!/usr/bin/env python3
"""Find a quotable moment in a podcast episode and download only that section.

Step 1 pulls the episode's (auto-)captions with yt-dlp and searches the transcript
for your keywords, printing the matching window. Step 2 downloads just that window
of video with yt-dlp --download-sections (which snaps to keyframes — expect a few
extra seconds; word_captions.py re-times precisely afterwards).

  python clip_fetch.py URL --keywords "hundreds of millions" --out work/
  # -> work/transcript.txt, work/section.webm (or .mp4), prints the window

Requires: yt-dlp and ffmpeg on PATH.
"""
import argparse
import json
import pathlib
import subprocess
import sys


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr[-2000:])
        sys.exit(1)
    return p.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--keywords", required=True, help="phrase to locate in the transcript")
    ap.add_argument("--pad", type=float, default=2.0, help="seconds of padding around the match")
    ap.add_argument("--window", type=float, default=40.0, help="max seconds of transcript context to scan from the match")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("work"))
    ap.add_argument("--height", type=int, default=720)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    # --- captions (json3) ---
    run(["yt-dlp", "--skip-download", "--write-auto-subs", "--write-subs",
         "--sub-langs", "en.*", "--sub-format", "json3",
         "-o", str(args.out / "ep.%(ext)s"), args.url])
    subs = sorted(args.out.glob("ep.*.json3"))
    if not subs:
        sys.exit("no English subtitles downloaded — cannot search the transcript")
    data = json.loads(subs[0].read_text())
    lines = []
    for ev in data.get("events", []):
        segs = ev.get("segs")
        if not segs:
            continue
        text = "".join(s.get("utf8", "") for s in segs).replace("\n", " ").strip()
        if text:
            lines.append({"start": ev["tStartMs"] / 1000.0,
                          "dur": ev.get("dDurationMs", 0) / 1000.0, "text": text})
    (args.out / "transcript.txt").write_text(
        "\n".join(f"{l['start']:7.1f}  {l['text']}" for l in lines))

    # --- locate the moment ---
    kw = args.keywords.lower()
    hit = None
    for i, l in enumerate(lines):
        joined = " ".join(x["text"] for x in lines[i:i + 6]).lower()
        if kw in joined:
            hit = i
            break
    if hit is None:
        sys.exit(f"keywords not found in transcript: {args.keywords!r}")
    start = max(0.0, lines[hit]["start"] - args.pad)
    end = start
    for l in lines[hit:]:
        if l["start"] - start > args.window:
            break
        end = l["start"] + l["dur"]
    end += args.pad
    print(f"moment: {start:.1f}s -> {end:.1f}s")
    for l in lines[hit:]:
        if l["start"] > end:
            break
        print(f"  {l['start']:7.1f}  {l['text']}")

    # --- download only that section ---
    def fmt(s):
        return f"{int(s // 60)}:{s % 60:05.2f}"
    run(["yt-dlp", "-f", f"bv*[height<={args.height}]+ba/b[height<={args.height}]",
         "--download-sections", f"*{fmt(start)}-{fmt(end)}",
         "--force-keyframes-at-cuts",
         "-o", str(args.out / "section.%(ext)s"), args.url])
    print("downloaded:", [str(p) for p in args.out.glob("section.*")])


if __name__ == "__main__":
    main()
