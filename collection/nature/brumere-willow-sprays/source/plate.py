"""An orthographic, paper-coloured print made from the exported GLBs alone."""
from array import array
from math import ceil, cos, floor, hypot, radians, sin
from struct import pack
import zlib

from readback import read_glb

WIDTH, HEIGHT = 1120, 828
INK = (42, 78, 72)
RUST = (161, 84, 55)
RULE = (182, 171, 131)
PAPER = (247, 243, 226)
TITLE = 'WILLOW SPRAYS'
RULES = [90, 496]
# Index, centre, drawing box, yaw and elevation, caption baseline and centre.
LAYOUT = [
    (1, 301, 272, 493, 318, -12, 11, 470, 301),
    (2, 736, 270, 303, 316, -21, 14, 470, 736),
    (3, 996, 271, 120, 321, 6, 42, 470, 986),
    (4, 148, 636, 190, 214, 22, 48, 777, 148),
    (5, 379, 651, 203, 189, -22, 15, 777, 379),
    (6, 578, 631, 120, 229, 0, 8, 777, 578),
    (7, 790, 652, 207, 183, 9, 17, 777, 790),
    (8, 996, 676, 132, 143, -22, 10, 777, 985),
]

# Original single-line lettering. Each pair of digits is an x,y pen position.
PEN = {
    'A': '083068 1555', 'B': '08005061635404 5465675808', 'C': '6150100107185867',
    'D': '08004062664808', 'E': '60000868 0454', 'F': '600008 0454',
    'G': '61101001071858676434', 'H': '0008 6068 0464', 'I': '1050 3038 1858',
    'J': '10606758180706', 'K': '0008 6004 2368', 'L': '000868',
    'M': '0800346068', 'N': '08006860', 'O': '105061675818070110',
    'P': '08005061635404', 'Q': '105061675818070110 4568', 'R': '08005061635404 3468',
    'S': '615010010314546567581807', 'T': '0060 3038', 'U': '000718586760',
    'V': '003860', 'W': '0018345860', 'X': '0068 0860', 'Y': '003460 3438',
    'Z': '00600868', '0': '205061675828171120', '1': '124048 1868',
    '2': '1211205061630868', '3': '005061635434 546567581807',
    '4': '5058 500565', '5': '600003536467581807', '6': '60201117285867655414',
    '7': '006018', '8': '145463615010010314 145465675818070514',
    '9': '18586761501001031464', '-': '1454', '/': '0860', ' ': '',
}


def pen_line(image, a, b, colour, weight):
    x, y = a
    dx, dy = b[0]-x, b[1]-y
    length = dx*dx+dy*dy
    if length == 0:
        return
    edge = weight/2+.5
    for j in range(floor(min(y, b[1])-edge), ceil(max(y, b[1])+edge)+1):
        for i in range(floor(min(x, b[0])-edge), ceil(max(x, b[0])+edge)+1):
            t = min(1, max(0, ((i-x)*dx+(j-y)*dy)/length))
            coverage = min(1, edge-hypot(i-x-t*dx, j-y-t*dy))
            if coverage > 0:
                offset = (j*WIDTH+i)*3
                for k, c in enumerate(colour):
                    v = image[offset+k]
                    image[offset+k] = round(v+(c-v)*coverage)


def lettering(image, text, x, y, h, space, weight, colour):
    scale = h/8
    for char in text:
        for path in PEN[char].split():
            pts = [(x+int(i)*scale, y-h+int(j)*scale) for i, j in zip(path[0::2], path[1::2])]
            for a, b in zip(pts, pts[1:]):
                pen_line(image, a, b, colour, weight)
        x += space


def paper():
    image = bytearray(bytes(PAPER) * (WIDTH*HEIGHT))
    for y in [20, *RULES, HEIGHT-21]:
        x = 20 if y in (20, HEIGHT-21) else 44
        image[(WIDTH*y+x)*3:(WIDTH*(y+1)-x)*3] = bytes(RULE) * (WIDTH-2*x)
    for x in (20, WIDTH-21):
        for y in range(20, HEIGHT-20):
            i = (WIDTH*y+x)*3
            image[i:i+3] = bytes(RULE)
    lettering(image, 'BRUMERE', 52, 67, 22, 26, 2.5, INK)
    pen_line(image, (160, 37), (166, 41), RUST, 2.3)
    lettering(image, TITLE, WIDTH-148-16*len(TITLE), 63, 14, 16, 1.7, INK)
    lettering(image, f'01-{len(LAYOUT):02d}', WIDTH-115, 62, 11, 13, 1.5, RUST)
    return image


