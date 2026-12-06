# Connect and run

## One-time Meta authorization

Use a Meta app configured for **Instagram API with Instagram Login**, with the Creator or Business account added to its App Dashboard. Meta documents standard access for accounts you own/manage and have added to the app. Third-party accounts generally require advanced access. Enable `instagram_business_basic`, `instagram_business_content_publish`, and `instagram_business_manage_insights`. Use the dashboard's access-token flow or your organization's Meta OAuth flow to obtain a valid Instagram User access token. See [Meta setup](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/get-started), [Business Login and long-lived tokens](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/business-login), and [Insights permissions](https://developers.facebook.com/documentation/instagram-platform/insights).

Run the CLI with Python 3.10 or later. In these examples replace `/path/to/instagram_growth.py` with the script path from the plugin. Run from the account's project folder, or put `--workspace /absolute/private/path` before every command.

```bash
python3 /path/to/instagram_growth.py connect --username exact_handle
python3 /path/to/instagram_growth.py status
python3 /path/to/instagram_growth.py catalog
```

`connect` takes the token through a hidden terminal prompt and checks the account before binding. It stores the token outside the project, in a private file under `~/.config/lehari-instagram-growth`. The alternative `connect --username exact_handle --env` reads `IG_ACCESS_TOKEN` and does not persist it. Keep supplying the environment variable to later runs or reconnect interactively. To refresh a valid long-lived saved token, use `refresh` before expiry. Use another workspace for another handle. All requests use `graph.instagram.com` and Graph API v27.0 by default. A compatible version can be selected with `IG_GRAPH_VERSION`.

## Edit and review a Reel

The optional studio uses FFmpeg with libx264, libass, and drawtext plus ffprobe. Run both tools locally on your own footage. Trim one take, preserve source audio, crop to 9:16, and choose one of the two title/subtitle presets. Create a second cut with a single creative change for a fairer test.

```bash
python3 /path/to/reel_studio.py render take.mov cut.mp4 --start 2 --end 26   --hook "What I check before a deposit" --captions captions.srt --style studio
python3 /path/to/reel_studio.py review cut.mp4 cut-review.png
```

The SRT timecode starts at the cut's first frame. Use UTF-8 text and preview line breaks and any unfamiliar glyphs. The contact sheet shows the first three seconds and points throughout the edit. Check the crop, placement of on-screen words, readable proof, and payoff before sharing the clip for review. Upload the final MP4 to a Meta-fetchable host as a separate step.

## Prepare a Reel

Prepare a vertical MP4 with original or licensed audio and host it at an HTTPS URL Meta can fetch. Use an immutable asset URL, with enough lifetime for the scheduled publish and processing. Keep real media manifests, private reports and working files out of source control. Report and preview suppress the asset URL and show its host. Review the video and caption before approval.

Create one JSON file per Reel. Replace the sample URL, date, and creative details before use. The offset makes the intended scheduling time explicit.

```json
{
  "key": "supplier-proof-a",
  "title": "The supplier check I do before a deposit",
  "experiment": "supplier-check-hooks",
  "variable": "spoken opening",
  "variant": "proof first",
  "hypothesis": "Showing the document first reduces early skips",
  "pillar": "China sourcing",
  "mode": "trial",
  "caption": "Save this before you wire a factory deposit.",
  "video_url": "https://example.com/reels/supplier-proof-a.mp4",
  "scheduled_at": "2027-01-11T18:30:00+08:00",
  "duration_seconds": 24
}
```

```bash
python3 /path/to/instagram_growth.py queue ./reel.json
python3 /path/to/instagram_growth.py preview supplier-proof-a
python3 /path/to/instagram_growth.py approve supplier-proof-a
python3 /path/to/instagram_growth.py run --publish
```

`run --publish` creates ready-to-upload containers and processes earlier containers on later calls. While a container is processing, space checks by at least a minute. With an owner-authorized schedule, use your own scheduler to invoke the exact command from the project folder every 15–30 minutes. Omit `--publish` for analytics-only runs. Use `cap COUNT` for the workspace's rolling 24-hour ceiling, with 2 as the default and 10 as the maximum. A fresh account's actual Trial Reel eligibility and any extra limits come from Meta. Run only one publishing workspace per account. [Meta publishing guide](https://developers.facebook.com/documentation/instagram-platform/content-publishing)

Trial mode sends Meta's documented Trial Reel parameter and sets follower sharing to manual. Choose “Share with everyone” in Instagram when appropriate. Public mode is a separate, explicitly selected publishing choice. If the tool loses a write response, it preserves the attempted state and avoids sending it again. Check Instagram. If Meta published the Reel, use `link REEL_KEY MEDIA_ID` with the matching ID from Meta or `catalog`. If a container was never sent for publishing, `cancel REEL_KEY` can remove it from the active queue. When Meta definitively failed an attempted publish, review the failed item in Instagram and approve a new key if you still want to publish the creative.

## Review

```bash
python3 /path/to/instagram_growth.py run
python3 /path/to/instagram_growth.py report
python3 /path/to/instagram_growth.py insights META_MEDIA_ID
```

Scheduled runs capture available data at 24 hours, 72 hours and seven days, with the actual age recorded. The report uses current account followers, a preserved first observed baseline, and per-Reel metrics that Meta returns. Instagram's early skip metric covers the first three seconds. If the Instagram app shows a retention chart, record only the values you can actually read.

```json
{
  "captured_at": "2027-01-14T18:36:00+08:00",
  "points": [{"second": 2, "percent": 74}, {"second": 7, "percent": 51}]
}
```

Import these observations with `retention REEL_KEY ./retention.json`. The points appear with subsequent reports. The viewer curve and average watch time answer different questions. The report also checks a Reel against the recent median of up to 15 earlier comparable Reels. After at least five peers, it flags possible repurposing when views are at least double, reach is at least 500, and the share or save rate meets the peer median. [Meta media insights reference](https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media/insights)
