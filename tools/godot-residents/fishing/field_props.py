"""Original farm implements, painted in editable local coordinates at 340 px character height."""
from math import atan2, ceil, cos, floor, pi, sin

from PIL import Image, ImageDraw


_SUPERSAMPLE = 3


def _curve(path):
    points = [path[0]]
    for segment in path[1:]:
        if len(segment) == 2:
            points.append(segment)
            continue
        x0, y0 = points[-1]
        x1, y1, x2, y2, x3, y3 = segment
        for step in range(1, 10):
            t = step / 9
            a = 1 - t
            points.append((
                a**3*x0 + 3*a*a*t*x1 + 3*a*t*t*x2 + t**3*x3,
                a**3*y0 + 3*a*a*t*y1 + 3*a*t*t*y2 + t**3*y3,
            ))
    return points


class Paint:
    """A tight transparent work area. Coordinates and line widths are in output pixels."""

    def __init__(self, points, margin):
        xs, ys = zip(*points)
        self.offset = (floor(min(xs) - margin), floor(min(ys) - margin))
        self.size = (ceil(max(xs) + margin) - self.offset[0], ceil(max(ys) + margin) - self.offset[1])
        self.image = Image.new('RGBA', tuple(n * _SUPERSAMPLE for n in self.size))
        self.pen = ImageDraw.Draw(self.image)

    def brush(self, origin=(0, 0), scale=1, facing=1, angle=0, width=1):
        return Brush(self, origin, scale, facing, angle, width)

    def layer(self, ground=None):
        image = self.image.resize(self.size, Image.Resampling.LANCZOS)
        if ground is not None:
            bottom = max(1, min(image.height, ceil(ground - self.offset[1])))
            image = image.crop((0, 0, image.width, bottom))
        left, top, right, bottom = image.getbbox()
        return image.crop((left, top, right, bottom)), (left + self.offset[0], top + self.offset[1])


class Brush:
    def __init__(self, paint, origin, scale, facing, angle, width):
        self.paint = paint
        self.origin = origin
        self.scale = scale
        self.facing = facing
        self.cos, self.sin = cos(angle), sin(angle)
        self.width = width

    def position(self, point):
        x, y = point
        x *= self.width
        return (
            self.origin[0] + self.facing*self.scale*(x*self.cos - y*self.sin),
            self.origin[1] + self.scale*(x*self.sin + y*self.cos),
        )

    def _pixels(self, points):
        left, top = self.paint.offset
        return [(round((x-left)*_SUPERSAMPLE), round((y-top)*_SUPERSAMPLE))
                for x, y in map(self.position, points)]

    def _weight(self, weight):
        return max(1, round(weight*self.scale*_SUPERSAMPLE))

    def shape(self, path, fill, edge=None, weight=1.25):
        points = self._pixels(_curve(path))
        self.paint.pen.polygon(points, fill=fill)
        if edge:
            self.paint.pen.line([*points, points[0]], fill=edge, width=self._weight(weight), joint='curve')

    def line(self, path, fill, weight=1):
        self.paint.pen.line(self._pixels(_curve(path)), fill=fill, width=self._weight(weight), joint='curve')

    def oval(self, x, y, rx, ry, fill, edge=None, weight=1):
        self.shape([(x + rx*cos(i*pi/12), y + ry*sin(i*pi/12)) for i in range(24)], fill, edge, weight)


