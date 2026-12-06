#!/usr/bin/env python3
"""Render a face-aware vertical crop or spotlight from local footage."""

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from reel_studio import LOCAL_INPUT, StudioError, copy_result, destination, run

FPS = 30
OUTPUT_WIDTH = 1080
OUTPUT_HEIGHT = 1920
DETECTION_INTERVAL = 5
TRACK_HOLD_FRAMES = 18


def smooth_step(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def source_info(path):
    path = path.expanduser().resolve(strict=True)
    if path.suffix.lower() not in (".mp4", ".mov", ".m4v", ".webm") or not path.is_file():
        raise StudioError("Choose a local MP4, MOV, M4V, or WebM video.")
    probe = json.loads(run("ffprobe", [
        *LOCAL_INPUT, "-select_streams", "v:0", "-show_entries",
        "stream=width,height,sample_aspect_ratio:stream_side_data=rotation:format=duration",
        "-of", "json", str(path),
    ]))
    if not probe.get("streams"):
        raise StudioError("The file does not contain a video stream.")
    stream = probe["streams"][0]
    width = float(stream["width"])
    height = float(stream["height"])
    pixel_ratio = stream.get("sample_aspect_ratio", "1:1")
    if ":" in pixel_ratio:
        horizontal, vertical = map(int, pixel_ratio.split(":"))
        if horizontal and vertical:
            width *= horizontal / vertical
    rotation = next((entry["rotation"] for entry in stream.get("side_data_list", [])
                     if "rotation" in entry), 0)
    if round(rotation / 90) % 2:
        width, height = height, width
    duration = float(probe.get("format", {}).get("duration", 0))
    if not math.isfinite(duration) or duration <= 0 or min(width, height) < 2:
        raise StudioError("Use a video with a known duration and valid dimensions.")
    scale = min(1, 1920 / max(width, height))
    return path, duration, max(2, round(width * scale / 2) * 2), max(2, round(height * scale / 2) * 2)


class FaceTrack:
    def __init__(self, cv2, width, height):
        self.cv2 = cv2
        self.classifier = cv2.CascadeClassifier(
            str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
        )
        if self.classifier.empty():
            raise StudioError("The OpenCV installation is missing its bundled frontal-face cascade.")
        self.scale = min(1, 600 / max(width, height))
        self.sample_size = (max(2, round(width * self.scale)), max(2, round(height * self.scale)))
        self.fallback = (width / 2, height * 0.42, width * 0.23)
        self.subject = self.fallback
        self.target = self.fallback
        self.strength = 0.0
        self.last_detection = -TRACK_HOLD_FRAMES - 1
        self.detection_samples = 0

    def update(self, frame, index):
        cv2 = self.cv2
        if index % DETECTION_INTERVAL == 0:
            sample = cv2.resize(frame, self.sample_size, interpolation=cv2.INTER_AREA)
            sample = cv2.equalizeHist(cv2.cvtColor(sample, cv2.COLOR_BGR2GRAY))
            faces = self.classifier.detectMultiScale(
                sample, scaleFactor=1.12, minNeighbors=6, flags=cv2.CASCADE_SCALE_IMAGE, minSize=(30, 30)
            )
            if len(faces):
                if index - self.last_detection <= TRACK_HOLD_FRAMES:
                    tx, ty, _ = self.target
                    near = [
                        face for face in faces
                        if math.hypot((face[0] + face[2] / 2) / self.scale - tx,
                                      (face[1] + face[3] / 2) / self.scale - ty)
                        < max(frame.shape[:2]) * 0.18
                    ]
                    faces = near
                if len(faces):
                    x, y, w, h = max(faces, key=lambda face: face[2] * face[3])
                    self.target = ((x + w / 2) / self.scale, (y + h / 2) / self.scale, w / self.scale)
                    self.last_detection = index
                    self.detection_samples += 1
        visible = index - self.last_detection <= TRACK_HOLD_FRAMES
        target = self.target if visible else self.fallback
        self.subject = tuple(current + (desired - current) * 0.20
                             for current, desired in zip(self.subject, target))
        self.strength += (float(visible) - self.strength) * 0.18
        return self.subject, self.strength, visible


def portrait_crop(cv2, frame, subject, follow, zoom):
    height, width = frame.shape[:2]
    crop_width = max(1, min(width, round(height * OUTPUT_WIDTH / OUTPUT_HEIGHT / zoom),
                            round(width / zoom)))
    crop_height = max(1, min(height, round(crop_width * OUTPUT_HEIGHT / OUTPUT_WIDTH)))
    face_x, face_y, face_width = subject
    center_x = width / 2 + follow * (face_x - width / 2)
    target_y = face_y + crop_height * 0.09
    center_y = height / 2 + follow * (target_y - height / 2)
    left = max(0, min(width - crop_width, round(center_x - crop_width / 2)))
    top = max(0, min(height - crop_height, round(center_y - crop_height / 2)))
    portrait = cv2.resize(
        frame[top:top + crop_height, left:left + crop_width],
        (OUTPUT_WIDTH, OUTPUT_HEIGHT),
        interpolation=cv2.INTER_AREA if crop_width > OUTPUT_WIDTH else cv2.INTER_LINEAR,
    )
    return portrait, ((face_x - left) / crop_width, (face_y - top) / crop_height, face_width / crop_width)


def spotlight(cv2, np, portrait, focus, strength, grid):
    x, y, face_width = focus
    x_grid, y_grid = grid
    radius = max(0.24, face_width * 1.2)
    distance = ((x_grid - x) / radius) ** 2 + ((y_grid - y) / (radius * 1.25)) ** 2
    fade = np.clip((distance - 0.50) / 1.6, 0, 1)
    light = 1.0 - strength * 0.62 * fade * fade * (3 - 2 * fade)
    light = cv2.resize(light, (OUTPUT_WIDTH, OUTPUT_HEIGHT), interpolation=cv2.INTER_LINEAR)
    return cv2.multiply(portrait, cv2.merge((light, light, light)), dtype=cv2.CV_8U)


def render(args):
    try:
        import cv2
        import numpy as np
    except ImportError as error:
        raise StudioError(
            "Subject effects need OpenCV in your local Python environment (opencv-python-headless)."
        ) from error

    source, duration, width, height = source_info(args.source)
    output = destination(args.output, ".mp4")
    end = duration if args.end is None else args.end
    if not all(math.isfinite(value) for value in (args.start, end, args.zoom)):
        raise StudioError("Use finite times and zoom.")
    if not 0 <= args.start < end <= duration or not 1.0 <= args.zoom <= 1.6:
        raise StudioError("The effect window must fit the video and zoom must be between 1.0 and 1.6.")

    cv2.setNumThreads(1)
    tracker = FaceTrack(cv2, width, height)
    mask_grid = np.meshgrid(np.linspace(0, 1, 180, dtype=np.float32),
                            np.linspace(0, 1, 320, dtype=np.float32))
    tracked_frames = fallback_frames = frame_index = 0
    with tempfile.TemporaryDirectory(prefix="lehari-subject-") as folder:
        work = Path(folder)
        result = work / "reel.mp4"
        with (work / "decode.log").open("w+b") as decode_log, (work / "encode.log").open("w+b") as encode_log:
            decode = subprocess.Popen([
                "ffmpeg", "-v", "error", "-nostdin", *LOCAL_INPUT, "-i", str(source),
                "-map", "0:v:0", "-an", "-sn", "-vf", f"fps={FPS},scale={width}:{height},setsar=1",
                "-pix_fmt", "bgr24", "-f", "rawvideo", "pipe:1",
            ], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=decode_log)
            encode = None
            try:
                encode = subprocess.Popen([
                    "ffmpeg", "-v", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "bgr24",
                    "-video_size", f"{OUTPUT_WIDTH}x{OUTPUT_HEIGHT}", "-framerate", str(FPS), "-i", "pipe:0",
                    *LOCAL_INPUT, "-i", str(source), "-map", "0:v:0", "-map", "1:a:0?",
                    "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", "-af", "apad", "-shortest", "-movflags", "+faststart",
                    str(result),
                ], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=encode_log)
                frame_size = width * height * 3
                while data := decode.stdout.read(frame_size):
                    if len(data) != frame_size:
                        raise StudioError("The source stopped during a video frame.")
                    frame = np.frombuffer(data, dtype=np.uint8).reshape(height, width, 3)
                    subject, strength, visible = tracker.update(frame, frame_index)
                    seconds = frame_index / FPS
                    if args.start <= seconds < end:
                        tracked_frames += int(visible)
                        fallback_frames += int(not visible)
                    ramp = smooth_step(min((seconds - args.start) / 0.3, (end - seconds) / 0.3))
                    level = ramp * strength
                    follow = level if args.look in ("follow", "follow-and-spotlight") else 0.0
                    portrait, focus = portrait_crop(cv2, frame, subject, follow, 1 + follow * (args.zoom - 1))
                    if level > 0.01 and args.look in ("spotlight", "follow-and-spotlight"):
                        portrait = spotlight(cv2, np, portrait, focus, level, mask_grid)
                    encode.stdin.write(portrait.tobytes())
                    frame_index += 1
                encode.stdin.close()
                if decode.wait() or not frame_index:
                    decode_log.seek(0)
                    raise StudioError(decode_log.read().decode(errors="replace").strip() or "Could not decode video.")
                if encode.wait():
                    encode_log.seek(0)
                    raise StudioError(encode_log.read().decode(errors="replace").strip() or "Could not encode video.")
            except BrokenPipeError as error:
                if encode is not None:
                    encode.wait(timeout=10)
                    encode_log.seek(0)
                    reason = encode_log.read().decode(errors="replace").strip()
                    raise StudioError(reason or "The video encoder stopped early.") from error
                raise
            finally:
                for process in (decode, encode):
                    if process is not None and process.poll() is None:
                        process.kill()
                        process.wait()
                decode.stdout.close()
                if encode is not None and not encode.stdin.closed:
                    try:
                        encode.stdin.close()
                    except BrokenPipeError:
                        pass
        return {
            "video": copy_result(result, output), "look": args.look, "duration_seconds": frame_index / FPS,
            "effect_start": args.start, "effect_end": end, "face_detection_samples": tracker.detection_samples,
            "tracked_effect_frames": tracked_frames, "fallback_effect_frames": fallback_frames,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--look", choices=("follow", "spotlight", "follow-and-spotlight"), default="follow")
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--zoom", type=float, default=1.16)
    args = parser.parse_args()
    try:
        print(json.dumps(render(args), indent=2))
    except (StudioError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"Subject effects: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
