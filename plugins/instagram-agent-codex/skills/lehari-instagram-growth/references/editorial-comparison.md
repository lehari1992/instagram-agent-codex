# Editorial portrait edits and before/after review

Start with the real wording and footage. Trim the shot and choose a small number of spoken beats where emphasis, a close-up, a sound cue, or an illustrative cutaway helps the story. Use the [creator's brand](brand-profile.md) for the palette and typography. Keep the comparisons and the finished Reel as separate MP4 exports when both are requested.

| Technique | IG Master control |
| --- | --- |
| Smaller original card beside a larger finished card, with room below for an editable CTA | `reel_compare.py` with `--layout staggered` |
| Framing that moves closer on a spoken beat, with soft exposure shaping and a darker base for light text | `cinematic-portrait`, with `value` for punch-in percentage and `labels` such as `['warm', 'texture']` |
| Small lead-in followed by a bold keyword or number | `kinetic-caption`, with `subtitle` and `title` |
| Selected words revealed in sequence, glow or high-contrast backing, movement away from the face | `kinetic-caption` with `labels` such as `['glow', 'auto']` or `['block', 'lower']` |
| An illustrative insert with foreground objects, background defocus, parallax, and a dotted connector | `story-cutaway` with up to three optional owned inputs in hero, supporting, background order |
| Timing and accents on the spoken phrase | Layer `when` with a word-timed transcript, or exact start/end and optional `sfx` events |

`cinematic-portrait` supports warm, neutral, and cool grades. Texture behind a subject depends on a person matte. For a clip with no usable matte, the grade, bottom fade and punch-in still work. `kinetic-caption` supports glow, block, and plain looks and auto, left, right, or lower placement. For everyday comprehension, keep a complete caption pass or use a series of cues that cover the words. Use supplied footage or graphic assets when they communicate the idea. The cutaway has original renderable fallback graphics as a starting point.

```json
{
  "typography": "reference",
  "transcript": "transcript.json",
  "layers": [
    {"effect":"cinematic-portrait","start":0,"end":3.2,"value":14,"labels":["warm","texture"],"depth":0.25},
    {"effect":"kinetic-caption","when":"stigla je poruka","duration":1.7,"title":"PORUKA","subtitle":"Stigla je","labels":["glow","auto"]},
    {"effect":"story-cutaway","start":3.25,"end":6.2,"title":"SJUTRA ODGOVARAM","assets":["message-card.png","calendar.png"],"sfx":[{"sound":"swoosh","offset":0.10,"gain_db":-13}]}
  ]
}
```

### Review with the same clock

For two outputs already matched to the same timing, run:

```bash
python3 scripts/reel_compare.py original-look.mp4 final-edit.mp4 before-after.mp4 \
  --cta "Od snimka do gotovog Reela" --brand instagram-workspace/brand.json
```

If the edit was built with trims of a single original, pass `--timeline timeline.json` and give the original recording as the first argument. A review can use `--edited-in`, `--original-in`, and `--duration` to align a chosen window. Use `--layout balanced` for equally sized panels, `--audio original` for the original program, or `--audio silent` for a muted preview. Choose `--original-label` and `--edited-label` for your language. The timeline alignment covers the source trims. For speed ramps, first prepare an original-look clip with the same retiming and compare the resulting pair. Review a frame before and after cuts and make sure both views represent the same spoken moment.

The public editing reference shows the comparison layout and the finished cut. Apply its techniques to the creator's own clip and visuals. [Before/after Reel by mahdiology.edit](https://www.instagram.com/reels/DdM89KRMPBJ/)
