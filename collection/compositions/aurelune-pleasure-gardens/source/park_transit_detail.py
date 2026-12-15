"""Aurelune scenic rail: small-scale craft, passenger access and water gardens.

Call build() after zone_landscape.build(), before motion_landscape.apply().
The deck and train keep their original centre line, rail gauge, wheel pivots
and clearances. All train trim stays in the train collection. Wheel furniture
is parented directly to the existing animated wheels. No new animation keys.
"""
import bpy
from math import cos, sin, pi, atan2
from mathutils import Vector, Matrix
from random import Random
from park_common import asset, label, tree
from zone_central import _Part, _angles, _xy, _bench, _plant, _lamp, _clock
from zone_landscape import track_points,sample_loop

T=2*pi
VERSION='rail-craft-1.0'
NORTH='aurelune-north-rail-station'
EAST='aurelune-east-rail-station'
TRACK='aurelune-elevated-railway'
TRAIN='aurelune-scenic-train'
GARDEN='aurelune-north-waiting-garden'

def _asset(slug):
    return bpy.data.collections.get('asset__'+slug)

def _text(c,txt,pos,sz,yaw=0,m='cream'):
    o=label('Rail enamel | '+txt,txt,pos,sz,m,c,rotation=(pi/2,0,yaw))
    o.data.resolution_u=3;o.data.extrude=.01;o.data.space_character=1.12

def _open_gate(x,y,w=.0):
    """Platform-only interruptions. Correspond to the three coach door centres."""
    if y>381 and abs(x)<18:u=x
    elif x>455 and abs(y)<18:u=y
    else:return False
    return min(abs(u-v) for v in (-10.8,0,10.8))<1.348+w

def _guard_breaks(o):
    """Preserve the curve/material; introduce three walk-throughs at each stop."""
    cr=o.data
    if len(cr.splines)!=1:return
    sp=cr.splines[0]
    pts=[tuple(v.co[:3]) for v in sp.points]
    if not sp.use_cyclic_u:return
    pts.append(pts[0]);runs=[[]]
    for a,b in zip(pts,pts[1:]):
        if not runs[-1]:runs[-1].append(a)
        is_north=(a[1]>381 and b[1]>381 and abs(a[0]-b[0])>60)
        is_east=(a[0]>455 and b[0]>455 and abs(a[1]-b[1])>60)
        if is_north or is_east:
            k=0 if is_north else 1
            # Sort in travel order; stop openings have a 2.70 m clear band.
            cuts=sorted((v+d*1.35 for v in (-10.8,0,10.8) for d in (-1,1)),reverse=a[k]>b[k])
            for j,t in enumerate(cuts):
                q=list(a);q[k]=t
                if j%2:runs.append([tuple(q)])
                else:runs[-1].append(tuple(q))
        runs[-1].append(b)
    if len(runs)!=7:raise RuntimeError('Unexpected track profile for boarding apertures')
    runs[0]=runs[-1][:-1]+runs[0];runs.pop()
    cr.splines.clear()
    for pts in runs:
        sp=cr.splines.new('POLY');sp.points.add(len(pts)-1)
        sp.points.foreach_set('co',[q for xyz in pts for q in (*xyz,1.)])
    o['station_openings']=6

