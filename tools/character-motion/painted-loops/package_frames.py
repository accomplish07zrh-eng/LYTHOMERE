"""Write and round-trip check Lythomere clips, fixed-cell sheets and loop previews."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw

from local_files import FRAME_FILES, HERE, publish_files, read, write

# Reuse the catalog packer's transparent RGB bleed and v1 validator.
sys.path.insert(0, str(HERE.parent))
from motion_io import integer  # noqa: E402
from sprites import Atlas, validate  # noqa: E402


def boundaries(count, duration):
    return [round(i * duration * 1000 / count) for i in range(count + 1)]


def export(out, data, duration, action, view, rig, pack, rate=None):
    out.mkdir(parents=True, exist_ok=True)
    images, samples = zip(*data)
    w, h = images[0].size
    count = len(images)
    timeline = boundaries(count, duration)
    delays = [b-a for a,b in zip(timeline,timeline[1:])]
    atlas = Atlas(out, 2048, 5)
    columns = min(count, 4)
    rows = math.ceil(count / columns)
    sheet = Image.new('RGBA', (w*columns,h*rows))
    thumb = []
    events, frames, images_small = [], [], []
    unique = set()
    if pack == 'png':
        (out / 'frames').mkdir(exist_ok=True)
    for i, (image, sample, ms) in enumerate(zip(images,samples,delays)):
        box = image.getchannel('A').getbbox()
        if not box or min(box[0],box[1],w-box[2],h-box[3]) < 2:
            raise ValueError(f'Empty or clipped frame {i} {box}')
        if pack == 'png':
            image.save(out/f'frames/{i:03}.png', compress_level=4)
        (page, rect), _ = atlas.add(image.crop(box))
        unique.add((page,*rect))
        frames.append({'page':page,'rect':rect,'offset':list(box[:2]),'durationMs':ms})
        sheet.paste(image, ((i%columns)*w,(i//columns)*h))
        tiny = image.copy()
        tiny.thumbnail((280,256), Image.Resampling.LANCZOS)
        thumb.append(tiny)
        images_small.append(np.asarray(tiny.resize((112,102)),dtype=np.float32)/255)
        if 'support' in sample:
            prev = samples[i-1]['support']
            for foot,(now,old) in enumerate(zip(sample['support'],prev)):
                if now and not old:
                    events.append({'frame':i,'timeMs':timeline[i],'name':f'foot-{foot+1}-contact'})
            if sample['airborne'] and not samples[i-1]['airborne']:
                events.append({'frame':i,'timeMs':timeline[i],'name':'takeoff'})
    atlas.flush()
    clip = dict(format='lythomere.motion.clip', version=1, name=action, direction=view, loop=True,
                width=w,height=h,pivot=rig['pivot'],padding=5,durationMs=timeline[-1],atlases=atlas.pages,
                frames=frames,events=events)
    write(out/'clip.json',clip)
    validate(out/'clip.json')
    sheet.save(out/'sheet.png',compress_level=4)
    write(out/'sheet.json',dict(frameWidth=w,frameHeight=h,columns=columns,rows=rows,frameCount=count,
                                pivot=rig['pivot'],frameDurationMs=timeline[-1]/count,
                                frameDurationsMs=delays,loop=True,order='row-major',
                                file='sheet.png',storage='frames/*.png' if pack=='png' else 'sheet.png'))
    check_pixels(out,clip,images)
    thumb[0].save(out/'preview.webp', save_all=True, append_images=thumb[1:],
                  duration=delays, loop=0, lossless=True, method=2)
    contact(out, thumb, samples, rig['pivot'], (w,h))
    movement = []
    for a,b in zip(images_small, images_small[1:]+images_small[:1]):
        movement.append(round(float(np.mean(np.abs(a[...,:3]*a[...,3:] - b[...,:3]*b[...,3:]))),6))
    technical = dict(formatValidation='catalog sprites.validate passed', roundTrip='all alpha and visible RGB match',
                     uniqueFrames=len(unique), totalFrames=count, adjacentPremultipliedDelta=movement,
                     seamDelta=movement[-1], maxInteriorDelta=max(movement[:-1]),
                     supportFrames=sum(sum(f.get('support',[]))>0 for f in samples),
                     airborneFrames=sum(f.get('airborne',False) for f in samples),
                     visualReview='pending')
    write(out/'quality.json',technical)
    ppm=rig['scalePx']/(rig['heightMetres']*math.cos(math.radians(rig['projectionDegrees'])))
    speed=(rate or 0.)/ppm
    write(out/'locomotion.json',dict(character=rig['character'], sourcePixelsPerMetre=ppm,
                                    projectionDegrees=rig['projectionDegrees'], heightMetres=rig['heightMetres'],
                                    speedMetresPerSecond=speed, strideMetres=speed*duration,
                                    cycleSeconds=duration, action=action,direction=view,yawDegrees=rig['yaw'],loop=True,inPlace=True,
                                    pivotPx=rig['pivot'],durationMs=timeline[-1],
                                    suggestedRootSpeedPxPerSecond=rate,
                                    convention='Ground contacts are sole or wheel reference points in sheet cell pixels.',
                                    samples=[dict(timeMs=timeline[i],**f) for i,f in enumerate(samples)]))
    return dict(path=f'{view}/{action}/clip.json',frames=count,uniqueFrames=len(unique),durationMs=timeline[-1],
                airborneFrames=technical['airborneFrames'])


def contact(out, thumbs, samples, pivot, dimensions):
    selected = list(range(0,len(thumbs),max(1,len(thumbs)//8)))[:8]
    frames = []
    for i in selected:
        f = thumbs[i].copy()
        f.thumbnail((168,154),Image.Resampling.LANCZOS)
        frames.append(f)
    w,h = frames[0].size
    ground = round(pivot[1]*h/dimensions[1])
    board = Image.new('RGB',(4*w,math.ceil(len(frames)/4)*(h+16)),'#323944')
    draw = ImageDraw.Draw(board)
    for n,(i,f) in enumerate(zip(selected,frames)):
        x,y = n%4*w,n//4*(h+16)
        draw.line((x,y+ground,x+w,y+ground),fill='#586775')
        board.paste(f,(x,y),f)
        sample = samples[i]
        contact = '/  '.join(str(idx+1) for idx,on in enumerate(sample.get('support',[])) if on)
        label = 'air' if sample.get('airborne') else ('support '+contact if contact else '')
        draw.text((x+5,y+h),f'{i:02}  {label}',fill='#e5edf4')
    board.save(out/'contact.jpg',quality=90)


def compare(actual, expected, label):
    a,b = np.asarray(actual),np.asarray(expected)
    if not np.array_equal(a[...,3],b[...,3]) or not np.array_equal(a[a[...,3]>0],b[b[...,3]>0]):
        raise ValueError(f'RGBA round trip failed: {label}')


def atlas_frames(out, clip):
    pages = []
    for entry in clip['atlases']:
        with Image.open(out / entry['file']) as page:
            pages.append(page.convert('RGBA'))
    for frame in clip['frames']:
        left, top, width, height = frame['rect']
        tile = pages[frame['page']].crop((left, top, left + width, top + height))
        image = Image.new('RGBA', (clip['width'], clip['height']))
        image.paste(tile, tuple(frame['offset']))
        yield image


def sheet_frames(out):
    data = read(out / 'sheet.json')
    width = integer(data['frameWidth'], 'frameWidth', 1)
    height = integer(data['frameHeight'], 'frameHeight', 1)
    columns = integer(data['columns'], 'columns', 1)
    count = integer(data['frameCount'], 'frameCount', 1)
    rows = integer(data.get('rows', math.ceil(count / columns)), 'rows', 1)
    with Image.open(out / 'sheet.png') as sheet:
        if sheet.mode != 'RGBA' or sheet.size != (columns * width, rows * height) or count > columns * rows:
            raise ValueError('Sheet pixels do not match the RGBA grid in sheet.json')
        for i in range(count):
            left, top = i % columns * width, i // columns * height
            yield sheet.crop((left, top, left + width, top + height))


def check_pixels(out, clip, originals):
    for label, restored in (('atlas', atlas_frames(out, clip)), ('sheet', sheet_frames(out))):
        for index, (actual, expected) in enumerate(zip(restored, originals, strict=True)):
            compare(actual, expected, f'{label} frame {index}')


def unpack(out, source='sheet'):
    restored = atlas_frames(out, validate(out / 'clip.json')) if source == 'atlas' else sheet_frames(out)
    with TemporaryDirectory(prefix='.unpack-', dir=out) as temporary:
        staged = Path(temporary)
        for i, image in enumerate(restored):
            image.save(staged / f'{i:03}.png', compress_level=4)
        publish_files(staged, out / 'frames', FRAME_FILES)
