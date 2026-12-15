"""Lythomere • Five houses, five vernaculars / 五馆异构, edition II.

Independent scene-level patch; keeps original anchor frames, doors, floor
levels, fit-outs, props, colour IDs and moving mechanisms. Run after the
Meridian accessibility fit-out, on a new build or an open copy of edition I.
"""
import bpy,bmesh,math
from math import sin,cos,pi,atan2,sqrt
from zone_central import _Part as P,_angles as angles,_xy,_crown
from zone_west_north import _palette

REV='Five Houses / 2.0'
def _drop(c,*prefixes):
    old=[o for o in c.objects if o.type=='MESH' and o.name.startswith(prefixes)]
    for o in old:
        data=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        if data.users==0:bpy.data.meshes.remove(data)
    return len(old)

def _mount(c,p,name,roof=False,alpha=0):
    if not p.d:return
    p.put(c,('ROOF_II | ' if roof else 'II | ')+name,
        (c['anchor_x'],c['anchor_y'],0.),math.radians(c.get('bearing_deg',0.))+alpha)

def _clean(c):
    # The arrival halls batch furniture, plasterwork and the interlocking
    # architraves per material. Only discard complete facade islands in those
    # meshes, never partition walls, fit-out, tenant props or the entrance floor.
    _drop(c,'ROOF_Lantern clerestory')
    for o in list(c.objects):
        if o.type!='MESH' or not o.name.startswith('Arrival furnishings and open colonnade'):continue
        bm=bmesh.new();bm.from_mesh(o.data);rm=[];todo=set(bm.verts)
        while todo:
            q=[todo.pop()]
            for v in q:
                for e in v.link_edges:
                    w=e.other_vert(v)
                    if w in todo:todo.remove(w);q.append(w)
            xmin=min(v.co.x for v in q);xmax=max(v.co.x for v in q)
            lo=min(v.co.y for v in q);hi=max(v.co.y for v in q)
            if (lo>-15.094 and hi<-13.5 and (max(abs(xmin),abs(xmax))<16.60 or (abs(abs(.5*(xmin+xmax))-17.99)<.034 and abs((lo+hi)*.5+14.35)<.084))) or (
                lo>-10.32 and hi<-9.66 and max(abs(xmin),abs(xmax))<17.3):
                rm+=q
        if rm:
            if len(rm)==len(bm.verts):bpy.data.objects.remove(o,do_unlink=True)
            else:
                bmesh.ops.delete(bm,geom=rm,context='VERTS')
                bm.to_mesh(o.data);o.data.update()
        bm.free()

def _plan(x,y,r,z,angle):
    return (x+r*cos(angle),y+r*sin(angle),z)

def _eave(q,base,z1,W,D,w,d,lip,n,material):
    # A cambered four-hip roof. Close the underside around a real open
    # clerestory; curved gutter, tied corners and edge course follow the skin.
    for f in range(4):
        dx,dy=((1,0),(0,1),(-1,0),(0,-1))[f]
        u,v=(W,D) if f%2==0 else (D,W)
        a,b=(w,d) if f%2==0 else (d,w)
        def pt(s,t,h=0):
            xx=(u*(1-t)+a*t)*s;yy=-v+(v-b)*t
            up=lip*(1-t)**2*(abs(s)**4)
            return (xx*dx-yy*dy,xx*dy+yy*dx-.4,base+(z1-base)*(.31*t+.69*t*t)+up+h)
        N=n if not f%2 else int(n*.71)
        seq=[2*i/N-1 for i in range(N+1)]
        for h,m in ((0,material),(-.26,'wood')):
            rows=[[pt(s,t/8,h) for t in range(9)] for s in seq]
            q.strip(m,rows if h==0 else rows[::-1])
        q.strip('jade',[[pt(s,0,-.26),pt(s,0,0)] for s in seq])
        q.pipe('brass',[pt(s,0,-.245) for s in seq],.085,7)
        for k,s in enumerate(seq[:-1]):
            q.pipe('jade' if k else 'gold',[pt(s,t/8,.081) for t in range(9)],.073 if k else .159,6)
            q.P('darkwood',pt(s,.015,-.202),pt(s,.215,-.28),.092,6)
        q.pipe('brass',[pt(s,1,.05) for s in seq],.125,7)
        X,Y,H=pt(-1,0,.12)
        q.pipe('gold',[(X,Y,H),(X*1.012,Y*1.012,H+.126),(X*1.025,Y*1.023,H+.575)],.106,7)
        q.orb('brass',X*1.025,Y*1.023,H+.642,.157,n=9,rings=4)