def _line(c):
    W,D,r=922,774,45
    p=_Part()
    for o in list(c.objects):
        if o.name.startswith('Rail edge safety handrail'):_guard_breaks(o)
    def loop(offset,n=16):return track_points(W,D,r,offset,n)
    # Open-section box beam, fascia tile and restrained gold reveal on both sides.
    for s in (-1,1):
        for m,sec in (
            ('slate',[(2.287,6.17),(2.287,5.936),(1.971,5.682),(1.727,5.677)]),
            ('jade',[(1.737,5.682),(1.516,5.49),(1.027,5.49)]),
            ('copper',[(2.262,5.953),(2.302,5.86),(2.189,5.836)]),
            ('stone',[(2.025,6.429),(2.009,6.146)])):
            rows=[[(x,y,z) for x,y in loop(s*a)] for a,z in sec]
            p.strip(m,[list(col)[::(-s)] for col in zip(*rows)],True)
    p.strip('deep_jade',[[(*a,5.493),(*b,5.493)] for a,b in zip(loop(-1.033),loop(1.033))],True)
    # Each slim baluster has a bolted flange. Keep all station doors open.
    for side in (-1,1):
        pts=loop(2.1*side,20)
        for j,(x,y,tx,ty) in enumerate(sample_loop(pts,3.6)):
            if _open_gate(x,y,.26):continue
            p.B('slate',x,y,6.423,.278,.286,.149,atan2(ty,tx))
            p.C('ink',x,y,6.728,.071,.594,6)
            if j%4==0:p.C('gold',x,y,6.991,.097,.132,7)
    p.put(c,'R01 | Longitudinal girder flanges, stanchions and brass fillet')

    # Use actual pier centres, including any adjusted clearances at the canal bridges.
    columns=[o for o in c.objects if o.name.startswith('Viaduct limestone pier')]
    capitals=[o for o in c.objects if o.name.startswith('Pier capital')]
    p=_Part()
    for j,o in enumerate(columns):
        x,y=o.location.xy
        cap=min(capitals,key=lambda a:(a.location.x-x)**2+(a.location.y-y)**2)
        a=cap.rotation_euler.z-pi/2;tx=cos(a);ty=sin(a)
        def P(u,v,z):return (x+u*tx-v*ty,y+u*ty+v*tx,z)
        p.prof('limestone',x,y,[(.495,1.095),(.622,1.095),(.94,.875),(1.048,.786)],12)
        p.C('copper',x,y,1.063,.815,.086,12)
        p.prof('sandstone',x,y,[(4.135,.766),(4.591,.901),(4.975,1.175),(5.39,1.34)],12)
        p.C('cream',x,y,4.246,.826,.112,12)
        p.C('jade',x,y,5.281,1.319,.143,12)
        for sign in (-1,1):
            p.P('slate',P(.295*sign,0,4.426),P(2.814*sign,0,5.624),.192,8)
            p.P('jade',P(0,.592*sign,4.076),P(0,2.056*sign,5.517),.171,8)
            p.B('copper',*P(0,2.404*sign,5.72),.738,.075,.217,a)
            if j%2==0:
                p.P('brass',P(0,1.49*sign,5.469),P(0,1.49*sign,4.897),.072)
                p.orb('light',*P(0,1.49*sign,4.888),.128,.13,.158,7,4)
    p.put(c,'R02 | Flared masonry pier caps and transverse cantilevers')
    # Station approach markers: high visibility to the traveller, clear of the kinematic gauge.
    p=_Part();ncount=0
    for j,(xx,yy,tx,ty) in enumerate(sample_loop(loop(0,20),96)):
        if abs(yy)>366 and abs(xx)<83:continue
        if xx>450 and (abs(yy)<66 or min(abs(yy-v) for v in (-180,180))<18):continue
        nx=ty;ny=-tx;x=xx+nx*2.542;y=yy+ny*2.542
        a=atan2(ty,tx)
        p.B('slate',xx+nx*2.305,yy+ny*2.305,6.32,.579,1.141,.238,a)
        p.C('deep_jade',x,y,7.649,.083,2.696,8)
        p.C('copper',x,y,8.986,.197,.158,8)
        p.orb('light',x,y,9.256,.207,.207,.271,9,4)
        p.B('jade',x,y,7.998,1.486,.133,.753,a)
        for z in (7.659,8.347):p.B('brass',x,y,z,1.486,.156,.075,a)
        _text(c,('%04d'%int(j*96)),(x+.084*nx,y+.084*ny,7.998),.379,a)
        ncount+=1
    p.put(c,'R03 | Numbered 96 metre chainage beacons')
    c['boarding_gaps_per_side']=6;c['chainage_beacons']=ncount;c['chainage_step_metres']=96