def hoe(paint, grip, angle, length, size, underside, profile):
    """Ash handle, forged socket and a thin worn cutting edge. The edge meets (length, 16)."""
    # The hoe's positive x-axis runs down the haft. Rotate it into the stroke
    # while keeping the cutting edge below the shaft in either direction.
    local_angle = atan2(sin(angle), underside*cos(angle))
    b = paint.brush(grip, size, underside, local_angle)
    b.shape([(-20, -4), (-15, -6, -9, -5, 0, -4), (length-12, -3),
             (length-6, -2, length-6, 2, length-12, 3), (1, 4),
             (-11, 5, -21, 6, -22, 2), (-23, -1, -22, -3, -20, -4)], '#a36b40', '#513e32')
    b.shape([(-20, 1), (0, 2), (length-7, -.5), (length-12, 3), (1, 4),
             (-11, 5, -21, 6, -22, 2)], '#775039')
    b.line([(-19, -2), (-1, -3, length*.55, -1.8, length-12, -2)], '#dfb684', 1.65)
    b.line([(-16, 1), (0, 0, 10, -.3, 19, .6), (length*.71, -.1)], '#c98f55', .85)
    for x in (-16, 7, 18, length*.48, length*.75):
        b.line([(x, 1.4), (x + 2, 2), (x + 6, 1.2)], '#754c30', .62)
    # The palm bears on a worn grip wrap. The bands are staggered under the wood grain.
    b.shape([(-10, -4.5), (9, -3.8), (10, 3.9), (-11, 4.6)], '#746558', '#513e32', .7)
    for x in (-9, -5, -1, 3, 7):
        b.line([(x, -3.7), (x-1.5, 3.7)], '#a69677', 1.16)
    b.line([(-21, -2), (-22, 1), (-19, 3.2)], '#c39563', 1.3)

    b = paint.brush(b.position((length, 0)), size, underside, local_angle, profile)
    b.shape([(-15, -4.2), (-7, -5), (2, -3, 4, .9, 5, 4),
             (3, 8), (-7, 7), (-16, 3)], '#59645f', '#373c37', 1.35)
    b.line([(-14, -2.7), (-7, -3.7), (1, -.3)], '#adab96', 1.65)
    b.line([(-12.5, -3.5), (-11.5, 3.4)], '#353e3a', 1)
    b.shape([(-6, 1.7), (3, 2), (10, 5, 14, 12.5, 16, 16),
             (4, 19, -10, 18.8, -17, 15), (-13, 9, -13, 4, -6, 1.7)], '#7a8982', '#394843', 1.5)
    b.shape([(-5, 3.2), (2, 3.3), (10, 7, 12, 11, 13, 15.4),
             (8, 15), (1, 13, -8, 13.8, -13.5, 14.8), (-10.5, 9, -10.5, 5.5, -5, 3.2)], '#606e68')
    b.shape([(-15.5, 14.4), (-6, 14, 4, 16.5, 15.4, 15.2), (15.3, 16.6),
             (4, 20, -12, 18, -16.3, 15.7)], '#c1c0a7')
    b.line([(-14, 16.2), (-7, 18, 9, 18.3, 14.7, 16.3)], '#535550', .78)
    b.line([(-9, 12.5), (-8, 9), (-6, 6.2)], '#a3ab9a', .9)
    b.line([(1, 7), (4, 9), (5, 11.7)], '#8b9589', .8)
    b.line([(8, 10.8), (9.6, 13.4)], '#afb6a7', .7)
    b.oval(-4.4, 4.8, 2.15, 1.82, '#4e5042')
    b.oval(-4.75, 4.4, 1.25, .83, '#b5ac8d')
    b.shape([(-12, 13.1), (-10, 12.1), (-8.6, 12.5), (-7.8, 15), (-11, 14.7)], '#8b6a4b')
    b.shape([(6, 15.5), (8.7, 14.8), (10.3, 16.5), (7.4, 17)], '#967552')


POUCH_MOUTH = (13, -.7)


