#!/usr/bin/env python3
"""Precise word timings for a downloaded quote section + bold word-group captions.

yt-dlp section downloads snap to keyframes, so the requested window is never the
real window. This re-transcribes the section with faster-whisper (word timestamps),
writes whisper_words.json, and renders an ASS caption file in the house style:
uppercase word groups of 3–5 words, large bold type, positioned over the quote band
of a 1080x1920 canvas.

  python word_captions.py section.mp4 [--out captions.ass] [--model tiny]

Requires: faster-whisper.
"""
import argparse
import json
import pathlib

WORDS_PER_GROUP = 4


def ass_time(s):
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    return f"{h}:{m:02d}:{s % 60:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("captions.ass"))
    ap.add_argument("--words-out", type=pathlib.Path, default=pathlib.Path("whisper_words.json"))
    ap.add_argument("--model", default="tiny")
    args = ap.parse_args()

    from faster_whisper import WhisperModel
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(args.video, word_timestamps=True)
    words = []
    for seg in segments:
        for w in seg.words or []:
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
    args.words_out.write_text(json.dumps(words, indent=1))
    print(f"{len(words)} words -> {args.words_out}")

    groups = []
    for i in range(0, len(words), WORDS_PER_GROUP):
        g = words[i:i + WORDS_PER_GROUP]
        groups.append({"text": " ".join(w["word"] for w in g).upper(),
                       "start": g[0]["start"], "end": g[-1]["end"]})

    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           "Style: Cap,DejaVu Sans,94,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,0,2,50,50,690,1",
           "", "[Events]",
           "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for g in groups:
        ass.append(f"Dialogue: 0,{ass_time(g['start'])},{ass_time(g['end'])},Cap,,0,0,0,,{g['text']}")
    args.out.write_text("\n".join(ass))
    print(f"{len(groups)} caption groups -> {args.out}")


if __name__ == "__main__":
    main()
