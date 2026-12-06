# Brand setup for Reel edits

At the start of the first Reel editing project, look for a saved profile at `instagram-workspace/brand.json` or an explicitly attached profile. If one exists, validate it and use it. If the creator already provided preferences in the conversation, use those answers. Ask for missing preferences together, once, before editing the first Reel. Keep the questions short enough to answer from a phone.

1. What is your brand called and who watches your videos?
2. Which two or three brand colors should I use? Send HEX codes, a logo or reference, or describe the colors.
3. Which fonts should I use for headlines and captions? Give a name or describe the look.
4. How much editing feels like you? Choose **minimal**, **balanced**, or **bold**. If you have a preferred caption language or sound level, include it.

If the creator says to skip, needs a quick edit, or supplies sufficient direction in the brief, start with their preferences and balanced defaults for the remaining choices. Inspect the footage while waiting for an answer when possible. Use speech and the user's instructions to choose the caption language. `voice` can capture tone, pacing, and sound preferences in plain language. Keep profile details scoped to the creator's project. Apply a one-off override to the current cut. Save a change when the creator asks to update the brand settings. If the project won't be available in the next chat, provide the profile to reuse there.

## Use a saved profile

Color keys are `bg`, `ink`, `accent`, `muted`, and `secondary`. Use six-digit HEX values. Keep text and backgrounds readable on a small screen. Confirm inferred colors when a logo or image contains several plausible palettes. If a requested typeface is missing, offer the closest bundled family and state the substitute when delivering the edit.

Typeface roles are `heading`, `body`, `caption`, `serif`, `italic`, `mono`, and `marker`. Available families include Anton, Archivo Black, Inter, Instrument Serif, Montserrat, Permanent Marker, Playfair Display, and Space Mono. Use the creator's chosen caption font when adding new captions. In the preset renderer, branded colors apply to palette-driven artwork and some designs keep their own colors. Use the closest palette-driven preset if a precise brand match matters. Review new captions and graphics on a phone-sized preview.

| Profile intensity | Cue suggestions |
| --- | --- |
| `minimal` | Up to four suggestions per rolling minute. Space cues farther apart and keep one quieter sound per suggestion. |
| `balanced` | Up to eight suggestions per rolling minute. Use sound for story beats and visible actions. |
| `bold` | Up to twelve suggestions per rolling minute when suitable phrases are present. Cue spacing and overlap checks still apply. |

Use the chosen intensity as an editorial direction for manual cuts as well. For minimal, focus on the hook, captions, and one or two accents. For bold, mix motion, sound, and layout changes at story beats. Check clarity and pacing against the clip.

```bash
python3 scripts/reel_brand.py show instagram-workspace/brand.json
python3 scripts/reel_studio.py render clip.mp4 branded.mp4 --brand instagram-workspace/brand.json --hook "Opening line" --captions captions.srt
python3 scripts/reel_presets.py story clip.mp4 transcript.json cues.json --brand instagram-workspace/brand.json
python3 scripts/reel_presets.py render clip.mp4 cues.json final.mp4
```

A story plan made with `--brand` records a relative reference to the profile. When creating a manifest by hand, add `"brand": "instagram-workspace/brand.json"` if that is its location relative to the manifest. Plan and render also accept an explicit `--brand` override. Move the profile along with the project if you change directories. For timings and sound choice, see [story cues and sound](story-cues.md).
