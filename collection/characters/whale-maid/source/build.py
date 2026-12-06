"""Bake the painter's plates, rest meshes and shared texture. All coordinates in the export are y-down."""
import argparse, io, json, math, shutil, struct, zipfile, xml.etree.ElementTree as ET
from plates import *
from bind import anchors, project, group_for, influences, PARENTS, SHOE_TOP
from turns import turn_layers, turn_anchors

VIEWS=[('front',0),('fr',45),('pr',90),('br',135),('back',180),('bl',-135),('side',-90),('fl',-45)]
SCALE=.70; PAD=11

def write_json(p,data):p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8',newline='\n')

def xy(x,y,view,angle,k,rest):
    if view in ('front','side','back'): return project(x,y,view,angle,k)
    # Register crown, shoulders, hem and sole separately. Generated keys have longer calves
    # than the source sheet; one global scale would make the character change age on turning.
    low=650 if view!='bl' else 649
    sy=np.interp(y,[0,38,110,395,480,low,710,735,771,784],[89,125,184,466,546,681,704,719,750,761]);return 320+(x-rest['root'][0])*.98,sy

def stack(view,layers):
    if view in ('back','bl','br'):
        keys=['leg.R','leg.L','body','bow','arm.R','arm.L','hair','head','ear.R','ear.L','tail','tuft']
    else:
        close='R' if view in ('pr','fr') else 'L'; far='L' if close=='R' else 'R'
        keys=['hair','tail','leg.'+far,'leg.'+close,'bow','arm.'+far,'body','apron','arm.'+close,'ear.'+far,'face','head','ear.'+close,'tuft']
        if view=='front': keys=['hair','tail','leg.R','leg.L','body','apron','arm.R','arm.L','ear.R','face','head','ear.L','tuft']
    return [k for k in keys if k in layers]

def dilate_edges(im):
    a=np.array(im); inside=a[:,:,3]>30
    if not inside.any(): return im
    idx=ndimage.distance_transform_edt(~inside,return_distances=False,return_indices=True); a[:,:,:3]=np.where(inside[:,:,None],a[:,:,:3],a[:,:,:3][tuple(idx)]);return Image.fromarray(a)

def pack(rects):
    # Maximal free rectangles, shortest leftover side first; stable ties by insertion key.
    for width,height in [(2048,2048),(2048,3072),(2048,4096),(4096,4096)]:
        free=[(0,0,width,height)]; placed={}
        for key,im in sorted(rects.items(),key=lambda item:(-max(item[1].size),-item[1].width*item[1].height,item[0])):
            w,h=im.size; fit=[(min(a-w,b-h),max(a-w,b-h),y,x) for x,y,a,b in free if a>=w and b>=h]
            if not fit: break
            _,_,y,x=min(fit); placed[key]=(x,y); regions=[]
            for l,t,rw,rh in free:
                r,b=l+rw,t+rh
                if l>=x+w or r<=x or t>=y+h or b<=y:regions.append((l,t,rw,rh));continue
                if l<x:regions.append((l,t,x-l,rh))
                if r>x+w:regions.append((x+w,t,r-x-w,rh))
                if t<y:regions.append((l,t,rw,y-t))
                if b>y+h:regions.append((l,y+h,rw,b-y-h))
            free=[a for i,a in enumerate(regions) if not any(i!=j and (a!=o or j<i) and a[0]>=o[0] and a[1]>=o[1] and a[0]+a[2]<=o[0]+o[2] and a[1]+a[3]<=o[1]+o[3] for j,o in enumerate(regions))]
        if len(placed)==len(rects):return (width,height),placed
    raise ValueError('atlas too large')

def layer_image(layers,k):return Image.fromarray(layers[k])

def ora(tag,layers,keys,path):
    image=ET.Element('image',{'version':'0.0.3','w':str(W),'h':str(H),'name':tag}); tree=ET.SubElement(image,'stack');merged=Image.new('RGBA',(W,H))
    with zipfile.ZipFile(path,'w') as z:
        def write(name,data):z.writestr(zipfile.ZipInfo(name,(2000,1,1,0,0,0)),data)
        write('mimetype',b'image/openraster'); items=keys+sorted(k for k in layers if k.startswith('face.'))
        for i,k in enumerate(reversed(items)):
            im=layer_image(layers,k);bbox=im.getchannel('A').getbbox(); part=im.crop(bbox);fname='data/'+str(i)+'.png'; buf=io.BytesIO(); part.save(buf,format='PNG');write(fname,buf.getvalue());ET.SubElement(tree,'layer',{'name':k,'src':fname,'x':str(bbox[0]),'y':str(bbox[1]),'visibility':'visible' if k in keys else 'hidden','composite-op':'svg:src-over'})
        for k in keys:merged.alpha_composite(layer_image(layers,k))
        buf=io.BytesIO();merged.save(buf,format='PNG');write('mergedimage.png',buf.getvalue());write('stack.xml',ET.tostring(image,encoding='utf-8',xml_declaration=True))