def _welcome(c):
    _clean(c)
    p=P();q=P()
    # Jiangnan dispensing hall, hand-assembled brackets / warm sliding screens.
    for s in (-1,1):
        for X in (2.89,6.65,10.41,14.17,17.88):
            x=s*X
            p.B('darkwood',x,-10,3.68,.304,.437,6.59)
            p.B('brass',x,-10.244,1.07,.271,.092,.494)
        for j in range(4):
            x=s*(4.77+j*3.76)
            p.B('cream',x,-10,.984,3.67,.307,1.09)
            p.B('wn_ice',x,-9.996,3.735,3.62,.105,4.445)
            p.B('ivory',x,-10,6.388,3.731,.346,1.543)
            for z in (1.602,2.755,4.61,5.839):p.B('darkwood',x,-10.139,z,3.671,.134,.11)
            for i in range(-3,4):
                p.B('wood',x+i*.43,-10.161,3.748,.068,.11,4.21)
            for i in (-1,1):
                for k in (-1,1):
                    xx=x+i*.851
                    p.pipe('wood',[(xx-.83,-10.236,5.256),(xx,-10.236,5.256+k*.522),(xx+.83,-10.236,5.256)],.047,5)
        for X in (5.96,11.94,17.93):
            x=s*X
            p.C('stone',x,-14.35,.616,.599,.475,12,.504)
            p.C('wn_cranberry',x,-14.35,3.271,.311,5.168,16,.279)
            p.C('copper',x,-14.35,.965,.353,.192,12)
            for k in range(3):
                p.B('darkwood',x,-14.35,5.136+k*.321,.923+1.073*k,.443,.214)
                for a in (-1,1):
                    p.B('wood',x+a*(.315+.507*k),-14.35,5.281+.321*k,.31,.69+.371*k,.194)
            p.B('wood',x,-13.159,6.866,.393,6.59,.486)
        for X in (8.92,14.91):
            x=s*X
            p.P('brass',(x,-14.73,5.81),(x,-14.73,5.164),.042)
            p.orb('wn_honey',x,-14.73,4.68,.39,.39,.602,12,7)
            for k in range(6):
                a=pi*k/3
                p.pipe('copper',[(x+.398*cos(a)*sin(pi*i/8),-14.73+.398*sin(a)*sin(pi*i/8),4.68+.601*cos(pi*i/8)) for i in range(9)],.023,5)
            for k in (-1,1):p.C('brass',x,-14.73,4.68+k*.524,.197,.139,12)
            p.C('wn_cranberry',x,-14.73,3.905,.078,.464,8)
    p.B('darkwood',0,-10,5.829,6.16,.686,.441)
    p.B('wn_ice',0,-10,6.572,6.126,.166,1.079)
    p.B('darkwood',0,-14.342,5.771,41.85,.686,.392)
    for y in (-14.,11.9):
        q.B('darkwood',0,y,7.138,38.631,.547,.661)
    for x in (-18.,-12.,-6.,0.,6.,12.,18.):
        q.B('wood',x,-1,7.26,.282,26.23,.416)
    _eave(q,7.342,11.461,22.42,17.19,12.35,5.791,1.92,56,'deep_jade')
    for side in (-1,1):
        q.B('wn_ice',0,side*5.713-.4,12.552,24.741,.164,2.494)
        q.B('wn_ice',side*12.22,-.4,12.552,.161,11.56,2.487)
        for i in range(-12,13):
            q.B('wn_cranberry',i*1.022,side*5.756-.4,12.608,.123,.214,2.51)
        for i in range(-5,6):
            q.B('darkwood',side*12.31,i*1.13-.4,12.604,.22,.144,2.561)
        for z in (11.461,12.335,13.51):
            q.B('wood',0,side*5.773-.4,z,24.925,.216,.176)
            q.B('wood',side*12.373,-.4,z,.209,11.739,.176)
    _eave(q,13.732,18.897,15.73,8.695,9.11,.063,1.47,44,'deep_jade')
    q.pipe('wn_petrol',[(-10.22,-.4,19.933),(-9.838,-.4,19.263),(-9.1,-.4,18.981),(9.1,-.4,18.981),(9.838,-.4,19.263),(10.22,-.4,19.933)],.283,10)
    for s in (-1,1):
        for k in range(5):
            x=s*(9.406+.206*k)
            q.C('brass',x,-.4,19.196+.123*k,.113,.41+.116*k,8,.025)
    _mount(c,p,'Jiangnan clinic | lattice and brackets')
    _mount(c,q,'Jiangnan clinic | two swept tile eaves',True)