def _car(c):
    """Coach roofs, folding doors, bellows and existing-axle details."""
    p=_Part()
    for i in range(3):
        u=i*10.8
        # Ribs, vents and glazed lantern clerestory above the original carriage.
        p.roof('jade' if i!=2 else 'terra',u,0,[(3.919,7.74,1.732),(4.085,7.433,1.597),
                                                 (4.294,6.992,1.403)])
        p.B('copper',u,0,4.303,7.208,1.443,.084)
        for j in range(11):
            p.B('slate',u+(j-5)*.579,0,4.37,.248,1.127,.078)
        for s in (-1,1):
            # Wood and brass split door, recessed in the existing glazed centre bay.
            p.B('cream',u,s*1.49,3.167,9.718,.074,.103)
            p.B('gold',u,s*1.493,1.836,9.639,.096,.057)
            p.B('gold',u,s*1.472,1.065,9.543,.109,.074)
            p.B('darkwood',u,s*1.623,2.093,.089,.075,1.921)
            p.B('jade',u,s*1.53,1.546,1.711,.166,.827)
            p.B('brass',u,s*1.59,1.131,1.887,.171,.115)
            p.B('slate',u,s*1.616,1.019,1.783,.386,.107)
            for d in (-1,1):
                p.B('brass',u+d*.858,s*1.575,2.119,.069,.122,2.076)
                p.B('copper',u+d*.108,s*1.661,1.956,.042,.053,.452)
                p.B('ivory',u+d*4.779,s*1.43,2.113,.115,.091,1.854)
                for off in (1.91,3.798):
                    p.B('jade',u+off*d,s*1.607,2.476,.071,.059,.996)
                    p.B('brass',u+off*d,s*1.608,2.663,1.373,.063,.056)
                p.star('gold',u+d*2.876,s*1.517,1.466,.238,4,pi/2,'Y',.33,.058)
            p.B('ink',u,s*1.167,.594,7.414,.209,.189)
            for d in (-1,1):
                p.B('slate',u+3.184*d,s*1.189,.495,1.165,.145,.247)
            for k in range(13):
                p.B('brass',u+(k-6)*.576,s*.791,4.024,.069,.111,.144)
        if i<2:
            for k in range(7):
                p.B('rubber' if k%2 else 'slate',u+5.052+.116*k,0,2.107,.119,2.051+.129*(k%2),2.014+.096*(k%2))
    for d,u in ((-1,-5),(1,26.6)):
        for side in (-1,1):
            p.B('brass',u+d*.044,side*.595,2.445,.132,1.102,1.091)
            p.B('navy',u+d*.144,side*.595,2.455,.076,.969,.968)
            p.B('glass',u+d*.192,side*.595,2.581,.061,.891,.614)
            p.P('brass',(u+d*.078,side*.919,1.495),(u+d*.273,side*.919,1.495),.206,12)
            p.P('light' if d>0 else 'red',(u+d*.261,side*.919,1.495),(u+d*.324,side*.919,1.495),.151,12)
        p.B('darkwood',u+d*.197,0,.877,.498,2.81,.197)
        p.P('brass',(u+d*.144,0,1.586),(u+d*.305,0,1.586),.282,16)
        p.R('cream',u+d*.311,0,1.586,.234,.027,18,'X')
    p.put(c,'R08 | Boarding doors, end lights and concertina gangways',(112,387,6.66))
    # Stay beneath the original wheel objects. motion_landscape rotates those
    # objects about their local Z axle; these children inherit the exact spin.
    wheels=[o for o in c.objects if o.name.startswith('Wheel') and o.type=='MESH']
    for i,w in enumerate(wheels):
        sg=1 if w.location.y<387 else -1
        p=_Part();p.C('darkwood',0,0,.14*sg,.422,.055,16)
        p.C('brass',0,0,.204*sg,.164,.108,12)
        p.R('copper',0,0,.177*sg,.411,.041,18)
        for a in _angles(8):p.P('brass',_xy(0,0,.123,a,.185*sg),_xy(0,0,.411,a,.185*sg),.032,5)
        p.orb('cream',.285,0,.216*sg,.049,n=7,rings=4)
        before=set(c.objects)
        p.put(c,'R09 | Axle decoration %02d'%(i+1))
        for ob in set(c.objects)-before:
            ob.parent=w;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
    c['decorated_axles']=len(wheels)