def read_painting(path):
    with zipfile.ZipFile(path) as archive:
        drawing = ET.fromstring(archive.read('stack.xml'))
        if (int(drawing.get('w')), int(drawing.get('h'))) != (W, H):
            raise ValueError(f'{path.name}: keep the registered {W} by {H} canvas')
        layers, order = {}, []
        for layer in reversed(list(drawing.find('stack'))):
            name = layer.get('name')
            if layer.tag != 'layer' or not name or name in layers:
                raise ValueError(f'{path.name}: expected uniquely named, flat paint layers')
            with Image.open(io.BytesIO(archive.read(layer.attrib['src']))) as source:
                plate = Image.new('RGBA', (W, H))
                plate.paste(source.convert('RGBA'), (int(layer.get('x', 0)), int(layer.get('y', 0))))
            layers[name] = np.array(plate)
            if not name.startswith('face.') and layer.get('visibility', 'visible') == 'visible':
                order.append(name)
        return layers, order

def clean_lower_hair(layer):
    # The still portraits hide scraps of the original sock and skirt outline
    # behind the legs. Those detached pixels become visible when a shoe swings.
    _, labels, stats, _ = cv2.connectedComponentsWithStats(np.uint8(layer[:, :, 3] > 0))
    scraps = (stats[:, cv2.CC_STAT_TOP] >= 670) & (stats[:, cv2.CC_STAT_AREA] < 140)
    cleaned = layer.copy()
    cleaned[scraps[labels]] = 0
    return cleaned


