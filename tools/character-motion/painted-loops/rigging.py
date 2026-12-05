"""Read a painted view, register the ground, and create editable PNG layers."""
from __future__ import annotations

import hashlib
import math

import cv2
import numpy as np
from PIL import Image

from kinematics import Skin, Leg, body_field, eased, pose, unpremultiply, premultiply
from lids import close_lids
from local_files import portable_provenance, read, write

CANVAS = (560, 512)
PIVOT = (280, 455)
HEIGHT = 397
YAWS = {'front':0, 'front-right':45, 'right':90, 'back-right':135, 'back':180,
        'back-left':-135, 'left':-90, 'front-left':-45, 'side':-90, 'three-quarter':-45}
ACTIONS = {'idle': (None, 32), 'walk': (None, 16), 'run': (None, 16)}


def source_from(folder, view):
    for manifest in [folder / 'views.json', folder / 'views/views.json']:
        if not manifest.is_file():
            continue
        meta = read(manifest)
        if not isinstance(meta, dict) or not isinstance(meta.get('views', {}), dict):
            raise ValueError(f'Expected a views object in {manifest.name}')
        record = meta.get('views', {}).get(view)
        if record and not isinstance(record, dict):
            raise ValueError(f'Expected a view object for {view} in {manifest.name}')
        if not record or record.get('available') is False:
            continue
        name = record.get('file', f'{view}.png')
        for src in dict.fromkeys((manifest.parent / name, folder / name, folder / 'views' / f'{view}.png')):
            if src.is_file():
                return src, record, meta.get('source', {})
    for src in (folder / 'views' / f'{view}.png', folder / f'{view}.png'):
        if src.is_file():
            return src, {}, {}
    return None


def select_source(key, view, design, turns, override, rgba):
    if override and (src := source_from(override / key, view)):
        return 'override', src
    if view not in ('side','three-quarter') and (src := source_from(turns / key, view)):
        return 'accepted-turn', src
    # The original design manifest uses the names side and three-quarter. Resolve its actual yaw.
    names = {'left':('left','side'), 'right':('right','side'),
             'front-left':('front-left','three-quarter'), 'front-right':('front-right','three-quarter')}.get(view,(view,))
    for name in names:
        if src := source_from(design / key, name):
            path, record, provenance = src
            yaw = yaw_of(record, YAWS[name])
            if abs(((yaw-YAWS[view]+180)%360)-180)<32:
                return 'design', (path, dict(record, guideView=name), provenance)
    name = 'side' if view == 'left' else view
    if src := source_from(rgba / key, name):
        path, record, provenance = src
        return 'supplied-board', (path, dict(record, guideView=name), provenance)
    return None


def yaw_of(record, default):
    value = record.get('yaw', record.get('yawDegrees',default))
    return float(value.get('degreesApprox',default) if isinstance(value,dict) else value)

def point(xy, offset, factor):
    return [round((xy[i] - offset[i]) * factor[i], 3) for i in (0, 1)]


