# Content Principles companion

## Load the original, not a summary

Remy Gaskell's [Content Principles](https://github.com/aiwithremy/content-principles) is a separate writing skill. LeHari pins the reviewed upstream revision [18f96703](https://github.com/aiwithremy/content-principles/tree/18f96703c98763b9c3bd647a46f2e031bda4a29d). Its entire repository at this revision contains a README and one skill file. No redistribution license is supplied there; the original is obtained directly from its author, not included in LeHari's MIT package.

From the active creator's project, resolve the installer path relative to the installed LeHari companion skill (or the standalone ChatGPT skill's `scripts/install_upstream.py`). Run `python3 /absolute/path/to/install_upstream.py status --project /absolute/path/to/project`. If it reports verified, read the full SKILL.md at the returned path before applying it. If the owner has independently installed the original Content Principles skill, read that complete skill instead, noting a different revision if known.

On an explicit request to install, run the same command with `install` instead of `status`, then verify and read the complete file. This needs Git, Python 3, network access to the public upstream and permission to write in the selected project. It downloads text only, verifies the pinned Git object and both file hashes, and never executes upstream code or overwrites a different installation. The files live in `.lehari-content-principles/` under the selected project. Keep that folder out of Git and public ZIPs. On ordinary writing requests do not install or fetch without authorization.

On a ChatGPT or Claude surface without a shell, follow the author's own README to import the original skill or attach its SKILL.md to the project and ask the assistant to read it. If the full original is not accessible, disclose that and offer the upstream link or proceed with LeHari's existing editorial workflow; never claim the companion was applied from a summary.

## Combine with the existing pipeline

- Work from the user's actual viewer, purpose, voice, facts, footage, and recent observed performance, not from a winning creator's wording.
- Apply the original's entire guidance to planning, composition and revision. LeHari's hook library is an optional idea bank, not a required pattern; its automated timing and language-specific scores are production feedback only. Never force a hook ID, beat shape, word-count target, generic CTA, fabricated detail or checklist of the author's principles when it makes the piece worse. Use the actual script and observed data to resolve conflicts.
- For Reels, once a natural narrative exists, use LeHari's three distinct opening options (when requested or part of the recording brief), on-screen copy, measured delivery time, shot list, evidence notes and one relevant action if needed. The shot list follows the script; it does not dictate the writing.
- For captions, carousels, Stories and repurposing, adapt to the asset and medium; maintain continuity with what the viewer actually sees. Use the creator's language and preserve their own phrasing.
- For post-mortems, distinguish an editorial judgment from measured retention, shares and conversion. Test a single change with matched windows and record sample size and uncertainty. Keep publication and messages separately authorized.

## Example request

"Use LeHari Content Principles and ig-reel. I have a real supplier quote for 300 units and a second quote for 1,000. Write a 35-second Reel in my voice, use only facts in my quotes, show three different openings, a natural recording script and the shots that support it. Don't publish."