def _patisserie(c):
    _clean(c);p=P();q=P()
    # Rue des Roses: scalloped sun cloth, brass relief, bowed bakery windows.
    for s in (-1,1):
        for xx in (5.926,11.914,17.962):
            x=xx*s
            p.prof('wn_petrol',x,-14.35,[(.385,.409),(.537,.367),(.836,.24),(4.724,.175),(5.207,.282),(5.544,.424),(5.829,.433)],12)
            for z in (.97,4.71,5.17):p.C('gold',x,-14.35,z,.291,.118,10)
            for d in (-1,1):
                p.pipe('wn_petrol',[(x+d*1.63*(1-cos(pi*i/20)),-14.35,3.72+1.97*sin(pi*i/20)) for i in range(11)],.089)
                p.R('brass',x+d*.776,-14.36,5.102,.312,.067,16,'Y')
        for i in range(3):
            x=s*(5.326+4.961*i)
            def node(j,h):
                a=(j/10-.5)*1.987
                return (x+2.958*sin(a),-10.039-2.318*(cos(a)-.545),h)
            p.strip('cream',[[node(k,.405),node(k,1.164)] for k in range(11)])
            p.strip('wn_ice',[[node(k,1.164),node(k,5.394)] for k in range(11)])
            for k in range(11):
                p.P('wn_petrol',node(k,1.081),node(k,5.437),.054 if k%2 else .087,7)
            for z in (1.147,4.437,5.365):
                p.pipe('gold',[node(k,z) for k in range(11)],.087,7)
            for k in range(10):
                m='rose' if k%2 else 'linen'
                q.raw(m,[node(k,5.394),node(k+1,5.394),(x+(k-4)*.4962,-9.985,6.976),(x+(k-5)*.4962,-9.985,6.976)],[(0,1,2,3)])
        for xx in (2.845,7.807,12.768,17.738):
            p.B('wn_petrol',s*xx,-10,3.644,.286,.404,6.452)
    p.B('wn_ice',0,-10,6.178,6,.18,1.795)
    p.arch('brass',0,-10.21,4.044,2.76,1.357,.171,.165)
    p.B('wn_petrol',0,-10,6.987,36.83,.61,.256)
    # Projecting striped awning: every panel has a turned hem and drop trim.
    for k in range(36):
        x=-20.25+1.125*k
        m='rose' if k%2 else 'cream'
        p.strip(m,[[(u,-14.159-2.02*sin(i*pi/14),5.724-1.183*(1-cos(i*pi/14))) for u in (x,x+1.125)] for i in range(8)])
        verts=[(x,-16.182,4.554),(x+1.125,-16.182,4.554)]+[(x+.5625+.5625*cos(a),-16.182,4.508-.326*sin(a)) for a in (pi*i/10 for i in range(11))]
        p.raw(m,verts,[tuple(reversed(range(len(verts))))])
        p.P('brass',(x,-14.2,5.655),(x,-16.165,4.478),.042,6)
    # Flat apron transitions continuously into the OPEN oval dome oculus:
    # the dome is not sitting on a hidden rectangular ceiling.
    profiles=[(7.03,21.58,16.21,11),(7.554,21.84,16.39,11),(7.764,21.72,16.23,11),
       (10.877,18.67,13.52,6),(11.013,18.41,13.35,6),(11.54,14.69,11.938,2),
       (12.146,14.604,11.849,2)]
    def point(a,pr):
        z,u,v,n=pr
        d=(abs(cos(a))**n+abs(sin(a))**n)**(-1/n)
        return (u*cos(a)*d,v*sin(a)*d-.53,z)
    A=list(angles(96))
    for k,m in enumerate(('cream','brass','wn_cranberry','gold','limestone','wn_petrol')):
        q.strip(m,[[point(a,profiles[k]),point(a,profiles[k+1])] for a in A],True)
    for a in angles(48):q.pipe('copper',[point(a,r) for r in profiles[2:5]],.086,6)
    def cap(a,t,d=0):
        return (14.613*cos(a)*cos(t),11.861*sin(a)*cos(t)-.53,12.126+8.98*sin(t)+d)
    for i,a in enumerate(angles(32)):
        b=a+pi/16
        q.strip('wn_transom' if i%4 else 'wn_petrol',[[cap(a,j*pi/32),cap(b,j*pi/32)] for j in range(16)])
        q.pipe('brass',[cap(a,j*pi/32,.05) for j in range(16)],.097,8)
    for j in (0,3,7,11,15):q.pipe('gold',[cap(a,j*pi/32,.084) for a in angles(64)],.106,7,True)
    q.C('wn_cranberry',0,-.53,21.11,1.808,.493,16)
    _crown(q,0,-.53,21.403,1.963,4.187,'deep_jade',12)
    q.P('gold',(0,-.53,25.403),(0,-.53,26.37),.083)
    q.orb('gold',0,-.53,26.472,.284,n=12,rings=6)
    for s in (-1,1):
        for j in (-2,-1,0,1,2):
            x=j*7.026;y=s*14.961-.53
            q.B('cream',x,y,8.815,3.028,.71,2.285)
            q.P('wn_petrol',(x,y,8.852),(x,y+s*.52,8.852),1.076,24)
            q.R('brass',x,y+s*.547,8.852,1.107,.157,28,'Y')
            for t in angles(6):
                q.P('brass',(x,y+s*.569,8.852),(x+1.035*cos(t),y+s*.569,8.852+1.035*sin(t)),.046,6)
            q.orb('cream',x,y+s*.62,8.852,.178,n=8,rings=4)
        for x in (-18,18):
            q.B('wn_petrol',x,s*14.44,7.213,.575,.575,.956)
    _mount(c,p,'Rosewater | six bowed shop windows')
    _mount(c,q,'Rosewater | winter garden lantern',True)

