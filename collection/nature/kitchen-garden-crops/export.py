#!/usr/bin/env python3
"""Export the collection's vector artwork as straight-alpha RGBA8 sprites."""

import argparse
import base64
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from PIL import Image

ROOT = Path(__file__).resolve().parent
SPECIES = ('carrot', 'wheat', 'radish', 'rice')
STAGES = ('seed', 'sprout', 'growing', 'mature', 'harvest')
DRY = ('soil_plot', *(f'{crop}_{stage}' for crop in SPECIES if crop != 'rice' for stage in STAGES))
WET = ('rice_paddy', *(f'rice_{stage}' for stage in STAGES), *(f'plant-only/rice_{stage}' for stage in STAGES[:-1]))
SPRITES = DRY + WET
WIDTH, HEIGHT = 192, 160
PREVIEWS = ('contact-sheet.png', 'placement-guide.png', 'ui-size.png',
            'rice-placement-guide.png', 'rice-ui-size.png')
SVG_NS = '{http://www.w3.org/2000/svg}'
COMMON_ATTRIBUTES = set('id transform fill stroke stroke-width stroke-linecap stroke-linejoin '
                        'opacity fill-opacity stroke-opacity fill-rule clip-rule clip-path'.split())
SVG_ATTRIBUTES = {
    'svg': {'width', 'height', 'viewBox'}, 'title': set(), 'desc': set(),
    'defs': set(), 'g': set(), 'clipPath': {'clipPathUnits'},
    'path': {'d'}, 'ellipse': {'cx', 'cy', 'rx', 'ry'}, 'circle': {'cx', 'cy', 'r'},
    'rect': {'x', 'y', 'width', 'height', 'rx', 'ry'}, 'line': {'x1', 'y1', 'x2', 'y2'},
    'polygon': {'points'}, 'polyline': {'points'},
    'linearGradient': {'x1', 'y1', 'x2', 'y2', 'gradientUnits', 'gradientTransform', 'spreadMethod'},
    'radialGradient': {'cx', 'cy', 'r', 'fx', 'fy', 'fr', 'gradientUnits', 'gradientTransform', 'spreadMethod'},
    'stop': {'offset', 'stop-color', 'stop-opacity'},
}
ElementTree.register_namespace('', SVG_NS[1:-1])
LOCAL_URL = re.compile(r'url\(\s*#([a-zA-Z_][\w.:-]*)\s*\)', re.ASCII)


def find_browser():
    for name in ('chromium', 'chromium-browser', 'google-chrome', 'chrome', 'msedge'):
        executable = shutil.which(name)
        if executable:
            return executable
    for env in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
        if env not in os.environ:
            continue
        parent = Path(os.environ[env])
        for browser in ('Google/Chrome/Application/chrome.exe', 'Microsoft/Edge/Application/msedge.exe'):
            if (path := parent / browser).is_file():
                return str(path)
    raise SystemExit('Supply a local Chromium, Chrome or Edge executable with --browser.')


def vector_source(path):
    raw = path.read_bytes()
    if re.search(rb'<!DOCTYPE|<!ENTITY', raw, re.IGNORECASE):
        raise ValueError(f'{path.name}: SVG declarations must be self-contained.')
    svg = ElementTree.fromstring(raw)
    if svg.tag != f'{SVG_NS}svg' or svg.get('viewBox') != f'0 0 {WIDTH} {HEIGHT}':
        raise ValueError(f'{path.name}: expected a {WIDTH} × {HEIGHT} SVG.')
    ids = {value for element in svg.iter() if (value := element.get('id'))}
    for element in svg.iter():
        kind = element.tag.removeprefix(SVG_NS)
        if element.tag != f'{SVG_NS}{kind}' or kind not in SVG_ATTRIBUTES:
            raise ValueError(f'{path.name}: {element.tag} is outside the vector drawing format.')
        extra = element.attrib.keys() - (SVG_ATTRIBUTES[kind] | COMMON_ATTRIBUTES)
        if extra:
            raise ValueError(f'{path.name}: unsupported SVG attributes {sorted(extra)}.')
        for key in ('fill', 'stroke', 'clip-path', 'stop-color'):
            value = element.get(key, '')
            if 'url' in value.casefold():
                reference = LOCAL_URL.fullmatch(value)
                if reference is None or reference[1] not in ids:
                    raise ValueError(f'{path.name}: {key} must reference a vector definition in this drawing.')
    # Serialize only the parsed drawing. Processing instructions and doctypes
    # from the source file have no place in the renderer input.
    return ElementTree.tostring(svg, encoding='utf-8')