def build(dest, ora_dir=None, painted=None):
    dest.mkdir(exist_ok=True, parents=True)
    if painted:
        paintings = {tag: read_painting(painted / (tag+'.ora')) for tag, _ in VIEWS}
    else:
        plates = build_plates()
        reference = extract(sheet(), 1001, 535, [(293,79),(58,444),(452,439)])
        for tag, _ in VIEWS:
            if tag not in plates: plates[tag] = turn_layers(tag, reference)
        paintings = {tag: (layers, stack(tag, layers)) for tag, layers in plates.items()}
    rects={}; bounds={}
    if ora_dir:ora_dir.mkdir(exist_ok=True,parents=True)
    for tag,angle in VIEWS:
        layers,keys=paintings[tag]
        if ora_dir:ora(tag,layers,keys,ora_dir/(tag+'.ora'))
        for k in keys:
            im=layer_image(layers,k);bbox=im.getchannel('A').getbbox();bounds[tag,k]=bbox
            states=['face.closed','face.sleepy','face.smile','face.wonder'] if k=='face' else []
            for p in [k]+states:
                part=layer_image(layers,p).crop(bbox);w,h=part.size;part=part.resize((max(round(w*SCALE),1),max(round(h*SCALE),1)),Image.Resampling.LANCZOS);pad=Image.new('RGBA',(part.width+PAD*2,part.height+PAD*2));pad.paste(part,(PAD,PAD));rects[tag,p]=dilate_edges(pad)
    size,at=pack(rects); atlas=Image.new('RGBA',size)
    for key,point in at.items():atlas.paste(rects[key],point)
    atlas.save(dest/'paint.webp',lossless=True,exact=True,method=5)
    data=bytearray();views={}; names=list(PARENTS)
    def align():
        while len(data)%4:data.append(0)
    for tag,angle in VIEWS:
        rest=anchors(tag) if tag in ('front','side','back') else turn_anchors(tag); layers,keys=paintings[tag]; parent=[names.index(PARENTS[k]) if PARENTS[k] else -1 for k in names];pts=[]
        for k in names:pts.append([round(float(i),2) for i in xy(*rest[k],tag,angle,group_for(k),rest)])
        vtx=[];idx=[];parts=[]; face_offsets={}
        for z,k in enumerate(keys):
            x0,y0,x1,y1=bounds[tag,k];u0,v0=at[tag,k];w=rects[tag,k].width-2*PAD;h=rects[tag,k].height-2*PAD
            if k=='face':
                for state in ('closed','sleepy','wonder','smile'):
                    xo,yo=at[tag,'face.'+state];face_offsets[state]=[xo-u0,yo-v0]
            # Extra vertices along the hair and sleeve chains let neighbouring bones share a bend.
            spacing=26 if k in ['hair','tail','body','apron'] or k.startswith(('leg.','arm.')) else 45
            xs = np.linspace(x0, x1, math.ceil((x1-x0)/spacing) + 1)
            ys = np.linspace(y0, y1, math.ceil((y1-y0)/spacing) + 1)
            if k in ('leg.L', 'leg.R'):
                shoe_top = SHOE_TOP[tag][0 if k == 'leg.L' else 1]
                # Put mesh edges on the sock / leather transition so coarse
                # triangles cannot interpolate shin weights across the shoe.
                seams = [y for y in (shoe_top-30, shoe_top-18, shoe_top-6) if y0+2 < y < y1-2]
                ys = sorted([y for y in ys if all(abs(y-s) >= 2 for s in seams)] + seams)
            cols, rows, start = len(xs)-1, len(ys)-1, len(vtx)
            # Preserve the registered atlas layout. Ignore isolated sock flecks when
            # deciding which hair mesh triangles will actually be drawn.
            paint = clean_lower_hair(layers[k]) if k == 'hair' else layers[k]
            mask = paint[:, :, 3]
            for y in ys:
                for x in xs:
                    xpos,ypos=xy(x,y,tag,angle,k,rest);u=u0+PAD+(x-x0)/(x1-x0)*w;v=v0+PAD+(y-y0)/(y1-y0)*h
                    weights=influences(k,x,y,tag,rest);ids=[names.index(n) for n,_ in weights];wt=[round(q*255) for _,q in weights];wt[0]+=255-sum(wt)
                    vtx.append(struct.pack('<hhHH4B4BBB',round(xpos*4),round(ypos*4),round(u*8),round(v*8),*(ids+[0]*(4-len(ids))),*(wt+[0]*(4-len(wt))),z,int(k=='face')))
            for row in range(rows):
                for col in range(cols):
                    a=start+row*(cols+1)+col;b=a+cols+1
                    l=max(0,int(xs[col])-2);r=min(W,int(xs[col+1])+3)
                    t=max(0,int(ys[row])-2);d=min(H,int(ys[row+1])+3)
                    if mask[t:d,l:r].any():idx.extend((a,b,a+1,a+1,b,b+1))
            parts.append({'slot':k,'order':z,'start':start,'count':len(vtx)-start})
        align();vo=len(data);data.extend(b''.join(vtx));align();ioffset=len(data);data.extend(np.asarray(idx,dtype='<u2').tobytes())
        views[tag]={'angle':angle,'rest':pts,'vertices':[vo,len(vtx)],'indices':[ioffset,len(idx)],'slots':parts,'expressionOffsets':face_offsets}
    (dest/'mesh.bin').write_bytes(data)
    desc={'format':'lythomere.painted-rig/1','id':'whale-maid','units':'metres','height':1.47,'pixelsPerMetre':510,'projectionDegrees':33.18,'anchor':[320,750],'texture':'paint.webp','mesh':'mesh.bin','atlasSize':size,'vertexStride':18,'boneNames':names,'parents':parent,'views':views,'motions':'motions.json','attachments':{'hand.left':'hand.L','hand.right':'hand.R','head':'head','pelvis':'pelvis'},'sourceViews':{'front':'front','side':'left','back':'back','fl':'front-left','fr':'front-right','pr':'right','br':'back-right','bl':'back-left'}}
    write_json(dest/'rig.json',desc)
    motions=ROOT/'runtime/motions.json'
    if dest.resolve()!=motions.parent.resolve():shutil.copyfile(motions,dest/motions.name)
    print('Paint atlas',size,'mesh bytes',len(data),'vertices',sum(v['vertices'][1] for v in views.values()),flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--from-ora',type=Path,help='bake edited OpenRaster paintings with the registered layer names and pivots')
    parser.add_argument('--ora',type=Path,help='export full editable paintings as OpenRaster')
    parser.add_argument('--out',type=Path,default=ROOT/'runtime',help='output directory for the runtime asset')
    opt=parser.parse_args(); build(opt.out,opt.ora,opt.from_ora)
