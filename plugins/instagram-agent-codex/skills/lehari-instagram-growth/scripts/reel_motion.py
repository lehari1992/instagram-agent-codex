"""Short, frame-rate-aware motion treatments for Reel graphic layers."""

from dataclasses import dataclass

from PIL import Image, ImageFilter


@dataclass(frozen=True)
class Motion:
    entrance: float
    exit: float
    x: float
    y: float
    scale: float
    shutter: float


PROFILES = {
    "editorial": Motion(.34, .20, 0, .033, .035, .55),
    "impact": Motion(.24, .15, .013, .026, .14, .58),
    "whip": Motion(.26, .18, .12, .008, .045, .68),
    "float": Motion(.48, .30, .015, .021, .025, .48),
}


def smooth(progress):
    p = max(0, min(1, progress))
    return p * p * (3 - 2 * p)


def windows(profile, duration):
    return min(profile.entrance, duration * .38), min(profile.exit, duration * .30)


def pose(profile, seconds, duration):
    enter, leave = windows(profile, duration)
    if seconds < enter:
        p = max(0, seconds / enter)
        # A small overshoot leaves the settled graphic aligned at its authored position.
        residual = (1 - p) ** 2 * (1 - 1.18 * p)
        return profile.x * residual, profile.y * residual, 1 - profile.scale * residual, smooth(p * 2.5)
    if seconds > duration - leave:
        p = smooth((seconds - (duration - leave)) / leave)
        return -profile.x * p, -profile.y * p * .64, 1 + profile.scale * p * .42, 1 - p
    return 0, 0, 1, 1


def move(layer, x, y, scale, alpha):
    if not alpha:
        return Image.new("RGBa", layer.size)
    width, height = layer.size
    cx, cy = width / 2, height / 2
    inverse = 1 / scale
    inverse_x = cx - (cx + x * width) * inverse
    inverse_y = cy - (cy + y * height) * inverse
    moved = layer.transform(layer.size, Image.Transform.AFFINE,
                            (inverse, 0, inverse_x, 0, inverse, inverse_y),
                            resample=Image.Resampling.BILINEAR)
    if alpha < 1:
        # Keep RGB and alpha premultiplied through the shutter blend.
        moved = moved.point([round(level * alpha) for level in range(256)] * 4)
    return moved


def motion_layer(layer, name, seconds, duration, fps):
    """Integrate neighboring layer positions across the frame's shutter interval."""
    profile = PROFILES.get(name)
    if profile is None or duration <= 0 or fps <= 0:
        return layer
    expose = profile.shutter / (2 * fps)
    enter, leave = windows(profile, duration)
    if enter + expose <= seconds <= duration - leave - expose:
        return layer
    source = layer.convert("RGBa")
    positions = [pose(profile, seconds + dt, duration) for dt in (-expose, 0, expose)]
    if positions[0] == positions[-1]:
        return move(source, *positions[1]).convert("RGBA")
    before, center, after = (move(source, *position) for position in positions)
    return Image.blend(Image.blend(before, after, .5), center, .5).convert("RGBA")


def depth_focus(frame, matte, strength, seconds, duration):
    """Defocus the room with a rack-in and rack-out, preserving the tracked subject."""
    if not strength or matte is None:
        return frame
    enter = min(.33, duration * .38)
    leave = min(.27, duration * .30)
    amount = strength * min(smooth(seconds / enter), smooth((duration - seconds) / leave))
    radius = amount * min(frame.width / 540, frame.height / 480) * 16
    if radius < .45:
        return frame
    small = frame.resize((max(1, frame.width // 2), max(1, frame.height // 2)), Image.Resampling.BOX)
    softened = small.filter(ImageFilter.GaussianBlur(radius / 2)).resize(frame.size, Image.Resampling.BILINEAR)
    return Image.composite(frame, softened, matte)
