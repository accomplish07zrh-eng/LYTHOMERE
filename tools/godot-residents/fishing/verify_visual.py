"""Contact sheets and filmstrips read solely from the delivered independent PNGs."""
from html import escape
from itertools import accumulate
from pathlib import Path
import os
from tempfile import NamedTemporaryFile

from PIL import Image, ImageDraw, ImageFont

from verify_frames import official_paths
from motion_io import local_file, read_json
from sources import DIRECTIONS

KEYFRAMES = {
    'fishing-cast': (0, 5, 8, 9, 12, 15),
    'fishing-wait': (0, 4, 8, 12, 14, 19),
    'fishing-reel': (0, 4, 5, 8, 11, 15),
    'farm-till': (0, 3, 6, 7, 8, 11),
    'farm-sow': (0, 4, 6, 7, 9, 13),
    'farm-water': (0, 4, 5, 8, 12, 15),
    'farm-harvest': (0, 4, 5, 7, 9, 13),
}
BG, TILE, INK, MUTED, ACCENT = '#222832', '#76808c', '#eef2f6', '#c3cdd9', '#ffdb93'
CELL_W, CELL_H, LEFT = 158, 140, 119


def font(size, bold=False):
    system = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    path = system / ('seguisb.ttf' if bold else 'segoeui.ttf')
    return ImageFont.truetype(str(path), size) if path.is_file() else ImageFont.load_default(size)


TITLE = font(24, bold=True)
LABEL = font(13, bold=True)
SMALL = font(11)


def replace_file(path, writer):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        stage = Path(tmp.name)
    try:
        writer(stage)
        stage.replace(path)
    finally:
        stage.unlink(missing_ok=True)


def save_png(image, path):
    replace_file(path, lambda temp: image.save(temp, format='PNG', compress_level=2))


def choose_frames(action, count):
    return tuple(i for i in KEYFRAMES[action] if i < count-1) + (count-1,)


def event_labels(seq):
    return {event['frame']: event['name'] for event in seq['events'] if event['name'] != 'rod-tip-track'}


