# Speech-triggered graphics and sound

Work from the final picture cut and its word-timestamp transcript. A sound can follow the beginning of the spoken phrase, the impact frame on a card, or the button click. Keep the voice in front. Use room for clean speech and place accents on pauses, transitions, or meaningful changes in the story.

| Spoken beat | Visual preset | Timing and audio |
| --- | --- | --- |
| “Javi mi se lik”, “javlja mi se čovjek”, “she messaged me” | `message-typing` | A notification hits near +0.20 s, typing dots pulse, then the first supplied label types on after +0.62 s. An optional second bubble enters at +0.86 s. |
| “Zvao me je”, “somebody called me” | `phone-alert` | The caller card pulses near +0.14 s, +0.48 s and +0.82 s. Start a `phone-ring` or `vibration` cue at the first pulse. |
| “Zapratio me čovjek”, “she followed me” | `follow-click` | Button animates from “Zaprati” to “Pratiš” with the click at +0.50 s. Supply `labels` in reverse for a confirmed unfollow. |

Use a descriptive message label such as “Stigla je poruka.” Show quoted text when the creator provides it or speaks it. Mark a hypothetical reply as a draft. Save a ringing phone for an explicit call in the story. Check numbers, proper names, and local variants against the recording before rendering.

## Generate a plan

```bash
python3 reel_presets.py story source.mp4 intake/transcript.json suggested.json
python3 reel_presets.py plan source.mp4 suggested.json
python3 reel_presets.py render source.mp4 suggested.json story-edit.mp4
```

`story` suggests phrase-anchored graphics and sound effects from English and Bosnian, Croatian, Montenegrin, or Serbian wording. Check the suggestions with the footage and adjust or add events using either word-level anchors or the final timeline. The CLI reports a suggestions count. An empty `layers` array in the saved project means there were no recognized cues. Add manual layers or sounds to an empty project before rendering. Use `--brand PROFILE.json` to apply the creator’s saved editing intensity.

```json
{
  "transcript": "intake/transcript.json",
  "typography": "reference",
  "layers": [
    {
      "effect": "message-typing", "when": "javlja mi se čovjek", "lead": 0.14, "duration": 2.0,
      "labels": ["Stigla je poruka"],
      "sfx": [
        {"sound": "notification", "offset": 0.2, "gain_db": -12},
        {"sound": "keyboard", "offset": 0.33, "duration": 0.68, "gain_db": -14}
      ]
    },
    {
      "effect": "follow-click", "when": "zapratio me", "lead": 0.5, "duration": 1.94,
      "labels": ["Zaprati", "Pratiš"],
      "sfx": [{"sound": "click", "offset": 0.5, "gain_db": -11}]
    }
  ],
  "sfx": [{"sound": "riser", "at": 18.2, "gain_db": -17, "duration": 0.9}]
}
```

A layer sound takes an `offset` from its visual start. A project sound takes `at` for a timestamp or `when` for a spoken phrase, plus an optional signed `offset`. Use `occurrence` for repeated phrases. The mix places sounds against the source clock and runs before any speed ramp, so picture and audio change speed together.

Available sounds are `click`, `swoosh`, `riser`, `crack`, `phone-ring`, `vibration`, `notification`, `keyboard`, `pop`, and `dismiss`. Each is synthesized locally. The telephone chime has its own tone and cadence. Run `python3 reel_sfx.py list` to inspect defaults or `python3 reel_sfx.py render keyboard keys.wav --duration 0.68` to audition a sound. Start around −12 to −18 dB gain under dialogue and adjust in the context of the rendered clip. Review the result with the captions, source voice, and existing sound effects.
