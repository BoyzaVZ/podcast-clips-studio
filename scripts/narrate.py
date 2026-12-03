#!/usr/bin/env python3
"""Narrate a text file with Kokoro TTS and emit sentence-level timings.

Splits the script into sentences, synthesises each one separately, inserts a real
pause between sentences, and writes narration.wav + timings.json
({voice, speed, total, lines: [{start, end, text}]}). The timings are the contract
the rest of the studio builds on: narrated_short.py times scenes and captions from
them.

  python narrate.py script.txt --voice bm_george --speed 1.05 --pause 0.35 --out work/

Requires: kokoro, soundfile, numpy.
"""
import argparse
import json
import pathlib
import re

import numpy as np
import soundfile as sf

SR = 24000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", type=pathlib.Path)
    ap.add_argument("--voice", default="bm_george", help="Kokoro voice id (calm/low reads best for narration)")
    ap.add_argument("--speed", type=float, default=1.05)
    ap.add_argument("--pause", type=float, default=0.35, help="seconds of silence between sentences")
    ap.add_argument("--lang", default="b", help="Kokoro lang code (b = British English, a = American)")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("work"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    from kokoro import KPipeline
    text = args.script.read_text().strip()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    print("sentences:", len(sentences))

    pipeline = KPipeline(lang_code=args.lang)
    out, timings, t = [], [], 0.0
    pause = np.zeros(int(SR * args.pause), dtype=np.float32)
    for s in sentences:
        chunks = [np.asarray(audio, dtype=np.float32)
                  for _, _, audio in pipeline(s, voice=args.voice, speed=args.speed)]
        a = np.concatenate(chunks) if chunks else np.zeros(1, dtype=np.float32)
        dur = len(a) / SR
        timings.append({"start": round(t, 3), "end": round(t + dur, 3), "text": s})
        out.append(a)
        out.append(pause)
        t += dur + args.pause

    full = np.concatenate(out)
    sf.write(args.out / "narration.wav", full, SR)
    (args.out / "timings.json").write_text(json.dumps(
        {"voice": args.voice, "speed": args.speed,
         "total": round(len(full) / SR, 3), "lines": timings}, indent=1))
    print("total duration:", len(full) / SR)


if __name__ == "__main__":
    main()
