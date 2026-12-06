# Workflow notes

## From an idea to an Instagram post

1. Use `ig-viral` to rank comparable posts by views divided by each account's recent median. Treat follower-based ratios as a separate fallback.
2. Use `ig-reel` to draft three spoken openings, compare them, and turn the strongest one into a timed script with separate on-screen text.
3. Use `ig-human` for a copy edit and `ig-caption` for a preview and caption checks. The original lexical rules are tuned to English. Preserve local phrasing when editing in a different language.
4. Bring confirmed post results back through `ig-audit` and use the findings in `ig-plan`.

The hook and editing scores are editorial heuristics. Author-reported validation on YouTube Shorts found the hook scorer more effective at catching deliberately weak hooks than predicting which posts would outperform. See the upstream benchmark in [NOTICE.md](../NOTICE.md).

## Local files and tools

The plugin uses standard Python 3 for hook scoring, beat timing, caption linting, text cleanup, and swipe file calculations. The carousel renderer needs a local Chromium browser. Private Instagram Insights can be provided as an export or screenshot. Public research uses available sources or user-supplied capture data.

Working voice, swipe, log and plan files belong in the active project under `instagram-workspace/`. The skill bundle contains the reusable template. The plugin prepares drafts and upload files for you to publish.

Run the offline suite with `python3 tests/smoke_test.py`. The suite checks the seven functional and packaging cases, including render handoff, mixed research baselines, and Unicode timing and hashtag handling.
