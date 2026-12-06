"""Paint the packed mesh with the actual game's joint trajectories for visual proof."""
from pathlib import Path
import argparse, json, subprocess
import cv2, numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]; runtime=root/'runtime'
rig=json.loads((runtime/'rig.json').read_text())


def __getattr__(name):
    # Team stills can supply every pixel. Open the catalogue paint only when
    # the default sampler or an audit explicitly asks for it.
    if name != 'atlas':
        raise AttributeError(name)
    with Image.open(runtime / rig['texture']) as image:
        result = np.asarray(image.convert('RGBA'))
    globals()['atlas'] = result
    return result
raw=(runtime/rig['mesh']).read_bytes(); dtype=np.dtype([('xy','<i2',(2,)),('uv','<u2',(2,)),('j','u1',(4,)),('w','u1',(4,)),('order','u1'),('face','u1')]); cache={}
def load(view):
    if view in cache:return cache[view]
    v=rig['views'][view]; off,n=v['vertices'];ver=np.frombuffer(raw,dtype,n,off);off,n=v['indices'];tri=np.frombuffer(raw,'<u2',n,off).reshape(-1,3)
    pts=ver['xy'].astype(np.float32)/4; uv=ver['uv'].astype(np.float32)/8; result=(v,ver,tri,pts,uv,np.asarray(v['rest'],np.float32));cache[view]=result;return result

def motion(view,action,number,fps):
    p=subprocess.run(['node',str(root/'source/sample-motion.mjs'),view,action,str(number),str(fps)],capture_output=True,text=True,check=True);return json.loads(p.stdout)

# Source coordinates are shared by the proof, the sheet and the contact audit.
CANVAS = (706, 814)
ORIGIN = np.array([40, -60], np.float32)


def deform_vertices(vertices, points, rest, pose):
    """Apply the same four bone weights as the catalogue's projected renderer."""
    anchors = np.column_stack([pose['x'], pose['y']])
    rot = np.array(pose['r'])
    c, s = np.cos(rot), np.sin(rot)
    joints, weights = vertices['j'], vertices['w'].astype(np.float32) / 255
    transformed = np.zeros_like(points)
    for i in range(4):
        bone = joints[:, i]
        dx, dy = (points - rest[bone]).T
        rotated = np.column_stack([c[bone]*dx - s[bone]*dy, s[bone]*dx + c[bone]*dy])
        transformed += weights[:, i, None] * (anchors[bone] + rotated)
    return anchors, transformed