def projected(model, w, h, yaw, pitch):
    _, points, normals, colours, triangles = model
    u, v = radians(yaw), radians(pitch)
    def turn(p):
        x, y, z = p
        a = cos(u)*x-sin(u)*z
        b = sin(u)*x+cos(u)*z
        return a, sin(v)*b-cos(v)*y, cos(v)*b+sin(v)*y

    def srgb(q):
        c = q/65535
        n = 12.92*c if c <= .0031308 else 1.055*c**(1/2.4)-.055
        return min(255., max(0., 255*n))

    positions = [turn(p) for p in points]
    xs, ys, _ = zip(*positions)
    scale = min((w-4)/(max(xs)-min(xs)), (h-4)/(max(ys)-min(ys)))
    ox = w/2-scale*(min(xs)+max(xs))/2
    oy = h/2-scale*(min(ys)+max(ys))/2
    vertices = []
    for (x, y, z), n, paint in zip(positions, normals, colours):
        # The sheet uses a constant studio wash. No lamps are stored in a GLB.
        a, b, c = turn(n)
        if c < 0:
            a, b, c = -a, -b, -c
        k = .69+.59*max(0, -.41*a-.65*b+.64*c)
        rgb = [srgb(channel*k) for channel in paint[:3]]
        vertices.append((ox+x*scale, oy+y*scale, z*scale, *rgb))
    for i, j, k in triangles:
        yield vertices[i], vertices[j], vertices[k]


def raster(model, width, height, yaw, pitch):
    # One small supersampled tile at a time, including a per-pixel depth test.
    w, h = width*2, height*2
    zbuf = array('f', [-1.e6]) * (w*h)
    pixels = bytearray(w*h*3)
    for tri in projected(model, w, h, yaw, pitch):
        ys = [p[1] for p in tri]
        for row in range(ceil(min(ys)-.5), ceil(max(ys)-.5)):
            y = row+.5
            cuts = []
            for a, b in zip(tri, tri[1:] + tri[:1]):
                if (a[1] <= y) != (b[1] <= y):
                    t = (y-a[1]) / (b[1]-a[1])
                    cuts.append([p+t*(q-p) for p, q in zip(a, b)])
            if len(cuts) != 2:
                continue
            a, b = sorted(cuts)
            start, end = ceil(a[0]-.5), ceil(b[0]-.5)
            if start >= end:
                continue
            dz, dr, dg, db = [(q-p)/(b[0]-a[0]) for p, q in zip(a[2:], b[2:])]
            for x in range(start, end):
                i = row*w+x
                t = x+.5-a[0]
                z = a[2]+t*dz
                if z > zbuf[i]:
                    zbuf[i] = z
                    pixels[i*3] = round(a[3]+dr*t)
                    pixels[i*3+1] = round(a[4]+dg*t)
                    pixels[i*3+2] = round(a[5]+db*t)
    return pixels, zbuf


def shade(mask, width, height, radius):
    """Small separable box filter. The mask includes a clear paper margin."""
    dst = bytearray(len(mask))
    span = 2*radius+1
    for start, length, step in ((range(0, len(mask), width), width, 1),
                                (range(width), height, width)):
        for a in start:
            total = 0
            for i in range(length):
                if i+radius < length:
                    total += mask[a+(i+radius)*step]
                if i > radius:
                    total -= mask[a+(i-radius-1)*step]
                dst[a+i*step] = total//span
        mask, dst = dst, mask
    return mask


