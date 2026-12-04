# Instagram Agent for Codex

**13 skills for creators who plan, write, and review Instagram content in OpenAI Codex.**

I’m Haris Memić, an architect and creator. I use Instagram to talk about design, business, and life in China. I wanted a practical way to turn things that actually happened into posts I’d say out loud. So I adapted this Instagram toolkit for the Codex workflow I use.

Give it a rough idea and it’ll write three Reel openings, compare them, and turn one into a timed script. Give it a transcript and it’ll pull out the parts that can stand on their own. Give it your Insights and it’ll help you spot what’s worth doing again.

It’s free and MIT-licensed. The local tools run on Python. Drafting, scoring, and planning need no Instagram login or API key. When the draft is ready, you decide what to post.

## Install

Download the package from [Releases](https://github.com/lehari1992/instagram-agent-codex/releases), extract it, and open a terminal in the extracted folder. Run:

```bash
codex plugin marketplace add .
codex plugin add instagram-agent-codex@instagram-agent-local
```

In the desktop app, add the marketplace with the first command, then select **Instagram Agent Local → Instagram Agent for Codex** in the Plugins Directory. Start a fresh conversation and select a skill by name.

## The 13 skills

| Skill | What I use it for |
| --- | --- |
| `ig-reel` | Compare three openings. Get a timed script, shot beats, and separate on-screen text. |
| `ig-viral` | Find what beat an account’s own median and build a swipe file from the examples. |
| `ig-caption` | Check what fits before “more,” place the main action early, and lint the whole caption. |
| `ig-carousel` | Write the cover, slides, caption, and alt text. Export 1080 × 1350 PNGs with Chromium. |
| `ig-story` | Plan each frame, choose a sticker or question, and decide what to do with the answers. |
| `ig-profile` | Review the profile with a 12-part rubric and prioritize practical edits. |
| `ig-plan` | Build a weekly plan around real stories, audience Insights, and available time. |
| `ig-human` | Edit stiff copy, flag stock phrasing, and see what changed. |
| `ig-comment` | Draft specific comments for someone else’s post in distinct styles. |
| `ig-reply` | Sort comments on my own posts and spot questions that deserve a Reel. |
| `ig-dm` | Draft keyword replies, warm introductions, collab pitches, and follow-ups. |
| `ig-repurpose` | Find standalone clips, hooks, and carousel ideas in a longer source. |
| `ig-audit` | Compare posts using my own Insights and pick something specific to test next. |

## A real example

I tested it on a video I’d written about trying to fit too much into one day. Halfway through, there was a better story. When I raised my prices, some clients left. I ended up working less and earning more.

1. **Repurpose.** Pull that story out of the longer script. It can carry a Reel on its own.
2. **Reel.** Compare three distinct openings. I picked the shortest, shown here in English: **“Fewer clients. I earned more.”** The original Montenegrin opening took about 1.8 seconds at the example pace. The script came to about 22 seconds across eight beats.
3. **Caption.** Put the save prompt in the first line. The opening fit within the feed preview estimate. The English checker missed the Montenegrin verb for “save,” so I checked that line by hand.

Try this with any story from your week:

> Use `ig-reel` to turn these notes into a 25-second Reel. Give me three possible opening lines, time the script, and write the words I should put on screen.

## A few things worth knowing

The package includes 26 hook formulas, a voice template, and local Python tools for scoring, timing, caption checks, editing, and research. Keep working files in `instagram-workspace/` if you want the skills to build on your earlier posts and ideas.

The English hook and copy scores catch writing problems you can fix before recording. Use a read-through and your own retention data to judge the result. For research, bring readable public sources, screenshots, or an export. The optional carousel renderer needs Chrome, Chromium, or Edge.

The download includes the source, test suite, workflow notes, MIT license, and upstream credit.
