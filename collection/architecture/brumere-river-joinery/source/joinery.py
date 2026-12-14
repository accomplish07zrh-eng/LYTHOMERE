"""Brumère • fabrication drawings. All numbers on this sheet are millimetres."""
from math import cos, sin, pi, sqrt, hypot
from forms import Form, circle, dye, lift, pairs, tint

# Window paint, weathered metals, stone and the two enamel grounds.
INK = dye('403b35')
IRON = dye('394544')
COPPER = dye('67837c')
GOLD = dye('c0985d')
STONE = dye('b9a589')
SAGE = dye('49655e')
MADDER = dye('714d42')
JADE = dye('41645e')
VERDIGRIS = dye('68867c')
SHALE = dye('475455')
OXIDE = dye('864f42')
OAK = dye('865c44')
BONE = dye('d9c69d')
STEEL = dye('626965')
BRONZE = dye('ae8451')


def casement(w=790, h=1030, leaf=0):
    """An opaque four-light sash. Set leaf to +1 for right, -1 for left."""
    m = Form()
    frame = MADDER if leaf else SAGE
    sill = dye('aa9577') if leaf else STONE
    glass = dye('afad94') if leaf else dye('91a19a')
    m.panel(0, 0, w+90, h+100, 1, 49, INK)
    m.panel(0, 0, w+44, h+55, 47, 54, frame)
    m.panel(0, 0, w-58, h-58, 52, 61, glass, .43)
    m.panel(0, 0, 42, h-35, 46, 80, frame)
    m.panel(0, .16*h, w-35, 43, 50, 87, frame)
    m.panel(0, -h/2-69, w+220, 88, 0, 112, sill)
    m.panel(0, h/2+64, w+160, 82, 0, 80, sill)
    if leaf:
        x = leaf * (w/2+188)
        m.panel(x, 0, 258, h, 0, 39, frame)
        m.panel(x, 0, 15, h-40, 37, 46, dye('83645b'))
        for side in (-1, 1):
            m.panel(x, side*.32*h, 211, 48, 36, 48, INK)
    return m


def vent():
    m = Form()
    m.panel(0, 0, 530, 430, 1, 43, SAGE)
    m.panel(0, 0, 451, 360, 41, 49, INK)
    for i in range(4):
        m.panel(0, (i-1.5)*79, 437, 42, 47, 56, dye('728c85'))
    m.panel(0, -232, 608, 67, 0, 71, STONE)
    return m


def stay(reach=508):
    m = Form()
    m.panel(0, 0, 102, 133, 1, reach+24, IRON)
    m.panel(0, 60, 137, 259, 0, 49, IRON)
    brace = Form()
    brace.beam((18, 150), (reach-42, 0), 50, 51, COPPER)
    m.add(brace, lambda x, y, z: (-z, y, x))
    return m


def finial(scale=1.46):
    # Diamond plan at the foot, diamond elevation at the crown.
    m, post, gem = Form(), Form(), Form()
    post.panel(0, 33, 164, 98, -82, 82, IRON)
    post.panel(0, 130, 56, 145, -28, 28, COPPER)
    s = scale / sqrt(2)
    m.add(post, lambda x, y, z: ((x+z)*s, (y+16)*scale, (z-x)*s))
    gem.panel(0, 0, 106, 106, -53, 53, GOLD)
    m.add(gem, lambda x, y, z: ((x-y)*s, 240*scale+(x+y)*s, z*scale))
    return m


def clock_ring(radius=607):
    # The facet centres mark the hours and half-hours. Keep the dial open.
    m = Form()
    angle = pi/24
    def outline(r):
        return circle(24, r/cos(angle), -angle)
    m.ribbon(outline(radius+26), outline(radius-26), 0, 79,
             lambda i: GOLD if i % 6 == 0 else COPPER, tint(COPPER, .74), True)
    return m


def badge(radius=248, depth=83, ground=JADE):
    """A closed twelve-sided seat, brass lip, enamel centre and raised star."""
    m = Form()
    outer = circle(12, radius)
    inner = circle(12, radius*.81)
    m.face(lift(outer[::-1], 0), SHALE)
    m.strip(lift(outer, 0), lift(outer, depth), BRONZE)
    m.strip(lift(outer, depth), lift(inner, depth), GOLD)
    m.face(lift(inner, depth), ground)
    # Fan from the centre so the four concave corners remain sharp.
    points = []
    for i in range(4):
        u, v = cos(i*pi/2)*radius, sin(i*pi/2)*radius
        points.extend([(.72*u, .72*v), (.165*(u-v), .165*(u+v))])
    back, top = lift(points, depth-1), lift(points, depth+4)
    m.strip(back, top, tint(BONE, .73))
    for a, b in pairs(top):
        m.face([(0, 0, depth+4), a, b], BONE)
    for a, b in pairs(back):
        m.face([(0, 0, depth-1), b, a], BONE)
    return m


