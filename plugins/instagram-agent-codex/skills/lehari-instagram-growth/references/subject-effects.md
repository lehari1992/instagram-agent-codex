# Edit around the speaker

Use this local stage for a speaking clip that needs a moving crop or a soft pool of light around the presenter's face. Run it on a clean shot before adding captions, proof cards, B-roll, or a music mix. The effect times refer to the input shot.

The stage needs FFmpeg, ffprobe, and a Python environment with `opencv-python-headless` and its NumPy dependency. An existing OpenCV installation also works if it includes its bundled frontal-face cascade. The stage uses that local cascade to detect the estimated face position. It does not identify the speaker or download a model at render time.

```bash
python3 /path/to/reel_subject.py speaker.mov speaker-focus.mp4 \
  --look follow --start 0.4 --end 3.2 --zoom 1.18
python3 /path/to/reel_subject.py speaker.mov speaker-light.mp4 \
  --look spotlight --start 5.0 --end 9.0
```

- `follow` moves a 9:16 crop smoothly toward a detected face and applies a gentle punch-in. `--zoom 1.0` disables magnification while retaining reframing.
- `spotlight` darkens the edges with a soft elliptical gradient. The center follows the face inside the crop.
- `follow-and-spotlight` applies both in the same time window.

The MP4 uses 1080 × 1920 at 30 frames per second and retains the input's first audio track when present. The report counts sampled detections and frames that used the fallback. When a face disappears, the effect holds briefly and then relaxes into a centered crop. This handles short occlusions but is best with one front-facing speaker. In group shots or profile views, review the full render for crop changes. The spotlight follows a face position using a soft falloff and also affects nearby scenery.
