"""Verify one published sequence and its registered, lossless game clip."""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
from itertools import accumulate, combinations
from math import ceil, dist, isclose
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / 'character-motion')]
from atlas import decode
from install import FARM_ACTIONS, FISHING_ACTIONS, lossless_webp, validate_clip
from motion_io import integer, local_file, pixel_pair, read_json, require
from performance import ACTIONS as FISH_BEATS, STYLES, Style
from sources import ANGLES

FISH_CUES = {
    'fishing-cast': [(5, 'backswing'), (9, 'line-release')],
    'fishing-wait': [],
    'fishing-reel': [(4, 'line-tight'), (8, 'lift')],
}
FARM_CUES = {
    'farm-till': [(6, 'hoe-contact'), (8, 'soil-turn')],
    'farm-sow': [(6, 'seed-release'), (9, 'seeds-land')],
    'farm-water': [(5, 'water-pour'), (8, 'water-contact'), (12, 'pour-stop')],
    'farm-harvest': [(5, 'crop-grasp'), (7, 'root-pull'), (9, 'harvest-lift')],
}
CHECKS = ('png', 'sheet', 'apng', 'atlas', 'foot_anchor', 'timing', 'duplicates', 'edges',
          'events', 'rod_tip', 'endpoints')
METRICS = ('frames', 'png_frames', 'sheet_match_frames', 'apng_match_frames', 'atlas_match_frames',
           'atlas_pages', 'duration_ms', 'min_canvas_margin_px', 'rod_tip_ink_frames',
           'rod_tip_nonpersistent_frames', 'rod_span_px', 'rod_max_step_px', 'rod_max_step_frame',
           'rod_loop_gap_px')


class Result:
    def __init__(self):
        self.checks = dict.fromkeys(CHECKS, '')
        self.details = {}
        self.metrics = dict.fromkeys(METRICS, 0)

    def test(self, check, condition, detail):
        if not condition:
            self.checks[check] = 'FAIL'
            messages = self.details.setdefault(check, [])
            if len(messages) < 4:
                messages.append(detail)
        elif not self.checks[check]:
            self.checks[check] = 'PASS'
        return condition


def official_paths(release, key):
    leaf = Path(*key)
    return release / 'sequences' / leaf, release / 'runtime' / 'clips' / leaf


def expected_holds(actor, action):
    beat = STYLES.get(actor, Style()).beat
    if action in FISHING_ACTIONS:
        count, duration = FISH_BEATS[action]
        total = round(duration * beat)
        ends = [round(i * total / count) for i in range(count + 1)]
    else:
        from fieldwork import _TIMING
        ends = [round(i * beat) for i in accumulate(_TIMING[action], initial=0)]
    return [b - a for a, b in zip(ends, ends[1:])]


def close(a, b):
    return isclose(a, b, rel_tol=0., abs_tol=1e-8)


def read_page(folder, entry):
    path = local_file(folder, entry['file'])
    raw = path.read_bytes()
    require(len(raw) == entry['bytes'] and sha256(raw).hexdigest() == entry['sha256'], f'Atlas hash/size: {path.name}')
    require(lossless_webp(raw), f'Expected lossless VP8L: {path.name}')
    return np.asarray(decode(raw, 'WEBP', entry['size']))


def area_half(image, bbox):
    """Area sampling with straight RGBA recovered from premultiplied 2×2 sums."""
    l, t, r, b = bbox
    origin = l // 2, t // 2
    even_box = origin[0] * 2, origin[1] * 2, (r + 1) // 2 * 2, (b + 1) // 2 * 2
    samples = np.asarray(image.crop(even_box), dtype=np.uint32)
    samples[..., :3] *= samples[..., 3:4]
    sums = samples[::2, ::2] + samples[1::2, ::2] + samples[::2, 1::2] + samples[1::2, 1::2]
    alpha = sums[..., 3:4]
    result = np.empty(sums.shape, np.uint8)
    result[..., 3:4] = np.rint(alpha * .25)
    rgb = np.zeros(sums.shape[:2] + (3,), np.float32)
    np.divide(sums[..., :3], alpha, out=rgb, where=alpha > 0)
    result[..., :3] = np.rint(rgb)
    result[result[..., 3] == 0] = 0
    return Image.fromarray(result), origin


