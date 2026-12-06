# Edit a phone recording in ChatGPT Work

From an iPhone Work chat, attach the original MOV or MP4 and ask for the completed edit. If the video is unavailable in Photos, use Share → Save to Files on the original, then choose it from Files in ChatGPT. If direct video selection is unavailable, compress that one video in the Files app and attach its ZIP with the same request. Attachment options vary with the app, account, and plan. Use the attached file's local copy when available. [ChatGPT video attachments](https://help.openai.com/en/articles/8400551-chatgpt-image-inputs-faq) · [ChatGPT Work on mobile](https://developers.openai.com/training/walkthroughs/working-on-your-phone) · [Compress a file on iPhone](https://support.apple.com/en-us/102532)

A prompt can be as short as “Edit this for Instagram. Find the hook, make the payoff clear, and use whichever LeHari effects fit.” Optional details, such as language, CTA, length, target platform, and placement, override editorial defaults. Use the supplied footage, transcript, and verified supporting material.

## Inspect and interpret the recording

1. Use the local media copy attached to the chat. Create a private scratch folder for intermediate files. If only a saved ChatGPT file was selected, materialize its bytes using the supported file workflow.
2. Read the recording with the intake tool. Use the speech environment Python if the optional speech setup has installed it. If the attachment is a single-video ZIP, use the resulting `extracted_video` in the intake folder for subsequent commands.
3. Open the contact sheet, then inspect individual frames around the opening and any uncertain cuts. Read the entire transcript when present. Identify the subject, who it is for, actual spoken opening, strongest supported proof, key beats, and actual spoken call to action. Record time ranges for observed speech. Mark an absent CTA as absent and keep suggested on-screen wording separate from what the creator said.
4. Select a main edit and cues. Keep the original speech intelligible. Favor a single strong first-frame idea, useful evidence at the payoff, and readable mobile typography. Use split-screen only where the second pane carries relevant material. Use a retained word timeline for word highlights and convert all effect times to the final cut if any source time is removed or reordered.
5. Render the final MP4, re-probe it for video and audio, and inspect representative frames. Return the rendered video and a brief note on the hook, CTA, and any material uncertainty. Save the final video for the user. The editing workflow does not publish.

## Intake commands

```bash
python3 /path/to/reel_intake.py doctor
python3 /path/to/reel_intake.py inspect "IMG_2042.MOV" intake
python3 /path/to/reel_intake.py inspect "IMG_2042.zip" intake --language sr
python3 /path/to/reel_intake.py inspect "IMG_2042.MOV" intake --transcript captions.srt
```

The intake creates `intake.json`, a time-labeled contact sheet, and its nine sampled frames. The report lists display and coded dimensions, rotation, duration, video color metadata, and whether audio and speech were available. The samples are timestamps used for frame seeking. The audio and transcript supply speech evidence. For recordings flagged HDR or a nonzero rotation, inspect the final preview for correct brightness and framing.

For automatic speech, run with `faster-whisper` available and a complete local model at `~/.cache/lehari-reels/faster-whisper-tiny`, selected via `--whisper-model /path/to/model`, or selected via `LEHARI_WHISPER_MODEL`. Analysis uses the model files on the renderer and processes the audio offline. Use a language hint such as `en`, `sr`, or `zh` for a single-language recording if needed. The optional `--export-audio` keeps `speech.wav` for review. Keep that preview private unless the user requests it.

When added with `--transcript`, SRT or JSON can supply speech evidence without the model. JSON accepts an array of `{"start":0.3,"end":2.5,"text":"…"}` segments or an object with `segments` and optional `language`. Timed words are available when contained in that JSON or produced by offline Whisper. If the report marks speech unavailable, proceed with a visually supported cut and identify any inferred CTA as a suggestion. Short speech, accents, background noise, and language switching warrant verification before highlighting or quoting exact wording.
