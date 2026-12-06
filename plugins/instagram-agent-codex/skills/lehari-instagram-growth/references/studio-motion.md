# Studio motion and typography

Choose an effect for a spoken hook, example, turning point, or CTA. Use a few words for a headline, plain wording for an on-screen message, and leave a readable hold between animated moves. For spoken Reels, attach large motions to speech beats and keep the persistent captions on their own layer.

| Preset | Use | Inputs |
| --- | --- | --- |
| `editorial-reveal` | Condensed title, then an italic line behind the presenter | Short `title`, optional `subtitle` and one small `labels` entry |
| `frosted-inbox` | Staggered cards with live, softened footage sampled under each card | Up to three short `labels`, optional `title` |
| `editorial-split` | Expanding magazine panel with the presenter reframed below | `title`, optional `subtitle` and one small `labels` entry |
| `contrast-stamp` | Brief motion and a warm monochrome grade around a key phrase | Short `title` and optional `subtitle` |

## Project settings

Set `typography`, `motion`, and `depth` for the whole project or override them on individual layers. Existing projects default to `classic` typography, `off` motion, and zero added depth. The four Studio effects use `reference` typography when the project has no typography setting. Effects retain their authored animation even with the extra motion profile switched off.

| Setting | Values | Behavior |
| --- | --- | --- |
| `typography` | `classic`, `reference` | Choose the legacy fonts or the bundled reference families |
| `motion` | `off`, `editorial`, `impact`, `whip`, `float` | Add eased entrance and exit motion with a vertical rise, a scale accent, a horizontal swipe, or a softer drift |
| `depth` | Number from `0` to `1` | Rack background focus in and out with a person matte |

For graphic layers, neighboring transform positions within each frame's shutter interval create directional motion blur. The graphic stays fully sharp at rest. Depth uses the available person matte and the actual pixels in the clip. Depth falls back to the source frame when no matte is available. Effects that change the whole shot can also have their own camera movement or grade. Render a timing preview, then check fine text, compositing around hair or hands, and the framing with captions.

```json
{
  "typography": "reference",
  "motion": "editorial",
  "layers": [
    {"effect": "editorial-reveal", "start": 0, "end": 2.6, "title": "FOLLOW BACK?", "subtitle": "je li obaveza?", "depth": 0.45},
    {"effect": "frosted-inbox", "start": 9.2, "end": 12.1, "labels": ["Stigla je poruka", "Sjutradan je nema"], "motion": "whip"},
    {"effect": "editorial-split", "start": 17.1, "end": 20.5, "title": "DRUGA SITUACIJA", "subtitle": "Zašto nijesam uzvratio?"}
  ]
}
```

The fonts include Inter for body and captions, Anton for condensed titles, Archivo Black for heavy display, Instrument Serif for high-contrast display and italics, Playfair Display for editorial text, Montserrat for geometric text, Space Mono for data or small labels, and Permanent Marker for handwritten annotations. Add captions separately with Inter from `assets/fonts`. See the [pinned font sources and licenses](../assets/fonts/SOURCES.md).

The motion treatment draws on short vertical edits with eased directional swipes, staggered text movements, and selective blur. [CapCut 2026 transition overview](https://www.capcut.com/help/capcut-transitions) · [Adobe text animation](https://helpx.adobe.com/after-effects/desktop/animating-text/text-animation/animating-text.html) · [Adobe motion blur and shutter settings](https://helpx.adobe.com/after-effects/desktop/animate-in-after-effects/assorted-animation-tools/assorted-animation-tools.html)