def _lift(p,dy):
    """Protected boarding lift at the western end; paired low/high openings."""
    x=-19.571
    p.B('stone',x,dy,.151,4.372,4.214,.302)
    # Freestanding structure, car at platform level, closed lower sliding doors.
    for s in (-1,1):
        for u in (-1,1):
            p.B('deep_jade',x+1.92*s,dy+1.805*u,5.264,.215,.21,10.147)
            p.B('brass',x+1.937*s,dy+1.839*u,5.293,.089,.228,9.314)
        p.B('glass',x,dy+1.756*s,5.247,3.774,.107,9.994)
        for j in (-1,0,1):
            p.B('jade',x+1.032*j,dy+1.845*s,5.238,.127,.114,9.938)
        p.B('stone',x+1.91*s,dy,3.562,.186,3.493,5.357 if s>0 else .575)
        for u in (-1,1):
            p.B('ivory',x+1.9*s,dy+1.433*u,5.247,.256,.733,9.953)
        if s<0:
            p.B('glass',x-1.905,dy,6.699,.127,2.166,6.572)
            for u in (-1,1):
                p.B('slate',x-1.884,dy+u*.528,1.811,.125,1.022,3.025)
                p.B('mint',x-1.966,dy+u*.528,1.941,.063,.817,2.442)
        else:
            p.B('jade',x+1.9,dy,9.762,.221,2.198,1.014)
        p.B('jade',x+1.977*s,dy,(3.612 if s<0 else 9.521),.34,3.888,.597)
    for z in (.375,3.946,6.086,9.845,10.283):
        p.B('brass',x,dy,z,4.071,3.86,.111)
    p.B('darkwood',x,dy,6.161,4.281,3.957,.213)
    p.B('lightwood',x,dy,6.249,4.198,3.912,.051)
    p.B('limestone',x-1.665,dy,7.676,.217,3.364,2.879)
    p.B('light',x-1.547,dy,8.89,.084,2.616,.113)
    p.B('jade',x,dy,9.263,3.787,3.56,.156)
    p.B('light',x,dy,9.149,2.364,2.381,.111)
    for u in (-1,1):
        p.P('brass',(x-1.547,dy+u*1.473,7.31),(x+1.084,dy+u*1.473,7.31),.043)
    p.roof('roof',x,dy,[(10.283,4.801,4.549),(10.453,4.794,4.541),(11.441,2.669,2.418)])
    p.B('brass',x,dy,11.455,2.748,2.53,.105)
    # Paired call controls and a prominent simple arrow.
    for s,z in ((-1,1.359),(1,7.367)):
        p.B('ink',x+2.054*s,dy-1.426,z,.078,.218,.569)
        for j in (-1,1):
            p.P('light' if j>0 else 'gold',(x+2.099*s,dy-1.428,z+.116*j),
                (x+2.15*s,dy-1.428,z+.116*j),.062,8)
    for s,z in ((-1,3.62),(1,9.53)):
        pts=[(x+2.158*s,dy+j*.192,z+.133*s*(2*abs(j)-1)) for j in (-1,0,1)]
        p.pipe('light',pts,.062,6)

