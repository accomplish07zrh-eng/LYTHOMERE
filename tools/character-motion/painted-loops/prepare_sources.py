"""Cut the supplied three-view boards locally when edited RGBA drawings are unavailable."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

from local_files import WORKSPACE, config_path, read, select_ids, write


class Matte:
    def __init__(self, weights):
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(weights), sess_options=options,
                                            providers=['CPUExecutionProvider'])

    def __call__(self, image):
        size = self.session.get_inputs()[0].shape[2]
        fit = ImageOps.contain(image, (size, size), Image.Resampling.LANCZOS)
        x, y = (size - fit.width) // 2, (size - fit.height) // 2
        canvas = Image.new('RGB', (size, size))
        canvas.paste(fit, (x, y))
        tensor = np.asarray(canvas, dtype=np.float32).transpose(2, 0, 1)[None] / 255
        logits = self.session.run([self.session.get_outputs()[-1].name], {self.session.get_inputs()[0].name: tensor})[-1].squeeze()
        matte = logits if logits.min() >= 0 and logits.max() <= 1 else 1 / (1 + np.exp(-np.clip(logits, -50, 50)))
        matte = cv2.resize(matte, (size, size))[y:y + fit.height, x:x + fit.width]
        return cv2.resize(matte, image.size, interpolation=cv2.INTER_CUBIC)


def alpha_cut(image, matte):
    rgb = np.asarray(image, dtype=np.float32)
    paper_like = (rgb.min(axis=2) > 234) & (np.ptp(rgb, axis=2) < 12)
    paper = np.median(rgb[paper_like], axis=0) if paper_like.any() else np.array([248, 248, 248])
    contrast = np.max(paper - rgb, axis=2)
    # Keep thin ink around the model boundary. Pale clothing inside the silhouette stays opaque.
    body = (matte > .65).astype(np.uint8)
    near = cv2.dilate(body, np.ones((7, 7), dtype=np.uint8)) > 0
    ink = np.clip((contrast - 7) / 27, 0, 1) * near
    a = np.maximum(np.clip((matte - .13) / .78, 0, 1), ink)
    cnt, labels, stats, _ = cv2.connectedComponentsWithStats((a > .055).astype(np.uint8), 8)
    if cnt < 2:
        raise ValueError('Empty matte')
    a[labels != 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])] = 0
    color = np.clip(paper + (rgb - paper) / np.maximum(a[..., None], .18), 0, 255)
    rgba = np.dstack((np.rint(color).astype(np.uint8), np.rint(a * 255).astype(np.uint8)))
    rgba[rgba[..., 3] == 0] = 0
    return Image.fromarray(rgba)


def cut_board(path, spec, out, matte):
    with Image.open(path) as image:
        board = image.convert('RGB')
    out.mkdir(parents=True, exist_ok=True)
    views = {}
    for key, yaw in {'front': 0, 'side': -90, 'back': 180}.items():
        left, top, right, bottom = spec[key]
        crop = board.crop((left, top, right, bottom))
        for x0, y0, x1, y1 in spec.get('erase', {}).get(key, []):
            ImageDraw.Draw(crop).rectangle([x0-left, y0-top, x1-left, y1-top], fill=crop.getpixel((0, 0)))
        rgba = alpha_cut(crop, matte(crop))
        x0, y0, x1, y1 = rgba.getchannel('A').getbbox()
        rgba.crop((x0, y0, x1, y1)).save(out / f'{key}.png')
        views[key] = {'file': f'{key}.png', 'yaw': {'degreesApprox': yaw},
                      'sourceBoxPx': [left+x0, top+y0, left+x1, top+y1],
                      'screenFacing': {0: 'camera', 180: 'away', -90: 'screen-left'}[yaw]}
    write(out / 'views.json', {'source': {'originalFilename': path.name, 'sizePx': list(board.size),
                                         'sha256': hashlib.sha256(path.read_bytes()).hexdigest()},
                               'views': views})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ids', nargs='*')
    parser.add_argument('--workspace', type=Path, default=WORKSPACE)
    parser.add_argument('--boards', type=Path, help='Folder with the original board images')
    parser.add_argument('--board-spec', type=Path, help='JSON with board filenames and crop boxes by character ID')
    parser.add_argument('--model', type=Path, required=True, help='Path to local AnimeSeg ONNX weights')
    parser.add_argument('--output', type=Path, help='Override the workspace RGBA cache folder')
    args = parser.parse_args()
    specs = read(args.board_spec or config_path(args.workspace, 'boards.json'))
    ids = select_ids(specs, args.ids)
    boards = args.boards or args.workspace / 'boards'
    output = args.output or args.workspace / 'rgba'
    matte = Matte(args.model)
    for key in ids:
        spec = specs[key]
        cut_board(boards / spec['file'], spec, output / key, matte)
        print(f'{key}: 3 RGBA views', flush=True)


if __name__ == '__main__':
    cv2.setNumThreads(1)
    main()