def paint(view, pose=None, scale=.66, wire=False, *, crop=None, on_layer=None):
    v, ver, tri, points, uv, rest = load(view)
    layers = ver['order'][tri[:, 0]]
    paint_source = globals().get('atlas')
    if paint_source is None:
        paint_source = __getattr__('atlas')
    size = np.ceil(np.array(CANVAS) * scale).astype(int)
    left, top, right, bottom = (0, 0, *size) if crop is None else crop
    low, high = np.array([left, top]), np.array([right, bottom])
    frame = np.zeros((bottom - top, right - left, 4), np.uint8)
    anchors = rest
    if pose:
        anchors, points = deform_vertices(ver, points, rest, pose)
    points = (points + ORIGIN) * scale

    for order in np.unique(layers):
        faces = tri[layers == order]
        verts = np.unique(faces)
        area = points[verts]
        l, t = np.floor(area.min(0) - 1).astype(int).clip(low, high)
        r, b = np.ceil(area.max(0) + 1).astype(int).clip(low, high)
        if r <= l or b <= t:
            continue
        maps = np.full((b-t, r-l, 2), -10, np.float32)
        for ids in faces:
            q = points[ids]
            a0, a1 = np.floor(q.min(0) - .2).astype(int).clip([l, t], [r, b])
            b0, b1 = np.ceil(q.max(0) + .2).astype(int).clip([l, t], [r, b])
            if a0 >= b0 or a1 >= b1:
                continue
            m = cv2.getAffineTransform(q, uv[ids])
            yy, xx = np.mgrid[a1:b1, a0:b0].astype(np.float32)
            xx += .5
            yy += .5
            edge = np.roll(q, -1, axis=0) - q
            cross = (xx[:, :, None] - q[:, 0]) * edge[:, 1] - (yy[:, :, None] - q[:, 1]) * edge[:, 0]
            inside = (cross.min(2) >= -.12) | (cross.max(2) <= .12)
            dest = maps[a1-t:b1-t, a0-l:b0-l]
            for channel in range(2):
                dest[:, :, channel][inside] = (xx*m[channel, 0] + yy*m[channel, 1] + m[channel, 2] - .5)[inside]
        patch = cv2.remap(paint_source, maps, None, cv2.INTER_LINEAR)
        if pose and ver['face'][verts[0]]:
            base = patch.astype(np.float32)
            ink = base.copy()
            for expression, mix in [(pose['expression'], pose['mix']), (pose.get('expression2'), pose.get('mix2', 0))]:
                offset = v['expressionOffsets'].get(expression)
                if offset and mix > 0:
                    lookup = maps + np.array(offset, np.float32)
                    ink += (cv2.remap(paint_source, lookup, None, cv2.INTER_LINEAR) - base) * mix
            patch = ink.clip(0, 255).astype(np.uint8)
        patch[maps[:, :, 0] < 0] = 0  # Uncovered pixels never sample expression tiles.
        if on_layer:
            on_layer(v['slots'][order]['slot'], l, t, patch, maps)
        dest = frame[t-top:b-top, l-left:r-left]
        dest[:] = np.asarray(Image.alpha_composite(Image.fromarray(dest), Image.fromarray(patch)))
    im = Image.fromarray(frame)
    if wire:
        overlay = Image.new('RGBA', im.size)
        draw = ImageDraw.Draw(overlay)
        joints = [tuple(p) for p in ((anchors + ORIGIN) * scale - low)]
        for i, parent in enumerate(rig['parents']):
            if parent >= 0:
                draw.line([joints[parent], joints[i]], fill=(248, 190, 74, 220), width=2)
        for x, y in joints:
            draw.ellipse((x-2, y-2, x+2, y+2), fill=(71, 233, 210, 255))
        return Image.alpha_composite(im, overlay)
    return im


def mounted(im):
    bg=Image.new('RGBA',im.size,'#d9e2e4'); bg.alpha_composite(im);return bg.convert('RGB')

def previews(directory,animated):
    directory.mkdir(exist_ok=True,parents=True);keys=['front','fr','pr','br','back','bl','side','fl'];cards=[]
    for key in keys:
        a=mounted(paint(key,scale=.46));a=a.crop((20,14,a.width-9,a.height-28));cards.append(a)
    contact=Image.new('RGB',(cards[0].width*4,cards[0].height*2),'#d9e2e4')
    for i,a in enumerate(cards):contact.paste(a,(i%4*a.width,i//4*a.height))
    contact.save(directory/'turnaround.jpg',quality=95)
    poses=motion('fl','wave',37,24);p=poses[32];a=mounted(paint('fl',p));b=mounted(paint('fl',p,wire=True));spread=Image.new('RGB',(a.width*2,a.height));spread.paste(a);spread.paste(b,(a.width,0));spread.save(directory/'binding.jpg',quality=94)
    if animated:
        greeting=[mounted(paint('fl',pose,scale=.63)) for pose in motion('fl','wave',63,24)]
        greeting[0].save(directory/'greeting.webp',save_all=True,append_images=greeting[1:],duration=[42,41,42]*21,loop=0,quality=92,method=4)
        sequence=[]
        for key,act,n in [('front','idle',40),('fl','wave',36),('side','walk',25),('pr','run',21),('br','look',26),('fr','curtsey',28)]:
            for pose in motion(key,act,n,14):sequence.append(mounted(paint(key,pose,scale=.51)))
        sequence[0].save(directory/'motion.webp',save_all=True,append_images=sequence[1:],duration=71,loop=0,quality=88,method=4)
if __name__=='__main__':
    args=argparse.ArgumentParser();args.add_argument('output',type=Path);args.add_argument('--animated',action='store_true');opt=args.parse_args();previews(opt.output,opt.animated)