def seed_pouch(b, opening):
    b.shape([(-9, 3), (-10, -1, -11, -5, -8, -7), (-1, -10, 8, -8, 14, -4),
             (17, -2, 15, 3, 11, 6), (7, 10), (7, 13)], '#c8aa79', '#5e4a37')
    b.shape([(-7, 4), (-6, 9, -10, 12, -15, 18), (-24, 31, -22, 44, -11, 47),
             (-7, 51, 12, 51, 18, 45), (27, 41, 26, 29, 19, 20),
             (16, 14, 10, 10, 11, 6)], '#c39d63', '#5d4939', 1.6)
    b.shape([(-5, 10), (-8, 21, -18, 22, -19, 36), (-20, 44, -12, 46, -9, 44),
             (2, 46, 4, 35, 9, 35), (16, 39, 13, 22, 9, 18), (9, 12, 3, 10, 5, 8)], '#dfbd83')
    b.shape([(11, 13), (17, 16, 21, 27, 22, 32), (26, 44, 17, 47, 9, 47),
             (-4, 50, -11, 46, -13, 45), (0, 45, 13, 47, 16, 41), (22, 34, 15, 24, 11, 13)], '#9b744e')
    b.shape([(-14, 23), (-13, 31, -19, 34, -16, 39), (-13, 41, -14, 43, -10, 44),
             (-16, 45, -20, 40, -18.5, 35), (-18, 31, -17, 28, -14, 23)], '#b58c57')
    b.line([(-6, 12), (-7, 17, -11.3, 23, -11, 27)], '#a8794f', 1.12)
    b.line([(3, 12), (0, 15, -.8, 16.4, -1, 19.6)], '#a8794f', 1.05)
    b.line([(8, 12), (10, 19), (12, 22)], '#efcb92', 1.17)
    b.line([(-12.7, 44), (-4, 48, 12, 48, 19, 42)], '#71543d', 1.02)
    for x, y in ((-15, 42), (-11, 45), (-6, 46.3), (-1, 47), (4, 47), (9, 46.7), (14, 45), (18, 42.7)):
        b.line([(x-1, y-.8), (x+.8, y+.45)], '#edce9c', .9)
    for x, y, length in ((-14, 30, 1.8), (-10, 33, 2.1), (-13, 37, 1.4), (-6, 24, 1.5),
                         (14, 31, 2.6), (16, 35, 1.4), (12, 40, 1.8), (7, 41, 2), (-7, 40, 2.8)):
        b.line([(x, y), (x+length, y+.4)], '#b59265', .66)
    # Three little stitches form the seedling sewn into the bag.
    b.line([(-1.4, 40), (1, 35), (2.4, 29)], '#666943', .94)
    b.shape([(1.7, 35), (-2, 34, -5, 31.3, -5.8, 28), (-1, 28.7, 1.7, 31.3, 1.7, 35)], '#818050')
    b.shape([(1.4, 35.9), (3, 31.5, 6.7, 30, 9.2, 30), (7.8, 34, 5.4, 35.4, 1.4, 35.9)], '#656c48')
    b.line([(-7, 7), (0, 11, 8.8, 7.6, 11.3, 6.1)], '#714f37', 3.15)
    b.line([(-7, 6.1), (0, 9.5, 8.8, 7, 11.3, 5.4)], '#e1c091', 1.7)
    b.line([(-5, 8), (-13, 3, -16, 9, -10, 10), (-4, 10, -7, 15, -13, 17)], '#77543c', 2.3)
    b.line([(-5.6, 7.3), (-12, 4, -14, 8, -10, 9.1), (-6, 9.5, -7, 14, -13, 16)], '#dbb385', 1.05)
    b.oval(-5.7, 8.4, 2.4, 1.8, '#b08358', '#78593d')
    b.oval(3.2, -.6, 10.9, 1.65+3.6*opening, '#594633', '#b78d5e', 1.05)
    b.line([(-7.1, -.3), (-2, 1.1+3*opening, 6.9, 2+3*opening, 14, -.9)], '#efcb99', 1.38)
    if opening > .45:
        for x, y in ((3.9, -.9), (7.6, -.28), (11, -1.1)):
            b.oval(x, y, 1.75, .84, '#c8934f')


def _watering_rose(b):
    """The can's perforated rose, with the face turned towards the pour."""
    b.shape([(61, 11), (67, 5), (72, 3.5, 79, 13, 77, 16), (67, 21),
             (63, 18, 60, 15, 61, 11)], '#c5a470', '#4d5142', 1.4)
    b.shape([(66, 9), (69, 6), (75, 11), (76, 15), (71, 18), (67, 15)], '#eed6a3')
    b.shape([(73, 5.9), (79, 7, 82, 13, 79, 16.3), (75, 19, 68, 10, 70, 7),
             (70.4, 6.3, 71.6, 5.5, 73, 5.9)], '#7b7960', '#4e5546', 1)
    b.line([(72, 7.1), (77, 8, 80, 12, 79, 14.3)], '#e1cfaa', 1.12)
    for x, y in ((72.9, 8.7), (75.4, 9.4), (73.9, 11.4), (76.7, 11.65), (75.6, 13.7), (78, 13.85)):
        b.oval(x, y, .71, .64, '#3b483f')


