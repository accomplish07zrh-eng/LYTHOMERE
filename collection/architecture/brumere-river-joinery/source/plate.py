"""An orthographic, paper-coloured print made from the exported GLBs alone."""
from array import array
from math import ceil, cos, floor, hypot, radians, sin
from struct import pack
import zlib

from readback import read_glb

WIDTH, HEIGHT = 1400, 1260
INK = (52, 73, 69)
RUST = (147, 80, 56)
RULE = (187, 166, 127)
# Part, centre, available space, view angles, label baseline and label centre.
# The little fan sits entirely in the empty area of the much wider arch.
LAYOUT = [
    (7, 477, 277, 800, 286, -7, 9, 448, 163),
    (10, 477, 350, 506, 131, -8, 12, 448, 477),
    (8, 1135, 275, 290, 276, 27, 16, 448, 1135),
    (1, 157, 594, 174, 210, -23, 14, 736, 157),
    (2, 386, 594, 201, 210, 18, 13, 736, 386),
    (9, 694, 594, 314, 212, -17, 10, 736, 694),
    (3, 989, 594, 181, 177, 25, 17, 736, 989),
    (6, 1231, 594, 203, 208, -28, 11, 736, 1231),
    (11, 287, 863, 424, 144, 14, 11, 973, 287),
    (12, 695, 863, 284, 155, -25, 19, 973, 695),
    (4, 994, 863, 184, 150, -64, 21, 973, 994),
    (5, 1231, 863, 170, 165, 17, 13, 973, 1231),
    (13, 243, 1098, 218, 159, -27, 23, 1209, 243),
    (14, 629, 1098, 316, 164, 18, 13, 1209, 629),
    (15, 994, 1098, 140, 160, -26, 18, 1209, 994),
    (16, 1231, 1098, 157, 161, 32, 44, 1209, 1231),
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
    image = bytearray(bytes((245, 239, 223)) * (WIDTH*HEIGHT))
    for y in (23, 100, 469, 758, 995, 1236):
        x = 24 if y in (23, 1236) else 53
        image[(WIDTH*y+x)*3:(WIDTH*(y+1)-x)*3] = bytes(RULE) * (WIDTH-2*x)
    for x in (24, WIDTH-25):
        for y in range(23, 1237):
            i = (WIDTH*y+x)*3
            image[i:i+3] = bytes(RULE)
    lettering(image, 'BRUMERE', 68, 75, 25, 30, 2.65, INK)
    pen_line(image, (193, 41), (199, 45), RUST, 2.4)
    lettering(image, 'RIVER JOINERY', 985, 70, 16, 18, 1.75, INK)
    lettering(image, '01-16', 1252, 70, 13, 16, 1.65, RUST)
    for s in (-1, 1):
        pen_line(image, (700+27*s, 62), (700+110*s, 62), RULE, 1.15)
        for d in (-1, 1):
            pen_line(image, (700+17*s, 62), (700+4*s, 62+4*d), RUST, 1.35)
            pen_line(image, (700, 62+17*d), (700+4*s, 62+4*d), RUST, 1.35)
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
        k = .46+.81*max(0, -.41*a-.65*b+.64*c)
        rgb = [srgb(channel*k) for channel in paint[:3]]
        vertices.append((ox+x*scale, oy+y*scale, z*scale, *rgb))
    for i, j, k in triangles:
        if turn(normals[i])[2] > 1.e-7:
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
                # A slight occlusion line at steps such as the sill and sash.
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
    assert sum(cover) > w*h*.05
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
        left = center - (len(text)*12+37)/2
        lettering(image, f'{number:02d}', left, baseline, 10.5, 12, 1.58, RUST)
        lettering(image, text, left+37, baseline, 10.5, 12, 1.46, INK)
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