def _station(c,east):
    X,Y,rot=((461,0,pi/2) if east else (0,387,0))
    def P(x,y,z):return X+x*cos(rot)-y*sin(rot),Y+x*sin(rot)+y*cos(rot),z
    # Turn each existing bench toward the line and place it in a clear bay.
    for ob in list(c.objects):
        if not ob.name.startswith('Platform bench'):continue
        x=(ob.location.x-X)*cos(rot)+(ob.location.y-Y)*sin(rot)
        y=-(ob.location.x-X)*sin(rot)+(ob.location.y-Y)*cos(rot)
        u=min((-10,0,10),key=lambda xx:abs(xx-x));s=1 if y>0 else -1
        ob.location=P((3.345 if u==0 else u)+s*(x-u),s*6.711+s*(y-s*5.2),ob.location.z-.045)
        if s<0:ob.rotation_euler.z+=pi
    p=_Part();q=_Part()
    for s in (-1,1):
        y=s*5.2
        _lift(p,y)
        # Slip-resistant boarding edge, paired tactile courses and door bays.
        p.B('sandstone',0,2.941*s,6.293,34.821,1.284,.037)
        p.B('gold',0,2.462*s,6.337,34.797,.149,.049)
        p.B('ivory',0,3.421*s,6.332,34.816,.214,.05)
        for j in range(88):
            p.B('cream',-17.046+.391*j,s*2.992,6.351,.131,.574,.085)
        for u in (-10.8,0,10.8):
            p.B('teal',u,3.29*s,6.391,2.629,.867,.056)
            p.B('ivory',u,3.37*s,6.426,.144,.471,.021)
            p.P('ivory',(u-.261,3.334*s,6.433),(u,3.038*s,6.433),.062,6)
            p.P('ivory',(u+.261,3.334*s,6.433),(u,3.038*s,6.433),.062,6)
            for d in (-1,1):
                p.C('ink',u+1.36*d,s*2.1,6.785,.077,.883,9)
                p.C('brass',u+1.36*d,s*2.1,7.262,.108,.115,9)
                p.orb('light',u+1.36*d,s*2.1,7.358,.077,n=7,rings=4)
        # End and outside guards leave the full width of both approaches free.
        for z in (6.78,7.476):
            p.P('jade' if z<7 else 'brass',(-17.416,s*8.016,z),(17.454,s*8.016,z),.061)
            p.P('jade',(17.452,s*8.016,z),(17.452,s*6.809,z),.063)
            p.P('jade',(17.452,s*3.604,z),(17.452,s*2.417,z),.063)
        for j in range(21):
            x=-17.416+34.879*j/20
            p.C('deep_jade',x,s*8.016,6.89,.079,1.219,8)
            if j%4==0:p.orb('gold',x,s*8.016,7.546,.103,n=7,rings=4)
        for j in (0,2,5,8,11,14,17,20,21):
            x=17.7+.52*j;z=6.25-.28*j
            for v in (-1,1):
                p.P('ink',(x,y+v*1.427,z-.078),(x,y+v*1.6,z+.942+j*.0133),.065)
        for j in range(22):
            x=17.7+.52*j;z=6.25-.28*j
            p.B('sandstone',x+.214,y,z+.016,.1,2.996,.031)
        # Passenger directions and suspended signs at a physically attached height.
        for k,x in enumerate((-12,0,12)):
            for v in (-1,1):
                p.C('brass',x+v*1.111,y,11.406,.047,.815,7)
                p.B('jade',x,y+.139*v,10.503,3.39,.068,.936)
                p.B('copper',x,y,10.503+v*.537,3.604,.364,.093)
            txt=('EAST' if east else 'NORTH') if k==1 else ('LIFT' if not k else 'EXIT')
            for v in (-1,1):
                _text(c,txt,P(x,y+.189*v,10.517),.61,rot+(pi if v>0 else 0),'cream')
        # Filigree supports and Art Nouveau lanterns above passenger head height.
        for x in (-15,-7.5,0,7.5,15):
            cy=s*6.2
            p.prof('brass',x,cy,[(6.268,.315),(6.56,.299),(6.688,.211)],9)
            p.C('gold',x,cy,10.85,.221,.128,10)
            for v in (-1,1):
                p.pipe('jade',[(x,cy,10.064),(x+v*.475,cy,10.917),
                          (x+v*1.123,cy,11.366),(x+v*2.008,cy,11.829)],.089,7)
            p.P('jade',(x,cy,10.088),(x,s*3.358,11.761),.119)
            p.C('copper',x,s*3.099,11.311,.06,.958,8)
            p.orb('light',x,s*3.099,10.759,.191,.191,.255,9,4)
        # Lightly pitched copper roofs with weathered standing seams.
        q.roof('roof' if east else 'jade',0,y,[(12.394,36.355,7.265),
                     (12.615,36.29,7.231),(13.731,33.225,1.426)])
        q.B('copper',0,y,13.801,33.577,1.519,.167)
        for v in (-1,1):
            yy=y+v*3.596
            q.B('gold',0,yy,12.476,36.34,.14,.132)
            for j in range(28):
                x=(j-13.5)*1.324
                q.P('brass',(x,yy,12.647),(.911*x,y+v*.797,13.799),.041,5)
            for k in range(15):
                q.orb('light',-16.85+2.406*k,yy,12.286,.086,n=7,rings=4)
        for u in (-1,1):
            q.C('brass',u*16.427,y,14.129,.071,.621,8)
            q.orb('gold',u*16.427,y,14.554,.202,n=9,rings=4)
        # Elevation-facing station medallion, inscribed route colour and nameplate.
        p.B('deep_jade',0,s*8.589,11.561,14.546,.356,1.21)
        p.B('gold',0,s*8.592,10.939,14.816,.412,.124)
        for v in (-1,1):
            p.star('gold',v*6.482,s*8.809,11.592,.469,4,0,'Y',.353,.051)
        _text(c,'EAST  PIER' if east else 'NORTH  BANK',P(0,s*8.801,11.581),
            .856,rot+(pi if s>0 else 0),'light')
        # Clear contiguous ground access, including under-track interchange.
        for u in (-1,1):
            px=-24.697 if u<0 else 34.203
            p.B('sandstone',px,y,.077,6.374,4.568,.148)
            if u>0:p.B('limestone',30.138,y,.088,3.184,3.661,.163)
    for px in (-24.697,34.203):
        yc=4.56 if east else -4.56
        p.B('pave',px,yc,.062,4.886,23.282,.129)
        for s in (-1,1):
            p.B('cream',px+s*2.389,yc,.134,.162,23.216,.039)
    # Paired light ribs span above the tracks. No sign hangs over train clearance.
    for x in (-14.881,0,14.881):
        for dx in (-.245,.245):
            q.pipe('brass',[(x+dx,3.683*cos(t*pi/22),12.649+2.522*sin(t*pi/22)) for t in range(23)],.102,7)
        for i in range(9):
            a=pi*i/8
            q.P('deep_jade',(x-.259,3.683*cos(a),12.656+2.522*sin(a)),
                            (x+.259,3.683*cos(a),12.656+2.522*sin(a)),.079,6)
    p.put(c,'R04 | Travel information, lifts, balustrades and bay inlays',(X,Y,0),rot)
    q.put(c,'R05 | Standing seam roofs and passenger crossing arches',(X,Y,0),rot)
    c['paired_lift_shafts']=2;c['boarding_bays']=6
    c['description']=('东岸' if east else '北岸')+'高架观景车站，双侧站台，升降梯井、楼梯、候车座椅、金属雨棚和上下客引导标识。'

