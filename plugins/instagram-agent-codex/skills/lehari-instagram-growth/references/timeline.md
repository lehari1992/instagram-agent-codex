# Build a Reel timeline

Use the timeline editor for an opening take, cutaways, product or project photos, and a closing clip. Keep a clean copy of the original recording and save each edit as a separate manifest. Use FFmpeg and ffprobe with H.264 and AAC support.

```bash
python3 /path/to/reel_timeline.py plan reel-edit.json
python3 /path/to/reel_timeline.py render reel-edit.json reel-cut.mp4
python3 /path/to/reel_studio.py review reel-cut.mp4 reel-check.png
```

Use `plan` to check source files and duration before rendering. The output is a 1080 × 1920, 30 fps MP4 with stereo audio. The renderer writes to a new filename. The original clips and images can stay in place. Relative media paths start at the manifest's folder, so the edit can travel with its footage.

## Example edit

```json
{
  "clips": [
    {"file": "footage/opening.mp4", "start": 1.2, "duration": 8.0},
    {"file": "footage/example.mov", "start": 0.5, "duration": 12.0, "fit": "contain"},
    {"file": "footage/closing.mp4", "duration": 4.0}
  ],
  "overlays": [
    {"file": "footage/factory.mp4", "start": 0.5, "at": 4.0, "duration": 2.5},
    {"file": "footage/diagram.png", "at": 12.0, "duration": 3.0, "placement": "upper-left"}
  ],
  "voiceover": {"file": "audio/pickup.wav", "at": 21.0, "duration": 2.0},
  "music": {"file": "audio/background.mp3", "gain_db": -20, "loop": true, "duck": true}
}
```

| Field | How it works |
| --- | --- |
| `clips` | Required. Joins video clips in order. Each source's audio goes with its cut. A clip without audio gets silence. |
| `overlays` | Optional. Adds video or a still image over the existing picture and preserves the main sound. Placement defaults to `full`. Inset placements are `upper-left` and `upper-right`. The last listed overlay wins where they overlap. |
| `voiceover` | Optional. Mixes one recording with the timeline sound. To replace an original take's sound, set that clip's `mute` to `true` before adding the recording. |
| `music` | Optional. Mixes one background track. Default level is `-18` dB. Set `loop` to repeat it and `duck` to lower it when the main sound and voice are present. |

Time values are seconds. `start` seeks within the source. `at` places an overlay or audio track in the final cut. `duration` limits the source selection and is required for still images. The editor rounds timeline durations and placement to the nearest 30 fps frame. A clip defaults to the rest of its source. Audio defaults to the shorter of the source or available timeline. Looped music can fill the timeline. Overlays and tracks must fit within it. Clips support `gain_db` between −60 and +12. Set `fit` to `contain` to keep the whole frame with padding. The default `cover` fills the frame with a centered crop.

## Combine the timeline with effects

For a face-tracked effect that belongs to one talking-head clip, render the effect on that source first. Use the resulting MP4 as the clip's `file`, then assemble the rest of the timeline. For effects that should follow faces across the final edit, assemble the entire edit first and use that output for tracking. Review the first frame of each cut and inspect tracking at scene changes. Use the Reel studio for titles or captions after assembling the cut.
