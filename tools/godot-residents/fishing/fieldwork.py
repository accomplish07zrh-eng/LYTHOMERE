"""Four one-shot farm performances on the registered resident paintings."""
from math import atan2, cos, pi, radians, sin, sqrt

import numpy as np
from scipy.interpolate import PchipInterpolator

import field_effects
import field_props


_TIMING = {
    'farm-till': (102, 101, 94, 117, 62, 48, 70, 93, 95, 86, 97, 126),
    'farm-sow': (96, 84, 88, 86, 71, 68, 73, 76, 78, 80, 83, 80, 97, 120),
    'farm-water': (108, 89, 90, 93, 82, 76, 80, 94, 99, 96, 93, 90, 79, 83, 95, 119),
    'farm-harvest': (99, 88, 84, 88, 78, 103, 73, 53, 71, 108, 97, 92, 99, 131),
}
ACTIONS = {action: (len(timing), sum(timing)) for action, timing in _TIMING.items()}
_TICK_ENDS = {action: tuple(np.cumsum((0, *timing)).tolist()) for action, timing in _TIMING.items()}

_HOE_HIT = 6
_SEED_RELEASE = 6
_POUR_START, _POUR_STOP = 5, 12
_CROP_GRASP, _ROOT_PULL = 5, 7
_CUES = {
    'farm-till': ((_HOE_HIT, 'hoe-contact'), (8, 'soil-turn')),
    'farm-sow': ((_SEED_RELEASE, 'seed-release'), (9, 'seeds-land')),
    'farm-water': ((_POUR_START, 'water-pour'), (8, 'water-contact'), (_POUR_STOP, 'pour-stop')),
    'farm-harvest': ((_CROP_GRASP, 'crop-grasp'), (_ROOT_PULL, 'root-pull'), (9, 'harvest-lift')),
}

# Frame, forward reach, lift, torso lean, and the implement's swing in degrees.
# Lift is negative on the descent. The original renderer keeps feet and wheels planted.
_KEYS = {
    'farm-till': (
        (0, .012, .026, .002, -37), (1, -.015, .052, -.016, -60),
        (3, -.044, .113, -.043, -94), (4, -.027, .089, -.02, -77),
        (5, .054, .028, .026, -48), (_HOE_HIT, .128, -.075, .077, 0),
        (7, .119, -.088, .083, 0), (8, .073, -.063, .057, -3),
        (9, .028, -.021, .025, -19), (11, .014, .021, .004, -43),
    ),
    'farm-sow': (
        (0, .010, .026, .005, -8), (2, .014, .068, -.007, -19),
        (4, .047, .103, -.012, 3), (5, .092, .082, .018, 42),
        (_SEED_RELEASE, .142, .042, .055, 76), (7, .152, .022, .063, 104),
        (8, .140, .041, .051, 91), (9, .117, .036, .038, 67),
        (10, .094, .029, .025, 44), (13, .019, .021, .008, -8),
    ),
    'farm-water': (
        (0, .008, .055, .006, -9), (2, .034, .103, .013, -1),
        (4, .094, .113, .036, 22), (_POUR_START, .117, .097, .049, 41),
        (7, .126, .088, .056, 49), (9, .126, .098, .052, 43),
        (11, .113, .084, .044, 34), (_POUR_STOP, .079, .098, .023, 12),
        (13, .052, .092, .018, -3), (15, .013, .057, .008, -9),
    ),
    'farm-harvest': (
        (0, .013, .004, .008, 0), (2, .049, -.042, .035, 0),
        (4, .112, -.104, .075, 0), (_CROP_GRASP, .139, -.123, .088, 0),
        (6, .135, -.112, .084, -3), (_ROOT_PULL, .108, -.026, .041, -16),
        (8, .087, .075, -.016, -27), (9, .065, .116, -.024, -17),
        (11, .075, .089, .002, -7), (13, .065, .078, .008, -12),
    ),
}
_CURVES = {action: PchipInterpolator([row[0] for row in keys], [row[1:] for row in keys], axis=0)
           for action, keys in _KEYS.items()}
_BLINKS = {
    'farm-till': {5: .30, 6: .85, 7: .22},
    'farm-sow': {1: .28, 2: .87, 3: .25},
    'farm-water': {8: .27, 9: 1., 10: .31},
    'farm-harvest': {5: .23, 6: .83, 7: .28},
}