def _arc_panel(p,x,y,z,w,h,coat,n=16):
    # Fanlight with a real semicircular perimeter, not a printed texture.
    v=[(x+w*cos(a),y,z+h*sin(a)) for a in (i*pi/n for i in range(n+1))]
    p.raw(coat,v,[tuple(range(n+1))])

def _post(c):
    _drop(c,'WN | Masonry reveals and mullions','ROOF_WN | Storm hips and copper battens')
    # Flemish red-ochre post house. The two ridges, crow-stepped parapets,
    # postal mark and half-round fanlights frame the original moving mail drum.
    for k in range(4):
        p=P();w,d=(16.5,13.) if not k%2 else (13.,16.5)
        spans=[(-w,-3.03),(3.03,w)] if not k else [(-w,w)]
        for A,B in spans:
            n=3 if not k else 6 if k%2 else 7
            dx=(B-A)/n
            for j in range(n):
                x=A+(j+.5)*dx;u=dx*.311
                p.B('terra',x,-d,.969,dx+.012,.424,1.338)
                p.B('stone',x,-d,.582,dx,.539,.525)
                p.B('sandstone',x,-d,1.612,dx,.583,.178)
                p.B('wn_ice',x,-d,3.142,2*u,.105,3.056)
                _arc_panel(p,x,-d,4.63,u,1.265,'wn_transom')
                p.arch('terra',x,-d,4.607,u,1.266,.527,.461,16)
                p.arch('ivory',x,-d-.251,4.607,u,1.253,.158,.121,16)
                # Brickwork spandrel conforms to the voussoirs below.
                for t in (-1,1):
                    p.B('terra',x+t*(dx*.5+u)*.5,-d,3.156,dx*.5-u,.453,3.028)
                    p.B('terra',x+t*(dx*.5+u+.51)*.5,-d,5.503,dx*.5-u-.51,.438,1.832)
                    p.B('cream',x+t*(u+.125),-d-.236,3.117,.161,.114,2.96)
                for a in (pi/6,pi/3,pi/2,2*pi/3,5*pi/6):
                    p.P('brass',(x,-d-.073,4.625),(x+u*cos(a),-d-.073,4.625+1.25*sin(a)),.041)
                for i in range(3):p.B('darkwood',x+(i-1)*u*.521,-d-.078,3.122,.069,.09,3.059)
                for z in (2.746,4.642):p.B('darkwood',x,-d-.079,z,2*u,.113,.146)
                p.strip('terra',[[(x+(u+.508)*cos(a),-d-.167,4.623+1.765*sin(a)),(x+(u+.508)*cos(a),-d-.167,6.523)] for a in (j*pi/16 for j in range(17))])
                p.B('cream',x,-d-.24,6.179,.332,.321,.463)
                p.B('terra',x,-d,7.258,dx+.009,.488,1.819)
                for i in range(5):
                    p.B('ivory',x+(i-2)*dx*.196,-d-.292,7.723,.342,.27,.351)
        for z,h in ((6.571,.193),(8.064,.327)):p.B('cream',0,-d,z,w*2+.97,.743,h)
        if not k:
            p.B('terra',0,-13,7.274,6.183,.49,1.713)
            for s in (-1,1):
                p.B('ivory',s*3.331,-13.095,3.403,.606,.809,6.213)
                p.B('wn_cranberry',s*3.168,-13.538,3.31,.231,.181,6.012)
            p.arch('ivory',0,-13,4.496,2.98,1.526,.392,.49)
            p.strip('terra',[[(3.339*cos(a),-13,4.471+1.929*sin(a)),(3.339*cos(a),-13,6.604)] for a in (j*pi/16 for j in range(17))])
        for s in (-1,1):
            p.B('terra',s*w,-d,4.192,.63,.637,7.789)
            for i in range(10):
                p.B('ivory',s*w,-d-.058,.913+i*.722,1.22 if i%2 else .772,.742,.34)
        _mount(c,p,'Postal house | brick arches',alpha=k*pi/2)
    q=P()
    q.B('darkwood',0,0,8.268,34.051,26.658,.364)
    q.roof('wn_azurite',0,0,[(8.384,14.82,27.71),(8.871,14.41,27.473),(12.295,12.881,15.79),(13.604,12.509,12.105)])
    q.B('copper',0,0,13.52,12.68,12.294,.291)
    for s in (-1,1):
        x=s*11.28
        q.roof('wn_cranberry',x,0,[(8.153,11.835,26.06),(8.512,11.833,26.061),(13.43,.322,26.064)])
        q.B('copper',x,0,13.492,.334,26.114,.316)
        for j in range(-9,10):
            y=j*1.347
            q.pipe('darkwood',[(x-5.881,y,8.615),(x,y,13.582),(x+5.881,y,8.615)],.068)
        for f in (-1,1):
            y=13.246*f
            for j in range(-5,6):
                h=6.129-abs(j)*.949
                q.B('terra',x+j*.992,y,8.111+h*.5,1.004,.566,h)
                q.B('cream',x+j*.992,y,8.132+h,1.122,.74,.199)
            q.P('wn_petrol',(x,y,10.204),(x,y+.332*f,10.204),1.263,28)
            q.R('cream',x,y+.346*f,10.204,1.29,.191,24,'Y')
            for a in angles(8):
                q.P('gold',(x,y+.392*f,10.204),(x+1.2*cos(a),y+.392*f,10.204+1.2*sin(a)),.048,6)
            q.C('copper',x,y,14.601,.165,.845,8,.096)
            q.orb('gold',x,y,15.117,.274,n=9,rings=5)
            q.B('brass',0,y+.17*f,8.568,9.606,.331,.288)
    _mount(c,q,'Postal house | stepped Flemish gables',True)