def arch(rx=2275, ry=1555):
    m = Form()
    def half(inset):
        return [((rx-inset)*cos(i*pi/18), (ry-inset)*sin(i*pi/18))
                for i in range(19)]
    m.ribbon(half(0), half(46), 0, 12,
             lambda i: BRONZE if i % 6 in (2, 3) else JADE, SHALE)
    m.panel(0, ry-70, 218, 300, 1, 34, STONE)
    m.add(badge(), lambda x, y, z: (x, y+ry-100, z+21))
    return m


def signal_window(w=1858, h=1099, lights=3):
    m = Form()
    m.panel(0, 0, w+115, h+115, 1, 47, OAK)
    m.panel(0, 0, w, h, 45, 55, dye('94a092'), .38)
    for k in range(1, lights):
        m.panel(w*(k/lights-.5), 0, 47, h-2, 39, 83, JADE)
    m.panel(0, .193*h, w-2, 46, 40, 89, JADE)
    m.panel(0, -h/2-60, w+210, 102, 0, 126, VERDIGRIS)
    m.panel(0, h/2+57, w+160, 76, 0, 93, JADE)
    return m


def fan():
    m = Form()
    m.beam((-1401, 0), (1401, 0), 74, 91, JADE)
    m.beam((0, -31), (0, 455), 65, 76, VERDIGRIS)
    # Join each pair on a mitre. A continuous top avoids doubled faces.
    for span, rise, w, depth, paint in ((770, 382, 47, 51, VERDIGRIS),
                                       (1408, 409, 79, 88, JADE)):
        length = hypot(span, rise)
        def edge(half):
            x = span + rise*half/length
            y = span*half/length
            return [(x, y), (0, rise+length*half/span), (-x, y)]
        m.ribbon(edge(w/2), edge(-w/2), -depth/2, depth/2, paint, tint(paint, .8))
    m.add(badge(117, 67, OXIDE), lambda x, y, z: (x, y+163, z+11))
    return m


def sign():
    m = Form()
    m.panel(0, 0, 2115, 465, 0, 28, JADE)
    for d in (-1, 1):
        m.panel(592*d, 0, 687, 21, 27, 33, BRONZE)
    m.add(badge(170, 41, OXIDE), lambda x, y, z: (x, y, z+23))
    return m


def tablet():
    m = Form()
    m.panel(0, 0, 816, 229, 0, 50, JADE)
    m.panel(0, 0, 728, 25, 49, 57, BRONZE)
    for d in (-1, 1):
        m.panel(299*d, 0, 81, 81, 36, 68, BRONZE)
    m.panel(0, 0, 185, 123, 35, 84, BRONZE)
    m.panel(0, 0, 117, 75, 82, 91, OXIDE)
    return m


def bridge_key():
    m = Form()
    m.panel(0, 0, 376, 254, 6, 132, dye('b39775'))
    m.panel(0, 140, 494, 86, 0, 156, STONE)
    m.panel(0, 4, 86, 128, 130, 138, OXIDE)
    return m


def impost():
    # Place the origin on the upright. The longer arm reaches to the left.
    m = Form()
    m.panel(-386, 387, 1790, 144, 1, 95, dye('ac8a68'))
    m.panel(0, .5, 413, 631, 3, 81, dye('b7a387'))
    m.panel(0, -325, 511, 122, 0, 116, STONE)
    m.panel(0, 35, 247, 351, 79, 88, dye('967e65'), .67)
    m.panel(0, 35, 158, 241, 87, 94, dye('ab987e'))
    return m


def strap():
    m = Form()
    m.panel(0, 0, 129, 397, 0, 74, JADE)
    m.panel(0, -163, 243, 78, 4, 90, VERDIGRIS)
    m.panel(0, 82, 53, 49, 72, 78, BRONZE)
    return m


def clip():
    m, block = Form(), Form()
    block.panel(0, 0, 122, 116, 0, 31, STEEL)
    block.panel(13, 0, 63, 57, 29, 35, BRONZE)
    m.add(block, lambda x, y, z: (y, z, x))
    return m


# Drawing order on the two sheets. Pivot codes are also embedded in the GLBs.
# All pieces share a right-handed, Y-up basis.
PARTS = [
    ('casement', 'window', casement),
    ('shutter', 'window', lambda: casement(leaf=1)),
    ('gable-vent', 'wall', vent),
    ('eave-stay', 'wall', stay),
    ('ridge-finial', 'base', finial),
    ('clock-ring', 'wall', clock_ring),
    ('station-arch', 'spring', arch),
    ('enamel-star', 'wall', badge),
    ('signal-window', 'window', signal_window),
    ('canopy-fan', 'chord', fan),
    ('platform-sign', 'wall', sign),
    ('portal-tablet', 'wall', tablet),
    ('bridge-key', 'wall', bridge_key),
    ('bridge-impost', 'wall', impost),
    ('girder-strap', 'wall', strap),
    ('sleeper-clip', 'base', clip),
]
