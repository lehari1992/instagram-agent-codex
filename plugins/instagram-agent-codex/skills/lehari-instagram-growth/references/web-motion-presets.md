# Web motion effects for Reels

Use these presets for a short accent, cover, product visual, or brand outro. They work on the Reel timeline with the saved [brand profile](brand-profile.md). Each cue supports `panel` for full, top, bottom, left, or right, and `region` for a custom position. A cue can use timestamps or `when` with a word-timed transcript. Give the spoken content and any call to action room to breathe.

| Preset | Result | Controls |
| --- | --- | --- |
| `orbit-object-3d` | A rotating, lit 3D form with a shadow and a floor reflection | `value` sets turns over the cue. Add `title` or `subtitle` for an optional label. |
| `refract-glass` | A rounded glass panel that softly blurs and bends the footage underneath it | `value` sets optical strength from 0 to 1. Provide short `title` and `subtitle` text for a card. Place it over texture or detail so the refraction is visible. |
| `flow-gradient` | A moving gradient set to the palette | `value` sets blend from 0 to 1. Use a low blend for footage or full blend for a graphic. |
| `chrome-logo` | An animated chrome surface inside a logo silhouette | Set `assets` to one transparent PNG, or use `title` for a typographic logo. Set `value` from 0 to 1 for the amount of liquid motion. |

For a sample with four separate moments, save this as `web-motion.json` next to a clip at least 11 seconds long. Replace the example text, and add `"assets": ["my-logo.png"]` to the final cue if you provide a logo.

```json
{
  "typography": "reference",
  "layers": [
    {"effect":"orbit-object-3d","start":0,"end":2.6,"panel":"top","value":0.8,"title":"Form in motion"},
    {"effect":"refract-glass","start":2.6,"end":5.3,"region":[0.12,0.48,0.76,0.38],"value":0.65,"title":"New message","subtitle":"See the detail through the glass"},
    {"effect":"flow-gradient","start":5.3,"end":8.1,"panel":"top","value":0.7,"title":"A change of pace"},
    {"effect":"chrome-logo","start":8.1,"end":10.8,"panel":"full","value":0.55,"title":"YOUR LOGO","subtitle":"Brand outro"}
  ]
}
```

```bash
python3 scripts/reel_presets.py plan phone-clip.mp4 web-motion.json
python3 scripts/reel_presets.py render phone-clip.mp4 web-motion.json web-motion.mp4
```

The four linked web projects have their own APIs, licenses, and browser requirements. The [asset library](asset-library.md) records those sources and their use in web projects. The Reel versions render original artwork and effects in the local editor. [Cindy Zhu’s guide](https://cindyzhu.com.au/guides/4-github-design-repos)
