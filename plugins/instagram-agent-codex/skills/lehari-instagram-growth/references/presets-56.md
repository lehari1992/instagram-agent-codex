# LeHari 56 motion presets

Use the original motion preset pack when a creator references any of the 56 effect names, asks for face-aware motion, or wants to combine several timed edits. Keep the existing Reel studio, split clip editor, typography effects and Trial Reel workflows available for their usual jobs.

Use `catalog --all` for the Studio and story presets as well. Apply project or per-layer `typography`, `motion`, and `depth` controls using [the Studio guide](studio-motion.md). Use [story cues and sound](story-cues.md) to time graphics and audio together.

Each entry in [the effect analysis](preset-analysis.md) describes the viewer job and editing decision. To inspect the executable names and capabilities use `reel_presets.py catalog` or `catalog --effect orbit`. The names in `effect` fields are lookup aliases shared with the reference examples. The compositions and implementation are LeHari originals. The inspiration catalog and current license are public. [Reference catalog](https://github.com/Vibha-Ramprakash/claude-video-effects#the-56-effects) · [Reference license](https://github.com/Vibha-Ramprakash/claude-video-effects/blob/main/LICENSE)

## Make a local render

Python needs Pillow, plus FFmpeg and ffprobe. For face-aware layers, use the speech environment with OpenCV and Pillow. If needed, run `python3 setup_reel_speech.py --with-face` and use the returned interpreter. Install the optional OpenCV Zoo model with `python3 reel_preset_tracking.py setup` when the effect needs the subject in front of the graphics. Setup fetches a pinned public model. Rendering and tracking use only local files. The renderer reports actual tracking and matte coverage. Missing coverage uses safer layout/fallback geometry. [OpenCV Zoo PP-HumanSeg](https://github.com/opencv/opencv_zoo/tree/main/models/human_segmentation_pphumanseg)

```bash
python3 /path/to/reel_presets.py catalog
python3 /path/to/reel_presets.py plan input.mp4 effects.json --width 540
python3 /path/to/reel_presets.py render input.mp4 effects.json finished.mp4
```

```json
{
  "palette": "lehari",
  "transcript": "intake/transcript.json",
  "layers": [
    {"effect":"lineup","start":0,"end":2,"panel":"top","labels":["Plan","Snimak","Rezultat"]},
    {"effect":"backdrop-word","when":"prva ideja","duration":1.6,"title":"IDEJA","panel":"full","lead":0.1},
    {"effect":"broll-split","start":8,"end":11,"panel":"top","assets":[{"file":"detalj.mov","in":1.1}],"title":"Detalj"},
    {"effect":"liquid-glass-graph","start":11,"end":14,"region":[0.06,0.09,0.54,0.43],"points":[12,11,18,25],"value":25},
    {"effect":"speed-ramp","start":18,"end":19.2,"speed":2.5}
  ]
}
```

- Use numeric `start` and `end` in the final source cut, or `when` and `duration` against a transcript containing word timestamps. `occurrence` starts at one. A positive `lead` starts the graphic before the phrase. Realign captions after retiming.
- Place each effect in `full`, `top`, `bottom`, `left`, `right` or a custom normalized `region`. Layers stack in manifest order. Full-frame use is best for physical zoom, freeze, picture split, and reframing. Partial regions localize effects to a pane.
- Specify original or approved PNG, JPG, WebP or video assets. Video inserts play in the supporting pane for up to 15 seconds, preserving original program audio. The final sample holds if the source insert has ended.
- Put observed numbers in `value` and series in `points`. Missing figures have no generated statistics. Use labels for the steps, messages, or cards the story really needs. Treat a chart with illustrative numbers as a demo and label it.
- `speed-ramp` speeds picture and sound within its source range in several steps, with pitch-preserving audio. Set `retime:false` for visual motion with the original timeline intact. `wave-trim` displays a measured waveform and illustrates gaps. Use the separate timeline editor for actual silence or dialogue cuts.
- Run subject replacements early, then separate captions with the existing editor after any speed change. For a talking-head Reel use one effect at the hook and one to three more on meaningful beats, and inspect the preview for faces, text, audio and user-supplied numbers.
