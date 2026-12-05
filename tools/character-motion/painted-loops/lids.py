"""Paint a registered closed eyelid from the surrounding skin and the existing lash pigment."""
import numpy as np
from PIL import Image


def close_lids(image, eyes):
    rgba=np.asarray(image.convert('RGBA')).copy()
    h,w=rgba.shape[:2]
    for x,y,rx,ry in eyes:
        cx,cy=x*w/200,y*h/400; width,height=rx*w/200,ry*h/400
        left=max(0,int(cx-width*1.6)); top=max(0,int(cy-height*1.65)); right=min(w,int(cx+width*1.6)+2); bottom=min(h,int(cy+height*1.8)+2)
        yy,xx=np.mgrid[top:bottom,left:right].astype(np.float32)
        u=(xx-cx)/width; v=(yy-cy)/height
        a=rgba[top:bottom,left:right,:3].astype(np.float32)
        # The lower cheek supplies the skin colour under the lifting lash. Edge samples
        # preserve the original warmth and shading on each side of the face.
        tone=[]
        for fx in [-.48,0,.48]:
            px=int(np.clip(cx+width*fx,1,w-2)); py=int(np.clip(cy+height*1.25,2,h-3))
            patch=rgba[py-2:py+3,px-1:px+2,:3].reshape(-1,3).astype(np.float32)
            luminance=patch@[.3,.55,.15];tone.append(np.median(patch[luminance>=np.quantile(luminance,.4)],axis=0))
        mix=np.clip(.5+u[...,None]*.52,0,1);skin=tone[0]*(1-mix)+tone[2]*mix
        if np.max(tone[1])>155: skin=skin*.66+tone[1]*.34
        edge=np.clip((1.14-(np.abs(u/1.12)**3+np.abs(v/1.13)**3)**(1/3))/.18,0,1)
        upper=a[(np.abs(u)<.76)&(v<-.18)&(v>-.87)]
        if not len(upper):continue
        light=upper@[.3,.55,.15];ink=np.median(upper[light<=np.quantile(light,.16)],axis=0)
        curve=.30-.25*(u+.04)**2-.08*u
        taper=np.clip((1-np.abs(u))/.20,0,1);stroke=np.clip(.5+(height*(.092+.045*taper)-np.abs(v-curve)*height),0,1)*taper
        replacement=skin*(1-stroke[...,None])+ink*stroke[...,None]
        rgba[top:bottom,left:right,:3]=np.rint(np.clip(a*(1-edge[...,None])+replacement*edge[...,None],0,255)).astype('uint8')
    return Image.fromarray(rgba)
