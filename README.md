# LeHari IG 1.7.2 · Instagram Studio for ChatGPT Work and Codex

![IG Master Plugin, LeHari for Codex, with film frames and an editing waveform](docs/images/ig-master-cover.jpg)

[ChatGPT · LeHari IG 1.7.2 ZIP](https://raw.githubusercontent.com/lehari1992/instagram-agent-codex/main/downloads/LeHari-IG-ChatGPT-1.7.2.zip) · [Download the complete ZIP](https://github.com/lehari1992/instagram-agent-codex/archive/refs/heads/main.zip) · [Install](#install) · [Dashboard guide](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/radar.md)

**Šta da snimim danas?** Preuzmi ZIP, raspakuj ga i otvori projekat u Codexu ili instaliraj dodatak po uputstvu ispod. Za ChatGPT Work sa uvozom pojedinačnih vještina koristi prvi ZIP direktno kroz opciju za uvoz, bez raspakivanja. Nakon uvoza pozovi @lehari-ig. Otvaranje ZIP-a u običnom razgovoru samo po sebi ne instalira dodatak.

> Moj profil je @____. Bavim se ____. Želim više ____. Otvori LeHari IG, pronađi direktne i srodne profile, provjeri šta im prolazi i predloži mi jedan Reel za danas. Pokaži izvore, tri uvoda, kadrove, cijelu skriptu i šta da mjerim poslije 72 sata. Ne objavljuj ništa.

## New in 1.7.2 · Reel transcript

Use `$ig-transcript` to inspect real speech or captions from an accessible Instagram Reel, or transcribe a provided audio or video file offline. The ChatGPT single-skill package includes the same workflow under `@lehari-ig`. Public Instagram links may expose only the post caption; the skill never treats that as verified speech.

## New in 1.7.1 · Content writing

LeHari IG now has a dedicated **Content Principles** companion, based on the
independent [skill by Remy Gaskell](https://github.com/aiwithremy/content-principles).
Bring a real idea or a draft, develop original copy for one viewer, then turn it
into a shootable Reel. The writing is not limited to the hook-template library.

| Write | Produce | Learn |
| --- | --- | --- |
| Original hooks, scripts and social copy | Timing, on-screen text, shots, captions and brand edits | Compare actual retention, shares and actions |

Use the same companion for TikTok, Shorts, carousels, Stories, captions and
rewrites. No Instagram login is required for writing.

[Install and use the writing companion](#content-principles-companion) ·
[How the two skills work together](plugins/instagram-agent-codex/skills/lehari-content-principles/references/content-companion.md)

## Five views in 1.7

| Tab | What you get |
| --- | --- |
| Overview | Owner metrics, median, 10× target, share rate, watch time and skip rate where available |
| Competitors | Up to 50 handles, Meta Business Discovery or authorized imports, timestamps and coverage |
| Viral Radar | 3× / 5× / 10× filters against seven prior Reels per creator. Views and likes plus comments stay separate. Caption patterns need three authors. |
| What to Film Today | Ranked original ideas, proof checklist, script, source links and keyword gaps in the observed sample |
| Experiments | Matched A/B pairs, attributed inquiries, sales and measured retention from supplied records |

The live board shows actual reported steps and subprocesses. The portable report replays its log. ChatGPT can prepare ideas and render a report where execution and visuals are available. Local history updates rankings using labeled Reel outcomes. No separate paid analytics service, Virlo key or publishing access required. ChatGPT features, Meta permissions and device requirements vary. No promise of reach or sales.

Run from a private project, using an absolute path to the installed package in S. Python 3.10+ standard library is sufficient for analytics.

```sh
S=/path/to/lehari-instagram-growth
python3 "$S/scripts/radar.py" --username yourhandle
# Optional, after setting up your own Meta app and professional account
python3 "$S/scripts/insights_panel.py" --username yourhandle --connect
python3 "$S/scripts/daily.py" --username yourhandle
```

Follow the dashboard guide to create strategy.json, link outcomes and import public view counts. Business Discovery depends on account access and may omit views. The daily command runs once per invocation. Schedule it on your own device for recurring refreshes. A separate ChatGPT task can review the results when it has access. Never send access tokens in a chat. Keep the generated instagram-workspace private.

**Record on your phone, edit in ChatGPT Work, and get back a vertical Reel.** Attach a clip in a supported Work session, describe the edit, and review the finished MP4 in the conversation. The open-source Codex plugin includes **70 visual presets, 10 sound effects, and a brand setup that carries your choices from one edit to the next**.

I’m Haris Memić, an architect and creator based in Shenzhen. I built LeHari for the way I record. I pick up my phone, tell a story, and turn the best part into a Reel. I wanted to direct the edit in plain language and have the result feel like something I would post myself.

[Phone quick start](#edit-from-your-phone) · [Brand setup](#set-up-your-brand) · [Presets and sound](#presets-and-sound) · [Install](#install)

## Live Studio

Ask **“Open LeHari IG Studio, show progress, review my Reels and plan the next four weeks.”** All 14 workflows share a local activity board. On desktop the default browser can open a tab or window. Short jobs support **Replay log**. The board shows reported milestones and local subprocess outcomes. It cannot inspect private Codex internals or unrelated sessions. For an inline run say “no window”.

Download [LeHari-Studio-Demo.html](docs/LeHari-Studio-Demo.html) and open it locally to replay a recorded run without Python. GitHub displays the source by default.

Try the offline demo from the repository root with Python 3.10+ on a desktop. The supplied numbers are fictional.

```sh
S=plugins/instagram-agent-codex/skills/lehari-instagram-growth
python3 "$S/scripts/studio.py" "$S/assets/cycle.example.json" --title "LeHari IG · Demo"
```

Replace the sample with your JSON for real work. Ranking and review run concurrently before calendar generation. Look in the printed folder for index.html, rank.json, review.json and plan.json. Keep the folder private. Use --quiet on a server. The [Studio guide](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/studio.md) covers evidence checks, input fields, activity reporting and weekly decisions. The batch uses supplied observations and ideas. It does not publish, fetch private metrics or require a paid data provider.

## Edit from your phone

1. Open **ChatGPT → Work** and start a conversation with **IG Master Plugin - Codex - LeHari** available. The skill needs the actual video file in its editing environment.
2. Attach an **MP4 or MOV** with **Add photos & files**. If the recording does not appear in Photos, save it to Files and attach it there. If the session accepts ZIPs but rejects the video directly, put just that one video in a ZIP in Files and attach the ZIP.
3. Ask for the edit. For the first project, share your style preferences or write **“skip the setup and use balanced editing.”** You can describe changes just as you would to an editor.
4. Review the portrait preview or download the finished **1080 × 1920 H.264 MP4**. Continue in the same project to revise the cut or reuse your brand profile.

> Use IG Master Plugin - Codex - LeHari to edit this video as a Reel. Find the strongest spoken hook, tighten the pauses, keep my voice, and add captions. When I mention a message, show a typing bubble and a soft notification. When someone follows me, animate the Follow button. Keep it under 60 seconds and return the MP4 here.

On a supported phone workflow, the upload, edit instructions, review, and download happen in ChatGPT. The render runs in the Work execution environment. Direct video attachments and access to plugins and execution depend on the client, account, and workspace. Local Codex can render from an MP4 or MOV on your computer when a Work session cannot expose the file. Editing requires no Instagram sign-in. [ChatGPT Work on your phone](https://developers.openai.com/training/walkthroughs/working-on-your-phone) · [LeHari phone workflow](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/mobile-workflow.md)

## Set up your brand

The first time you edit in a project, the skill asks for the brand name and audience, colors, fonts, and editing intensity. You can also specify a caption language, describe the voice you use on camera, or provide a reference clip. Share the details you have and use defaults for the rest.

| Editing intensity | What it changes |
| --- | --- |
| **Minimal** | Fewer automatic callouts, more space between them, and quieter sound with one sound per suggested cue |
| **Balanced** | Story-led captions and graphics, with sound at meaningful beats |
| **Bold** | More opportunities for speech-triggered animation, with the same checks for clear timing and overlap |

LeHari saves the choices in the project’s `instagram-workspace/brand.json`. Use the same project or attach that profile when you start another editing session. Say **“Update my brand settings”** to change a preference. For a one-off edit, say **“Use minimal editing for this Reel only.”** The profile can set custom HEX colors and map the bundled fonts to headings, body text, and other supported typography roles. Some preset artwork uses its own fixed accents.

> My brand is Studio North. My audience is small business owners. Use warm white, charcoal, and #C45535 for accents. Use Anton for titles and Inter for body text. Captions in English. Keep the edits minimal and the sound quiet.

[Brand setup guide](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/brand-profile.md) · [Example brand profile](docs/examples/brand.json)

## Presets and sound

![Twelve actual LeHari preset outputs, including orbit, message typing, follow click, editorial split, refractive glass, animated gradient, and a chrome logo](docs/images/lehari-motion-presets.png)

The gallery shows real preset renders on an original illustrated demo. The **70 presets** include the original 56, four Studio looks, three speech-triggered story effects, three editorial presets, and four effects inspired by web motion.

| What you want on screen | Try |
| --- | --- |
| A title that moves with the first line | Editorial Reveal, Backdrop Word, Contrast Stamp, Headline Box |
| A clean layout with you and a visual example | Editorial Split, B-roll Split, Split Headline |
| A tracked presenter or camera-like movement | Subject Lock, Spotlight, Orbit, Slow Push, Speed Ramp |
| A product, screenshot, or data point in a card | Frosted Inbox, Carousel Spin, Phone Fan, Liquid Glass Graph |
| A message, incoming call, or follow on a spoken phrase | Message Typing, Phone Alert, Follow Click |
| Portrait grading, animated captions, or illustrative B-roll | Cinematic Portrait, Kinetic Caption, Story Cutaway |
| A rotating 3D object, refractive glass, a moving gradient, or a liquid-metal logo | Orbit Object 3D, Refract Glass, Flow Gradient, Chrome Logo |

Put graphics above or below the presenter, on either side, full-screen, or inside a custom region. The Studio adds motion blur, background defocus where a person matte is available, and eight bundled font families. The renderer can time a keyboard tap to text, a chime to a notification, or a click to the Follow button. It suggests cues from recognized English and common Bosnian, Croatian, Montenegrin, and Serbian phrases. Check the suggested cues against the recording before rendering.

The ten synthesized sounds are **click, swoosh, riser, crack, phone ring, vibration, notification, keyboard, pop, and dismiss**. They mix under the original audio. LeHari also supports assembled timelines, cutaways, voiceover, ducked music, and alternate hooks.

[Preset catalog and placement](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/presets-56.md) · [Studio effects](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/studio-motion.md) · [Speech and sound cues](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/story-cues.md)

## Compare the original with the finished edit

Request **“Show the original on the left and the finished edit on the right.”** The comparison gives the edited shot the larger panel and keeps the sound on one track. Both sides play on the same clock. If your edit uses trims from a single original, provide the timeline JSON so the left side follows those same cuts with its original look. Branded labels and an optional CTA make the comparison easy to share as its own vertical MP4. Use the original vertical edit when you only want the finished Reel.

```bash
LEHARI_SKILL=plugins/instagram-agent-codex/skills/lehari-instagram-growth
python3 "$LEHARI_SKILL/scripts/reel_compare.py" original.mp4 final-edit.mp4 compare.mp4 \
  --cta "From recording to Reel"
```

[Editorial editing and synchronized comparison](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/editorial-comparison.md)

## Asset library

Search the built-in presets and sounds, browse a folder of your own reusable footage or graphics, or look up optional external tools with their license notes. The bundled tools run independently. External entries link to their maintainers and show how to evaluate or use the source on its own terms.

[Cindy Zhu’s four GitHub picks](https://cindyzhu.com.au/guides/4-github-design-repos) have corresponding native preset recipes. Ask for a rotating 3D accent, a card that refracts the actual footage behind it, a moving gradient, or a chrome reveal using your transparent PNG logo. Each renders into the Reel through the normal editing workflow. [Motion presets and example timeline](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/web-motion-presets.md)

```bash
LEHARI_SKILL=plugins/instagram-agent-codex/skills/lehari-instagram-growth
python3 "$LEHARI_SKILL/scripts/reel_library.py" --json
python3 "$LEHARI_SKILL/scripts/reel_library.py" --query caption
python3 "$LEHARI_SKILL/scripts/reel_library.py" --kind external --query "Cindy Zhu"
python3 "$LEHARI_SKILL/scripts/reel_library.py" --kind project --assets instagram-workspace/assets
```

[Library contents, source links, and license notes](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/asset-library.md)

## Install

### Codex CLI or desktop

Add the GitHub marketplace in Codex CLI:

```bash
codex plugin marketplace add lehari1992/instagram-agent-codex
codex plugin add instagram-agent-codex@instagram-agent-local
```

From a local clone, use `codex plugin marketplace add .` in the repository root and run the same plugin installation command. In supported desktop versions, open **Plugins → IG Master Plugin - Codex - LeHari**. In a new conversation, invoke `$lehari-instagram-growth`. [OpenAI plugin packaging and marketplace guide](https://developers.openai.com/plugins/build/plugins)

### ChatGPT Work on web or mobile

Use **IG Master Plugin - Codex - LeHari** if it appears under **Plugins → Skills**. For a supported workspace, use its ChatGPT web plugin upload or GitHub marketplace import to make the plugin available. If you have the ability to upload a custom skill, the skill folder is [here](plugins/instagram-agent-codex/skills/lehari-instagram-growth). Open a new Work chat on your phone once the skill is available to your account. The GitHub marketplace above installs it in Codex. Availability on other surfaces follows the ChatGPT account or workspace setup. [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) · [Plugin installation and ZIP upload](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt)

### Content Principles companion

The Codex plugin includes `$lehari-content-principles` as its 15th skill.
Remy's complete standalone source is downloaded from the original repository,
not republished under LeHari's license. After updating the plugin, say
**"Use $lehari-content-principles and install the full original companion in this project."**
The companion checks the exact reviewed revision and the two file hashes.
It is a one-time per-project setup and later works offline. If the assistant
has not loaded it or cannot reach the source, it should say so.

Alternatively, from a LeHari clone (the selected project can be any existing folder):

```bash
python3 plugins/instagram-agent-codex/skills/lehari-content-principles/scripts/install_upstream.py install --project "$PWD"
python3 plugins/instagram-agent-codex/skills/lehari-content-principles/scripts/install_upstream.py status --project "$PWD"
```

The original README and full skill are saved in `.lehari-content-principles/`.
Use the following prompts in Codex after installing; prefix commands with `$`
or select them in the skill picker if supported:

| Need | Prompt |
| --- | --- |
| New script | `$lehari-content-principles $ig-reel Write a 35-second Reel from these verified facts, in my voice.` |
| Improve a hook | `$lehari-content-principles Give me three distinct openings for this real story, choose the strongest, then explain why.` |
| Script audit | `$lehari-content-principles Review this script for the moments a viewer might leave. Rewrite it naturally.` |
| Caption | `$lehari-content-principles $ig-caption Write a caption that adds to this video's actual payoff.` |
| Daily strategy | `$lehari-instagram-growth Use Content Principles for today's original script, with a specific shot list and experiment.` |

In a ChatGPT workspace that supports skill import, the existing **LeHari IG ZIP**
has the companion instructions and installer. Where shell access is unavailable,
import or attach the original [Content Principles skill](https://github.com/aiwithremy/content-principles)
separately as its author describes. Then ask `@lehari-ig` to use both. Claude
Code users can install the original directly according to its README and use
LeHari's workflow as a separate project resource. Do not assume that Codex
marketplace installation automatically installs a skill on another platform.

### Editing tools

Local rendering needs Python 3.10+, FFmpeg and ffprobe, and Pillow for motion overlays. Use an FFmpeg build with H.264 encoding and subtitle rendering if you want burned-in captions. Optional speech transcription uses faster-whisper and a downloaded local model. Optional OpenCV face tracking and a local person-matte model power subject lock and foreground/background layers. The carousel renderer can use Chromium. Work can use the same local tools in an execution environment where they are available.

```bash
LEHARI_SKILL=plugins/instagram-agent-codex/skills/lehari-instagram-growth
python3 -m pip install Pillow
python3 "$LEHARI_SKILL/scripts/reel_intake.py" doctor
python3 "$LEHARI_SKILL/scripts/setup_reel_speech.py" --with-face
python3 "$LEHARI_SKILL/scripts/reel_presets.py" catalog --all
python3 "$LEHARI_SKILL/scripts/reel_sfx.py" list
```

The speech setup prints an interpreter and a model path. Use that interpreter for speech intake and tracking. Provide the cleaned transcript on the edited video’s clock when generating cue suggestions. To run a branded cue test with existing local footage and a word-timed transcript:

```bash
python3 "$LEHARI_SKILL/scripts/reel_brand.py" show docs/examples/brand.json
python3 "$LEHARI_SKILL/scripts/reel_studio.py" render input.mp4 branded-cut.mp4 --brand docs/examples/brand.json --hook "My first line" --captions captions.srt
python3 "$LEHARI_SKILL/scripts/reel_presets.py" story edited-input.mp4 transcript.json cues.json --brand docs/examples/brand.json
python3 "$LEHARI_SKILL/scripts/reel_presets.py" plan edited-input.mp4 cues.json
python3 "$LEHARI_SKILL/scripts/reel_presets.py" render edited-input.mp4 cues.json story-edit.mp4
```

Use the simple render command for a branded hook and subtitles. Use the story and preset commands for speech-triggered graphics and sound. Inspect the suggestions before rendering. When the phrase planner finds no appropriate cues, edit the project to add the timed layers or sounds you want. [Intake and transcription](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/intake.md)

## Plan, publish, and measure Reels

The editing workflow also works as part of an Instagram content cycle. Use your actual audience, offer, voice, and previous data to choose one variable to test. Generate alternative hooks or scripts, cut a Reel, write the caption, and review the result.

To publish via LeHari, connect an eligible Instagram Creator or Business account through Meta authorization. Supply the finished media on a direct HTTPS URL, queue the post, and approve the exact account, asset, caption, format, and time. Trial Reel publishing depends on account eligibility and Meta support. The local queue defaults to two posts per rolling day and can be configured up to ten within Meta’s limits. A scheduler and an authorized environment are required for unattended polling or publication.

LeHari can collect the Insights fields your account and API provide, including average watch time and skip rate when available. Set up runs around 24 hours, 72 hours, and seven days to compare similar posts at similar ages. You can import points from a retention chart you have and flag organic results for review. The zero-to-100,000 playbook is a goal-setting and testing guide.

[Connect and publish](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/operations.md) · [Research and experiments](plugins/instagram-agent-codex/skills/lehari-instagram-growth/references/experiment-design.md)

## Read a Reel script from a link

Use `$ig-transcript` with an Instagram Reel link, video, audio, SRT or VTT. It checks which spoken content or visible captions are available, separates the post description from the speech, and analyzes the hook, structure, payoff and CTA. For an original adaptation add `$lehari-content-principles` and `$ig-reel`. Public links may require accessible playback; a metadata result alone is not a spoken transcript. For local or authorized media the offline Whisper helper can produce timecoded speech without paid services.

**Example:** `$ig-transcript Analyze what this Reel actually says, then use $ig-reel and $lehari-content-principles to write an original version in my voice: [Instagram link]`.

[Transcript skill and offline commands](plugins/instagram-agent-codex/skills/ig-transcript/SKILL.md)

## The 16 skills in the plugin

| Skill | What it does |
| --- | --- |
| `lehari-instagram-growth` | Edit originals, reuse a brand profile, run experiments, queue posts, and review Insights |
| `lehari-content-principles` | Load the original writing companion for viewer-focused hooks, scripts, captions, and draft reviews |
| `ig-reel` | Compare hooks and turn one into a timed Reel script |
| `ig-transcript` | Inspect accessible Reel speech, subtitles and timed transcripts before analyzing or adapting a reference |
| `ig-viral` | Compare researched Reels with the account’s usual performance |
| `ig-caption` | Draft captions with an action and a clear opening |
| `ig-carousel` | Write slides, captions, and alt text, and render carousel images |
| `ig-story` | Map Stories by beat, sticker, and follow-up |
| `ig-profile` | Review the bio, positioning, and pinned posts |
| `ig-plan` | Build a weekly plan from your audience and prior results |
| `ig-human` | Revise phrasing to fit how you actually speak |
| `ig-comment` | Draft comments on other creators’ posts |
| `ig-reply` | Draft replies and find audience questions worth a Reel |
| `ig-dm` | Draft keyword, introduction, collaboration, and follow-up messages |
| `ig-repurpose` | Pull standalone clips and carousel ideas from a longer source |
| `ig-audit` | Review your Insights and pick one change to test |

## Development and credits

```bash
python3 -m unittest discover -s tests -p '*test*.py'
```

The code is [MIT licensed](LICENSE). See [upstream credits](NOTICE.md) for Jake Schincariol’s Instagram Agent workflows and Remy Gaskell’s independent Content Principles companion and [font sources and licenses](plugins/instagram-agent-codex/skills/lehari-instagram-growth/assets/fonts/SOURCES.md) for the bundled typefaces. The LeHari presets are independently implemented and the sound cues are synthesized by the plugin.