def mount(image, model, x, y, w, h, yaw, pitch, occupied):
    pixels, depth = raster(model, w, h, yaw, pitch)
    mw, mh = w+24, h+24
    mask = bytearray(mw*mh)
    rgb = bytearray(w*h*3)
    cover = bytearray(w*h)
    for row in range(h):
        for col in range(w):
            j = row*w+col
            a = row*4*w+2*col
            n = r = g = b = 0
            for i in (a, a+1, a+2*w, a+2*w+1):
                if depth[i] < -1.e5:
                    continue
                # Ink the near side of a step in depth.
                k = .82 if depth[i-2*w-1] > depth[i]+3.5 else 1.
                n += 1
                r += pixels[i*3]*k
                g += pixels[i*3+1]*k
                b += pixels[i*3+2]*k
            if n:
                rgb[3*j:3*j+3] = bytes((round(r/n), round(g/n), round(b/n)))
                cover[j] = n
                mask[(row+12)*mw+col+12] = n*60
    shadow = shade(mask, mw, mh, 5)
    left, top = x-w//2, y-h//2
    assert 10 < left < WIDTH-w-16 and 10 < top < HEIGHT-h-18
    for j, alpha in enumerate(shadow):
        if alpha:
            offset = WIDTH*(top+j//mw-6)+left+j%mw-9
            assert not occupied[offset], 'overlapping silhouettes'
            i = 3*offset
            for c in (0, 1, 2):
                image[i+c] -= alpha//8
    assert sum(cover) > w*h*.025
    for j, n in enumerate(cover):
        if n:
            at = (top+j//w)*WIDTH+left+j%w
            assert not occupied[at], 'overlapping exhibits'
            occupied[at] = 1
            for c in (0, 1, 2):
                i = 3*at+c
                image[i] = (image[i]*(4-n)+rgb[3*j+c]*n+2)//4


def print_pixels(root, names):
    image = paper()
    occupied = bytearray(WIDTH*HEIGHT)
    assert sorted(line[0] for line in LAYOUT) == list(range(1, len(names)+1))
    for number, x, y, w, h, yaw, pitch, baseline, center in LAYOUT:
        name = names[number-1]
        model, = read_glb((root / 'exports' / (name+'.glb')).read_bytes())
        assert model[0]['name'] == name
        mount(image, model, x, y, w, h, yaw, pitch, occupied)
        text = name.upper().replace('-', ' ')
        left = center - (len(text)*10+29)/2
        lettering(image, f'{number:02d}', left, baseline, 10, 10, 1.5, RUST)
        lettering(image, text, left+29, baseline, 10, 10, 1.38, INK)
    return image


def png(image):
    def chunk(key, data):
        return pack('>I', len(data)) + key + data + pack('>I', zlib.crc32(key+data))
    header = pack('>2I5B', WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    rows = bytearray()
    for i in range(0, len(image), WIDTH*3):
        rows.append(0)
        rows.extend(image[i:i+WIDTH*3])
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'sRGB', b'\0') +
            chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b''))


def shapes(root, names):
    """Each folded blade is one movable vector path. Retain the wood facets."""
    import json
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}">',
             f'<title>Brumère / {TITLE.title()}</title>']
    for number, x, y, w, h, yaw, pitch, _, _ in LAYOUT:
        name = names[number-1]
        model, = read_glb((root / 'exports' / (name+'.glb')).read_bytes())
        rows = json.loads((root / 'source' / (name+'.json')).read_bytes())['pieces']
        lines.append(f'<g id="{name}" transform="translate({x-w//2} {y-h//2})">')
        lines.append(f'<title>{name.replace("-", " ").title()}</title>')
        faces = iter(projected(model, w, h, yaw, pitch))
        layers = []
        for i, (kind, _, *pts) in enumerate(rows, 1):
            if kind == 'blade':
                (a, b, c), (_, _, d) = next(faces), next(faces)
                shapes = [(a, b, d, c)]
            else:
                shapes = [next(faces) for _ in range(2*len(pts)-4)]
            for j, polygon in enumerate(shapes):
                colour = bytes(round(sum(p[ch] for p in polygon)/len(polygon))
                               for ch in range(3, 6)).hex()
                def line(poly):
                    return ' '.join(f'{p[0]:.3f},{p[1]:.3f}' for p in poly)
                outline = line(polygon)
                if kind == 'blade':
                    # When the tip folds back over the base, keep the two fills
                    # winding in the same direction within one compound path.
                    def side(p):
                        return (c[0]-b[0])*(p[1]-b[1])-(c[1]-b[1])*(p[0]-b[0])
                    if side(a)*side(d) > 0:
                        outline = line((a, b, c))+'Z M'+line((d, b, c))
                key = f'{name}-{kind}-{i}' + (f'-{j}' if kind == 'wood' else '')
                stroke = f' stroke="#{colour}" stroke-width=".24" stroke-linejoin="round"' if kind == 'wood' else ''
                tag = f'<path id="{key}" fill="#{colour}"{stroke} d="M{outline}Z"/>'
                layers.append((sum(p[2] for p in polygon)/len(polygon), tag))
        assert next(faces, None) is None
        lines.extend(tag for _, tag in sorted(layers))
        lines.append('</g>')
    return ('\n'.join(lines+['</svg>', ''])).encode('utf-8')


def illustrations(root, names):
    yield 'plates/plate.png', png(print_pixels(root, names))
    yield 'plates/shapes.svg', shapes(root, names)
