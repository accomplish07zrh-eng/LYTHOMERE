"""Rest anchors in the painted elevation. Coordinates are in source pixels, Y down."""
import math
import numpy as np

PARENTS={'root':None,'pelvis':'root','chest':'pelvis','head':'chest','tuft':'head','hem':'pelvis','hem.L':'hem','hem.R':'hem','bib':'chest','ribbon':'pelvis','tail':'pelvis','tail.bend':'tail','fluke':'tail.bend'}
for side in ['L','R']:
    for k,parent in [('ear','head'),('hair','head'),('strand','hair.'+side),('tip','strand.'+side),('upper','chest'),('fore','upper.'+side),('hand','fore.'+side),('thigh','pelvis'),('shin','thigh.'+side),('shoe','shin.'+side)]:PARENTS[k+'.'+side]=parent

POSE={
'front':[(266,772),(266,567),(266,519),(266,426),(281,98),(265,558),(330,617),(204,617),(265,526),(271,547),(318,627),(416,668),(461,635)],
'side':[(182,772),(179,565),(172,518),(153,421),(176,94),(177,556),(192,623),(148,622),(125,526),(226,542),(222,626),(298,672),(355,647)],
'back':[(256,772),(256,565),(255,518),(258,420),(247,103),(256,559),(197,623),(319,625),(255,523),(262,537),(248,631),(279,675),(329,676)]}
LIMBS={
'front':[[[433,300],[391,340],[414,461],[451,552],[335,459],[367,523],[395,579],[302,612],[311,695],[312,748]],[[93,301],[135,337],[118,455],[87,545],[199,459],[165,523],[134,579],[230,612],[222,697],[221,748]]],
'side':[[[242,303],[252,337],[281,460],[329,552],[188,462],[182,527],[172,588],[180,614],[183,697],[182,748]],[[235,286],[218,334],[209,448],[254,540],[165,456],[159,520],[148,581],[198,610],[201,693],[201,744]]],
'back':[[[85,300],[126,338],[116,465],[80,561],[186,455],[164,522],[125,581],[212,610],[205,692],[206,749]],[[420,301],[391,337],[404,453],[436,551],[324,455],[359,524],[390,580],[295,610],[303,697],[305,748]]],
}

def anchors(view):
    out=dict(zip(list(PARENTS)[:13],POSE[view]))
    for i,s in enumerate('LR'):
        for k,v in zip(['ear','hair','strand','tip','upper','fore','hand','thigh','shin','shoe'],LIMBS[view][i]):out[k+'.'+s]=v
    return out

# Rows measured at the upper edge of the painted leather in each registered ORA.
# The shoe stays rigid below that line, with the blend confined to the sock.
SHOE_TOP = {
    'front': (734, 739), 'fr': (690, 710), 'pr': (698, 703), 'br': (719, 695),
    'back': (743, 742), 'bl': (697, 710), 'side': (733, 730), 'fl': (707, 688),
}


def part_family(k): return k.split('.')[0]

def project(x,y,mode,angle,part):
    # An elevated camera reveals more crown and shifts nearer plates lower in the image.
    # The face, bonnet, hem, nape and tail have different cross sections. All deformations
    # below are in the illustration plane; the runtime does not rotate a model of a body.
    family=part_family(part); profile=mode=='side'; rear=mode=='back'; x0={'front':266,'back':256,'side':182}[mode]
    u=x-x0; a=math.radians(angle); depth_cos=abs(math.cos(a)); turn=math.sin(a)
    if profile:
        sign=-1 if angle>0 else 1
        sx=sign*u*.96
        depth={'ear':48,'face':20,'head':15,'upper':35,'arm':34,'hand':34,'leg':23,'thigh':23,'shin':23,'shoe':23,'bib':-14,'apron':-14}.get(family,0)
        if part.endswith('.R'):depth=-depth
        if family=='tuft':sx=sx+10*math.sin((y-69)*.04)*(1 if sign<0 else 0)
        if family in ('tail','fluke'):sx=sx+sign*(5*(y-632)/80+4*np.sin((x-295)*.043))
    else:
        d={'head':111,'face':118,'ear':19,'tuft':3,'body':51,'apron':77,'arm':24,'upper':28,'fore':28,'hand':28,'leg':13,'thigh':13,'shin':13,'shoe':13,'bow':-58,'ribbon':-58,'tail':-72,'fluke':-103,'hair':-18,'strand':-18,'tip':-18,'bib':77,'hem':46}.get(family,43)
        if rear: d={'head':-13,'hair':-92,'ear':10,'tail':-89,'fluke':-105,'bow':-73,'ribbon':-73}.get(family,-d)
        radius=186 if family in ('head','face','tuft','ear','hair','strand','tip') else 152
        roundness=np.maximum(.13,1-(u/radius)**2*.67)
        # The skull recedes from fringe to crown; the side-view plate has its own contour.
        if family in ['face','head']: d=d*np.clip(.49+(y-103)/245,.45,1.13)
        depth=d*roundness*math.cos(a)-u*turn*.57
        squash=.69 if family in ('head','face','apron','body','bib') else .56 if family in ('leg','thigh','shin','shoe','ear','arm','upper','fore','hand') else .30
        sx=u*(1-(1-depth_cos)*squash)+d*roundness*turn
        if family in ('tail','fluke') and not rear: sx-=turn*16*np.clip((u-60)/130,0,1)
    if rear and family in ('head','hair','tuft','ear','strand','tip'):
        blend=np.clip((y-195)/133,0,1);depth=(1-blend)*13+blend*depth
    # Close the throat and elongate the visible crown band under a high sightline.
    depth=np.asarray(depth)*np.clip((772-y)/100,0,1)
    sy=750+(y-772)*.852+depth*.31
    if family=='tuft':sy=sy+4
    return 320+sx,sy