def watering_can(b):
    # The hollow arch leaves the original palm and sleeve visible through it.
    handle = [(-25, 31), (-30, 23, -29, 11, -22, 4), (-15, -4, 3, -6, 14, 1),
              (24, 6, 27, 20, 20, 29)]
    b.line(handle, '#3d5349', 7.9)
    b.line(handle, '#80a280', 5.2)
    b.line([(-26.5, 23.1), (-28.5, 14, -24, 6.5, -17.2, 2.2),
            (-10, -2, -3, -2.6, 3.4, -.65)], '#e6deb9', 1.5)
    b.line([(11, 2.1), (17, 4.8, 22.7, 12, 22.2, 18.2)], '#bfcab0', 1.25)
    # Soldered spout at the base. Its upper edge stays light around the bend.
    b.shape([(15, 43), (34, 42, 49, 24, 61, 13), (64, 10), (69, 12, 70, 17, 66, 19),
             (55, 31, 41, 51, 23, 53), (16, 56, 12, 50, 15, 43)], '#708f75', '#3a5248', 1.54)
    b.shape([(24, 46), (39, 42, 53, 29, 65, 15), (68, 16),
             (57, 29, 42, 49, 24, 51)], '#92ac8a')
    b.line([(26, 44), (40, 41, 56, 21, 62.7, 15.2)], '#e1dfb9', 2.1)
    b.line([(31, 50), (39, 48, 48, 39, 53, 34)], '#506e60', 1.15)
    _watering_rose(b)
    # Warm reflected values separate the painted face, side wall and rolled rim.
    b.shape([(-26, 26), (-18, 18, 16, 18, 23, 26), (26, 34, 29, 52, 26, 59),
             (24, 71, -26, 72, -29, 59), (-30, 52, -29, 33, -26, 26)], '#7a9c76', '#3c5449', 1.55)
    b.shape([(-25, 30), (-16, 35, 2, 34, 12, 31), (17, 34, 18, 49, 14, 59),
             (12, 68, -16, 68, -25, 60), (-27, 53, -26, 39, -25, 30)], '#96b18a')
    b.shape([(13, 32), (20, 31, 23, 29, 24, 27), (26, 40, 29, 52, 26, 59),
             (24, 66, 15, 68, 4, 69), (13, 65, 17, 57, 16, 45), (15, 39, 15, 35, 13, 32)], '#64866d')
    b.shape([(-21, 37), (-18, 34, -9, 36, -8, 39), (-10, 41, -14, 40, -14, 43),
             (-10, 44, -13, 50, -17, 49), (-24, 50, -26, 42, -21, 37)], '#dedcba')
    b.shape([(-10, 50), (-8, 47, -3, 48, -1, 49), (2, 51, -3, 53, -4, 54),
             (-8, 56, -7, 60, -12, 59), (-15, 60, -16, 57, -13, 54), (-11, 53)], '#e5dfba')
    b.shape([(5, 38), (10, 36, 15, 38, 16, 42), (16, 45, 10, 44, 8, 43),
             (6, 45, 1, 43, 2, 40)], '#c4cca7')
    b.shape([(16, 52), (19, 48, 22, 51, 23, 54), (24, 58, 16, 61, 14, 58),
             (13, 55, 16, 55, 16, 52)], '#c9ceac')
    b.shape([(-23, 52), (-21, 52), (-18, 57), (-18, 59), (-23, 57)], '#c9cba3')
    b.line([(-23, 39), (-24, 43), (-23, 46.2)], '#f6e9ce', 1.5)
    b.line([(-12.5, 55.5), (-10, 54.2), (-8.1, 53.6)], '#f5e9d1', 1.08)
    b.line([(-3, 35.7), (4, 36.6, 11, 35.8, 15.2, 34.4)], '#b9c6a2', 1.22)
    for x, y, rx, ry in ((-9, 43, 1.6, 1.2), (-3, 46, 1.15, .72), (-4, 38.5, 1.5, .8),
                         (5, 52, 2.4, 1.6), (9, 56, 1.2, 1.45), (8, 47.5, 1.08, 1),
                         (19.6, 38, 1.0, 1.8), (-1.3, 61, 1.62, .88), (-13, 62.8, 1.4, .66),
                         (2.7, 58, .8, .66), (-19, 51, .88, .77), (24, 46, 1.25, .96)):
        b.oval(x, y, rx, ry, '#d7d9b5')
    b.line([(-27, 57), (-19, 68, 17, 69, 26, 58)], '#485f51', 1.9)
    b.line([(-24, 60.5), (-16, 67.3, 13, 68.3, 22.5, 61.5)], '#a7b998', 1.05)
    for x, y in ((-18, 64), (-13, 66), (20, 61), (23.3, 59)):
        b.shape([(x-1, y), (x+1.2, y-.45), (x+.6, y+1.2), (x-.9, y+.76)], '#766e56')
    b.oval(-1.4, 26.7, 25, 10.1, '#c4cbab', '#4c6756', 1.35)
    b.oval(-2.2, 25.9, 20.1, 7, '#4b6654', '#edf0c9', 1.1)
    b.shape([(-16, 26.8), (-8, 23, 8, 21.5, 16, 25.2), (14, 29, 6, 30, -3, 30),
             (-11, 30, -15, 28.3, -16, 26.8)], '#769485')
    b.line([(-14.4, 26.9), (-10, 25.5, -.3, 24.8, 5, 24.9)], '#a8b5a0', .95)
    b.line([(-24, 26.5), (-22, 35, 14, 37, 22, 28)], '#eee6c3', 1.63)
    b.line([(-26, 24.6), (-24, 29.1), (-21.9, 29.9)], '#746e54', 1.48)
    for x, y in ((-24, 25.6), (19.2, 29.1)):
        b.oval(x, y, 1.6, 1.46, '#506657')
        b.oval(x-.2, y-.4, .73, .58, '#ebdfb9')
    # The last few pixels of the near handle stay above the fill opening.
    b.line([(22.2, 18.6), (22, 22.2, 21, 25, 19.5, 28.1)], '#42594c', 5)
    b.line([(21.5, 19), (21.4, 22.8, 20.5, 24.5, 19.1, 26.9)], '#9bb192', 2.65)


