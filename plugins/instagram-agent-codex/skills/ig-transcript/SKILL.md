---
name: ig-transcript
description: Read and analyze spoken scripts or visible subtitles from Instagram Reel links and supplied video or audio files. Extract timestamped speech when accessible, distinguish the post caption from spoken words, and hand off to LeHari Content Principles and ig-reel for an original script when requested.
---

# LeHari IG Transcript

Use this skill when someone sends an Instagram link and asks what the creator says, how the script works, or for a new script based on the reference. Do not equate Instagram's written post description with the video's spoken script.

## Get real speech evidence

1. Normalize the exact Reel/post link with `scripts/reel_script.py normalize URL`. Prefer the available, authorized Instagram page in the configured browser or read-only connected source. Inspect its actual playback/subtitles. If a browser can play the spoken material, use the audio/video understanding capability or inspect visible timed captions; do not infer dialogue from the title, comments, thumbnails or search snippet. A page description is only a post caption. The helper's `probe` mode can check public metadata and subtitle availability, not transcribe speech. If it finds genuine platform subtitle tracks, use `captions-link URL --language CODE` to obtain only those captions, without downloading the video/audio. Label automatic captions as unverified until reviewed.
2. For the creator's own or otherwise authorized media file, use the attached MP4/MOV/audio or a timed SRT/VTT/JSON transcript. Prefer available video-understanding tools for inspecting a supplied video. Use the local helper for a repeatable, private, timecoded speech transcript: resolve the existing offline Whisper runtime (`doctor`), then run `transcribe FILE` or `captions FILE`. No paid service is necessary. A public URL is not permission to access private files or bypass login, and do not fetch protected music from external sources. `transcribe-link URL --authorized-speech` is an optional direct download route only when the user confirms the linked content is authorized for download and contains no protected music being fetched. It uses a temporary file, no cookies and no account credentials. Do not use it just because another creator's Reel is public.
3. If captions are burned into the video, inspect enough sequential frames to read each actual cue and note the time range; label it on-screen text rather than verified speech unless corroborated with audio. Verify low-confidence words, proper names, numbers, accents and language switches by listening when available. Mark uncertain words as unclear; do not fill gaps by imitation. If authentic audio/subtitles are inaccessible, report the reason and ask for the original video, audio or captions. Do not claim a transcript from a metadata-only response.

## Interpret and deliver

For the available source, identify the link, language, duration if known, which parts were actually inspected, and evidence type (audio transcription, visible subtitles, supplied captions or post description only). Provide timecoded spoken text for owned/authorized material or a non-reproducing summary with brief supporting excerpts for other creators' public material. Keep visual observations separate. Explain hook, audience tension, curiosity or promise, argument/story beats, proof, pivots, payoff, actual CTA, and where the viewer may stop watching as a hypothesis, not a measured retention fact. If requested, note editing and on-screen hooks separately. Never manufacture metrics.

For an adaptation, read `../lehari-content-principles/SKILL.md` and `../ig-reel/SKILL.md` when available. Adapt the underlying idea or rhetorical technique, not the author's distinctive wording. Ground the new spoken script in the user's own experience, language and verified facts; keep source claims attributed. Provide an original spoken script (one continuous teleprompter block if requested), optional alternate hooks, timed beats, and one CTA. Do not post, send messages, or upload private media to external providers without separate authorization.

## Local commands

Run from this skill directory or use the absolute path. `doctor` finds a pre-existing compatible Python and model; it does not download anything or install packages. For an explicit local model use `--model PATH` with the `transcribe` command or set `LEHARI_WHISPER_MODEL`. The helper prints JSON with a clear evidence status, language and timecoded segments, when available. The optional sibling `lehari-instagram-growth/scripts/setup_reel_speech.py` can prepare an offline model when dependency installation and network access are separately permitted. Prefer a compatible Python 3.11/3.12 environment. The helper never auto-installs or auto-downloads a model.

```bash
python3 scripts/reel_script.py doctor
python3 scripts/reel_script.py probe 'https://www.instagram.com/reel/SHORTCODE/'
python3 scripts/reel_script.py captions-link 'https://www.instagram.com/reel/SHORTCODE/' --language en
python3 scripts/reel_script.py captions captions.srt --language sr
python3 scripts/reel_script.py transcribe my-reel.mp4 --language sr
# Only for a confirmed authorized spoken clip, without protected music:
python3 scripts/reel_script.py transcribe-link 'https://www.instagram.com/reel/SHORTCODE/' --authorized-speech --language en
```
