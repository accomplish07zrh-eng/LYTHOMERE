"""Verify the distributable character, the expression paintings and optional round-trip."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / 'runtime'
VERTEX = np.dtype([('xy', '<i2', 2), ('uv', '<u2', 2), ('j', 'B', 4), ('w', 'B', 4), ('order', 'B'), ('face', 'B')])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def inspect_painting(key, name, face):
    with zipfile.ZipFile(ROOT / name) as archive:
        stack = ET.fromstring(archive.read('stack.xml'))
        layers = {n.attrib['name']:n for n in stack.find('stack')}
        def bitmap(layer):
            elem = layers[layer]; rgba = Image.new('RGBA', (int(stack.get('w')), int(stack.get('h'))))
            rgba.paste(Image.open(io.BytesIO(archive.read(elem.attrib['src']))), (int(elem.get('x')), int(elem.get('y'))))
            return np.array(rgba, dtype=np.int16)
        require(layers and 'body' in layers and 'tail' in layers, key+' source layers')
        if face:
            from expressions import MOUTH
            neutral, smile = bitmap('face'), bitmap('face.smile')
            delta = np.max(np.abs(smile[:,:,:3]-neutral[:,:,:3]), axis=2)
            y,x = np.nonzero((neutral[:,:,3]>140) & (delta>8)); cx,cy,w,h = MOUTH[key]
            require(len(x)>6, key+' smile is empty')
            require(max(abs(x-cx))<w/2+4 and max(abs(y-cy))<h/2+4, key+' smile picked up another facial feature')
            require(np.array_equal(smile[:,:,3],neutral[:,:,3]),key+' ink changes the silhouette')
        return len(layers)


def inspect_asset():
    meta,rig = read(ROOT/'asset.json'), read(RUNTIME/'rig.json')
    motion = read(RUNTIME/rig['motions']); data = (RUNTIME/rig['mesh']).read_bytes()
    rgba = np.array(Image.open(RUNTIME/rig['texture']).convert('RGBA')); height,width = rgba.shape[:2]
    require([width,height]==rig['atlasSize'] and rgba[:,:,3].min()==0 and rgba[:,:,3].max()==255,'atlas dimensions or alpha')
    require(rig['vertexStride']==VERTEX.itemsize and rig['height']>0 and rig['pixelsPerMetre']>0,'mesh scale')
    names,parents = rig['boneNames'],rig['parents']
    require(len(set(names))==len(names)==len(parents) and parents.count(-1)==1,'bone names or root count')
    require(all(-1<=p<i for i,p in enumerate(parents)), 'joints must precede their children')
    require(set(rig['attachments'].values())<=set(names),'unknown attachment')
    require(set(rig['views'])==set(meta['editablePaintings'])==set(rig['sourceViews']),'editable directions')
    require(set(v['angle']%360 for v in rig['views'].values())==set(range(0,360,45)),'eight compass directions')
    require(meta.get('provenance',{}).get('source') and meta.get('rights',{}).get('note'),'source and publication record')
    used_rects, counts = [], {}
    for key,view in rig['views'].items():
        rest=np.array(view['rest']);require(rest.shape==(len(names),2) and np.isfinite(rest).all(),key+' pivots')
        foot=rest[parents.index(-1)];require(np.linalg.norm(foot-rig['anchor'])<=4,key+' unregistered sole anchor')
        vo,n=view['vertices'];ioff,m=view['indices']
        require(vo>=0 and vo%4==0 and ioff%2==0 and n>0 and 0<m and m%3==0 and vo+n*VERTEX.itemsize<=ioff and ioff+2*m<=len(data),key+' buffer span')
        verts=np.frombuffer(data,VERTEX,n,vo); triangles=np.frombuffer(data,'<u2',m,ioff).reshape(-1,3)
        require(triangles.max()<n and verts['j'].max()<len(names) and np.all(verts['w'].sum(1)==255),key+' mesh references / weights')
        require(np.all(np.ptp(verts['order'][triangles],axis=1)==0), key+' triangles cross painted layers')
        slots=view['slots'];cursor=0
        for i,slot in enumerate(slots):
            count=slot['count']; require(slot['order']==i and slot['start']==cursor and count>0,key+' slot layout')
            span=verts[cursor:cursor+count];cursor+=count
            isface=slot['slot']=='face'
            require(np.all(span['order']==i) and np.all(span['face']==int(isface)),key+' draw order / face flag')
            uv=span['uv'].astype(float)/8
            for offset in [[0,0],*(view['expressionOffsets'].values() if isface else [])]:
                low=np.floor(uv.min(0)+offset).astype(int); high=np.ceil(uv.max(0)+offset).astype(int)
                l,t=low;r,b=high;name=key+'/'+slot['slot']
                require(7<=l<r<=width-7 and 7<=t<b<=height-7,name+' atlas bounds')
                require(rgba[t:b,l:r,3].max()>200 and np.all(rgba[t-7:t,l:r,3]==0) and np.all(rgba[t:b,l-7:l,3]==0),name+' missing paint or bleed guard')
                require(all(r<=x or l>=xx or b<=y or t>=yy for x,y,xx,yy in used_rects),name+' overlaps another atlas rectangle')
                used_rects.append((l,t,r,b))
        require(cursor==n,key+' unassigned vertices')
        counts[key] = inspect_painting(key,meta['editablePaintings'][key],bool(view['expressionOffsets']))
    declared=set(names)
    for spec in motion['secondary']: require(spec['bone'] in declared and spec['hz']>0 and spec['limit']>0,'spring binding')
    for leg in motion['legs']: require(all(leg[k] in declared for k in ('hip','knee','ankle')),'IK binding')
    for key,clip in motion['clips'].items():
        if clip.get('loop'): continue
        require(clip['duration']>0 and clip['tracks'],key+' duration / tracks')
        for prop,keys in clip['tracks'].items():
            bone=prop[:-2] if prop.endswith(('.x','.y')) else prop
            ts,values=np.array(keys).T
            require(bone in declared and ts[0]==0 and ts[-1]==1 and (np.diff(ts)>0).all() and np.isfinite(values).all(),key+'/'+prop)
            require(values[0]==values[-1]==0,key+'/'+prop+' return to rest')
    for frame_list in motion.get('frames',{}).values():
        ts=[r[0] for r in frame_list];require(ts[0]==0 and all(b>a for a,b in zip(ts,ts[1:])),'expression frame durations')
        require(all(0<=w<=1 and (not tag or all(tag in v['expressionOffsets'] for v in rig['views'].values() if v['expressionOffsets'])) for _,tag,w in frame_list),'unknown expression')
    # Transparent texels beside the ink carry its colour after filtering.
    a=rgba[:,:,3];rim=(a==0)&ndimage.binary_dilation(a>100,iterations=2);nearest=ndimage.distance_transform_edt(a<=30,return_distances=False,return_indices=True)
    error=np.abs(rgba[rim,:3].astype(float)-rgba[tuple(nearest[:,rim])][:,:3]);require(np.percentile(error,95)<=2,'coloured fringe in transparent texels')
    return {'directions':list(counts),'editableLayers':counts,'atlas':[width,height],'bleedSamples':int(rim.sum()),'bleedP95':float(np.percentile(error,95))}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--rebake',action='store_true');parser.add_argument('--report',type=Path)
    opt=parser.parse_args();summary=inspect_asset()
    output=subprocess.check_output(['node',str(ROOT/'source/pose-check.mjs')],text=True)
    summary['movement']=json.loads(output)
    if opt.rebake:
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)
            subprocess.run([sys.executable,str(ROOT/'source/build.py'),'--from-ora',str(ROOT/'source/editable'),'--out',str(out)],check=True)
            hashes={}
            for file in sorted(RUNTIME.iterdir()):
                require(file.read_bytes()==(out/file.name).read_bytes(),'editable round-trip changed '+file.name)
                hashes[file.name]=hashlib.sha256(file.read_bytes()).hexdigest()
            summary['roundTripSHA256']=hashes
    if opt.report:opt.report.write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    print(json.dumps(summary))

if __name__=='__main__':main()
