"""Facial paintings in the five visible elevations, registered to the supplied ink.

Each eye has a contour for retouching and two points on the closed lash. Eye
and mouth donors are isolated before projection so a fringe or chin cannot be
copied into a cheek. All coordinates are in the native drawing, before rigging.
"""
import cv2
import numpy as np

# Eye outline, outer-to-inner drawing orientation expressed left-to-right, and donor side.
EYES = {
    'fl': [
        ('142,305 151,298 159,288 163,292 175,292 188,299 194,308 197,323 196,339 190,347 178,348 167,339 158,320 153,325 150,316', (150,312,193,317), 0),
        ('246,320 251,307 264,302 273,301 288,304 297,305 299,302 302,308 316,319 324,328 317,330 306,345 307,336 298,347 290,357 279,361 264,359 256,350 255,334', (252,325,311,331), 1)],
    'fr': [
        ('252,323 263,314 278,304 286,300 288,296 291,299 310,297 322,299 330,303 335,312 328,309 331,322 328,337 320,349 312,354 299,355 290,350 280,332 278,341 268,327', (263,327,327,318), 0),
        ('381,314 384,302 393,294 400,290 406,290 411,286 411,290 417,298 424,304 425,307 419,309 410,326 408,324 404,337 398,345 388,345 384,340', (384,312,416,306), 1)],
    'front': [
        ('155,340 166,332 176,326 179,318 184,321 196,318 213,318 225,322 233,332 238,343 232,339 233,354 231,368 225,379 211,383 194,383 184,375 176,355 172,361 164,350', (164,346,231,345), 0),
        ('294,341 299,330 309,322 321,318 340,318 348,321 353,316 354,323 367,328 378,338 381,341 375,343 366,356 362,361 363,351 353,371 344,381 331,383 316,380 307,372 302,351 303,337', (299,345,370,346), 1)],
    'pr': [('358,303 366,299 379,289 382,283 386,282 394,280 402,279 407,280 411,278 411,286 417,294 413,293 412,305 410,318 404,333 397,336 388,332 384,322 382,313 381,320 375,313 369,306', (367,306,410,296), 1)],
    'side': [('101,329 103,319 107,313 119,312 130,317 137,318 137,316 140,321 151,329 157,335 152,342 143,353 140,356 140,343 133,341 131,359 125,373 118,374 111,363 111,347 109,331', (106,332,150,341), 0)],
}
# Position of the original mouth and its widest comfortable smile in this projection.
MOUTH = {'front':(266.5,397.5,17.5,10), 'fl':(217.8,371.8,14.5,8), 'fr':(359.5,368.6,14,8),
         'pr':(419.5,355.1,8.2,5.3), 'side':(79.6,390.5,7.6,5.1)}

def contour(shape, points):
    out=np.zeros(shape,np.uint8)
    pts=np.array([list(map(int,p.split(','))) for p in points.split()])
    cv2.fillPoly(out,[pts],255,cv2.LINE_AA)
    return out

TEMPLES = {
    'fl':[(271,166,272),(291,157,282),(305,149,293),(315,149,305),(325,152,315),(333,154,311),(345,156,306),(359,159,300),(372,170,291)],
    'fr':[(271,303,402),(291,292,410),(305,280,416),(317,266,413),(324,263,411),(334,268,407),(348,273,406),(365,287,400)],
    'front':[(303,190,331),(317,181,344),(330,168,357),(341,158,373),(352,163,367),(365,169,362),(384,181,349)],
    'pr':[(265,392,410),(281,384,415),(294,374,422),(304,360,423),(320,367,421),(340,376,428)],
    'side':[(290,104,118),(309,100,132),(321,99,144),(335,99,155),(345,85,153),(357,89,151),(378,88,142)],
}

def eye_mask(shape, path):
    return cv2.dilate(contour(shape,path),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))

def face_ink(view, shape):
    return np.maximum.reduce([eye_mask(shape,eye[0]) for eye in EYES[view]])

def drawn_feature(rgb, rect, mode):
    x,y,w,h=rect
    src=rgb[y:y+h,x:x+w].astype(np.float32)
    if mode=='lash':
        # These crops contain the curved lash and peach skin from the happy expression.
        alpha=np.clip((204-src.mean(2))/130,0,1)
    else:
        alpha=np.clip((src[:,:,0]-src[:,:,1]-18)/38,0,1)
    rgba=np.dstack((src,alpha*255)).astype(np.uint8)
    return rgba

