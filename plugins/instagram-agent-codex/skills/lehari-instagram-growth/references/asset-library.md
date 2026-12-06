# Asset library for IG Master Plugin - Codex - LeHari

Start with the creator’s footage, saved brand profile, and built-in tools. Choose an external tool when it provides a specific edit or check the current project needs. The [machine-readable catalog](../assets/asset-library.json) records each source, license, and integration route.

## Use the tools already in LeHari

| Task | Entry point |
| --- | --- |
| Inspect a phone clip and get timed speech and frame samples | [Reel intake](intake.md) |
| Choose the creator’s type, colors, caption language, and cue density | [Brand profile](brand-profile.md) and [bundled font licenses](../assets/fonts/SOURCES.md) |
| Lay out speaker, B-roll, and comparison shots | [Timeline](timeline.md), [split layouts](split-edit.md), and [before/after comparison](editorial-comparison.md) |
| Add kinetic titles, blur, masks, and layered graphics | [56 base presets](presets-56.md), [four Studio presets](studio-motion.md), [three story presets](story-cues.md), [three editorial presets](editorial-comparison.md), and [four design presets](#design-effects-from-cindy-zhu) |
| Sync dialogue cues, message cards, clicks, and other accents | [Story cues and locally synthesized audio](story-cues.md) |
| Review and return a finished vertical MP4 | [Mobile editing and export](mobile-workflow.md) |

Use `python3 scripts/reel_presets.py catalog --all` from the skill directory to look up the 70 visual presets. The eight bundled font families have their own upstream licenses. The examples for charts, follow badges, and message cards should use the creator’s actual words or clearly labeled illustrative content. [Effect analysis](preset-analysis.md)

## Design effects from Cindy Zhu

In *4 GitHub repos for insane design effects (with Claude Code)*, Cindy Zhu shows four libraries for interactive web graphics. The LeHari presets below render original versions of those effects into a Reel. Her demo also shows Three.js Journey as a learning resource for 3D. [Instagram Reel](https://www.instagram.com/reel/DdrK2xeJY15/) · [Cindy’s written guide](https://cindyzhu.com.au/guides/4-github-design-repos) · [Three.js Journey](https://threejs-journey.com/)

| Project | What the upstream library does | LeHari preset |
| --- | --- | --- |
| React Three Fiber · MIT | Renders Three.js scenes in React using `<Canvas>` and `useFrame` for per-frame updates. Match the package version to the project’s React version. | Use `orbit-object-3d` for an orbiting object in the video composition. [Repository](https://github.com/pmndrs/react-three-fiber) · [License](https://github.com/pmndrs/react-three-fiber/blob/master/LICENSE) |
| Liquid Glass JS · MIT | Adds refractive glass, blur, and edge distortion to HTML via its vanilla JavaScript `Container` and `Button` classes. The setup uses `html2canvas`. | Use `refract-glass` for a moving glass card over the footage. [Repository and API](https://github.com/dashersw/liquid-glass-js) · [License](https://github.com/dashersw/liquid-glass-js/blob/main/LICENSE) |
| ShaderGradient · MIT | Creates moving WebGL gradients with `ShaderGradient` inside `ShaderGradientCanvas`. React projects can install `@shadergradient/react`. | Use `flow-gradient` for an animated color field behind or alongside the presenter. [Repository and license](https://github.com/ruucm/shadergradient#license) |
| Liquid Logo by Paper · PolyForm Shield 1.0.0 | Turns a transparent logo into animated liquid metal using Paper Shaders. The standalone app has competition terms. Review the license for each package version if you use the upstream app or library. | Use `chrome-logo` with an approved logo for a liquid-metal reveal. [Repository](https://github.com/paper-design/liquid-logo) · [App license](https://github.com/paper-design/liquid-logo/blob/main/LICENSE) · [Separate Paper Shaders project](https://github.com/paper-design/shaders) |

## Choose a GitHub workflow by task

| Task | Tool | How to use it with LeHari |
| --- | --- | --- |
| Build a custom product demo, UI animation, or motion card | **HyperFrames** · Apache-2.0 | Use the official Codex plugin and its authoring, registry, and CLI skills. Render the graphic as a short clip for the LeHari timeline. The local workflow needs compatible Node.js, Chromium, and FFmpeg. Check individual registry assets and third-party notices. [Codex plugin](https://github.com/openai/plugins/tree/main/plugins/hyperframes) · [HeyGen instructions](https://github.com/heygen-com/hyperframes/blob/main/docs/guides/with-codex.mdx) · [License](https://github.com/heygen-com/hyperframes/blob/main/LICENSE) |
| Reuse a React composition, build a data animation, or export an editable timeline | **Remotion** · MIT plugin, separate renderer terms | Use the official plugin in its project, then bring the render into LeHari. Verify eligibility for the installed Remotion version and intended automation. The current terms offer free commercial use to eligible individuals and small organizations, including for-profit organizations with up to three employees. [Codex plugin and license](https://github.com/remotion-dev/codex-plugin/blob/main/LICENSE) · [Renderer license](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md) · [Pricing and eligibility](https://www.remotion.dev/docs/license/pricing) |
| Compare alternate takes or review a specialist talking-head workflow | **Video Edit** · Apache-2.0 | Use in a separate local project with its documented dependencies. Its best-take selection, face-aware overlays, and quality checks can inform the edit. Review its optional downloads and integrations before running them. Carry the selected cut or timecodes into LeHari. [Repository and setup](https://github.com/yerinsabraham/video-edit-skill) · [License](https://github.com/yerinsabraham/video-edit-skill/blob/main/LICENSE) |
| Probe media, cut picture and sound, or burn captions | **FFmpeg / ffprobe** · LGPL-2.1-or-later baseline, GPL with applicable options | Use the LeHari renderer’s system executables. Confirm the installed build has the required codecs and subtitle filters. Check the build’s terms separately if shipping binaries. [Repository](https://github.com/FFmpeg/FFmpeg) · [FFmpeg licensing](https://ffmpeg.org/legal.html) |
| Transcribe and align captions and speech cues | **faster-whisper** or **whisper.cpp** · MIT code | Prefer LeHari’s pinned faster-whisper setup. If using whisper.cpp in a separate environment, convert the transcript to LeHari’s expected word timestamps and review names, accents, and timing. Check the selected model separately. [faster-whisper](https://github.com/SYSTRAN/faster-whisper) · [License](https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE) · [whisper.cpp](https://github.com/ggml-org/whisper.cpp) · [License](https://github.com/ggml-org/whisper.cpp/blob/master/LICENSE) |
| Render styled captions or layer graphics behind a subject | **libass** · ISC, and **OpenCV Zoo PP-HumanSeg** · Apache-2.0 | Use a libass-enabled FFmpeg build for ASS captions. LeHari’s optional pinned human-segmentation model supplies the person matte. Inspect caption wrapping and the edges around hair, hands, and motion. [libass](https://github.com/libass/libass) · [License](https://github.com/libass/libass/blob/master/COPYING) · [PP-HumanSeg model notes and license](https://github.com/opencv/opencv_zoo/blob/main/models/human_segmentation_pphumanseg/README.md) |
| Find existing cuts or propose a pause trim | **PySceneDetect** · BSD-3-Clause, and **Auto-Editor** · Unlicense | Use PySceneDetect for scene boundaries, or use Auto-Editor for a silence-based first pass and timeline export. Review pauses against the story, then align captions and sound cues to the chosen cut. [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) · [License](https://github.com/Breakthrough/PySceneDetect/blob/main/LICENSE) · [Auto-Editor](https://github.com/WyattBlue/auto-editor) · [License](https://github.com/WyattBlue/auto-editor/blob/master/LICENSE) |
| Match measured dialogue loudness across clips | **ffmpeg-normalize** · MIT | Use for an optional loudness pass and compare it with the original mix. Audition the result after adding music and effects. The tool needs a compatible FFmpeg build. [Repository](https://github.com/slhck/ffmpeg-normalize) · [License](https://github.com/slhck/ffmpeg-normalize/blob/master/LICENSE.md) |
| Add simple interface symbols to a motion graphic | **Lucide** · ISC with upstream Feather notices | Choose individual icons such as a message, phone, or check mark. Keep notices with source assets you redistribute and use the creator’s approved files for brand marks. [Repository](https://github.com/lucide-icons/lucide) · [License](https://github.com/lucide-icons/lucide/blob/main/LICENSE) |

## Creator references

Vibha Ramprakash’s own setup page lists these resources. Use them to study visual treatment, pacing, and shot structure. The linked license files specify PolyForm Noncommercial 1.0.0. The setup README describes broader use, so obtain explicit permission from the author before using these files in a commercial project. [Author’s published setup](https://github.com/Vibha-Ramprakash/claude-video-editor-setup) · [Setup license](https://github.com/Vibha-Ramprakash/claude-video-editor-setup/blob/main/LICENSE)

| Reference | Study | Source |
| --- | --- | --- |
| Claude Video Effects | The visual role of an orbit, spotlight, a split headline, or frosted card | [Catalog](https://github.com/Vibha-Ramprakash/claude-video-effects) · [License](https://github.com/Vibha-Ramprakash/claude-video-effects/blob/main/LICENSE) |
| Claude Caption Styles | Word emphasis, caption rhythm, and readability | [Repository](https://github.com/Vibha-Ramprakash/claude-caption-styles) · [License](https://github.com/Vibha-Ramprakash/claude-caption-styles/blob/main/LICENSE) |
| Claude Motion Styles | How to describe entry, easing, hold, and visual hierarchy | [Repository](https://github.com/Vibha-Ramprakash/claude-motion-styles) · [License](https://github.com/Vibha-Ramprakash/claude-motion-styles/blob/main/LICENSE) |
| Fable Video Editing Guide | How an editor can ask for footage review, direction, and a revision | [Repository](https://github.com/Vibha-Ramprakash/fable-video-editing-guide) · [License](https://github.com/Vibha-Ramprakash/fable-video-editing-guide/blob/main/LICENSE) |
| Remotion Cinematic Skill | Story progression from problem to product proof and payoff | [Repository](https://github.com/Vibha-Ramprakash/remotion-cinematic-skill) · [License](https://github.com/Vibha-Ramprakash/remotion-cinematic-skill/blob/main/LICENSE) |

## Bring an asset into an edit

1. Inspect the footage and transcript first. Pick tools by the beats they serve, such as a headline on the hook or a product inset on the proof.
2. Work with tools available in the current execution environment. Check the upstream requirements and license for new runtimes, models, registry components, fonts, and assets.
3. Keep a source URL, version, and license with any external asset you choose to reuse. Source fonts, footage, logos, and music from the creator or an authorized source. Use provider upload workflows when the creator authorizes that transfer.
4. Render a short preview before applying a new tool to the entire edit. Bring the useful clip, asset, or timecodes into the LeHari timeline. Preserve the dialogue and review caption timing, face clearance, sound levels, and vertical framing in the final MP4.
