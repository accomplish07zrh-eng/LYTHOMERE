#!/usr/bin/env python3
"""Rasterize the editable fishing artwork and make previews from the exported PNGs."""
import argparse
import base64
import hashlib
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

WORK = Path(__file__).resolve().parent
ICONS = (
    ("silver_minnow", "小银鱼"),
    ("green_scale", "青鳞"),
    ("floating_perch", "浮岛鲈"),
    ("moonlight_carp", "月光鲤"),
    ("old_boot", "旧靴子"),
)
ART_SIZE = (192, 144)
RESULT_SLOT = (46, 34)
LIST_SLOT = (42, 30)
SMALL_SLOT = (32, 32)
PREVIEW_FILES = ("contact-sheet.png", "preview-32px.png")
RESAMPLE = Image.Resampling.LANCZOS


def rasterize(browser):
    width, height = ART_SIZE
    scale = 3
    cell_w, cell_h = width * scale, height * scale
    atlas_w, atlas_h = 3 * cell_w, 2 * cell_h
    tiles = []
    for index, (key, _) in enumerate(ICONS):
        svg = (WORK / "source" / f"{key}.svg").read_bytes()
        source = base64.b64encode(svg).decode("ascii")
        x, y = index % 3 * cell_w, index // 3 * cell_h
        tiles.append(
            f'<img src="data:image/svg+xml;base64,{source}" width="{cell_w}" height="{cell_h}" '
            f'style="position:absolute;left:{x}px;top:{y}px" alt="">'
        )
    with TemporaryDirectory(prefix="resident-fishing-") as directory:
        temp = Path(directory)
        page = temp / "atlas.html"
        atlas_file = temp / "atlas.png"
        page.write_text('<!doctype html><body style="margin:0">' + "\n".join(tiles), encoding="utf-8")
        run = subprocess.run(
            [str(browser), "--headless", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
             "--no-default-browser-check", "--no-proxy-server", "--disable-background-networking",
             "--force-device-scale-factor=1", "--default-background-color=00000000",
             f"--window-size={atlas_w},{atlas_h}", f"--user-data-dir={temp / 'chrome'}",
             f"--screenshot={atlas_file}", page.as_uri()],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        if run.returncode or not atlas_file.is_file():
            raise RuntimeError(f"Chromium screenshot failed ({run.returncode}): {run.stderr}")
        result = {}
        with Image.open(atlas_file) as atlas:
            if atlas.mode != "RGBA" or atlas.size != (atlas_w, atlas_h) or atlas.getpixel((0, 0))[3] != 0:
                raise ValueError(f"Expected a transparent RGBA atlas, got {atlas.mode} {atlas.size}")
            for index, (key, _) in enumerate(ICONS):
                x, y = index % 3 * cell_w, index // 3 * cell_h
                tile = atlas.crop((x, y, x + cell_w, y + cell_h))
                icon = tile.resize(ART_SIZE, RESAMPLE)
                alpha = icon.getchannel("A")
                bounds = alpha.getbbox()
                if not bounds or alpha.getextrema() != (0, 255):
                    raise ValueError(f"Expected opaque artwork on a transparent canvas for {key}")
                left, top, right, bottom = bounds
                if min(left, top, width - right, height - bottom) < 3:
                    raise ValueError(f"Artwork is too close to the canvas edge for {key}: {bounds}")
                result[key] = icon
    return result


def fit_icon(icon, slot):
    fitted = icon.copy()
    fitted.thumbnail(slot, RESAMPLE)
    result = Image.new("RGBA", slot)
    result.alpha_composite(fitted, ((slot[0] - fitted.width) // 2, (slot[1] - fitted.height) // 2))
    return result


def build_previews(icons):
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    title = ImageFont.truetype(str(fonts / "msyhbd.ttc"), 26)
    name = ImageFont.truetype(str(fonts / "msyhbd.ttc"), 17)
    text = ImageFont.truetype(str(fonts / "msyh.ttc"), 12)
    key_font = ImageFont.truetype(str(fonts / "consola.ttf"), 13)

    contact = Image.new("RGBA", (1128, 376), "#f2ebdd")
    strip = Image.new("RGBA", (len(ICONS) * SMALL_SLOT[0], SMALL_SLOT[1]))
    draw = ImageDraw.Draw(contact)
    draw.text((23, 18), "浮岛小镇 · 渔获图标", font=title, fill="#283735")
    draw.text((24, 55), "上排为 192 × 144 正式像素，下排为游戏尺寸与 32 px 预览。", font=text, fill="#525d54")
    for index, (key, label) in enumerate(ICONS):
        x = 24 + index * 217
        icon = icons[key]
        draw.rounded_rectangle((x, 85, x + 211, 352), radius=10, fill="#f9f3e8", outline="#d8cbb5")
        draw.rounded_rectangle((x + 9, 93, x + 201, 237), radius=6, fill="#eae2d1")
        contact.alpha_composite(icon, (x + 10, 93))
        draw.text((x + 11, 245), label, font=name, fill="#2b3835")
        draw.text((x + 12, 270), key, font=key_font, fill="#52605a")
        draw.rounded_rectangle((x + 8, 298, x + 203, 347), radius=7, fill="#1e2127")
        for slot, cx, dimension in (
            (RESULT_SLOT, 42, "46×34"), (LIST_SLOT, 105, "42×30"), (SMALL_SLOT, 168, "32 px"),
        ):
            thumb = fit_icon(icon, slot)
            contact.alpha_composite(thumb, (x + cx - slot[0] // 2, 315 - slot[1] // 2))
            draw.text((x + cx, 339), dimension, font=text, fill="#dfd7c8", anchor="mm")
            if slot == SMALL_SLOT:
                strip.alpha_composite(thumb, (index * SMALL_SLOT[0], 0))
    return contact, strip


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", type=Path, default=Path("C:/Program Files/Google/Chrome/Application/chrome.exe"))
    parser.add_argument("--game-dir", type=Path, help="copy PNG bytes to the game's assets/fish directory")
    parser.add_argument("--review-dir", type=Path, help="copy the two previews to a release directory")
    args = parser.parse_args()

    icons = rasterize(args.browser)
    exports = WORK / "exports"
    exports.mkdir(exist_ok=True)
    for key, icon in icons.items():
        icon.save(exports / f"{key}.png", optimize=True)
    previews = WORK / "previews"
    previews.mkdir(exist_ok=True)
    # Read the saved masters so both previews reflect the exact files shipped to the game.
    for key, _ in ICONS:
        with Image.open(exports / f"{key}.png") as saved:
            icons[key] = saved.copy()
    for filename, image in zip(PREVIEW_FILES, build_previews(icons), strict=True):
        image.save(previews / filename, optimize=True)

    checked = [WORK / "source" / f"{key}.svg" for key, _ in ICONS]
    checked.extend(exports / f"{key}.png" for key, _ in ICONS)
    checked.extend(previews / name for name in PREVIEW_FILES)
    checksums = [
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(WORK).as_posix()}"
        for path in sorted(checked)
    ]
    (WORK / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="ascii", newline="\n")
    if args.game_dir:
        args.game_dir.mkdir(parents=True, exist_ok=True)
        for key, _ in ICONS:
            shutil.copyfile(exports / f"{key}.png", args.game_dir / f"{key}.png")
    if args.review_dir:
        args.review_dir.mkdir(parents=True, exist_ok=True)
        for filename in PREVIEW_FILES:
            shutil.copyfile(previews / filename, args.review_dir / filename)
    print(f"Exported {len(icons)} RGBA icons at {ART_SIZE[0]}×{ART_SIZE[1]} and both previews.")


if __name__ == "__main__":
    main()
