# Compare opening text on the same Reel

Start with one finished cut that contains the spoken audio and payoff you want in every version. Use an original recording, or render the timeline first. This command reuses one local copy of that video and changes only the wording in one on-screen headline layer. Keep the caption, call to action, account, and rollout conditions comparable when you prepare the publishing plans.

```bash
python3 /path/to/reel_variants.py cut.mp4 instagram-workspace/receipt-hook-test \
  --experiment receipt-hook --hypothesis "An avoided cost will hold attention" \
  --hook cost "This receipt can save you a deposit" \
  --hook proof "Read this receipt before you wire money"
```

The default headline runs from 0 to 3 seconds with the `lehari` preset. Repeat `--hook LABEL TEXT` for two to six variants. Supply `--start`, `--end`, and `--preset` to tune the shared presentation. Keep every title short enough to fit and compare the previews for layout differences. The output directory must have an existing parent and a new name.

When you already have a local effects edit, pass `--base-edit effects.json`. The command applies its existing timing and styling and replaces the headline text only. If the edit includes several headline layers, specify the zero-based layer position with `--headline-layer INDEX`.

The new directory contains a `comparison/` folder with one MP4, a matching PNG preview sampled at the same time in each cut, a reproducible effects JSON per version, and `experiment.json`. The experiment file includes the common source hash and timing, the variant titles, and checksums for the final assets. Use `experiment`, `variable`, and each row's `key` and `variant` in the LeHari queue after reviewing the videos. The videos remain local until you upload and queue them.

Trial Reel delivery is observational. At equal ages, compare the share of viewers who leave in the first three seconds alongside watch time and reach. Repeat the test on new material before changing the account's publishing plan.
