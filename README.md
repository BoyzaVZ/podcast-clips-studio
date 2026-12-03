# Podcast Clips Studio

A local pipeline for turning long-form podcast moments into vertical short-form videos **the compliant way**: your own original narration and analysis carry the video, and the source material appears only as short, clearly attributed quotes that the commentary is *about*. Plus a companion line for fully original narrated fiction shorts, where every asset — story, voice, stills, sound — is generated in-house.

## Why the commentary format (read this first)

Raw re-uploads of other people's podcast clips fail twice:

1. **Copyright.** A clip channel built on lifted segments lives one Content ID claim — or one takedown — away from losing its revenue or the channel itself. Attribution is not a licence.
2. **Monetisation review.** Platform "reused content" / "inauthentic content" policies reject channels whose value is mostly other people's footage, however it's edited. Reviewers ask: *what is the original contribution?*

The format this studio produces is built to have a real answer:

- **Original narration dominates.** Your script, your voice (here: local TTS), your argument — the majority of the runtime.
- **Quotes are short and purposeful.** A quote is evidence for a point the narration makes, trimmed to the seconds that carry it — never the segment that *is* the video.
- **Attribution is burned in, not buried.** A persistent on-screen banner names the source and points to the full episode on the creator's own channel.
- **The packaging is original.** Hook text, commentary card, captions and layout are produced by this pipeline, not copied from the source's own clips.

None of this is legal advice — it's the production standard this tooling was built to satisfy. When a creator runs an official clipping programme or gives permission, prefer that route.

## What it does

| Script | Job |
| :--- | :--- |
| `scripts/clip_fetch.py` | Fetch a podcast episode's subtitles with yt-dlp, find a quotable moment by keyword, and download **only that section** of the video |
| `scripts/word_captions.py` | Re-time the quote precisely with faster-whisper word timestamps and render bold word-group captions (ASS) |
| `scripts/build_clip.py` | Assemble the commentary-format short: original commentary card → quote in a 9:16 layout with hook text (first 2 s), persistent attribution banner, burned-in captions |
| `scripts/narrate.py` | Local TTS narration (Kokoro) with sentence-level timing output — the same timings drive scenes and captions |
| `scripts/narrated_short.py` | Fully original narrated short: generated stills + narration → Ken Burns scenes, synthesised ambience, captions, loudness-normalised master |

## Structure

```
scripts/    The five pipeline tools above
docs/       usage.md — end-to-end recipes for both production lines
examples/   night-shift-script.txt — an original micro-story used as a pilot input
```

## The two production lines

**A. Commentary clip** — `clip_fetch.py` → `word_captions.py` → record/write the commentary → `build_clip.py`. Output: a ≤60 s, 1080×1920 short where the quote is the evidence, not the content.

**B. Original narrated short** — write a 130–150 word original story → `narrate.py` → generate one still per scene → `narrated_short.py`. Output: a 45–65 s, 1080×1920 fiction short that is 100% yours — the safest inventory a channel can own.

## Requirements

Python 3.11+, FFmpeg, `yt-dlp`, and (per line) `faster-whisper` and/or `kokoro` + `soundfile` + `numpy`. Everything runs locally; no paid APIs.

## License

MIT