def tile(panel, draw, x, y, w, h, sprite, label, cue):
    draw.rounded_rectangle((x+1, y+1, x+w-2, y+h-22), radius=4, fill=TILE)
    if sprite.width > w-4 or sprite.height > h-25:
        sprite = sprite.copy()
        sprite.thumbnail((w-4, h-25), Image.Resampling.LANCZOS)
    panel.paste(sprite, (x+(w-sprite.width)//2, y+(h-21-sprite.height)//2), sprite)
    draw.text((x+4, y+h-20), str(label), font=SMALL, fill=INK)
    if cue:
        draw.text((x+w-4, y+h-20), cue, anchor='ra', font=SMALL, fill=ACCENT)


def review_row(direction, seq, samples):
    row = Image.new('RGB', (LEFT+CELL_W*len(KEYFRAMES[seq['action']]), CELL_H), BG)
    draw = ImageDraw.Draw(row)
    starts = list(accumulate((r['duration_ms'] for r in seq['frames']), initial=0))
    cues = event_labels(seq)
    draw.text((11, 16), direction, fill=INK, font=LABEL)
    draw.text((11, 40), f'{len(seq["frames"])} frames', fill=MUTED, font=SMALL)
    draw.text((11, 57), f'{seq["duration_ms"]} ms', fill=MUTED, font=SMALL)
    for col, (i, sprite) in enumerate(sorted(samples.items())):
        tile(row, draw, LEFT+col*CELL_W, 0, CELL_W, CELL_H, sprite, f'{i:02d} / {starts[i]} ms', cues.get(i, ''))
    return row


def contact_sheet(path, thumb, actor, action, rows):
    head = 68
    width = LEFT + CELL_W * len(KEYFRAMES[action])
    image = Image.new('RGB', (width, head+CELL_H*len(DIRECTIONS)+8), BG)
    draw = ImageDraw.Draw(image)
    draw.text((12, 10), f'{actor} / {action}', fill=INK, font=TITLE)
    draw.text((13, 44), 'Published PNG key frames • frame index / elapsed milliseconds', fill=MUTED, font=LABEL)
    for i, direction in enumerate(DIRECTIONS):
        y = head+i*CELL_H
        if rows.get(direction):
            with Image.open(rows[direction]) as row:
                image.paste(row, (0, y))
        else:
            draw.text((12, y+20), f'{direction}   —   pending', fill=MUTED, font=LABEL)
    save_png(image, path)
    image.thumbnail((256, 288), Image.Resampling.LANCZOS)
    replace_file(thumb, lambda temp: image.save(temp, format='WEBP', quality=86))


def film_path(review, group, key):
    actor, action, direction = key
    return review / group / 'films' / actor / action / f'{direction}.png'


def make_film(release, path, key):
    sequence, _ = official_paths(release, key)
    seq = read_json(sequence / 'sequence.json')
    left, top = seq['sheet']['offset']
    width, height = seq['sheet']['cell_size']
    box = left, top, left+width, top+height
    cues = event_labels(seq)
    starts = list(accumulate((r['duration_ms'] for r in seq['frames']), initial=0))
    w, h, heading, cols = 212, 183, 68, 5
    rows = (len(seq['frames'])+cols-1)//cols
    film = Image.new('RGB', (w*cols, heading+h*rows+6), BG)
    draw = ImageDraw.Draw(film)
    draw.text((12, 9), ' / '.join(key), fill=INK, font=TITLE)
    draw.text((13, 43), 'Every published PNG • frame index / start time • event names in gold', fill=MUTED, font=LABEL)
    for i, record in enumerate(seq['frames']):
        with Image.open(local_file(sequence, record['file'])) as frame:
            sprite = frame.crop(box)
        sprite.thumbnail((w-4, h-25), Image.Resampling.LANCZOS)
        tile(film, draw, i%cols*w, heading+i//cols*h, w, h, sprite, f'{i:02d} / {starts[i]} ms', cues.get(i, ''))
    save_png(film, path)


def html_index(review, groups, actors, summaries, rows, summaries_by_group):
    findings = []
    for (group, actor, action, direction), row in rows.items():
        if not (row.get('visual_status') or '').endswith('-issue'):
            continue
        closeup = f'{group}/close-ups/{actor}/{action}-{direction}.png'
        link = closeup if (review / closeup).is_file() else row['film'] or row['contact']
        label = escape(f'{actor} / {action} / {direction}')
        findings.append(f'<li><a href="{escape(link)}">{label}</a> · {escape(row["visual_note"])}</li>')
    sections = []
    for group, actions in groups.items():
        summary = summaries_by_group[group]
        sections.append(f'<section><h2>{escape(group.title())}</h2><p>{summary["pass_clips"]}/{summary["clips"]} clips passed · '
                        f'{summary["frames"]:,} source frames · {summary["visual_clips"]} clips reviewed visually · '
                        f'<a href="{group}/coverage.csv">Coverage CSV</a></p>')
        sections.append('<table><thead><tr><th>Character</th>' + ''.join(f'<th>{escape(a)}</th>' for a in actions) + '</tr></thead><tbody>')
        for actor in actors:
            columns = [f'<th scope="row">{escape(actor)}</th>']
            for action in actions:
                passed, present, reviewed = summaries[group, actor, action]
                label = f'{passed}/8 pass · {reviewed}/8 viewed'
                if present:
                    base = f'{actor}/{action}'
                    films = []
                    for direction in DIRECTIONS:
                        rel = f'{group}/films/{base}/{direction}.png'
                        row = rows[group, actor, action, direction]
                        if row.get('film'):
                            films.append(f'<a href="{rel}">{direction}</a>')
                    film_links = ' · '.join(films)
                    columns.append(f'<td><a href="{group}/contacts/{base}.png"><img loading="lazy" '
                                   f'src="{group}/thumbs/{base}.webp" alt="{actor} {action} eight directions"></a>'
                                   f'<div>{label}</div><div class="films">{film_links}</div></td>')
                else:
                    columns.append('<td>Awaiting clips</td>')
            sections.append('<tr>' + ''.join(columns) + '</tr>')
        sections.append('</tbody></table></section>')
    html = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Resident action review</title><style>
body{background:#21262e;color:#f3f5f8;margin:24px;font:15px/1.5 system-ui,sans-serif}h1,h2{line-height:1.16}
a{color:#f2d3a1}section{overflow-x:auto;margin-bottom:34px}table{border-collapse:collapse;width:100%}
th,td{padding:8px;border-bottom:1px solid #495462;text-align:left;vertical-align:top}th{white-space:nowrap}
img{width:min(17vw,218px);min-width:120px;height:auto;border:1px solid #536171}td{min-width:130px}.films{font-size:12px}
</style><h1>Resident action review</h1><p>Open a thumbnail for eight directions. Direction links open an all-frame filmstrip.</p>'''
    if (review/'revision-changes.csv').is_file():
        html += '<p><a href="before-revisions/index.html">Review before revisions</a> · <a href="revision-changes.csv">Revision changes CSV</a></p>'
    if findings:
        html += '<section><h2>Visual findings</h2><ul>' + '\n'.join(findings) + '</ul></section>'
    replace_file(review/'index.html', lambda tmp: tmp.write_text(html + '\n'.join(sections) + '</html>\n', encoding='utf-8'))