def lightweight_guides(image, registration, yaw):
    """Guide for new RGBA art. Production views can supply hand-placed guides."""
    alpha = np.array(image.getchannel('A'))
    x0, y0, x1, y1 = image.getchannel('A').point(lambda a: 255 if a >= 128 else 0).getbbox()
    height = y1-y0
    cut = y1 - max(12, int(height*.14))
    strong = alpha[cut:] >= 128
    weights = strong[-max(10, height//14):].sum(axis=0)
    edges = np.flatnonzero(np.diff(np.r_[False, weights >= max(3, height//75), False]))
    segments = [(l,r) for l, r in edges.reshape(-1, 2) if r-l >= height*.018]
    side = abs(math.sin(math.radians(yaw))) > .87
    soles = [s['pixel'] for s in registration.get('soles', []) if 'pixel' in s]
    if not soles:
        for l,r in sorted(sorted(segments, key=lambda s: s[1]-s[0], reverse=True)[:1 if side else 2]):
            rows, cols = np.where(strong[:, l:r]); bottom = rows.max()
            soles.append([float(np.median(cols[rows>=bottom-2]))+l, float(bottom)+cut])
    if not soles:
        raise ValueError('Cannot locate the ground contacts. Supply footRegistration and motionGuide.')
    x = float(np.mean([s[0] for s in soles]))
    limits = [[max(0, s[0]-height*.09), min(image.width, s[0]+height*.09)] for s in soles]
    if len(soles) == 2:
        limits[0][1] = limits[1][0] = (soles[0][0]+soles[1][0])*.5
    return {'soles': soles, 'join': [s[1]-height*.17 for s in soles], 'limits': limits,
            'waist':[x,y0+height*.66], 'neck':[x,y0+height*.46], 'basis':'Alpha silhouette guide'}


def guides_for(profile, view, kind, record, image, yaw):
    registration = record.get('footRegistration', {})
    if record.get('motionGuide'):
        guides = dict(record['motionGuide'], basis='Supplied motionGuide')
    elif record.get('guideView', view) in profile.get('views', {}) and record.get('sourceBoxPx') and kind in ('design', 'supplied-board'):
        spec = profile['views'][record.get('guideView', view)]
        x0,y0,x1,y1 = record['sourceBoxPx']
        sx,sy = image.width/(x1-x0), image.height/(y1-y0)
        guides = {name: point(spec[name], (x0,y0), (sx,sy)) for name in ('waist','neck')}
        guides['soles'] = [point(p, (x0,y0), (sx,sy)) for p in spec['soles']]
        guides['join'] = [(v-y0)*sy for v in spec['join']]
        guides['limits'] = [[(l-x0)*sx,(r-x0)*sx] for l,r in spec['limits']]
        for name in ('soft','tail','arm'):
            guides[name] = [[*point((x,y), (x0,y0), (sx,sy)), rx*sx, ry*sy, w]
                            for x,y,rx,ry,w in spec.get(name, [])]
        guides['basis'] = 'Individually placed on the supplied board'
    else:
        return lightweight_guides(image, registration, yaw)
    if len(registration.get('soles', [])) == len(guides['soles']):
        guides['soles'] = [s['pixel'] for s in registration['soles']]
    return guides


def checked_sole(alpha, xy, limit):
    x, y = np.rint(xy).astype(int)
    l = max(0, round(x-5), round(limit[0]))
    r = min(alpha.shape[1], round(x+6), math.ceil(limit[1]))
    t, b = max(0,y-19), min(alpha.shape[0],y+12)
    ys, xs = np.where(alpha[t:b,l:r] >= 146)
    if len(xs) == 0:
        raise ValueError(f'No opaque contact near {xy}')
    best = ys >= ys.max()-2
    return [float(np.median(xs[best]))+l, float(ys.max())+t+1]


def make_layers(key, profile, view, source, target):
    kind, (path, record, provenance) = source
    with Image.open(path) as im:
        image = im.convert('RGBA')
    if image.getchannel('A').getextrema() == (255,255):
        raise ValueError('View must contain real transparency')
    yaw = yaw_of(record,YAWS[view])
    guides = guides_for(profile, view, kind, record, image, yaw)
    alpha = np.array(image.getchannel('A'))
    soles = [checked_sole(alpha, xy, l) for xy, l in zip(guides['soles'], guides['limits'])]
    # A profile often shows a single shoe. Keep its scale and record when that visible
    # drawing supplies the usually occluded far leg in a locomotion pose.
    anchor = [float(np.mean([s[0] for s in soles])), max(s[1] for s in soles)]
    marked = record.get('footRegistration', {}).get('anchorPx')
    if marked:
        anchor[0] = float(marked[0])
    visible = image.getchannel('A').point(lambda a: 255 if a >= 96 else 0).getbbox()
    height = max(25., anchor[1] - visible[1])
    # Optional image-specific height and scale for separately drawn turns.
    scale = float(record.get('registrationHeightPx', HEIGHT*profile.get('factor',1)))/height
    trans = [PIVOT[i] - anchor[i]*scale for i in (0,1)]
    rgb = np.asarray(image).copy()
    rgb[rgb[..., 3] == 0] = 0
    image = Image.fromarray(rgb)
    registered = image.transform(CANVAS, Image.Transform.AFFINE,
                                 (1/scale,0,-trans[0]/scale,0,1/scale,-trans[1]/scale),
                                 resample=Image.Resampling.BICUBIC)
    def to_canvas(p):
        return [round(p[i]*scale + trans[i], 3) for i in (0,1)]
    rig = dict(format='lythomere.painted-loops.rig', version=1, character=key, view=view, yaw=yaw,
               screenFacing=record.get('screenFacing'), canvas=list(CANVAS), pivot=list(PIVOT),
               scalePx=HEIGHT*profile.get('factor',1), heightMetres=profile['heightMetres'], projectionDegrees=33.18, waist=to_canvas(guides['waist']), neck=to_canvas(guides['neck']),
               calibration=guides['basis'], meshSpacingPx=14, body='body.png', reference='rest.png', legs=[],
               source=dict(kind=kind, basename=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                           sizePx=list(image.size), pivotPx=anchor, sourceScale=scale,
                            provenance=portable_provenance(provenance)))
    for name in ('soft','tail','arm'):
        rig[name] = [[*to_canvas((x,y)),rx*scale,ry*scale,weight] for x,y,rx,ry,weight in guides.get(name, [])]
    target.mkdir(parents=True, exist_ok=True)
    registered.save(target/'rest.png')
    # The thigh pieces overlap the body in a short feathered strip. Deliberate masks and
    # paint retouching can replace these body/leg images at the same registered coordinates.
    arr = np.asarray(registered).copy()
    copy_alpha = arr[...,3].astype(np.float32)
    X, Y = np.meshgrid(np.arange(CANVAS[0]),np.arange(CANVAS[1]))
    remove = np.zeros(copy_alpha.shape,dtype=np.float32)
    for i,(xy,join,limit) in enumerate(zip(soles,guides['join'],guides['limits'])):
        x, y = to_canvas(xy)
        jy = join*scale + trans[1]
        left,right = np.asarray(limit)*scale + trans[0]
        region = (X >= left) & (X < right)
        # Digitised silhouettes separate an overlapping prop, tail or the other shoe.
        # Vertices use the original view pixels so resizing the registered canvas preserves the cut.
        if contours := guides.get('legPolygons'):
            if len(contours) != len(soles) or len(contours[i]) < 3:
                raise ValueError('Each marked leg needs its own silhouette polygon')
            vertices = np.rint([to_canvas(p) for p in contours[i]]).astype(np.int32)
            stencil = np.zeros_like(copy_alpha, dtype=np.uint8)
            cv2.fillPoly(stencil, [vertices], 255, lineType=cv2.LINE_AA)
            region = stencil.astype(np.float32) / 255
        # No lower hem or trailing prop outside the annotated leg interval is cut away.
        alpha_leg = copy_alpha * region * eased((Y-jy+3)/5)
        remove = np.maximum(remove, region * eased((Y-jy)/5))
        rgba_leg = arr.copy()
        rgba_leg[...,3] = alpha_leg.astype(np.uint8)
        rgba_leg[rgba_leg[...,3] == 0] = 0
        if not alpha_leg.any():
            raise ValueError(f'Leg {i+1} has no visible paint below join')
        yk = jy + (y-jy)*.43
        ya = jy + (y-jy)*.75
        centers = []
        for py in [jy+6, yk, ya]:
            row = alpha_leg[round(py)]
            ink = np.flatnonzero(row >= 128)
            centers.append(float(np.median(ink)) if ink.size else x)
        file = f'leg-{i+1}.png'
        Image.fromarray(rgba_leg).save(target/file)
        rig['legs'].append(dict(file=file, sole=[x,y], knee=[centers[1],yk], ankle=[centers[2],ya], hipX=centers[0]))
    arr[...,3] = (copy_alpha*(1-remove)).astype(np.uint8)
    arr[arr[...,3]==0] = 0
    Image.fromarray(arr).save(target/'body.png')
    rig['farLeg'] = 'reused-visible-leg-paint' if len(rig['legs']) == 1 else 'independent-visible-paint'
    if kind == 'accepted-turn' and (eyes := profile.get('lidGuides', {}).get(view)):
        lids = close_lids(image, eyes).transform(CANVAS, Image.Transform.AFFINE,
                   (1/scale,0,-trans[0]/scale,0,1/scale,-trans[1]/scale), resample=Image.Resampling.BICUBIC)
        opened, closed = np.asarray(registered), np.asarray(lids)
        changed = np.any(opened != closed, axis=2)
        ys, xs = np.where(changed)
        if xs.size:
            box = [int(xs.min()), int(ys.min()), int(xs.max())+1, int(ys.max())+1]
            lids.crop(box).save(target/'eyelids.png')
            rig['eyelids'] = dict(file='eyelids.png', box=box)
    write(target/'rig.json', rig)
    return rig


class Actor:
    def __init__(self, rig_path, profile):
        rig = read(rig_path)
        self.rig, self.profile = rig, profile
        self.skin = Skin(Image.open(rig_path.parent / rig['body']).convert('RGBA'), rig,
                         step=rig['meshSpacingPx'])
        self.lidPatch = None
        if 'eyelids' in rig:
            info = rig['eyelids']; l,t,r,b = info['box']
            self.lidTarget = self.skin.texture[t:b,l:r]
            self.lidBase = self.lidTarget.copy()
            self.lidPatch = premultiply(Image.open(rig_path.parent/info['file']).convert('RGBA'))
            self.lidOpenRows = np.arange(b-t,dtype=np.float32)[:,None]
            self.lidHeight = b-t
        self.legs = [Leg(Image.open(rig_path.parent / leg['file']).convert('RGBA'), leg) for leg in rig['legs']]
        if len(self.legs)==1:
            self.legs *= 2

    def loop(self, action):
        span, count = ACTIONS[action]
        duration = self.profile['idleSeconds'] if action == 'idle' else (span or self.profile[action][0])
        return duration, [self.draw(action, i/count) for i in range(count)]

    def draw(self, action, phase):
        p = pose(self.profile, self.rig, action, phase)
        secondary = self.profile['secondary']
        one = self.rig['farLeg'] == 'reused-visible-leg-paint'
        rgb = np.zeros_like(self.skin.texture)
        contacts = [None,None]
        sequence = [1,0] if one else sorted([0,1], key=lambda i:p['feet'][i][1])
        for i in sequence:
            if action == 'idle' and i == 1 and one:
                continue
            leg = self.legs[i]
            x, y = leg.source[0]
            dx,dy = body_field(np.array([[x]]), np.array([[y]]), self.rig, p, secondary)
            # Keep the unsupported hem overlap small, especially with tall boots / narrow skirts.
            foot_x, foot_y = p['feet'][i]
            limb = leg.source[3,1] - leg.source[0,1]
            max_stride = min(self.rig['scalePx']*.13, limb*(.63 if action=='walk' else .86))
            foot_x = float(np.clip(foot_x,-max_stride,max_stride))
            foot_y = max(-limb*.55, foot_y)
            xy = leg.stamp(rgb, (foot_x,foot_y), p['angles'][i], (dx.item(), dy.item()), p['travel'], one and i==1)
            contacts[i] = [round(float(v),3) for v in xy]
        if self.lidPatch is not None:
            closure = eased(1-abs(phase-.65625)/.06) if action=='idle' else 0.
            # A descending lid covers the iris progressively. A whole-eye dissolve would leave two pupils.
            if closure <= 0: self.lidTarget[:] = self.lidBase
            elif closure >= .999: self.lidTarget[:] = self.lidPatch
            else:
                edge = self.lidHeight*(closure*1.3-.14)
                mask = np.clip((edge-self.lidOpenRows)/2.4+.5,0,1)[...,None]
                self.lidTarget[:] = self.lidBase+(self.lidPatch-self.lidBase)*mask
        torso = self.skin.warp(p, secondary)
        rgb = torso + rgb * (1 - torso[...,3:])
        support = [on and contact is not None for on,contact in zip(p['stance'],contacts)]
        metrics = dict(phase=round(phase,6), contacts=contacts, support=support,
                       airborne=not any(p['stance']), rootPx=[round(float(v),3) for v in p['root']])
        return unpremultiply(rgb), metrics