WATER_OUTLET = (78.9, 12.8)


def _leaf(b, leaf, vein, fill, shadow, highlight):
    b.shape(leaf, fill, '#38523d', 1.03)
    b.shape(vein[1], shadow)
    b.line(vein[0], highlight, .95)


def radish(paint, grip, angle, size, facing, stem):
    b = paint.brush(grip, size, facing, angle)
    crown = b.position((4, stem))
    root = paint.brush(crown, size, facing, angle)
    root.line([(4.8, 33), (8, 43, 4, 48, 11, 52), (16, 55, 15, 57, 19, 57.8)], '#896d58', 1.4)
    root.line([(5.5, 35.5), (7, 43, 6, 48.6, 11.5, 51)], '#d9b99c', .72)
    root.line([(5.4, 39.2), (5.2, 45, 1, 45, -.5, 47)], '#aa8369', .82)
    root.line([(12.4, 21.4), (14, 25, 18, 26, 17.7, 29)], '#9d7864', .66)
    root.line([(-12.3, 17.2), (-17.2, 20, -15.5, 20.5, -19.8, 21.5)], '#9d7864', .77)
    root.shape([(-5, -2), (2, -4, 12, -2, 16, 4), (21, 10, 19, 21, 12, 28),
                (9, 32, 10, 39, 6, 42), (2, 40, 3, 37, -.4, 34),
                (-6, 29, -16, 21, -17.3, 13), (-20, 3, -14, -.8, -5, -2)], '#c9605c', '#794940', 1.38)
    root.shape([(-15, 3), (-12, -2, -4, -2, 4, -.6), (9, 0, 12, 8, 9, 13),
                (7, 19, -1, 21, -8.6, 16), (-14, 15, -16.5, 9, -15, 3)], '#e28b74')
    root.shape([(14, 2), (20, 7, 18, 20, 12.3, 27), (10, 30),
                (5, 33, -.6, 29, -3, 26), (8, 27, 13, 19, 14.5, 12), (15, 8, 14, 5, 14, 2)], '#ad5553')
    root.shape([(-12, 20), (-7, 22, -4, 21, -.2, 24), (4, 28, 9, 24, 13.6, 24),
                (8.4, 30, 10, 36, 6, 41.3), (2.6, 39.2, 3.2, 35.5, -1.2, 33.4),
                (-6, 29, -10.3, 24, -12, 20)], '#edc5a4')
    root.shape([(13.6, 24.3), (8.4, 30, 10, 37, 6, 41.3), (3.6, 40.2),
                (6.9, 36.4, 4.8, 33.3, 8, 31.5), (9, 29, 10.5, 27, 9, 26)], '#cf9c80')
    root.line([(-13.6, 6.8), (-13.9, 3, -9, 1, -5.2, 1.2)], '#f4ba97', 1.45)
    root.line([(-11, 10.2), (-8, 9.8), (-6, 8.7)], '#b56857', .8)
    root.line([(10, 14), (14, 12.9)], '#8f5350', .87)
    root.line([(-3.7, 26), (-.8, 27.4, 1, 27.1, 2.7, 27.8)], '#bc8d72', .92)
    root.line([(3.2, 33.4), (4.3, 34.2)], '#b78e70', .9)
    for x, y in ((-11.4, 17.8), (-8.9, 19.8), (13.6, 16), (12.1, 20.1), (-5.6, 28.2), (3.8, 37.1)):
        root.shape([(x-.9, y), (x+.4, y-.8), (x+1.8, y+.8), (x+.2, y+1.1)], '#9f7256')
    # Upright stems lead to the grasp. Smaller loose leaves fan to each side.
    b.line([(4, stem+1), (-4, stem*.78, -9, stem*.25, -1.8, 1), (-1, -5), (3, -11)], '#526142', 3.6)
    b.line([(4, stem), (-2, stem*.74, -7, stem*.24, -.6, 1), (2, -8)], '#a1a868', 1.45)
    b.line([(6, stem-.5), (10, stem*.61, 15, stem*.57, 21, stem*.43)], '#62764b', 2.5)
    b.line([(3, stem-.7), (-6, stem*.7, -14, stem*.63, -20, stem*.53)], '#597a4c', 2.25)
    b.line([(6, stem-.6), (4, stem*.67, 3, stem*.36, 9, stem*.25)], '#839557', 2.4)
    # The blades are separate so their painted veins stay attached to their own stems.
    left = paint.brush(b.position((-12, stem*.64)), size, facing, angle-.10)
    _leaf(left, [(1, 1), (-10, 0, -17, 1, -22, -6), (-24, -9, -20, -9, -25, -13),
                 (-26, -15, -29, -19, -29, -22), (-25, -21, -21, -21, -17, -22),
                 (-16, -18, -18, -15, -12, -17), (-7, -17, -3, -13, 1, 1)],
          ([(-1, -1), (-12, -6, -21, -15, -25, -19)],
           [(0, -.5), (-12, 0, -20, -2, -23, -8), (-24, -13), (-15, -7), (-8, -9, -4, -5, 0, -.5)]),
          '#748b54', '#56704a', '#a6ad70')
    right = paint.brush(b.position((12.5, stem*.63)), size, facing, angle+.07)
    _leaf(right, [(-1, 2), (4, -6, 6, -18, 14, -19), (15, -16, 17, -16, 20, -21),
                  (23, -21, 28, -26, 34, -24), (30, -20, 33, -16, 29, -13),
                  (25, -12, 28, -9, 24, -6), (18, -1, 9, -1, -1, 2)],
          ([(0, 1), (9, -7, 24, -17, 30, -21)],
           [(-.5, 1.5), (10, -3, 21, -3.1, 27, -11), (29, -15), (16, -8), (5, -5, 3, -1, -.5, 1.5)]),
          '#8ea360', '#5d804f', '#c1c684')
    right.line([(14, -9), (15, -13), (14, -16.4)], '#aebc78', .72)
    right.line([(20, -13), (22.5, -12.7), (25.5, -12.6)], '#aebc78', .72)
    top = paint.brush(b.position((1, 1)), size, facing, angle)
    _leaf(top, [(-1, 1), (3, -7, 1, -14, 4, -19), (7, -19, 6, -21, 9, -25),
                (11, -28, 16, -27, 19, -32), (21, -27, 20, -24, 18, -21),
                (20, -20, 20, -17, 16, -14), (17, -11, 11, -7, 7, -5), (-1, 1)],
          ([(-.5, 0), (8, -8, 12, -22, 17, -28)],
           [(0, .5), (10, -4, 17, -10, 17, -15), (12, -14), (13, -20), (11, -18, 6, -8, 0, .5)]),
          '#6e925c', '#51774f', '#9eae72')
