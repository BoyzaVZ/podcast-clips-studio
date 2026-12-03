#!/usr/bin/env python3
"""Build a fully original narrated short: stills + TTS narration -> 1080x1920 master.

Project dir layout (see docs/usage.md, Line B):
  narration.wav   from narrate.py
  timings.json    sentence timings from narrate.py
  scenes.json     [{"still": "still1.webp", "from_sentence": 0, "to_sentence": 1}, ...]
  stills/         one generated still per scene

Method: each scene becomes a slow Ken Burns clip (alternating push-in / pull-out)
whose length is cut from the narration's own sentence timings; scenes are joined
with 0.8 s crossfades. Ambience is synthesised — a low drone, filtered room tone,
a faint mains buzz, and soft footsteps laid on any sentence containing a cue phrase
(--step-cues, default "slow step,Then another"). Captions are the narration lines
themselves, burned in large in the lower third. Master is loudness-normalised
to −16 LUFS.

  python narrated_short.py work/ --out pilot.mp4

Requires: ffmpeg/ffprobe, numpy, soundfile.
"""
import argparse
import json
import pathlib
import subprocess
import sys
import textwrap

import numpy as np
import soundfile as sf

FPS = 30
XF = 0.8  # crossfade seconds


def run(cmd):
    print("+", " ".join(str(c) for c in cmd)[:200])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-3000:])
        sys.exit(1)
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("pilot.mp4"))
    ap.add_argument("--step-cues", default="slow step,Then another",
                    help="comma-separated sentence substrings that get a footstep accent")
    args = ap.parse_args()
    W = args.project

    T = json.loads((W / "timings.json").read_text())
    lines, TOTAL = T["lines"], T["total"]
    scenes = json.loads((W / "scenes.json").read_text())
    print("narration total:", TOTAL, "sentences:", len(lines), "scenes:", len(scenes))

    # ---- scene boundaries from sentence timings ----
    bounds = []
    for sc in scenes:
        s0, s1 = sc["from_sentence"], sc["to_sentence"]
        start = 0.0 if s0 == 0 else lines[s0]["start"] - 0.25
        end = TOTAL if s1 >= len(lines) - 1 else lines[s1]["end"] + 0.25
        bounds.append((W / "stills" / sc["still"], start, end))

    # ---- per-scene zoompan clips ----
    scene_files, scene_durs = [], []
    for i, (still, start, end) in enumerate(bounds):
        dur = end - start + (XF if 0 < i < len(bounds) - 1 else XF / 2)
        frames = max(2, int(round(dur * FPS)))
        out = W / f"scene{i}.mp4"
        z = "1+0.12*on/%d" % frames if i % 2 == 0 else "1.12-0.12*on/%d" % frames
        fc = (f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
              f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={FPS},"
              f"setsar=1,format=yuv420p")
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(still),
             "-vf", fc, "-t", str(frames / FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "17", str(out)])
        scene_files.append(out)
        scene_durs.append(frames / FPS)

    # ---- xfade chain ----
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for f_ in scene_files:
        cmd += ["-i", str(f_)]
    fc_parts, prev, offset = [], "[0:v]", scene_durs[0] - XF
    for i in range(1, len(scene_files)):
        lbl = f"[x{i}]" if i < len(scene_files) - 1 else "[vout]"
        fc_parts.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={offset:.3f}{lbl}")
        prev = lbl
        offset += scene_durs[i] - XF
    run(cmd + ["-filter_complex", ";".join(fc_parts), "-map", "[vout]",
               "-c:v", "libx264", "-preset", "medium", "-crf", "17", str(W / "video_raw.mp4")])
    vdur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", str(W / "video_raw.mp4")]).strip())
    print("video duration:", vdur)

    # ---- ambience: drone + room tone + sparse soft steps (numpy synth) ----
    SR = 48000
    n = int(vdur * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(7)
    drone = 0.05 * np.sin(2 * np.pi * 55 * t) + 0.03 * np.sin(2 * np.pi * 82.4 * t + 0.7)
    drone *= (0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t))  # slow breathing
    noise = rng.standard_normal(n)
    room = np.convolve(noise, np.ones(64) / 64, mode="same") * 0.55
    buzz = 0.006 * np.sin(2 * np.pi * 120 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 2.3 * t))
    amb = drone + room + buzz
    cues = [c.strip() for c in args.step_cues.split(",") if c.strip()]
    for ln in lines:
        if any(c in ln["text"] for c in cues):
            for tt in (ln["start"] + 0.4, ln["start"] + 1.4):
                j, L = int(tt * SR), int(0.28 * SR)
                if j + L < n:
                    burst = np.convolve(rng.standard_normal(L), np.ones(200) / 200, mode="same")
                    amb[j:j + L] += burst * np.exp(-np.arange(L) / (0.06 * SR)) * 0.5
    amb = amb / max(1.0, np.max(np.abs(amb)) / 0.5)
    sf.write(W / "ambience.wav", np.stack([amb, amb * 0.97], axis=1).astype(np.float32), SR)

    # ---- captions (ASS) ----
    def ass_time(s):
        h = int(s // 3600)
        m = int((s % 3600) // 60)
        return f"{h}:{m:02d}:{s % 60:05.2f}"

    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           "Style: Cap,DejaVu Sans,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,1,2,60,60,300,1",
           "", "[Events]",
           "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for ln in lines:
        wrapped = "\\N".join(textwrap.wrap(ln["text"], width=26))
        ass.append(f"Dialogue: 0,{ass_time(ln['start'])},{ass_time(ln['end'] + 0.3)},Cap,,0,0,0,,{wrapped}")
    (W / "caps.ass").write_text("\n".join(ass))

    # ---- final: burn captions, mix audio, loudnorm ----
    run(["ffmpeg", "-y", "-v", "error",
         "-i", str(W / "video_raw.mp4"), "-i", str(W / "narration.wav"), "-i", str(W / "ambience.wav"),
         "-filter_complex",
         f"[0:v]ass={W / 'caps.ass'}[v];"
         f"[1:a]aresample=48000[vox];[2:a]volume=0.12[amb];"
         f"[vox][amb]amix=inputs=2:duration=first:dropout_transition=0,"
         f"loudnorm=I=-16:TP=-1.5:LRA=11[a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(args.out)])
    print("DONE", args.out)


if __name__ == "__main__":
    main()