def pixel_hash(image, bbox, *, offset=None):
    pixels = np.array(image.crop(bbox))
    pixels[pixels[..., 3] == 0] = 0
    registration = (pixels.shape, offset)
    digest = sha256(str(registration).encode('ascii'))
    digest.update(pixels)
    return digest.hexdigest()


def visible_equal(actual, expected):
    if actual.shape != expected.shape:
        return False
    alpha = expected[..., 3]
    if not np.array_equal(actual[..., 3], alpha):
        return False
    return not np.any((actual[..., :3] != expected[..., :3]) & (alpha[..., None] != 0))


def check_atlas_frame(result, pages, occupied, clip, index, frame, bbox):
    record = clip['frames'][index]
    page = record['page']
    x, y, w, h = record['rect']
    ox, oy = record['offset']
    gutter = clip['gutter_px']
    y0, y1 = y - gutter, y + h + gutter
    x0, x1 = x - gutter, x + w + gutter
    atlas = pages[page]
    inside = min(x0, y0) >= 0 and x1 <= atlas.shape[1] and y1 <= atlas.shape[0]
    actual = atlas[y:y+h, x:x+w]
    if result.test('atlas', inside, f'f{index:02d}: missing atlas gutter'):
        slot = occupied[page][y0:y1, x0:x1]
        result.test('atlas', not slot.any(), f'f{index:02d}: atlas slots overlap')
        slot[:] = True
        padded = atlas[y0:y1, x0:x1, 3]
        alpha = actual[..., 3]
        result.test('atlas', np.count_nonzero(padded) == np.count_nonzero(alpha), f'f{index:02d}: visible gutter')
        result.test('edges', not (alpha[0].any() or alpha[-1].any() or alpha[:, 0].any() or alpha[:, -1].any()),
                    f'f{index:02d}: no transparent pixel around atlas tile')
    small, origin = area_half(frame, bbox)
    box = small.getbbox()
    require(box is not None, f'f{index:02d}: no alpha after 2× reduction')
    ix, iy = origin
    cw, ch = clip['canvas']
    left, top = max(ix + box[0] - 1, 0), max(iy + box[1] - 1, 0)
    right, bottom = min(ix + box[2] + 1, cw), min(iy + box[3] + 1, ch)
    expected = np.asarray(small.crop((left - ix, top - iy, right - ix, bottom - iy)))
    result.test('foot_anchor', (ox, oy, w, h) == (left, top, right - left, bottom - top),
                f'f{index:02d}: tile at {ox, oy, w, h}; expected {left, top, right-left, bottom-top}')
    if result.test('atlas', visible_equal(actual, expected), f'f{index:02d}: differs from independent 2× area RGBA'):
        result.metrics['atlas_match_frames'] += 1
    tile = Image.fromarray(actual)
    return pixel_hash(tile, (0, 0, w, h))


