# Split-screen Reel

The default layout puts the presenter in the bottom half of a 1080 × 1920 Reel and the examples in the top half. Each pane is 1080 × 960. Only the presenter's source audio plays. Each visual example can be a clip, recording, or still from the project.

Set `position` to `top`, `bottom`, `left` or `right` to move the examples. The presenter occupies the opposite half. Side-by-side panes are 540 × 1920. Omit `position` for the top example pane.

## Manifest

Create a JSON file next to the footage or use absolute local paths.

```json
{
  "presenter": {
    "file": "presenter.mp4",
    "in": 0.5,
    "out": 12.5,
    "fit": "cover",
    "anchor": [0.5, 0.28]
  },
  "position": "top",
  "gap": "presenter",
  "examples": [
    {
      "file": "screen-recording.mp4",
      "start": 0,
      "end": 4,
      "in": 1,
      "fit": "contain"
    },
    {
      "file": "subject-effect.mp4",
      "start": 4,
      "end": 8,
      "fit": "cover",
      "anchor": [0.5, 0.35]
    },
    {
      "file": "before-after.png",
      "start": 8,
      "end": 12
    }
  ]
}
```

The presenter's `in` and `out` are optional source timestamps. Example `start` and `end` are output times after the presenter has been trimmed. Use optional example `in` to skip part of its own source. Stills need no source trim. Example ranges cannot overlap. The editor snaps ranges to the nearest frame at 30 fps.

Choose `contain` to keep an entire screen recording. Choose `cover` to fill its pane and optionally set the horizontal and vertical crop anchor from 0 to 1. The presenter defaults to `cover` and `[0.5, 0.30]` to favor the upper part of portrait footage. Examples default to `contain`. Unoccupied example ranges use a neutral navy panel by default. Use `"gap": "presenter"` for a synchronized duplicate of the presenter in those ranges. The `top` key is an alias for `examples` in the default layout.

## Render and review

```bash
python3 /path/to/reel_split.py plan split.json
python3 /path/to/reel_split.py render split.json split.mp4
python3 /path/to/reel_studio.py review split.mp4 split-review.png
```

Watch the changeovers and check that the presenter's face stays framed while on-screen text remains legible. Use effects confined to the example pane for additional cards or graphics. This command outputs a local H.264 MP4.
