#!/usr/bin/env python3
"""Assemble a commentary-format vertical short (1080x1920).

Layout:
  [0.0–3.5 s]  Original commentary card (your text, on black) — the framing is yours.
  [3.5 s–end]  The quote, reframed into the middle band of the canvas:
               - hook text across the top for the first 2 s of the quote,
               - the source-attribution banner pinned under the band, always on,
               - word-group captions (from word_captions.py) burned over the band.

  python build_clip.py --quote section.mp4 \
      --commentary "A founder admits the fortune he walked away from." \
      --hook "HE SAID NO TO HUNDREDS OF MILLIONS" \
      --source "Source: <Podcast Name> — full episode on their channel" \
      --captions captions.ass --out demo-clip.mp4

Requires: ffmpeg/ffprobe on PATH.
"""
import argparse
import pathlib
import subprocess
import sys
import tempfile

CARD_S = 3.5
FONT = "DejaVu-Sans-Bold"


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr[-3000:])
        sys.exit(1)
    return p.stdout


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", str(path)]).strip())


def wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quote", required=True)
    ap.add_argument("--commentary", required=True, help="your original framing text for the opening card")
    ap.add_argument("--hook", required=True)
    ap.add_argument("--source", required=True, help="attribution banner text")
    ap.add_argument("--captions", required=True)
    ap.add_argument("--out", default="demo-clip.mp4")
    args = ap.parse_args()

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="clip_"))
    txt = {}
    for name, content in [("card", wrap(args.commentary, 30)),
                          ("hook", wrap(args.hook, 22)),
                          ("banner", args.source)]:
        p = tmp / f"{name}.txt"
        p.write_text(content)
        txt[name] = p

    # --- commentary card ---
    card = tmp / "card.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:r=30",
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(CARD_S),
         "-vf", f"drawtext=font={FONT}:textfile={txt['card']}:fontcolor=white:fontsize=64:"
                f"line_spacing=14:x=(w-text_w)/2:y=(h-text_h)/2",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-shortest", str(card)])

    # --- quote band with hook + banner + captions ---
    qdur = duration(args.quote)
    quote = tmp / "quote.mp4"
    fc = (
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:5,eq=brightness=-0.25[bg];"
        f"[0:v]scale=1080:-2[fg];"
        f"[bg][fg]overlay=0:(H-h)/2[band];"
        f"[band]drawtext=font={FONT}:textfile={txt['hook']}:fontcolor=yellow:fontsize=76:borderw=4:bordercolor=black:"
        f"x=(w-text_w)/2:y=180:enable='lt(t,2)'[hooked];"
        f"[hooked]drawtext=font={FONT}:textfile={txt['banner']}:fontcolor=white:fontsize=40:borderw=3:bordercolor=black:"
        f"x=(w-text_w)/2:y=1560[bannered];"
        f"[bannered]ass={args.captions}[v]"
    )
    run(["ffmpeg", "-y", "-v", "error", "-i", args.quote, "-filter_complex", fc,
         "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-c:a", "aac", "-b:a", "160k", str(quote)])

    # --- concat card + quote ---
    lst = tmp / "concat.txt"
    lst.write_text(f"file '{card}'\nfile '{quote}'\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "160k", args.out])
    print(f"DONE {args.out} ({CARD_S + qdur:.1f}s total)")


if __name__ == "__main__":
    main()