def _rain_bed(p,x,y,w,d,seed):
    """Shallow planted bowl with four kinds of water-edge growth."""
    rng=Random(seed)
    p.prof('limestone',x,y,[(.152,w*.486),(.296,w*.5),(.584,w*.5)],32,ys=d/w)
    p.C('water_deep',x,y,.606,w*.467,.117,32,ys=d/w)
    p.R('cream',x,y,.627,w*.492,.117,36,ys=d/w)
    for i in range(14):
        a=T*i/14
        xx=x+w*.381*cos(a); yy=y+d*.368*sin(a)
        p.orb('stone',xx,yy,.734,.477,.291,.248,7,4)
        for k in range(5):
            xx0=xx+rng.uniform(-.245,.256);yy0=yy+rng.uniform(-.137,.164)
            h=rng.uniform(.42,1.417);dx=rng.uniform(-.284,.284);dy=rng.uniform(-.182,.182)
            p.P('leaf' if k%2 else 'grass_dark',(xx0,yy0,.652),(xx0+dx,yy0+dy,.662+h),.029,5)
            if k<2:p.orb('cream' if i%2==0 else 'peach',xx0+dx,yy0+dy,.707+h,.081,.081,.196,6,4)
    for i in range(11):
        a=rng.uniform(0,T);r=rng.uniform(.117,.281)
        xx=x+w*r*cos(a);yy=y+d*r*sin(a)
        p.C('leaf_light' if i%2 else 'leaf',xx,yy,.679+i*.001,rng.uniform(.234,.463),.018,8,a=i,ys=.786)
        if i%4==0:p.orb('flower',xx,yy,.779,.157,.157,.119,7,4)

