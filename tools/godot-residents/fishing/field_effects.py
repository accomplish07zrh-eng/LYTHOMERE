"""Short-lived, ground-registered seeds, droplets and crumbs for the farm gestures."""
from math import atan2, pi, sin


# Positions and trajectories are deliberately uneven, like grains of different weight.
_CLODS = (
    (-7, -13, 10, 0, 2.0), (-4, 11, 16, 0, 3.9), (0, 21, 24, 0, 4.1),
    (6, 32, 18, 0, 2.8), (11, 12, 11, 0, 2.2), (2, 17, 15, .18, 2.5),
    (14, 27, 14, .16, 1.3), (-12, -8, 9, .12, 1.8), (-4, -17, 21, .12, 1.8),
    (6, 21, 28, .26, 1.6), (-11, 1, 6, .26, 1.4), (4, 34, 15, .22, 1.3),
)


def soil(paint, origin, age, size, facing, force=1):
    for index, (offset, travel, rise, delay, radius) in enumerate(_CLODS):
        t = age - delay
        if not 0 <= t < 1:
            continue
        flight = min(1., .10 + t*1.46)
        fade = min(1., (1-t)*3.5)
        x = origin[0] + facing*size*(offset + travel*flight*force)
        y = origin[1] - size*(2 + 4*rise*flight*(1-flight)*force) + size*((index % 4)-1)*flight
        b = paint.brush((x, y), size*radius, facing, t*2 + index*.94)
        b.shape([(-1, -.1), (-.52, -.88), (.16, -.85), (.78, -.23), (.85, .38), (.1, .66), (-.65, .5)],
                (134, 101, 73, round(250*fade)), (96, 76, 63, round(210*fade)), .23)
        b.shape([(-.77, -.21), (-.42, -.68), (.21, -.71), (.60, -.35), (.02, -.21), (-.39, -.34)],
                (183, 145, 105, round(244*fade)))


_SEEDS = (
    # Frame delay, scatter at landing, flight frames, grain size.
    (0, -16, 3., 1.18), (0, -5, 3., .93), (0, 14, 3.6, .87), (0, 23, 3.7, .92),
    (1, -19, 2.75, .8), (1, 2, 3.3, 1.19), (1, 9, 3., .99), (1, 31, 3.48, .83),
    (2, -12, 3., .78), (2, 4, 2.8, .92), (2, 19, 3.2, 1.11), (2, 34, 3.1, .7),
)


def seeds(paint, mouths, landing, age, size, facing):
    for index, (delay, scatter, flight, grain) in enumerate(_SEEDS):
        if age < delay:
            continue
        mouth = mouths[delay]
        progress = min(1., (.47 + age - delay)/flight)
        settled = max(0., .47 + age - delay - flight)
        fade = min(1., 1.3 - settled*.36)
        if fade <= 0:
            continue
        target_x = landing[0] + facing*size*scatter
        target_y = landing[1] + size*((index*7 % 9)-4)*.72
        x = mouth[0] + (target_x - mouth[0])*progress
        y = mouth[1] + (target_y - mouth[1])*progress**1.78 - size*14*progress*(1-progress)
        angle = (index*.88 + progress*2.4) if not settled else (-.45 + index*.44)
        b = paint.brush((x, y), size*grain*1.16, facing, angle)
        b.shape([(-2.8, .13), (-1.7, -1.65, .58, -1.68, 2.5, -.35),
                 (1.91, 1.21, -.16, 1.98, -2.8, .13)],
                (184, 137, 77, round(252*fade)), (102, 73, 48, round(235*fade)), .62)
        b.line([(-1.87, -.05), (-.47, -.93), (.99, -.75)], (245, 216, 150, round(253*fade)), .82)


def _drop(paint, point, size, angle, opacity):
    b = paint.brush(point, size, angle=angle)
    b.shape([(0, -3.4), (.55, -2.1, 2.05, -.78, 1.99, .67), (1.73, 2.75, -1.66, 2.78, -1.9, .67),
             (-2.01, -.43, -.65, -2.25, 0, -3.4)],
            (152, 200, 201, round(opacity*.90)), (86, 141, 153, round(opacity*.89)), .72)
    b.line([(-.65, -.83), (-1.03, .29), (-.78, .9)], (237, 246, 229, round(opacity)), .70)


def water(paint, mouth, landing, frame, start, stop, size, facing):
    """Five rivulets fan out from the rose. The tail keeps falling after cutoff."""
    age = frame - start
    front = min(1., .21 + age*.34)
    tail = max(0., (frame-stop+.38)*.37)
    if age < 0 or tail >= 1:
        return
    intake = paint.brush()
    for i, fan in enumerate((-15, -7, 0, 8, 17)):
        def point(t):
            x = mouth[0] + facing*size*(i-2)*1.42
            y = mouth[1] + size*(i-2)*.66
            return (x + (landing[0]-x + facing*fan*size)*t,
                    y + (landing[1]-y + size*(2-abs(i-2))*1.3)*(.34*t + .66*t*t))

        leading = max(tail, front - (i % 3)*.031)
        a = tail
        while a < leading:
            b = min(leading, a + .17 - .021*(i % 3))
            if b - a > .025:
                path = [point(a), point((a+b)/2), point(b)]
                clarity = 1. - .29 * a
                intake.line(path, (89, 154, 170, round(214*clarity)), size*(2.25 if i % 2 == 0 else 1.9))
                intake.line([(x-.42*size*facing, y) for x, y in path],
                            (209, 239, 226, round(248*clarity)), size*1.07)
            a = b + .037 + (i % 2)*.025
        t = .17 + (i*.173 + age*.133) % .77
        if tail < t < leading:
            p = point(t)
            q = point(t+.015)
            heading = atan2(q[1]-p[1], q[0]-p[0]) - pi/2
            _drop(paint, p, size*(.53+.085*(i % 3)), heading, 222)

    if front >= 1:
        # Only a fleeting splash travels with the clip. The plot is a world asset.
        for j, (offset, rise, travel) in enumerate(((-13, 8, -10), (-5, 13, -3), (1, 6, 4), (5, 10, 9), (16, 7, 8))):
            t = (.14 + age*(.31 + .045*(j % 2)) + j*.19) % 1
            x = landing[0] + facing*size*(offset+travel*t)
            y = landing[1] - size*rise*4*t*(1-t)
            opacity = round(225*(1-.42*t) * (1-.65*tail))
            _drop(paint, (x, y), size*(.56+.11*(j % 3)), facing*travel*.06, opacity)
        for offset in (-13, 5, 15):
            x = landing[0] + facing*size*offset
            y = landing[1] + size*((offset+7) % 4)*.63
            intake.line([(x-2.6*size, y), (x-.4*size, y+.8*size), (x+2.6*size, y)],
                        (159, 198, 183, round(171*(1-tail))), size*.82)
