"""Pack registered straight-alpha frames into small, independently decoded WebP pages."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

import cv2
import numpy as np
from PIL import Image

from motion_io import require
from sprites import nearest_rgb


GUTTER = 2


def decode(data, expected_format, expected_size=None):
    with Image.open(BytesIO(data)) as image:
        require(image.format == expected_format and image.mode == "RGBA" and image.n_frames == 1,
                f"Expected a single straight-alpha {expected_format} image")
        require(expected_size is None or image.size == tuple(expected_size), "Wrong atlas or frame size")
        return image.copy()


def visible_equal(first, second):
    a, b = np.asarray(first), np.asarray(second)
    if a.shape != b.shape or not np.array_equal(a[..., 3], b[..., 3]):
        return False
    mask = a[..., 3] > 0
    return np.array_equal(a[mask], b[mask])


def registered_tile(tile, offset, canvas, divisor):
    """Downsample on the canvas grid without sampling adjacent atlas tiles or hidden RGB."""
    x, y = offset
    left, top = x // divisor, y // divisor
    right = (x + tile.width + divisor - 1) // divisor
    bottom = (y + tile.height + divisor - 1) // divisor
    if divisor == 1:
        resized = tile
    else:
        aligned = Image.new("RGBA", ((right - left) * divisor, (bottom - top) * divisor))
        aligned.paste(tile, (x % divisor, y % divisor))
        pixels = np.asarray(aligned, dtype=np.float32)
        pixels[..., :3] *= pixels[..., 3:4]
        small = cv2.resize(pixels, (right - left, bottom - top), interpolation=cv2.INTER_AREA)
        np.divide(small[..., :3], small[..., 3:4], out=small[..., :3], where=small[..., 3:4] > 0)
        resized = Image.fromarray(np.rint(small).astype(np.uint8))
    box = resized.getchannel("A").getbbox()
    require(box is not None, "Frame is transparent at the requested export scale")
    # Keep a transparent pixel inside the draw rectangle wherever the source canvas allows it.
    dst_width, dst_height = ((size + divisor - 1) // divisor for size in canvas)
    x0, y0 = max(0, left + box[0] - 1), max(0, top + box[1] - 1)
    x1, y1 = min(dst_width, left + box[2] + 1), min(dst_height, top + box[3] + 1)
    rgba = np.array(resized.crop((x0 - left, y0 - top, x1 - left, y1 - top)), copy=True)
    rgba[rgba[..., 3] == 0] = 0
    return Image.fromarray(rgba), [x0, y0]


def padded_tile(tile):
    rgba = np.pad(np.asarray(tile), ((GUTTER, GUTTER), (GUTTER, GUTTER), (0, 0)))
    visible = rgba[..., 3] > 0
    # Only the local filter footprint needs hidden RGB. Keep the rest of the page zero.
    halo = cv2.dilate(visible.astype(np.uint8), np.ones((3, 3), dtype=np.uint8), iterations=GUTTER) > 0
    palette, labels = nearest_rgb(rgba, visible)
    fill = halo & ~visible
    rgba[..., :3][fill] = palette[labels[fill]]
    return Image.fromarray(rgba)


@dataclass
class Placement:
    page: int
    rect: list[int]
    padded: Image.Image


def layout(tiles, limit):
    placements = {}
    pages = [[]]
    x = y = row_height = 0
    for key in sorted(tiles, key=lambda key: -tiles[key].height):
        padded = padded_tile(tiles[key])
        width, height = padded.size
        require(max(width, height) <= limit, "Frame and gutter exceed the atlas limit")
        if x + width > limit:
            x, y, row_height = 0, y + row_height, 0
        if y + height > limit:
            pages.append([])
            x = y = row_height = 0
        rect = [x + GUTTER, y + GUTTER, width - 2 * GUTTER, height - 2 * GUTTER]
        placement = Placement(len(pages) - 1, rect, padded)
        pages[-1].append(placement)
        placements[key] = placement
        x += width
        row_height = max(row_height, height)
    return pages, placements


def write_pages(folder, tiles, limit):
    """Verify padded slots, lossless decode, and the source color/alpha of every unique tile."""
    pages, placements = layout(tiles, limit)
    files = []
    for page_number, slots in enumerate(pages):
        width = max(p.rect[0] + p.rect[2] + GUTTER for p in slots)
        height = max(p.rect[1] + p.rect[3] + GUTTER for p in slots)
        image = Image.new("RGBA", (width, height))
        used = np.zeros((height, width), dtype=np.bool_)
        for placement in slots:
            x, y, w, h = placement.rect
            slot = used[y-GUTTER:y+h+GUTTER, x-GUTTER:x+w+GUTTER]
            require(not slot.any(), "Atlas gutters overlap")
            slot[:] = True
            alpha = np.asarray(placement.padded)[..., 3]
            require(np.count_nonzero(alpha) == np.count_nonzero(alpha[GUTTER:-GUTTER, GUTTER:-GUTTER]),
                    "Atlas gutter contains visible pixels")
            image.paste(placement.padded, (x-GUTTER, y-GUTTER))
        buffer = BytesIO()
        image.save(buffer, format="WEBP", lossless=True, method=4, exact=True)
        data = buffer.getvalue()
        decoded = decode(data, "WEBP", image.size)
        require(np.array_equal(np.asarray(decoded), np.asarray(image)), "WebP changed the RGBA or bleed pixels")
        require(not np.asarray(decoded)[~used].any(), "Pixels leaked outside their atlas slots")
        name = f"atlas-{page_number:02d}.webp"
        (folder / name).write_bytes(data)
        files.append({"file": name, "size": [width, height], "bytes": len(data), "sha256": sha256(data).hexdigest()})
    for key, tile in tiles.items():
        require(visible_equal(placements[key].padded.crop((GUTTER, GUTTER, GUTTER + tile.width, GUTTER + tile.height)), tile),
                "Padding changed visible tile colors or opacity")
    return files, placements
