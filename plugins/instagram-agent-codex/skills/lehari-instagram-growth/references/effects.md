# Time and place original LeHari effects

The effects renderer uses FFmpeg with libass and H.264. It works on a finished cut and keeps its first audio track. Run it after the simple editor, timeline, or split stage. Run face-aware effects on individual source clips earlier in the workflow.

```bash
python3 /path/to/reel_effects.py catalog
python3 /path/to/reel_effects.py plan reel-cut.mp4 effects.json
python3 /path/to/reel_effects.py render reel-cut.mp4 effects.json reel-finished.mp4
python3 /path/to/reel_studio.py review reel-finished.mp4 final-review.png
```

## Choose an area per effect

Use `panel` to select `full`, `top`, `bottom`, `left`, or `right`. Each effect can use a different placement. The optional project default applies only to effects without individual placement. For custom areas use `region` with normalized `[x, y, width, height]` from the upper-left corner. Leave at least 15% of the frame's width and height. Choose either a panel or a region for one effect. Text and graphics are clipped to the chosen area. A regional color grade also stays in its own area.

Use “show it above me” to select top or use the split editor to put example footage above the presenter. A top panel on an effects layer alone leaves the source footage in place.

```json
{
  "preset": "lehari",
  "layers": [
    {"effect":"headline","start":0,"end":2.8,"text":"One invoice detail to check","panel":"top"},
    {"effect":"lower-third","start":0.6,"end":2.8,"text":"LeHari","detail":"Sourcing notes","panel":"bottom"},
    {"effect":"proof-card","start":3,"end":6,"text":"Match the names","detail":"Invoice and company registration","region":[0.04,0.09,0.58,0.55]},
    {"effect":"edit-board","start":6,"end":9,"text":"The check in three steps","labels":["Invoice","Registry","Match"],"panel":"top"}
  ]
}
```

| Effect | Inputs | What it adds |
| --- | --- | --- |
| `headline` | `text` | Opening title with a short entrance |
| `lower-third` | `text`, `detail` | Speaker, quote, or source information |
| `proof-card` | `text`, `detail` | A focused fact or evidence card |
| `metric-card` | `value`, `text` | A large figure and its meaning |
| `checklist` | `text`, `items` | Up to four checks that reveal on selected beats |
| `word-captions` | `words` | Short caption phrases with the current word highlighted |
| `progress` | Timing only | A bar that fills through the chosen interval |
| `glow-title` | `text` | Large glowing italic type for an emphasis beat |
| `floating-notes` | `labels` | Up to four translucent cards revealed in sequence |
| `edit-board` | `text`, `labels` | Timeline-style diagram with a moving playhead |
| `grade` | `look` | `warm`, `cool`, or `mono` for a time and region |

For checklist items use objects like `{"at":3.2,"text":"Verify the beneficiary"}`. For word captions use ordered objects like `{"start":0.6,"end":0.88,"text":"verify"}`. Word intervals use the final edit clock. Rebase them after trimming or cutting. Color presets are `lehari` (navy and orange), `paper` (warm white and rust), and `after-dark` (plum and lilac). Inspect actual frames for face position, legibility, and Instagram safe zones.
