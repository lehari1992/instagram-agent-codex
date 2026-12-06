#!/usr/bin/env python3
"""Local face tracking and person mattes for LeHari preset layers."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from urllib.request import urlopen

MODEL_REVISION = "48b10fa505aeb51fbd127fc60a5c660040e823b7"
MODEL_LINK = (
    "https://media.githubusercontent.com/media/opencv/opencv_zoo/"
    f"{MODEL_REVISION}/models/human_segmentation_pphumanseg/"
    "human_segmentation_pphumanseg_2023mar.onnx"
)
MODEL_HASH = "552d8a984054e59b5d773d24b9b12022b22046ceb2bbc4c9aaeaceb36a9ddf24"
MODEL_BYTES = 6_163_938
DEFAULT_MODEL = Path.home() / ".cache" / "lehari-reels" / "human-segmentation" / "pphumanseg.onnx"


def has_verified_model(path):
    if not path.is_file() or path.stat().st_size != MODEL_BYTES:
        return False
    return hashlib.sha256(path.read_bytes()).hexdigest() == MODEL_HASH


def setup_model(path=DEFAULT_MODEL):
    """Fetch one hash-validated Apache-2.0 OpenCV Zoo model, before editing."""
    path = Path(path).expanduser().resolve()
    if has_verified_model(path):
        return path
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    name = None
    try:
        with urlopen(MODEL_LINK, timeout=35) as source:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as download:
                name = Path(download.name)
                data = source.read(MODEL_BYTES + 1)
                if len(data) != MODEL_BYTES or hashlib.sha256(data).hexdigest() != MODEL_HASH:
                    raise ValueError("The published model did not match the pinned SHA-256.")
                download.write(data)
        os.replace(name, path)
    finally:
        if name is not None:
            name.unlink(missing_ok=True)
    return path


class Tracker:
    """Return normalized detection geometry and a soft, frame-sized person matte."""

    def __init__(self, matte_model: Path | None = None, *, rate=30):
        self.cv = self.np = None
        self.network = None
        self.detector = None
        self.matte_source = "none"
        self.face_source = "none"
        self.matte_status = "model-not-installed"
        self.face_status = "opencv-unavailable"
        self.face_frames = 0
        self.matte_frames = 0
        self._face_start = None
        self._last_index = None
        self._last_frame_sample = None
        self._matte_low = None
        self._matte = None
        self._matte_used = False
        self._matte_interval = max(1, round(rate / 12))
        self._size = None
        self._rate = rate
        try:
            import cv2
            import numpy
        except ImportError:
            self.matte_status = "opencv-unavailable"
            return
        self.cv, self.np = cv2, numpy
        cv2.setNumThreads(1)
        self.face_status = "ready"
        path = Path(matte_model).expanduser() if matte_model is not None else DEFAULT_MODEL
        if path.is_file() and (matte_model is not None or has_verified_model(path)):
            try:
                self.network = cv2.dnn.readNetFromONNX(str(path.resolve()))
            except cv2.error:
                self.matte_status = "invalid-model"
            else:
                self.matte_status = "ready"
                self.matte_source = "pphumanseg"
        elif matte_model is not None and path.exists():
            self.matte_status = "invalid-model"

    @property
    def backend(self):
        return {
            "face": self.face_source,
            "face_status": self.face_status,
            "face_frames": self.face_frames,
            "matte": self.matte_source,
            "matte_status": self.matte_status,
            "matte_frames": self.matte_frames,
        }

    def _reset_tracking(self):
        self.detector = None
        self._face_start = None
        self._matte_low = None
        self._matte = None
        self._matte_used = False

    def _update_face(self, rgb, index):
        from reel_studio import StudioError
        from reel_subject import FaceTrack

        if self.detector is None:
            try:
                self.detector = FaceTrack(self.cv, self._size[0], self._size[1])
            except StudioError:
                self.face_status = "cascade-unavailable"
                return None
            self._face_start = index
            self.face_source = "opencv-frontal-face"
        frame = self.cv.cvtColor(rgb, self.cv.COLOR_RGB2BGR)
        prior = self.detector.detection_samples
        relative = round((index - self._face_start) * 30 / self._rate)
        (x, y, face_px), _, visible = self.detector.update(frame, relative)
        if prior == 0 and self.detector.detection_samples > 0:
            x, y, face_px = self.detector.target
            self.detector.subject = self.detector.target
        if not visible:
            return None
        self.face_frames += 1
        width, height = self._size
        return (x / width, y / height, face_px / width, face_px / height)

    def _person_probability(self, frame):
        cv, np = self.cv, self.np
        input_tensor = cv.dnn.blobFromImage(
            frame, scalefactor=1 / 127.5, size=(192, 192), mean=(127.5,) * 3
        )
        self.network.setInput(input_tensor)
        results = self.network.forward()
        if results.shape[:2] != (1, 2) or results.ndim != 4:
            raise ValueError("Expected two-class PP-HumanSeg output.")
        background, person = results[0]
        if not np.isfinite(results).all():
            raise ValueError("Nonfinite segmentation output.")
        if results.min() < 0 or results.max() > 1:
            difference = np.clip(background - person, -25, 25)
            person = 1 / (1 + np.exp(difference))
        return person

    def _update_matte(self, frame, index):
        from PIL import Image

        cv, np = self.cv, self.np
        if not self._matte_used or index % self._matte_interval == 0:
            try:
                person = self._person_probability(frame)
            except (cv.error, ValueError):
                self.matte_status = "inference-failed"
                self._matte = self._matte_low = None
                self._matte_used = False
                return None
            area = float(np.mean(person > 0.6))
            if 0.014 < area < 0.995:
                stable = self._matte_low
                binary = person > 0.5
                if stable is not None:
                    prior = stable > 0.5
                    overlap = np.count_nonzero(binary & prior) / max(1, np.count_nonzero(binary | prior))
                    if overlap > 0.60:
                        person = person * 0.84 + stable * 0.16
                self._matte_low = person
                softer = np.clip((person - 0.22) / 0.59, 0, 1)
                alpha = np.rint(softer * 255).astype(np.uint8)
                self._matte = Image.fromarray(cv.resize(alpha, self._size, interpolation=cv.INTER_LINEAR))
            else:
                self._matte = self._matte_low = None
            self._matte_used = True
        if self._matte is not None:
            self.matte_frames += 1
        return self._matte

    def update(self, rgb, index: int, *, need_face: bool, need_matte: bool):
        if self.cv is None or not (need_face or need_matte):
            return None, None
        cv, np = self.cv, self.np
        frame = np.asarray(rgb if rgb.mode == "RGB" else rgb.convert("RGB"))
        thumb = cv.resize(frame, (24, 24), interpolation=cv.INTER_AREA)
        prior = self._last_frame_sample
        jump = prior is not None and np.mean(cv.absdiff(thumb, prior)) > 38
        if self._size != rgb.size or (self._last_index is not None and index != self._last_index + 1) or jump:
            self._reset_tracking()
        self._size = rgb.size
        self._last_index = index
        self._last_frame_sample = thumb
        face = self._update_face(frame, index) if need_face and self.face_status == "ready" else None
        matte = self._update_matte(frame, index) if need_matte and self.matte_status == "ready" else None
        return face, matte


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup", help="Install the pinned optional person segmentation model")
    setup.add_argument("--path", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    try:
        path = setup_model(args.path)
    except (OSError, ValueError) as error:
        parser.exit(1, f"LeHari preset tracking setup: {error}\n")
    print(json.dumps({"model": str(path), "source": "OpenCV Zoo PP-HumanSeg", "license": "Apache-2.0"}))


if __name__ == "__main__":
    main()