def paddy_sprite(source):
    # The rice masters were painted on level terraces at 4x with Qt's CPU
    # rasterizer. Keep its edge coverage, including the registered hand crop.
    from PySide6.QtCore import QByteArray, QRectF
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    renderer = QSvgRenderer(QByteArray(vector_source(source)))
    if not renderer.isValid():
        raise ValueError(f'Invalid SVG: {source}')
    w, h = WIDTH * 4, HEIGHT * 4
    image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, w, h))
    painter.end()
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    sprite = Image.frombytes('RGBA', (w, h), image.constBits().tobytes())
    return sprite.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def export(browser, output):
    wet = {key: paddy_sprite(ROOT / 'source' / f'{key}.svg') for key in WET}
    scale, cols = 3, 4
    w, h = WIDTH * scale, HEIGHT * scale
    atlas_size = cols * w, math.ceil(len(DRY) / cols) * h
    markup = ['<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0">']
    for i, key in enumerate(DRY):
        data = base64.b64encode(vector_source(ROOT / 'source' / f'{key}.svg')).decode('ascii')
        x, y = i % cols * w, i // cols * h
        markup.append(f'<img width="{w}" height="{h}" alt="" style="position:absolute;left:{x}px;top:{y}px"'
                      f' src="data:image/svg+xml;base64,{data}">')
    markup.append('</body></html>')
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='kitchen-garden-svg-') as temp:
        work = Path(temp)
        page = work / 'atlas.html'
        screenshot = work / 'atlas.png'
        page.write_text('\n'.join(markup), encoding='utf-8')
        proc = subprocess.run([browser, '--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
                               '--no-default-browser-check', '--disable-background-networking', '--disable-extensions',
                               '--force-device-scale-factor=1', '--default-background-color=00000000',
                               f'--window-size={atlas_size[0]},{atlas_size[1]}', f'--user-data-dir={work / "profile"}',
                               f'--screenshot={screenshot}', page.as_uri()], capture_output=True, timeout=60)
        if proc.returncode or not screenshot.is_file():
            raise RuntimeError(proc.stderr.decode(errors='replace'))
        with Image.open(screenshot) as atlas:
            if atlas.mode != 'RGBA' or atlas.size != atlas_size or atlas.getpixel((0, 0))[3] != 0:
                raise ValueError('Expected a transparent supersampled atlas.')
            for i, key in enumerate(DRY):
                x, y = i % cols * w, i // cols * h
                sprite = atlas.crop((x, y, x + w, y + h)).resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
                path = output / f'{key}.png'
                path.parent.mkdir(parents=True, exist_ok=True)
                sprite.save(path, optimize=True)
                print(f'{key}.png {sprite.getbbox()}')
    for key, sprite in wet.items():
        path = output / f'{key}.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        sprite.save(path, optimize=True)
        print(f'{key}.png {sprite.getbbox()}')


def update_checksums():
    registry = ROOT / 'asset.json'
    asset = json.loads(registry.read_text(encoding='utf-8'))
    for key in SPRITES:
        spec = asset['gameExport']['sprites'][key]
        path = ROOT / 'exports' / f'{key}.png'
        spec['sha256'] = sha256(path.read_bytes()).hexdigest()
        with Image.open(path) as image:
            left, top, right, bottom = image.getchannel('A').getbbox()
        spec['contentBoundsPx'] = [left, top, right - left, bottom - top]
    asset['previewChecksums'] = {f'previews/{name}': sha256((ROOT / 'previews' / name).read_bytes()).hexdigest()
                                 for name in PREVIEWS}
    registry.write_text(json.dumps(asset, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', help='Path to Chromium, Chrome or Edge')
    parser.add_argument('--output', type=Path, default=ROOT / 'exports')
    args = parser.parse_args()
    export(args.browser or find_browser(), args.output)
    if args.output.resolve() == (ROOT / 'exports').resolve():
        update_checksums()