def _kiln(c):
    _drop(c,'WN | Masonry reveals and mullions')
    # Twin hot-shop shed, braced metal bays, opaque refractory plinths, louvres
    # and large cast arched annealing windows. Existing glass furnaces, ducts,
    # extraction chimneys, open lessons and five sawtooth roof bays remain.
    for k in range(4):
        p=P();w,d=(21,18) if not k%2 else (18,21)
        runs=[(-w,-3.517),(3.517,w)] if k==0 else [(-w,w)]
        for lo,hi in runs:
            n=2 if not k else (4 if k%2 else 5)
            step=(hi-lo)/n
            for j in range(n):
                x=lo+(j+.5)*step
                p.B('stone',x,-d,.926,step,.731,1.258)
                p.B('terra',x,-d,1.793,step,.583,.565)
                p.B('copper',x,-d,2.136,step,.84,.165)
                p.B('wn_bottle',x,-d,4.144,step-.905,.108,4.049)
                _arc_panel(p,x,-d,6.126,step*.5-.496,1.721,'wn_amber',20)
                p.arch('terra',x,-d,6.113,step*.5-.49,1.735,.482,.632,20)
                p.arch('ink',x,-d-.33,6.113,step*.5-.49,1.735,.149,.203,20)
                p.strip('terra',[[(x+step*.5*cos(t),-d+.005,6.073+2.186*sin(t)),(x+step*.5*cos(t),-d+.005,9.631)] for t in (a*pi/20 for a in range(21))])
                for v in range(-3,4):
                    xx=x+v*(step-.972)/8
                    H=6.136+1.717*sqrt(1-(v/4)**2)
                    p.B('ink',xx,-d-.119,(2.097+H)/2,.113,.168,H-2.09)
                for z in (3.175,4.219,5.279,6.142):p.B('ink',x,-d-.119,z,step-.896,.169,.124)
                for v in range(4):
                    p.B('slate',x,-d-.171,8.453+.217*v,step-.861,.375,.146)
                for f in ((-1,1) if not j else (1,)):
                    xx=x+step*.5*f
                    p.B('terra',xx,-d,4.866,.98,1.075,9.131)
                    p.B('slate',xx,-d-.62,4.895,.571,.291,9.174)
                    for z in (1.091,2.146,4.91,6.315,8.227,9.145):
                        p.B('copper',xx,-d-.76,z,.612,.112,.166)
                        for v in (-1,1):p.orb('brass',xx+.186*v,-d-.819,z,.058,n=6,rings=3)
        if not k:
            p.B('terra',0,-d,8.132,6.251,.64,2.913)
            p.B('ink',0,-d-.119,6.562,6.884,.833,.464)
            for i in range(-3,4):p.B('slate',i*.717,-d-.359,7.042,.667,.285,.491)
            for f in (-1,1):
                p.P('copper',(3.776*f,-d-.91,6.389),(5.176*f,-d-.91,9.317),.164,8)
        p.B('ink',0,-d,9.456,w*2+1.211,.921,.409)
        _mount(c,p,'Annealing shop | kiln portals',alpha=k*pi/2)
    q=P()
    # Narrow aluminium flue service bridge and exchange crown caps follow
    # the exhaust centres. Never cover a flue opening with a sealed cylinder.
    for i,x in enumerate((-8.3,8.3)):
        z=24.4+3.48*i
        for a in angles(8):
            q.C('ink',x+.984*cos(a),9.05+.984*sin(a),z+.363,.054,.882,8)
        q.prof('copper',x,9.05,[(z+.721,1.542),(z+.887,1.549),(z+1.493,.682),(z+1.561,.591)],20,caps=False)
        q.R('gold',x,9.05,z+.819,1.562,.076,20)
        for zz in (16.3,17.42):
            q.R('slate',x,9.05,zz,1.989,.093,20)
        q.prof('ink',x,9.05,[(16.13,1.113),(16.144,2.12),(16.282,2.112),(16.282,1.106)],18,caps=False)
        for a in angles(12):
            q.C('slate',x+1.986*cos(a),9.05+1.986*sin(a),16.87,.05,1.185,8)
            q.P('ink',(x+1.168*cos(a),9.05+1.168*sin(a),14.68),(x+1.934*cos(a),9.05+1.934*sin(a),16.142),.093,7)
    q.B('slate',0,9.05,16.173,13.02,1.342,.231)
    for d in (-1,1):
        y=9.05+.641*d
        q.P('copper',(-6.458,y,17.412),(6.458,y,17.412),.067)
        q.P('slate',(-6.458,y,15.81),(6.458,y,15.81),.127)
        for j in range(11):q.C('ink',(j-5)*1.271,y,16.689,.055,1.517,8)
    # External caged ladder terminates at the bridge, not in empty sky.
    for d in (-1,1):
        q.P('ink',(.367*d,9.861,12.283),(.367*d,9.861,17.34),.052)
    for i in range(14):
        z=12.364+i*.284
        q.P('brass',(-.363,9.861,z),(.363,9.861,z),.042)
    _mount(c,q,'Annealing shop | paired flue bridge',True)