def _rain_garden():
    """A real rest stop off the north walk; not another ticketed attraction."""
    if _asset(GARDEN):return
    X,Y=-49.,380.95
    c=asset('park-infrastructure',GARDEN,'北岸候车雨庭','service',(X,Y,0),
            '北岸步道旁独立的候车长廊。双侧雨水浅池、饮水台、线路简图与弧面花架，室外休憩用途。')
    c['entry_x']=X;c['entry_y']=Y-3.04;c['entry_z']=.207;c['entry_dir']='N';c['entry_width']=5.331
    p=_Part();q=_Part()
    p.B('sandstone',0,0,.096,35.864,7.886,.186)
    p.B('limestone',0,-.571,.133,5.723,7.29,.152)
    for s in (-1,1):
        _rain_bed(p,s*13.917,-.027,7.117,4.693,8038+s)
        for x in (s*3.28,s*9.62):
            for y in (-2.363,2.341):
                p.prof('jade',x,y,[(.171,.278),(.408,.256),(.643,.133),(3.235,.108),(3.547,.223)],8)
                p.C('brass',x,y,.596,.172,.113,8)
                p.P('brass',(x,y,2.893),(x,y*.617,3.653),.072)
        for y in (-1.866,1.817):
            _bench(p,s*6.563,y,.193,pi if y<0 else 0)
        _plant(p,s*8.606,1.578,.19,.774,1 if s>0 else 0)
        for j in range(8):
            y=-2.396+4.791*j/7
            p.P('jade',(s*9.62,y,.494),(s*9.62,y,3.891+.48*cos(y*.513)),.052,6)
    # A shallow vaulted canopy with slatted shades between the solid storm ribs.
    for i in range(12):
        x=-9.62+19.24*i/11
        q.pipe('brass',[(x,2.724*cos(pi*j/24),3.487+1.302*sin(pi*j/24)) for j in range(25)],.083,7)
    for j in range(18):
        a=pi*(j+.5)/18
        q.B('lightwood' if j%3 else 'teal',0,2.72*cos(a),3.529+1.302*sin(a),19.552,.242,.154)
    for s in (-1,1):
        q.B('deep_jade',0,2.388*s,3.531,19.893,.329,.295)
        for x in (-8,-4,0,4,8):
            q.C('copper',x,2.33*s,3.294,.057,.449,7)
            q.orb('light',x,2.33*s,3.036,.126,.126,.191,7,4)
    # Route relief and double-height bottle filling station against the back edge.
    for d in (-1,1):p.B('jade',d*1.408,2.299,1.657,.117,.123,2.973)
    p.B('deep_jade',0,2.293,2.166,3.286,.146,1.895)
    p.B('linen',0,2.201,2.161,3.11,.057,1.714)
    route=[(-1.182,-.342),(-1.029,-.562),(.974,-.562),(1.187,-.338),(1.187,.349),
           (.986,.565),(-1.031,.565),(-1.182,.367)]
    p.pipe('teal',[(x,2.132,2.14+z) for x,z in route],.049,6,True,(0,1,0))
    for x,z in ((0,.563),(1.178,0)):
        p.P('terra',(x,2.089,2.14+z),(x,2.141,2.14+z),.108,12)
    p.star('gold',0,2.128,2.113,.438,8,0,'Y',.359,.049)
    for x,z in [(-4.148,1.136),(4.148,.877)]:
        p.C('jade',x,1.493,.178+z/2,.269,z,12)
        p.C('cream',x,1.493,.188+z,.392,.114,12,.457)
        p.C('glass',x,1.493,.26+z,.315,.029,14)
        p.pipe('brass',[(x,1.837,z+.212),(x,1.837,z+.468),(x,1.624,z+.468),(x,1.624,z+.399)],.042,6)
    p.put(c,'R13 | Rain basins, route relief and bottle stations',(X,Y,0))
    q.put(c,'ROOF_R14 | North garden shade canopy',(X,Y,0))
    _text(c,'NORTH GARDEN',(X,Y-2.601,3.581),.44,0,'cream')