def events(action, holds):
    """Report the start time of each visual cue using the actual frame durations."""
    return [{'name': name, 'frame': frame, 'time_ms': int(sum(holds[:frame]))}
            for frame, name in _CUES[action]]


def _pose(art, action, frame, style):
    reach, lift, lean, pitch = _CURVES[action](frame)
    reach *= style.reach
    lift *= style.reach
    lean *= style.reach
    # From the rear, bring carried tools just beyond the hair or the seat back.
    if action in ('farm-sow', 'farm-water', 'farm-harvest'):
        reach += max(0., -.52 - art.depth)*.22
    if art.seated:
        reach *= .87
        lift *= .71
        lean *= .56
    if art.actor == 'wenxin-wheelchair' and art.view == 'right' and action == 'farm-water':
        # Bring the spout in front of the footplate before the first water drops.
        extension = np.interp(frame, (0, 4, 11, 15), (.015, .16, .16, .015))
        reach += extension
        pitch *= .72
    if art.actor == 'mistral' and art.view == 'back' and action == 'farm-harvest':
        reach += .035
    if art.actor == 'doubao':
        lean *= .73
    phase = frame / (ACTIONS[action][0] - 1)
    breath = .0035*sin(pi*phase)**2
    return [0., 0., float(reach), float(lift), float(lean)], breath, _BLINKS[action].get(frame, 0.), float(pitch)


def _palm_at(art, action, frame, style):
    channels, breath, blink, pitch = _pose(art, action, frame, style)
    _, grip, _ = art.body_pose(channels, breath, blink)
    return np.asarray(grip) + art.origin, pitch


def _soil_site(art, facing, distance):
    # Extra room around a wheel and enough lateral separation to read back views.
    if art.seated:
        distance += .04
    return np.asarray(art.pivot) + art.height * np.array((
        art.lateral*distance + facing*(.18 if art.seated else .15),
        .27*art.depth*distance,
    ))


def _angle(pitch, style):
    return radians(pitch * (.72 + .28*style.flex))


def _hoe_axis(delta, size, facing):
    dx, dy = delta
    span = sqrt(max((11*size)**2, dx*dx + dy*dy - (16*size)**2))
    return atan2(dy, dx) - facing*atan2(16*size, span), span/size


def _till(art, grip, frame, pitch, size, facing, width, style):
    hit = grip if frame == _HOE_HIT else _palm_at(art, 'farm-till', _HOE_HIT, style)[0]
    site = _soil_site(art, facing, .33)
    # Keep the blade within the reach of a hand hoe even if the selected palm
    # is on the far side of the body in this view.
    low, high = (.20, .30) if art.seated else (.145, .275)
    travel = np.clip((site[0]-hit[0])*facing, low*art.height, high*art.height)
    site[0] = hit[0] + facing*travel
    _, length = _hoe_axis(site - hit, size, facing)
    if _HOE_HIT <= frame <= 8:
        drag = (.0, .012, .067)[frame - _HOE_HIT]
        edge = site - art.height*drag*np.array((art.lateral, art.depth*.27))
        angle, length = _hoe_axis(edge - grip, size, facing)
    else:
        angle, _ = _hoe_axis(site - grip, size, facing)
        opposite_front = facing != art.sign and art.depth > .33
        swing = 1.40 if opposite_front and 2 <= frame <= 4 else 1.
        angle += facing*_angle(pitch*swing, style)
        edge = grip + size*np.array((length*cos(angle) - facing*16*sin(angle),
                                    length*sin(angle) + facing*16*cos(angle)))
    paint = field_props.Paint((grip, edge, site), art.height*.19)
    field_props.hoe(paint, grip, angle, length, size, facing, width)
    field_effects.soil(paint, site, (frame - _HOE_HIT)/5.1, size, facing, .78 + .22*style.flex)
    if frame >= 8:
        rake = site - art.height*.067*np.array((art.lateral, art.depth*.27))
        field_effects.soil(paint, rake, (frame-8)/3.4, size*.57, -facing, .76)
    return (*paint.layer(), 2 <= frame <= 4)


