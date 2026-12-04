"""Paint separations in the coordinates of the supplied 1536 px model sheet.

The paths are mattes on the original brushwork. Hidden cloth, nape, heel and
shoulder pixels are restored before these paintings are posed or reprojected.
"""
import cv2
import numpy as np
from PIL import Image
from pathlib import Path
from scipy import ndimage
from expressions import face_ink, paintings

ROOT = Path(__file__).resolve().parents[1]
W, H = 554, 784
Y, X = np.mgrid[:H, :W].astype(np.float32)

def matte(points):
    p=np.array([list(map(float,p.split(','))) for p in points.split()])
    result=np.zeros((H,W),np.uint8)
    cv2.fillPoly(result,[np.rint(p*16).astype(np.int32)],255,cv2.LINE_AA,shift=4)
    return result

def cut(image, mask):
    out=image.copy(); out[:,:,3]=cv2.multiply(image[:,:,3],mask,scale=1/255)
    return out

def complement(m): return 255-m

def union(*m): return np.maximum.reduce(m)

def blank(): return np.zeros((H,W,4),np.uint8)

def over(a,b):
    return np.array(Image.alpha_composite(Image.fromarray(a),Image.fromarray(b)))

def field(rgb,alpha):
    rgba=blank(); rgba[:,:,:3]=np.clip(rgb,0,255).astype(np.uint8); rgba[:,:,3]=alpha
    return rgba

def pigment(source, points, colour, light=0):
    # Reconstruct the dark cloth underneath aprons and sleeves at its original scale.
    grain=(np.sin(X*.060+Y*.017)*1.5+np.sin(X*.031-Y*.008)*3.0+light)[:,:,None]
    return field(np.asarray(colour)+grain,matte(points))

def sheet():
    return np.asarray(Image.open(ROOT/'source/design.webp').convert('RGB'))

def backing(plate, area, reference, xoff=0):
    """Continue the nape and locks behind a shoulder with the back-view painting."""
    xx=np.clip(X+xoff,0,W-1).astype(np.float32)
    yy=np.clip(Y,143,610).astype(np.float32)
    sample=cv2.remap(reference[:,:,:3],xx,yy,cv2.INTER_LINEAR)
    # At the central parting the sheet shows the back bow. Continue actual strands instead.
    bx=np.clip(99+(X%110)*.42,0,W-1).astype(np.float32)
    fill=cv2.remap(reference[:,:,:3],bx,np.clip(Y,142,590),cv2.INTER_LINEAR)
    use=(sample[:,:,2].astype(float)-sample[:,:,0]<13)|(sample.max(2)<51)
    sample[use]=fill[use]
    return over(field(sample,area),plate)