def group_for(b):
    stem=part_family(b)
    return {'root':'root','pelvis':'body','chest':'body','head':'head','tuft':'tuft','hem':'body','bib':'apron','ribbon':'bow','tail':'tail','fluke':'tail','ear':'ear','hair':'hair','strand':'hair','tip':'hair','upper':'arm','fore':'arm','hand':'arm','thigh':'leg','shin':'leg','shoe':'leg'}[stem]+(b[-2:] if b.endswith(('.L','.R')) else '')

def influences(part,x,y,view,bones):
    stem=part_family(part); s=part[-1] if part.endswith(('.R','.L')) else None
    if stem in ('head','face','tuft','ear'):return [(part if stem in ('tuft','ear') else 'head',1.)]
    if stem=='hair':
        # Split the broad mantle into overlapping chains; the central parting is carried by the head.
        left=bones['strand.L'][0]; right=bones['strand.R'][0]; leftness=np.clip((x-right)/(left-right if abs(left-right)>5 else 65),0,1)
        choices=[('head',max(0.,1-(y-292)/115))]
        for side,w in [('L',leftness),('R',1-leftness)]:
            for name,cy in [('hair',344),('strand',461),('tip',590)]: choices.append((name+'.'+side,w*max(0,1-abs(y-cy)/131)*np.clip((y-285)/105,0,1)))
    elif stem in ('body','apron','bow'):
        if stem=='bow':return [('ribbon',1.)]
        side='L' if (x-bones['hem'][0])*(bones['hem.L'][0]-bones['hem'][0])>0 else 'R'
        hem=np.clip((y-568)/96,0,1); chest=np.clip((545-y)/55,0,1); edge=np.clip(abs(x-bones['hem'][0])/94,0,.68)
        if stem=='apron':choices=[('bib',1-hem),('hem',hem*(1-edge)),('hem.'+side,hem*edge)]
        else:choices=[('chest',chest),('pelvis',(1-chest)*(1-hem)),('hem',hem*(1-edge)),('hem.'+side,hem*edge)]
    else:
        chain=({'arm':['upper.'+str(s),'fore.'+str(s),'hand.'+str(s)],'leg':['thigh.'+str(s),'shin.'+str(s),'shoe.'+str(s)],'tail':['tail','tail.bend','fluke']})[stem]
        pts=np.array([bones[k] for k in chain]); p=np.array([x,y]); dist=np.linalg.norm(pts-p,axis=1)
        if stem in ('arm','leg'):
            # The last local rotation starts at the joint. Let its influence grow across the crease.
            axis=np.diff(pts,axis=0); axis=axis/np.maximum(1,np.linalg.norm(axis,axis=1))[:,None]
            elbow=float(np.dot(p-pts[1],axis[0])); wrist=float(np.dot(p-pts[2],axis[1]))
            t1 = np.clip(.5 + elbow/34, 0, 1)
            if stem == 'leg':
                shoe_top = SHOE_TOP[view][0 if s == 'L' else 1]
                t2 = np.clip((y - (shoe_top - 30)) / 24, 0, 1)
                w = [(1-t1)*(1-t2), t1*(1-t2), t2]
            else:
                t2 = np.clip(.5 + wrist/22, 0, 1)
                w = [1-t1, t1*(1-t2), t2]
        else:w=1/(dist**2+180)**1.32
        choices=list(zip(chain,w))
    choices=sorted(((key,float(v)) for key,v in choices if v>0),key=lambda i:-i[1])[:4]
    total=sum(v for _,v in choices)
    return [(key,v/total) for key,v in choices] if total else [('head',1.)]