def _sow(art, grip, frame, pitch, size, facing, width, style):
    site = _soil_site(art, facing, .28)
    pitch *= 1 - .35*max(0., -art.depth-.45)
    opening = (.16, .48, .95, 1., .88, .62, .37, .17)[min(7, max(0, frame-4))]
    paint = field_props.Paint((grip, site), art.height*.24)
    brush = paint.brush(grip, size, facing, _angle(pitch, style), width)
    if frame >= _SEED_RELEASE:
        mouths = []
        for release in range(_SEED_RELEASE, min(frame+1, _SEED_RELEASE+3)):
            if frame == release:
                spout = brush
            else:
                palm, tilt = _palm_at(art, 'farm-sow', release, style)
                tilt *= 1 - .35*max(0., -art.depth-.45)
                spout = paint.brush(palm, size, facing, _angle(tilt, style), width)
            mouths.append(spout.position(field_props.POUCH_MOUTH))
        first = mouths[0]
        travel = np.clip((site[0]-first[0])*facing, 22*size, 47*size)
        landing = (first[0]+facing*travel, site[1])
        field_effects.seeds(paint, mouths, landing, frame - _SEED_RELEASE, size, facing)
    field_props.seed_pouch(brush, opening)
    return (*paint.layer(), False)


def _water(art, grip, frame, pitch, size, facing, width, style):
    site = _soil_site(art, facing, .41)
    paint = field_props.Paint((grip, site), art.height*.265)
    brush = paint.brush(grip, size, facing, _angle(pitch, style), width)
    if _POUR_START <= frame <= _POUR_STOP + 2:
        source = brush
        if frame >= _POUR_STOP:
            palm, tilt = _palm_at(art, 'farm-water', _POUR_STOP-1, style)
            source = paint.brush(palm, size, facing, _angle(tilt, style), width)
        mouth = source.position(field_props.WATER_OUTLET)
        # Drop to the ground plane along the spout's forward spray, even on
        # opposite-hand views where the palm starts across the body.
        dx = np.clip((site[0]-mouth[0])*facing, 9*size, 41*size)
        y = max(site[1], mouth[1]+21*size)
        landing = (mouth[0]+dx*facing, y)
        field_effects.water(paint, mouth, landing, frame, _POUR_START, _POUR_STOP, size, facing)
    field_props.watering_can(brush)
    return (*paint.layer(), False)


def _harvest(art, grip, frame, pitch, size, facing, width, style):
    anchor = grip if frame == _CROP_GRASP else _palm_at(art, 'farm-harvest', _CROP_GRASP, style)[0]
    pivot_y = art.pivot[1] + art.height*(.047*art.depth - (.095 if art.seated else 0.))
    ground = np.clip(pivot_y, anchor[1]+19*size, anchor[1]+66*size)
    stem = (ground - anchor[1])/size
    palm = anchor if frame < _CROP_GRASP else grip
    paint = field_props.Paint((palm, (anchor[0], ground)), art.height*.245)
    field_props.radish(paint, palm, _angle(pitch, style), size, facing, stem)
    field_effects.soil(paint, (anchor[0]+4*size*facing, ground), (frame-_ROOT_PULL)/5.1, size*.69, facing, .75)
    return (*paint.layer(ground=ground), False)


_DRAW = {'farm-till': _till, 'farm-sow': _sow, 'farm-water': _water, 'farm-harvest': _harvest}


def sample_frame(art, action, frame, style):
    """Return one full registered RGBA frame and its hold in integer milliseconds."""
    count, _ = ACTIONS[action]
    if not 0 <= frame < count:
        raise IndexError(f'{action} frame {frame} outside 0..{count-1}')
    channels, breath, blink, pitch = _pose(art, action, frame, style)
    body, grip, _ = art.body_pose(channels, breath, blink)
    facing = (-1 if art.lateral < 0 else 1) if art.lateral else art.sign
    size = art.height/340. * (.93 if art.seated else 1.)
    width = .77 + .23*abs(art.lateral)
    prop, offset, behind_head = _DRAW[action](art, np.asarray(grip) + art.origin, frame, pitch, size, facing, width, style)
    ticks = _TICK_ENDS[action]
    hold = round(ticks[frame+1]*style.beat) - round(ticks[frame]*style.beat)
    return art.finish(body, grip, prop, offset, behind_head=behind_head), hold
