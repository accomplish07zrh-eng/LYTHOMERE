"""Small workshop of closed solids. Dimensions here and in the drawings are in mm."""
from math import cos, sin, hypot, tau


def dye(hex_code):
    """sRGB paint swatch to linear RGB, as required by glTF vertex colours."""
    def linear(byte):
        v = byte / 255
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(linear(byte) for byte in bytes.fromhex(hex_code))


def tint(rgb, ratio):
    return tuple(min(1., v * ratio) for v in rgb)


def corners(x, y, w, h):
    a, b = w / 2, h / 2
    return [(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)]


def pairs(points):
    return zip(points, points[1:] + points[:1])


def circle(count, radius, turn=0):
    return [(radius * cos(turn + i*tau/count), radius * sin(turn + i*tau/count))
            for i in range(count)]


def lift(points, z):
    return [(x, y, z) for x, y in points]


class Form:
    def __init__(self):
        self.faces = []

    def add(self, part, transform):
        """A rigid local placement. The transform must preserve handedness."""
        for points, colours in part.faces:
            self.faces.append(([transform(*p) for p in points], colours))

    def face(self, points, paint, fade=1):
        # A bottom-to-top wash is reserved for painted panels and panes.
        colours = [paint] * len(points)
        if fade != 1:
            lo, hi = min(p[1] for p in points), max(p[1] for p in points)
            colours = [tint(paint, 1 + (fade-1)*(p[1]-lo)/(hi-lo)) for p in points]
        self.faces.append((points, colours))

    def strip(self, low, high, paint, loop=True):
        """Connect two perimeter paths with quads, in path order."""
        for i in range(len(low) if loop else len(low)-1):
            j = (i+1) % len(low)
            self.face([low[i], low[j], high[j], high[i]],
                      paint(i) if callable(paint) else paint)

    def prism(self, outline, back, front, paint, fade=1.06):
        """Extrude a convex counterclockwise outline towards the observer."""
        if front <= back:
            raise ValueError('Non-positive extrusion')
        low, high = lift(outline, back), lift(outline, front)
        self.face(high, paint, fade)
        self.face(low[::-1], tint(paint, .84))
        self.strip(low, high, tint(paint, .80))

    def panel(self, x, y, w, h, back, front, paint, fade=1.08):
        self.prism(corners(x, y, w, h), back, front, paint, fade)

    def beam(self, start, end, width, depth, paint, centre=0):
        x, y = start
        u, v = end
        k = width / (2 * hypot(u-x, v-y))
        a, b = (y-v)*k, (u-x)*k
        self.prism([(x-a, y-b), (u-a, v-b), (u+a, v+b), (x+a, y+b)],
                   centre-depth/2, centre+depth/2, paint)

    def ribbon(self, outer, inner, back, front, paint, edge, loop=False):
        """One continuous band, including the two cut ends of an open arch."""
        a, b = lift(outer, back), lift(outer, front)
        c, d = lift(inner, back), lift(inner, front)
        self.strip(b, d, paint, loop)
        self.strip(c, a, edge, loop)
        self.strip(a, b, edge, loop)
        self.strip(d, c, edge, loop)
        if not loop:
            self.face([a[0], b[0], d[0], c[0]], edge)
            self.face([b[-1], a[-1], c[-1], d[-1]], edge)
