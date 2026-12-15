from PIL import Image, ImageDraw, ImageFont
import numpy as np
from pathlib import Path
import random

root = Path(__file__).resolve().parents[1]
size = (1440, 810)
y, x = np.mgrid[:810, :1440]
canvas = np.full((810, 1440, 3), [18.0, 14.0, 40.0])
for cx, cy, r, tint in [
    (120, 820, 540, [80, 5, 72]),
    (920, 90, 460, [38, 14, 80]),
    (1490, 590, 450, [0, 62, 96]),
    (690, 300, 225, [52, 13, 61]),
]:
    canvas += np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / r**2)[:, :, None] * tint
canvas += np.random.default_rng(13).normal(0, 1, (810, 1440, 1))
image = Image.fromarray(canvas.clip(0, 255).astype("uint8"))
draw = ImageDraw.Draw(image, "RGBA")
rng = random.Random(13)
for _ in range(155):
    a, b = rng.randrange(1440), rng.randrange(810)
    if 410 < a < 1030 and 80 < b < 700:
        continue
    r = rng.choice([1, 1, 1, 2, 3])
    draw.ellipse(
        (a - r, b - r, a + r, b + r), fill=(225, 216, 255, rng.randint(50, 185))
    )
for side, tint in [(1, (255, 70, 160)), (-1, (48, 213, 255))]:
    for i in range(20):
        points = []
        for yy in range(-10, 830, 2):
            u = yy if side == 1 else 810 - yy
            xx = (
                -220
                + u * 0.61
                + 110 * np.sin(u / 150 + i * 0.05)
                + i * (13 - u * 0.006)
            )
            points.append((xx if side == 1 else 1440 - xx, yy))
        draw.line(points, fill=(*tint, 44 + i * 3), width=2)
for cx, cy, r in [
    (296, 279, 19),
    (1136, 539, 23),
    (1200, 124, 10),
    (412, 635, 10),
    (957, 248, 14),
    (478, 159, 8),
]:
    draw.polygon(
        [
            (
                cx + np.cos(k * np.pi / 4) * (r if k % 2 == 0 else r * 0.25),
                cy + np.sin(k * np.pi / 4) * (r if k % 2 == 0 else r * 0.25),
            )
            for k in range(8)
        ],
        fill=(247, 222, 255, 219),
    )
logo = (
    Image.open(root / "branding/deblissos-logo.png")
    .convert("RGBA")
    .resize((440, 440), Image.Resampling.LANCZOS)
)
image.paste(logo, (500, 44), logo)
font = "/usr/share/fonts/noto/NotoSans-Bold.ttf"
draw.text(
    (720, 533),
    "DeblissOS",
    font=ImageFont.truetype(font, 117),
    anchor="mm",
    fill="white",
)
draw.text(
    (720, 655),
    "C L A S S R O O M    /    1 3",
    font=ImageFont.truetype(font, 36),
    anchor="mm",
    fill="#d7ccff",
)
mask = Image.new("L", size, 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, 1439, 809), 38, fill=255)
image.putalpha(mask)
image.save(root / "config/live-iso/calamares/deblissos/welcome.png")