def rod_geometry(result, track, seq):
    points = [pixel_pair(point, 'rod tip') for point in track]
    ppm = seq['pixels_per_metre']
    px, py = seq['pivot']
    w, h = seq['canvas']
    pixels = [(px + x * ppm, py - y * ppm) for x, y in points]
    result.test('rod_tip', all(2 <= x < w-2 and 2 <= y < h-2 for x, y in pixels), 'tip leaves the registered canvas')
    steps = [dist(a, b) for a, b in zip(pixels, pixels[1:])]
    require(steps, 'Rod track needs multiple points')
    span, biggest, gap = max(dist(a, b) for a, b in combinations(pixels, 2)), max(steps), dist(pixels[0], pixels[-1])
    fast_frame = steps.index(biggest) + 1
    result.metrics.update(rod_span_px=round(span, 2), rod_max_step_px=round(biggest, 2),
                          rod_max_step_frame=fast_frame, rod_loop_gap_px=round(gap, 2) if seq['loop'] else '')
    result.test('rod_tip', min(steps) > 0 and biggest < .39*h, 'rod tip repeats or jumps too far in one frame')
    action = seq['action']
    if action == 'fishing-wait':
        result.test('rod_tip', 0 < span < .04*h and gap <= max(4, biggest * 1.10), 'wait tip drifts or jumps at the loop seam')
    elif action == 'fishing-cast':
        result.test('rod_tip', span > .25*h and fast_frame in (8, 9), 'casting stroke missing around release')
    else:
        result.test('rod_tip', span > .15*h and fast_frame in range(4, 7) and pixels[8][1] < pixels[4][1],
                    'reel tip does not gather and then lift')
    return points, pixels


def measure_tip(result, pixel_tips, index, image, persistent):
    # The recorded tip is the blank's centre. Rings and antialiasing can put its
    # nearest ink a few pixels away. A tip over the body still has alpha support.
    alpha = image.getchannel('A')
    x, y = (round(v) for v in pixel_tips[index])
    near = alpha.crop((x-3, y-3, x+4, y+4))
    if result.test('rod_tip', near.getextrema()[1] >= 48, f'f{index:02d}: no ink near tip {(x, y)}'):
        result.metrics['rod_tip_ink_frames'] += 1
    if persistent is not None:
        np.logical_and(persistent, np.asarray(alpha) >= 48, out=persistent)