def extract(rgb, start, width, holes):
    frame=blank(); frame[:,:width,:3]=rgb[:H,start:start+width]
    frame[:,width:,:3]=253; frame[:22,:,:3]=253
    colour=frame[:,:,:3].astype(float)
    bg=np.median(colour[25:31,0:12],axis=(0,1)); d=np.linalg.norm(colour-bg,axis=2)
    border=np.uint8(d>26)*255
    contours,_=cv2.findContours(cv2.morphologyEx(border,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    alpha=np.zeros((H,W),np.uint8); cv2.drawContours(alpha,[max(contours,key=cv2.contourArea)],-1,255,cv2.FILLED)
    free=(d<27).astype(np.uint8); _,labels=cv2.connectedComponents(free)
    for x,y in holes:
        label=labels[y,x]
        if label: alpha[labels==label]=0
    # Recover the ink edge from its white matte, leaving enclosed white lace opaque.
    inside=cv2.erode(alpha,np.ones((3,3),np.uint8))>0
    outside=cv2.dilate(alpha,np.ones((3,3),np.uint8))>0
    near=ndimage.distance_transform_edt(~inside,return_distances=False,return_indices=True)
    base=colour[near[0],near[1]]; delta=bg-base
    cov=np.clip(np.sum((bg-colour)*delta,axis=2)/(np.sum(delta*delta,axis=2)+.01),0,1)
    cov=np.where(inside,1,np.where(outside,cov,0)); a=cov[:,:,None]
    frame[:,:,:3]=np.clip((colour-bg*(1-a))/np.maximum(.025,a),0,255)
    frame[:,:,3]=np.uint8(cov*255+.5)
    return frame

# The cuts follow hair locks and garment seams. The adjacent paintings overlap under them.
FRONT={
 'tuft':'158,24 298,24 304,78 283,101 271,102 275,82 242,60 200,86 181,108 162,109',
 'head':'82,271 79,239 98,181 130,131 172,107 204,86 247,76 268,85 287,81 323,77 360,95 395,112 432,151 455,205 472,257 450,288 433,309 433,366 414,404 399,417 380,425 382,444 368,466 374,479 387,485 399,479 388,492 371,499 358,492 348,481 346,465 350,443 358,420 338,419 315,425 278,431 254,430 218,425 190,419 184,430 185,451 179,470 173,478 169,488 157,496 151,500 157,482 145,487 133,484 127,480 141,472 148,458 143,444 128,425 109,403 98,376 96,348 79,361 76,350 87,326',
 'ear.R':'18,345 65,311 72,294 72,271 80,258 91,262 103,271 110,269 107,307 103,321 98,344 95,366 88,376 60,378 28,368',
 'ear.L':'417,258 436,261 444,268 454,265 471,256 479,267 477,296 472,308 495,327 536,343 537,359 506,376 477,377 454,371 432,364 428,340 429,315 419,312 416,296',
 'body':'198,434 228,426 258,421 279,421 306,426 335,431 345,452 333,481 329,511 335,527 351,543 371,577 400,614 429,639 435,652 443,667 432,685 407,696 379,708 342,718 312,724 279,727 245,727 216,725 191,719 162,716 137,710 110,699 87,680 89,663 105,650 106,634 125,611 150,578 177,536 196,511 200,489 190,460',
 'apron':'209,516 230,516 253,519 286,518 312,516 323,514 329,522 330,530 340,539 343,547 342,553 347,565 345,576 349,586 345,598 339,605 338,616 328,622 316,629 304,631 294,638 280,640 271,645 257,642 242,643 231,637 216,638 207,632 199,629 193,621 184,616 184,605 177,597 178,582 182,574 179,564 184,553 184,544 191,536 198,532 201,522',
 'arm.R':'197,440 213,448 209,484 210,513 201,526 186,540 165,561 152,587 142,596 124,594 113,582 115,563 120,551 129,543 134,528 153,507 157,494 175,486 186,468',
 'arm.L':'328,449 343,446 349,472 364,492 373,498 389,515 398,533 402,542 406,551 414,562 416,581 410,594 396,599 382,592 375,580 366,572 348,550 334,531 321,517',
 'leg.R':'185,706 249,706 247,733 250,752 246,773 234,780 200,780 190,765 187,746',
 'leg.L':'278,706 345,704 345,739 343,763 336,779 302,782 282,768 281,748',
 'tail':'410,614 437,623 431,605 437,577 447,552 461,536 473,543 483,572 490,596 500,600 524,602 542,587 551,594 545,632 530,656 507,678 480,693 445,699 418,692 424,680 422,653',
}
SIDE={
 'tuft':'111,43 181,41 188,72 177,99 168,101 166,81 143,81 136,99 139,117 116,117',
 'head':'28,239 52,181 84,142 128,120 152,113 160,91 179,76 195,80 212,90 233,104 253,136 258,159 260,189 267,215 269,239 263,265 246,283 233,314 234,350 230,380 222,403 212,422 205,440 188,448 179,460 176,477 181,488 164,489 151,483 146,470 154,445 166,427 147,431 139,451 135,465 127,474 108,481 98,480 95,469 111,470 117,451 117,439 127,422 106,423 84,411 70,388 66,365 76,351 60,347 41,343 29,328',
 'ear.L':'214,256 228,257 248,267 252,274 269,264 287,258 294,265 289,295 291,305 313,329 350,345 350,366 325,373 289,380 258,374 238,360 229,345 230,314 216,311',
 'body':'133,428 156,422 173,432 196,438 214,445 222,464 229,492 221,517 228,530 248,561 266,601 292,643 293,658 304,675 291,695 258,705 226,711 191,711 162,715 127,714 93,713 55,706 28,697 25,679 36,659 37,646 49,615 66,584 95,551 109,520 116,487',
 'apron':'110,515 149,517 158,521 153,534 145,538 145,550 138,563 134,575 127,583 123,594 116,601 110,613 96,617 85,624 72,627 57,628 47,623 46,613 54,602 61,593 65,578 80,552 98,532',
 'arm.L':'176,451 191,445 206,452 214,468 217,486 219,506 213,535 209,554 207,568 204,580 197,594 193,607 175,613 153,606 146,595 146,583 150,575 147,567 149,549 155,536 156,514 158,493 163,469',
 'leg.L':'143,702 220,699 225,735 225,756 209,771 177,778 145,776 139,765 144,749 155,740',
 'tail':'282,633 293,613 306,617 318,637 339,646 334,626 341,609 360,585 375,557 387,565 398,595 398,615 388,633 405,630 425,637 445,637 452,650 435,675 410,691 378,692 354,682 337,693 316,701 292,700',
 'bow':'220,523 232,517 253,508 263,510 268,534 267,553 259,563 271,573 290,587 289,598 264,603 246,574 224,556',
}
BACK={
 'tuft':'231,40 353,43 356,111 341,113 328,91 292,70 264,73 252,94 251,110 238,105',
 'hair':'69,262 80,213 100,174 129,147 165,128 204,122 258,115 311,118 359,134 390,165 413,206 428,261 425,306 424,363 429,394 444,416 463,442 471,463 469,479 490,502 497,529 483,553 474,570 482,580 496,566 503,560 503,590 491,607 474,612 466,611 475,622 491,618 482,635 462,643 443,639 429,629 433,642 418,646 399,635 392,628 381,633 365,630 351,615 347,597 342,589 332,606 323,590 318,577 303,564 287,552 272,522 251,519 237,536 215,551 191,568 174,583 169,601 176,612 187,615 197,610 193,625 175,632 159,629 143,617 148,629 137,634 117,629 106,616 108,628 94,644 79,646 85,635 86,622 69,629 49,635 35,631 24,616 47,621 48,615 30,610 20,597 19,582 27,585 40,596 52,588 57,569 44,555 21,542 17,516 22,493 37,474 42,466 35,448 39,428 55,402 72,374 78,351',
 'crown':'60,268 73,205 100,158 135,129 165,114 192,101 221,88 251,93 276,94 295,91 321,95 343,110 372,111 397,128 419,154 437,206 449,251 440,279 418,286 411,254 394,216 370,185 337,159 308,142 278,134 248,131 208,135 176,149 146,168 123,192 104,228 96,262 93,283 79,292',
 'ear.R':'408,261 427,261 435,273 446,259 454,269 455,302 481,328 506,346 505,363 480,373 452,377 426,373 415,359',
 'ear.L':'0,342 32,321 51,304 52,274 57,259 69,261 81,272 96,260 103,269 98,312 94,354 87,369 65,381 30,377 5,367',
 'body':'118,527 182,510 227,501 279,501 337,513 385,546 391,601 420,638 425,653 438,671 430,688 404,702 368,716 326,724 278,729 228,730 176,724 136,714 109,704 78,692 73,675 87,656 100,631 111,608',
 'leg.L':'168,710 239,710 241,741 236,770 227,779 190,780 177,769 174,746',
 'leg.R':'268,710 343,703 340,743 334,767 324,778 288,779 275,767 272,744',
 'bow':'181,581 195,560 220,540 233,526 245,512 270,511 282,532 300,546 320,560 337,588 325,609 302,630 289,636 279,608 265,560 259,542 254,541 246,559 231,601 219,635 210,630 203,613 187,608 175,603',
 'tail':'243,620 250,634 275,647 299,637 311,648 308,630 318,609 331,594 341,580 353,595 363,617 366,637 360,656 350,675 373,672 391,662 409,652 411,672 398,694 376,713 357,721 336,720 316,708 306,694 283,692 259,679 248,663 240,641',
}

FACE_FRONT='152,327 167,314 181,306 194,284 207,255 212,281 219,308 231,332 246,349 257,353 268,349 286,356 295,355 284,341 299,320 307,298 315,252 321,276 331,304 349,322 369,334 377,343 366,369 355,389 340,400 358,397 349,408 332,416 309,423 281,427 256,428 227,426 208,421 192,416 177,405 185,397 176,393 164,383 155,364'
FACE_SIDE='74,349 87,347 101,345 98,329 101,302 108,260 118,287 133,308 155,326 152,349 147,373 134,394 152,392 165,384 153,404 143,417 124,422 106,419 86,408 76,395 72,380 68,369 72,362'

def build_plates():
    rgb=sheet(); fronts=extract(rgb,0,553,[(245,73),(78,514),(87,438),(491,429),(507,515)]); side=extract(rgb,554,451,[(149,88),(388,434),(395,516)]); back=extract(rgb,1001,535,[(293,79),(58,444),(452,439),(46,519),(462,516)])
    sets={}; keys={'front':(FRONT,fronts),'side':(SIDE,side),'back':(BACK,back)}
    for mode,(outlines,art) in keys.items():
        m={k:matte(v) for k,v in outlines.items()}; layers={}
        def ink(k,keep=None): return cut(art,m[k] if keep is None else np.minimum(m[k],keep))
        for k in ['tuft','ear.L','ear.R','apron','bow','arm.L','arm.R','leg.L','leg.R','tail']:
            if k not in m:continue
            plate=ink(k)
            if k.startswith('leg'):
                # Extend the sock above the original petticoat. Skin and shoe remain separate from the hem.
                choices={'front':((221,736),(310,736)),'side':((183,734),(183,734)),'back':((306,736),(206,736))}
                cx,cy=choices[mode][k.endswith('L')]; top=cy-22
                width=51 if mode!='side' else 57
                cap=np.uint8((np.abs(X-cx)<width*.5)&(Y>=664)&(Y<=top))*255
                band=art[np.clip((731+(Y-710)*.10).astype(int),723,740),np.clip(X.astype(int),int(cx-width*.41),int(cx+width*.41)),:3]
                plate=over(field(band,cap),cut(plate,np.uint8(Y>=top)*255))
            if k.startswith('arm'):
                a= (355 if k.endswith('L') else 180,474) if mode=='front' else (188,479)
                dx,dy=a; width=22; cap=np.uint8(((X-dx)**2/width**2+(Y-dy)**2/40**2)<1)*255
                plate=over(field(art[np.clip(Y.astype(int),dy,dy+14),np.clip(X.astype(int),dx-8,dx+8),:3],cap),plate)
            layers[k]=plate
        if mode=='side':
            # The supporting heel and far sleeve are hidden in the printed side elevation.
            # Reconstruct each from its counterpart and place behind the actual near limb.
            for k,dx,dy in [('leg',8,-4),('arm',-14,-6)]:
                twin=cv2.warpAffine(layers[k+'.L'],np.float32([[1,0,dx],[0,1,dy]]),(W,H)); twin[:,:,:3]=np.uint8(twin[:,:,:3]*.91)
                layers[k+'.R']=twin
        cover=union(*[v for k,v in m.items() if k in ['arm.L','arm.R','apron','bow','tail']])
        if mode=='back': cover=union(cover,m['hair'])
        cloth=pigment(art,outlines['body'],(58,60,95))
        layers['body']=over(cloth,ink('body',complement(cover)))
        # Only paint below the original silhouette where the upper body is under another plate.
        layers['body'][:,:,3]=np.minimum(layers['body'][:,:,3],np.maximum(art[:,:,3],np.uint8((Y<610)&(np.abs(X-(266 if mode=='front' else 180 if mode=='side' else 257))<55))*255))
        if mode!='back':
            face=matte(FACE_FRONT if mode=='front' else FACE_SIDE); face=union(np.minimum(face,m['head']), face_ink(mode,(H,W)))
            layers['face']=cut(art,face); layers.update(paintings(rgb,layers['face'],mode))
            ears=union(*[v for k,v in m.items() if k.startswith('ear')]); head=ink('head',complement(union(face,ears,m['tuft'])))
            layers['head']=head
            hair_keep=complement(union(*m.values())); rem=cut(art,hair_keep)
            if mode=='front':
                hidden=matte('90,300 150,228 371,224 435,331 461,474 475,554 434,615 399,625 352,596 295,540 230,550 175,599 116,626 77,602 61,560 85,465')
            else: hidden=matte('168,125 239,116 320,141 355,222 369,366 373,482 369,588 327,628 291,625 219,583 157,504 146,415')
            hidden=np.minimum(hidden,union(*m.values())); layers['hair']=backing(rem,hidden,back,0 if mode=='front' else 44)
        else:
            layers['hair']=ink('hair',complement(union(m['tail'],m['tuft'],m['crown'],m['ear.R'],m['ear.L'])))
            layers['head']=ink('crown',complement(union(m['tuft'],m['ear.R'],m['ear.L'])))
            # Crown sits over the roots. Continue the roots underneath the lace and fin attachments.
            layers['hair']=backing(layers['hair'],matte('90,264 122,191 178,143 243,127 296,131 345,149 394,203 425,283 417,314 102,315'),back)
        sets[mode]=layers
    return sets