def _museum(c):
    _drop(c,'WN | Masonry reveals and mullions','ROOF_WN | Folded wings and ribbed lantern')
    # A living contour map. The exhibition envelope is a pair of asymmetric
    # peaks separated by a soft pass above the train; side cuts display the
    # true profile of every roof rib down to the mullion head.
    def height(x,y):
        g=lambda a,b:math.exp(-a*a-b*b)
        return 11.437+13.53*g((x+12.12)/14.68,(y-4.15)/19.76)+8.26*g((x-17.87)/12.08,(y+6.32)/17.77)+.92*sin(.105*x+.082*y)
    for k in range(4):
        p=P();w,d=(32.,24.) if not k%2 else (24.,32.)
        dx,dy=((1,0),(0,1),(-1,0),(0,-1))[k]
        def H(t):return height(t*dx+d*dy,t*dy-d*dx)-.237
        n=32 if k%2==0 else 24
        for j in range(n):
            a=-w+2*j;b=a+2
            if not k and -4<=a<4:
                bottom=6.544
            else:
                bottom=.31
                p.B('slate',a+1,-d,.457,2.006,.51,.314)
            p.raw('wn_ice',[(a,-d,bottom),(b,-d,bottom),(b,-d,H(b)),(a,-d,H(a))],[(0,1,2,3)])
            p.B('wn_azurite',a,-d,(H(a)+bottom)/2,.134,.177,H(a)-bottom)
            if j%4==0 and (k or abs(a)>=4):
                for t in (-1,1):
                    p.P('cream',(a,-d-.235,.395),(a+t*2.01,-d-.235,H(a+t*2.01)-.101),.178,8)
        if not k:
            # Keep a 6.4-m entrance incl. true depth reveals. Props in the
            # exterior line of plinths keep 3.5 m absolute clearance.
            for f in (-1,1):
                p.B('wn_ice',3.571*f,-24,3.403,.872,.12,6.2)
                p.B('ivory',3.119*f,-24.233,3.429,.293,.687,6.259)
            p.B('wn_azurite',0,-24.19,6.524,8.719,.6,.321)
        p.B('wn_azurite',0,-d,9.962,w*2+.27,.431,.317)
        for y in (-d-.33,):
            p.B('cream',0,y,9.824,w*2+.604,.22,.197)
        _mount(c,p,'Topographic hall | V-truss curtain wall',alpha=k*pi/2)
    q=P()
    def point(i,j,z=0):
        x=-34+2*i
        y=-25.37+j*2.537
        return (x,y,height(x,y)+z)
    for i in range(34):
        shade=('cream','white','ivory','white','wn_ice','wn_transom','wn_ice','white','cream','white','white','cream')[i%12]
        q.strip(shade,[[point(i+1,j),point(i,j)] for j in range(21)])
        q.pipe('brass' if i%6==4 else 'jade',[point(i,j,.077) for j in range(21)],.096,7)
        if i%3==1:
            q.pipe('cream',[point(i,j,-.232) for j in range(21)],.242,8)
        for j in (0,20):
            q.strip('wn_azurite',[[point(k,j,.06),point(k,j,-.638)] for k in (i,i+1)])
    for j in range(0,21,4):
        q.pipe('wn_azurite',[point(i,j,-.302) for i in range(35)],.251,9)
    for s in (-1,1):
        i=0 if s<0 else 34
        q.strip('wn_azurite',[[point(i,j,.026),point(i,j,-.612)] for j in range(21)])
        q.pipe('gold',[point(i,j,.08) for j in range(21)],.107,8)
        for j in range(5):
            # Carbon-fibre tails at either end of the streamlined gallery.
            x=s*(29.324-j*1.231);y=-24.511
            tip=height(x,-24)-.367
            a=(x,y,2.01);b=(x,y,tip);u=(x+s*.611,-26.086,tip-1.477);v=(x-s*.34,-25.03,3.074)
            q.raw('ivory' if j%2 else 'teal',[a,b,u,v],[(0,1,2),(0,2,3)])
            q.P('cream',u,v,.071)
    # No floating old pendant rods: connect them up to the ribs.
    for a in (-1,1):
        for f in (-1,1):
            x=a*17.92;y=f*12.96
            q.P('ink',(x,y,10.16),(x,y,height(x,y)-.046),.069)
    _mount(c,q,'Topographic hall | twin peaks and glass slots',True)

def build():
    _palette()
    updates={}
    for slug,fn,name in (
        ('west-welcome-house',_welcome,'江南药庐式双层起翘青瓦与榫架'),
        ('rosewater-patisserie',_patisserie,'法式冬园铸铁椭圆穹顶与六扇弧橱窗'),
        ('wisp-post',_post,'佛兰德阶梯山墙邮政钟厦'),
        ('wisp-kiln',_kiln,'耐火砖熔炉厂、北光锯齿天窗与排烟联桥'),
        ('wisp-diorama',_museum,'双峰地景展馆、折线斜撑与透光带')):
        c=bpy.data.collections.get('asset__'+slug)
        if c is None or c.get('architecture_revision')==REV:continue
        n=len(c.objects)
        fn(c);c['architectural_language']=name;c['architecture_revision']=REV
        updates[slug]=len(c.objects)-n
    return updates