def verify_clip(release, key, sample_indices):
    sequence, runtime = official_paths(release, key)
    seq, clip = read_json(sequence / 'sequence.json'), read_json(runtime / 'clip.json')
    actor, action, direction = key
    validate_clip(clip, key)
    require(seq['format'] == 'lythomere.fishing-sequence/1', 'Wrong independent sequence format')
    require((seq['character_id'], seq['action'], seq['direction']) == key, 'Sequence identity differs from its path')
    canvas = tuple(integer(n, 'canvas size', 2) for n in seq['canvas'])
    require(len(canvas) == 2 and not any(n % 2 for n in canvas), 'Full canvas requires two even dimensions')
    count = len(seq['frames'])
    require(count == len(clip['frames']) and count >= 2, 'Runtime and independent frame counts differ')
    result = Result()
    holds = [integer(f['duration_ms'], 'hold', 1) for f in seq['frames']]
    starts = list(accumulate(holds, initial=0))[:-1]
    result.metrics.update(frames=count, duration_ms=sum(holds), atlas_pages=len(clip['atlases']))
    result.test('timing', holds == expected_holds(actor, action), 'Holds differ from authored timing')
    result.test('timing', holds == [f['duration_ms'] for f in clip['frames']] and
                sum(holds) == seq['duration_ms'] == clip['duration_ms'], 'Runtime, sequence durations or sum disagree')
    result.test('endpoints', seq['loop'] is clip['loop'] is (action == 'fishing-wait'), 'Wrong loop or one-shot flags')
    px, py = pixel_pair(seq['pivot'], 'source pivot')
    ppm = seq['pixels_per_metre']
    result.test('foot_anchor', clip['canvas'] == [n//2 for n in canvas] and
                all(close(a, b / 2) for a, b in zip(clip['pivot'], (px, py))) and
                ppm > 0 and close(clip['pixels_per_metre'], ppm / 2) and 0 <= px < canvas[0] and 0 <= py < canvas[1],
                'Runtime canvas, pixel density or foot pivot is not ½ of the registered source')
    result.test('foot_anchor', clip['in_place'] is True and clip['stride_metres'] == clip['speed_metres_per_second'] == 0 and
                seq['yaw_degrees'] == clip['yaw_degrees'] == ANGLES[direction] and
                close(seq['projection_degrees'], clip['projection_degrees']), 'Motion or view registration differs')
    result.test('events', seq['events'] == clip['events'], 'Runtime and sequence events differ')
    cues = FISH_CUES[action] if action in FISHING_ACTIONS else FARM_CUES[action]
    names = [(event['frame'], event['name']) for event in seq['events']]
    expected_names = cues + ([(0, 'rod-tip-track')] if action in FISHING_ACTIONS else [])
    result.test('events', names == expected_names, f'cue frames: {names}; expected {expected_names}')
    result.test('events', all(type(e['frame']) is int and 0 <= e['frame'] < count and e['time_ms'] == starts[e['frame']]
                              for e in seq['events']), 'Event timestamp differs from its frame start')
    tip_track = pixel_tips = persistent = None
    if action in FISHING_ACTIONS:
        track = next((e.get('billboard_metres', []) for e in seq['events'] if e['name'] == 'rod-tip-track'), [])
        if result.test('rod_tip', len(track) == count, f'rod has {len(track)} points for {count} frames'):
            tip_track, pixel_tips = rod_geometry(result, track, seq)
            persistent = np.ones((canvas[1], canvas[0]), dtype=bool)
    else:
        result.checks['rod_tip'] = 'N/A'
        result.metrics.update({key: '' for key in METRICS if key.startswith('rod_')})

    expected_names = [f'frames/{index:03d}.png' for index in range(count)]
    result.test('png', [f['file'] for f in seq['frames']] == expected_names and
                sorted(p.relative_to(sequence).as_posix() for p in (sequence/'frames').glob('*.png')) == expected_names,
                'Independent PNG names, ordering or count differ')
    named_sheet = seq['sheet']
    sw, sh = (integer(n, 'sheet cell size', 1) for n in named_sheet['cell_size'])
    sx, sy = (integer(n, 'sheet crop offset') for n in named_sheet['offset'])
    cols = integer(named_sheet['columns'], 'sheet columns', 1)
    rows = integer(named_sheet['rows'], 'sheet rows', 1)
    box = sx, sy, sx + sw, sy + sh
    require(cols * rows >= count and box[2] <= canvas[0] and box[3] <= canvas[1], 'Invalid sheet crop or grid')
    result.test('sheet', cols == 4 and rows == ceil(count / cols), 'Unexpected fixed-grid layout')
    names = [p['file'] for p in clip['atlases']]
    require(len(set(names)) == len(names), 'Duplicate atlas page names')
    gutter = integer(clip['gutter_px'], 'atlas gutter', 1)
    result.test('atlas', gutter == 2, 'Expected 2-pixel atlas gutter')
    pages = [read_page(runtime, p) for p in clip['atlases']]
    occupied = [np.zeros(page.shape[:2], dtype=bool) for page in pages]

    hashes, atlas_hashes, bboxes, samples = [], [], [], {}
    needed = set(sample_indices(action, count))
    with ExitStack() as stack:
        sheet = stack.enter_context(Image.open(local_file(sequence, named_sheet['file'])))
        preview = stack.enter_context(Image.open(local_file(sequence, seq['preview'])))
        require(sheet.format == 'PNG' and sheet.mode == 'RGBA' and sheet.n_frames == 1 and sheet.size == (cols*sw, rows*sh),
                'Invalid transparent PNG sheet dimensions or format')
        result.test('apng', preview.format == 'PNG' and preview.mode == 'RGBA' and preview.n_frames == count and
                    not preview.info.get('default_image') and preview.size == (sw, sh), 'Invalid APNG canvas or frame count')
        result.test('endpoints', preview.info.get('loop') == (0 if seq['loop'] else 1), 'APNG repeat mode differs')
        for i, record in enumerate(seq['frames']):
            frame_path = local_file(sequence, record['file'])
            with Image.open(frame_path) as frame:
                require(frame.format == 'PNG' and frame.mode == 'RGBA' and frame.n_frames == 1 and frame.size == canvas,
                        f'f{i:02d}: invalid independent PNG format or dimensions')
                bbox = frame.getbbox()
                require(bbox is not None, f'f{i:02d}: transparent frame')
                result.metrics['png_frames'] += 1
                margin = min(bbox[0], bbox[1], canvas[0] - bbox[2], canvas[1] - bbox[3])
                result.test('png', margin > 0, f'f{i:02d}: independent PNG does not have clear outer transparency')
                result.test('edges', margin >= 2, f'f{i:02d}: source ink only {margin}px from edge')
                bboxes.append(bbox)
                hashes.append(pixel_hash(frame, bbox, offset=(*canvas, *bbox[:2])))
                x, y = i % cols * sw, i // cols * sh
                cell = frame.crop(box)
                raw = cell.tobytes()
                if result.test('sheet', sheet.crop((x, y, x+sw, y+sh)).tobytes() == raw, f'f{i:02d}: grid cell RGBA differs'):
                    result.metrics['sheet_match_frames'] += 1
                if i < preview.n_frames:
                    preview.seek(i)
                    if result.test('apng', preview.tobytes() == raw, f'f{i:02d}: decoded APNG RGBA differs'):
                        result.metrics['apng_match_frames'] += 1
                    result.test('apng', preview.info.get('blend') == preview.info.get('disposal') == 0,
                                f'f{i:02d}: APNG blend/disposal policy differs')
                    result.test('timing', preview.info.get('duration') == holds[i], f'f{i:02d}: APNG hold differs')
                atlas_hashes.append(check_atlas_frame(result, pages, occupied, clip, i, frame, bbox))
                if pixel_tips is not None:
                    measure_tip(result, pixel_tips, i, frame, persistent)
                if i in needed:
                    cell.thumbnail((154, 115), Image.Resampling.LANCZOS)
                    samples[i] = cell
        for i in range(count, cols * rows):
            x, y = i % cols * sw, i // cols * sh
            result.test('sheet', sheet.crop((x, y, x+sw, y+sh)).getbbox(alpha_only=False) is None,
                        f'empty grid cell {i} contains data')

    union = min(b[0] for b in bboxes)-2, min(b[1] for b in bboxes)-2, max(b[2] for b in bboxes)+2, max(b[3] for b in bboxes)+2
    result.test('edges', union == box, 'Sheet/APNG do not contain the full alpha union and its 2-pixel margin')
    result.metrics['min_canvas_margin_px'] = min(min(x, y, canvas[0]-r, canvas[1]-b) for x,y,r,b in bboxes)
    for i, (page, slots) in enumerate(zip(pages, occupied)):
        result.test('atlas', slots.any() and not np.any(page[~slots]), f'page {i}: pixels outside atlas slots or an unused page')
    result.test('duplicates', len(set(hashes)) == count, f'{count-len(set(hashes))} repeated independent poses')
    result.test('duplicates', len(set(atlas_hashes)) == count, f'{count-len(set(atlas_hashes))} repeated runtime tiles')
    result.test('endpoints', hashes[0] != hashes[-1], 'Exact duplicate of first frame at end')
    if persistent is not None:
        for x, y in pixel_tips:
            x, y = round(x), round(y)
            if 3 <= x < canvas[0]-3 and 3 <= y < canvas[1]-3:
                result.metrics['rod_tip_nonpersistent_frames'] += not persistent[y-3:y+4, x-3:x+4].any()
        result.metrics['rod_tip_nonpersistent_frames'] = int(result.metrics['rod_tip_nonpersistent_frames'])
    evidence = dict(pose_start=hashes[0], pose_end=hashes[-1], tip_start=tip_track[0] if tip_track else None,
                    tip_end=tip_track[-1] if tip_track else None, registration=[list(canvas), seq['pivot'], ppm,
                    seq['yaw_degrees'], seq['projection_degrees']], events=[e for e in seq['events'] if e['name'] != 'rod-tip-track'])
    return dict(checks=result.checks, details=result.details, metrics=result.metrics, evidence=evidence), seq, samples