def stamp(dst, donor, centre, size, angle=0):
    h,w=donor.shape[:2]
    u=np.array([np.cos(angle),np.sin(angle)])*size[0]; v=np.array([-np.sin(angle),np.cos(angle)])*size[1]
    p=np.array(centre)-.5*(u+v)
    mat=cv2.getAffineTransform(np.float32([[0,0],[w-1,0],[0,h-1]]),np.float32([p,p+u,p+v]))
    patch=cv2.warpAffine(donor,mat,(dst.shape[1],dst.shape[0]),flags=cv2.INTER_CUBIC)
    alpha=patch[:,:,3:]/255.
    return dst*(1-alpha)+patch[:,:,:3]*alpha

def paintings(sheet, base, view):
    h,w=base.shape[:2]; y,x=np.mgrid[:h,:w].astype(np.float32)
    rgb=base[:,:,:3].astype(np.float32)
    defs=EYES[view]; masks=[eye_mask((h,w),a[0]) for a in defs]
    cx,cy,mw,mh=MOUTH[view]
    lips=np.uint8(255*np.clip(2.3-np.hypot((x-cx)/4.4,(y-cy)/3.0)*1.85,0,1))
    used=np.maximum(np.maximum.reduce(masks),lips)
    # Interpolate only skin of this particular cheek. Ink, hair and the opposite
    # side of the jaw cannot leak into the exposed skin underneath a closed eye.
    trust=((rgb[:,:,0]>207)&(rgb[:,:,1]>166)&(rgb[:,:,2]>151)&(rgb[:,:,0]>rgb[:,:,2]+3)&(base[:,:,3]>248)&(used==0)).astype(np.float32)
    blur=lambda a:cv2.GaussianBlur(a,(0,0),17)
    denom=blur(trust)[:,:,None]; under=np.where(denom>.002,blur(rgb*trust[:,:,None])/np.maximum(.002,denom),[250,235,229])
    # At the temples, lashes cross the hairline. Restore hair on the outside of
    # that line and skin on the inside, including the fine pen stroke between.
    from scipy import ndimage
    row,left,right=np.transpose(TEMPLES[view]); left=np.interp(y[:,0],row,left)[:,None];right=np.interp(y[:,0],row,right)[:,None]
    outside=(x<left)|(x>right); hair=(rgb[:,:,2]>rgb[:,:,0]+22)&(rgb[:,:,2]>rgb[:,:,1]+12)&(rgb[:,:,0]>55)&(used==0)&outside
    ny,nx=ndimage.distance_transform_edt(~hair,return_distances=False,return_indices=True)
    edge=np.minimum(x-left,right-x); skin=np.clip(.50+edge*.66,0,1)[:,:,None]
    hair_rgb=rgb[ny,nx]*(1-.28*np.exp(-np.square((edge+.55)/1.25)))[:,:,None]
    cheek=under
    under=skin*under+(1-skin)*hair_rgb
    lashes=[drawn_feature(sheet,(776,1046,37,15),'lash'),drawn_feature(sheet,(849,1046,36,15),'lash')]
    smiles=drawn_feature(sheet,(818,1068,26,18),'mouth'); wonder=drawn_feature(sheet,(822,1319,19,16),'mouth')
    result={}
    for name in ('closed','sleepy','wonder','smile'):
        dest=rgb.copy()
        if name in ('closed','sleepy'):
            for mask,(_,line,i) in zip(masks,defs):
                a=cv2.GaussianBlur(mask,(5,5),1.05)[:,:,None]/255.
                dest=dest*(1-a)+under*a
                x1,y1,x2,y2=line
                if name=='closed':
                    dest=stamp(dest,lashes[i],((x1+x2)/2,(y1+y2)/2+3),(np.hypot(x2-x1,y2-y1)*.86,11 if view in ('pr','side') else 15),np.arctan2(y2-y1,x2-x1))
                else:
                    # Lower the upper lid using this view's own painted lashes and iris.
                    by=float(np.nonzero(mask>128)[0].max()); frac=.50
                    mat=np.float32([[1,0,0],[0,frac,by*(1-frac)]])
                    restored=cv2.warpAffine(base,mat,(w,h),flags=cv2.INTER_CUBIC)
                    lid=cv2.warpAffine(contour((h,w),defs[i if len(defs)>1 else 0][0]),mat,(w,h),flags=cv2.INTER_LINEAR)[:,:,None]/255.
                    lid*=skin
                    dest=dest*(1-lid)+restored[:,:,:3]*lid
        if name in ('smile','wonder'):
            a=lips[:,:,None]/255.;dest=dest*(1-a)+cheek*a
            dest=stamp(dest,smiles if name=='smile' else wonder,(cx,cy),(mw,mh) if name=='smile' else (mw*.73,mh*1.05))
        layer=base.copy();layer[:,:,:3]=np.uint8(np.clip(dest+.5,0,255));result['face.'+name]=layer
    return result
