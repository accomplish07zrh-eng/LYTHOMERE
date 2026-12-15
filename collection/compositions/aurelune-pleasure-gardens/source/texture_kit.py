"""Original seamless procedural PBR surface maps, deterministic NumPy/Pillow source.
No third-party images. Base maps are sRGB; normals/roughness are linear.
"""
from pathlib import Path
import numpy as np, json, zipfile
from PIL import Image
R=Path(__file__).resolve().parent;T=R/'textures';T.mkdir(exist_ok=True)
N=384
X,Y=np.meshgrid(np.arange(N,dtype=np.float32)/N,np.arange(N,dtype=np.float32)/N)
PALETTE={'grass':'#789485','grass_dark':'#56796C','pave':'#ADA99D','stone':'#AAA69A','limestone':'#D4C7AE','ivory':'#D8CDB6','cream':'#F1DFC3','sandstone':'#BDA27C','wood':'#8B614A','lightwood':'#C39A70','darkwood':'#4A3833','roof':'#557481','terra':'#A75D54','copper':'#B18257','brass':'#C6A46B','jade':'#416E67','water':'#528D99','water_deep':'#397681'}
TILE={'grass':12.,'grass_dark':9.,'pave':6.,'stone':3.0,'limestone':3.,'ivory':2.2,'cream':2.2,'sandstone':3.,'wood':2.,'lightwood':2.,'darkwood':2.,'roof':2.4,'terra':2.2,'copper':1.6,'brass':1.5,'jade':2.1,'water':10.,'water_deep':10.}
def periodic(seed,k):
 r=np.random.default_rng(seed).normal(size=(N,N));f=np.fft.fft2(r);u=np.fft.fftfreq(N)*N;xx,yy=np.meshgrid(u,u)
 low=np.exp(-(xx*xx+yy*yy)/(2*k*k));n=np.fft.ifft2(f*low).real
 return (n-n.mean())/(n.std()+.000001)
def base_color(hex):return np.array([int(hex[i:i+2],16)/255 for i in (1,3,5)],np.float32)
def normal(height,strength,scale=1.0):
 dx=(np.roll(height,-1,1)-np.roll(height,1,1))*strength
 dy=(np.roll(height,-1,0)-np.roll(height,1,0))*strength
 v=np.stack([-dx,dy,np.ones_like(dx)],axis=-1);v/=np.linalg.norm(v,axis=-1,keepdims=True);return (v*.5+.5)
def write(name,arr):
 arr=np.clip(arr,0,1);Image.fromarray(np.round(arr*255).astype('uint8')).save(T/name,optimize=True)
def make(key,seed):
 a=periodic(seed,5);b=periodic(seed+1,18);c=periodic(seed+2,65);d=periodic(seed+3,130)
 h=.04*b+.018*c
 rough=np.ones_like(X)*.60
 if key in ('grass','grass_dark'):
  variation=.055*a+.033*b+.017*c
  h=.07*b+.026*c+.012*d;rough=.79+.025*b
 elif key=='pave':
  rows=np.floor(Y*5).astype(int);cols=np.floor(X*5+(rows%2)*.5).astype(int)
  xu=(X*5+(rows%2)*.5)%1;yu=(Y*5)%1
  edge=np.minimum(np.minimum(xu,1-xu),np.minimum(yu,1-yu))
  mortar=np.clip((.035-edge)/.028,0,1)
  rng=np.random.default_rng(seed);tab=rng.uniform(-.04,.04,(5,6));shade=tab[rows%5,cols%6]
  variation=.025*a+.012*b+.012*c+shade-.14*mortar
  h=.018*b+.009*c-.16*mortar;rough=.70+.035*b+.08*mortar
 elif key in ('stone','sandstone','limestone'):
  # Fine stone grain/porosity without tiling joints on mouldings.
  variation=.027*a+.018*b+.014*c+.008*d
  h=.022*a+.024*b+.025*c+.013*d;rough=.63+.044*b
 elif key in ('ivory','cream'):
  variation=.012*a+.012*b+.011*c+.004*d
  h=.011*b+.016*c;rough=.61+.025*b
 elif key in ('wood','lightwood','darkwood'):
  grain=np.sin(2*np.pi*(Y*28+.075*b+.3*a+.16*np.sin(2*np.pi*X*2)))+.42*np.sin(2*np.pi*(Y*61+.1*a+.07*c))
  planks=np.abs(np.sin(np.pi*Y*5));seam=np.clip((.033-planks)/.033,0,1)
  variation=.045*a+.024*b+.032*grain-.08*seam
  h=.045*grain+.015*c-.04*seam;rough=.48+.033*grain+.02*b
 elif key in ('roof','terra'):
  rows=np.floor(Y*8).astype(int);xu=(X*6+(rows%2)*.5)%1;yu=(Y*8)%1
  seam=np.maximum(np.clip((.024-np.minimum(xu,1-xu))/.024,0,1),np.clip((.052-yu)/.052,0,1))
  variation=.035*a+.022*b+.01*c-.12*seam
  h=.023*b+.018*c-.085*seam+.025*yu;rough=.55+.05*b+.03*seam
 elif key in ('copper','brass','jade'):
  brushed=np.sin(2*np.pi*(Y*90+.1*b))
  variation=.023*a+.011*b+.008*c+.006*brushed
  h=.012*c+.009*brushed;rough=(.32 if key in ('brass','copper') else .50)+.035*b
 elif 'water' in key:
  waves=.55*np.sin(2*np.pi*(X*3+Y*5+.1*a))+.30*np.sin(2*np.pi*(X*12-Y*4+.05*b))+.15*np.sin(2*np.pi*(X*7+Y*13))
  variation=.035*a+.013*waves;h=.12*waves+.015*b;rough=.20+.025*waves
 else:variation=.02*a+.015*b+.012*c
 bc=base_color(PALETTE[key]);rgb=np.clip(bc[None,None,:]*(1+variation[:,:,None])+.005*variation[:,:,None],0,1)
 write(key+'-base.png',rgb);write(key+'-normal.png',normal(h,1.5 if 'water' not in key else 2.3));write(key+'-rough.png',np.clip(rough,.09,.9))
for j,key in enumerate(PALETTE):make(key,3071+j*23)
(T/'texture-index.json').write_text(json.dumps({k:{'repeat_m':v,'base':k+'-base.png','normal':k+'-normal.png','roughness':k+'-rough.png'} for k,v in TILE.items()},indent=2))
RT=R/'textures_runtime';RT.mkdir(exist_ok=True)
for p in sorted(T.glob('*.png')):
 # Portable GLBs use 160px maps. Full-resolution .blend retains all surface detail.
 im=Image.open(p).resize((160,160),Image.Resampling.LANCZOS)
 im.save(RT/p.name,optimize=True)
with zipfile.ZipFile(R/'textures.zip','w',zipfile.ZIP_DEFLATED,compresslevel=8) as z:
 for folder in (T,RT):
  for p in sorted(folder.iterdir()):z.write(p,folder.name+'/'+p.name)
print('Created',len(PALETTE),'seamless material sets.')