def _arrival(c):
    p=_Part()
    # South entry fans from the two outer station walks. Maintain the full gate axis.
    p.B('sandstone',0,-398.171,.057,131.636,19.171,.119)
    p.B('pave',0,-398.243,.083,26.871,19.183,.131)
    p.B('limestone',0,-407.027,.13,131.628,.829,.063)
    for s in (-1,1):
        p.B('jade',s*9.001,-398.481,.151,.331,17.631,.04)
        p.B('cream',s*10.507,-398.481,.155,1.171,17.631,.066)
        for i in range(7):
            p.B('ivory',s*7.48,-390.868-i*2.371,.157,2.14,.221,.027)
        for i in range(5):
            x=s*(18.619+10.026*i)
            p.B('limestone',x,-401.524,.177,9.493,6.393,.163)
            _bench(p,x,-400,.269,0)
            _lamp(p,x+3.857*s,-400.208,.258,4.908)
            _plant(p,x-3.713*s,-400.256,.255,.926,i%3)
            tree('South forecourt ornamental cherry',x,-402.941,.265,5.334+.466*(i%3),c,(1,3,0,4,3)[i])
        for i in range(3):
            _rain_bed(p,s*(21.188+17.114*i),-392.713,12.79,4.867,1305+4*i+s)
        x=14.396*s
        for v in (-1,1):
            p.C('deep_jade',x+1.346*v,-393.173,1.942,.122,3.705,9)
            p.C('brass',x+1.346*v,-393.173,3.857,.174,.274,9)
            p.orb('light',x+1.346*v,-393.173,4.136,.193,.193,.214,8,4)
        p.B('jade',x,-393.174,2.776,3.24,.287,1.089)
        p.B('gold',x,-393.175,3.309,3.41,.337,.122)
        p.B('gold',x,-393.175,2.237,3.41,.337,.122)
        _text(c,'ENTRY' if s<0 else 'TICKETS',(x,-393.344,2.788),.502,0,'cream')
    p.put(c,'R15 | South gate flowering forecourt and arrival inlays')
    c['arrival_rain_basins']=6

def build():
    """Incremental and idempotent; safe on a partial scene without landscape."""
    stats={}
    for name,fn in ((TRACK,_line),(NORTH,lambda c:_station(c,False)),(EAST,lambda c:_station(c,True)),
                    (TRAIN,_car),('aurelune-connective-promenades',_arrival)):
        c=_asset(name)
        if c is None or c.get('transit_detail')==VERSION:continue
        old=len(c.objects);fn(c)
        stats[name]=len(c.objects)-old;c['transit_detail']=VERSION
    if _asset(NORTH) and not _asset(GARDEN):
        _rain_garden()
        stats[GARDEN]=len(_asset(GARDEN).objects)
    return stats

