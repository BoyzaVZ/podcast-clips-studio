# Usage

## Line A — commentary-format podcast clip

Goal shape: an original commentary card up front, then a short attributed quote reframed into the middle band of a 1080×1920 canvas, hook text over the first 2 seconds, big word-group captions throughout, and a persistent source banner.

```bash
# 1. Find the moment and download only that section (subtitles first, video second)
python scripts/clip_fetch.py "https://www.youtube.com/watch?v=VIDEO_ID" \
    --keywords "hundreds of millions" --pad 2 --out work/

# 2. Precise word timings for the downloaded section + caption file
python scripts/word_captions.py work/section.mp4 --out work/captions.ass

# 3. Assemble (the commentary text is yours — write it, don't lift it)
python scripts/build_clip.py \
    --quote work/section.mp4 \
    --commentary "A founder admits the fortune he walked away from — and why he'd still turn it down." \
    --hook "HE SAID NO TO HUNDREDS OF MILLIONS" \
    --source "Source: <Podcast Name> — full episode on their channel" \
    --captions work/captions.ass \
    --out demo-clip.mp4
```

Notes from production:

- yt-dlp section downloads snap to keyframes, so sections come back a few seconds long — that's what the Whisper re-timing in step 2 is for. Align cuts to word timestamps, not to the requested window.
- Keep the quote to the seconds that carry the point. If the finished short is mostly quote, it isn't a commentary video — re-script until the narration dominates.
- The banner is not a legal shield; it's honest attribution. The compliance comes from the format (see the README).

## Line B — original narrated fiction short

Goal shape: a 45–65 s vertical short built from a 130–150 word original micro-story: hook in the first sentence, escalation, twist ending.

```bash
# 1. Narrate the story (Kokoro), sentence timings land in timings.json
python scripts/narrate.py examples/night-shift-script.txt --voice bm_george --out work/

# 2. Generate one still per scene into work/stills/ (any image generator),
#    and write work/scenes.json mapping scenes to sentence ranges:
#    [{"still": "still1.webp", "from_sentence": 0, "to_sentence": 1}, ...]

# 3. Build the master: Ken Burns scenes crossfaded on the narration beats,
#    synthesised ambience (drone + room tone, footsteps on cue lines), captions, loudnorm
python scripts/narrated_short.py work/ --out pilot.mp4
```

Craft notes:

- Voice casting matters more than voice quality: a calm, low, slow-leaning voice at ~1.0× with real pauses (0.35 s between sentences) reads as storytelling; flat and fast reads as synthetic.
- Ambience is synthesised (sine drone + filtered noise + mains buzz) and mixed ≈ −18 dB under the voice. No music library, no licence questions.
- Captions are the narration itself, line by line, large and outlined in the lower third — they carry retention on muted autoplay.
- Verify every output: duration, streams, and one extracted frame to confirm captions sit inside the frame before anything is published.
