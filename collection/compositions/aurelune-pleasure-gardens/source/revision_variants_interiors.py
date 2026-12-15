"""Aurelune / The five houses: distinct exterior structures for a COPY of the park.

Call build() on an assembled scene. The existing metric rooms, access meshes,
stages, ceiling fit-out, transform anchors, fixtures and animations are retained.
Only the designated original *exterior* roof skins are exchanged in the scene.
There is no file IO, no scene reset, no external texture or font dependency.
"""
import bpy
from math import cos,sin,sqrt,pi,tau,atan2
from zone_interiors import _Kit
from park_common import mat

VERSION='five-houses-1'
IDS=('lucent-opera','lucent-ocean','lucent-arcade','social-teahouse','lucent-curio')
RECIPES={
 'lucent-opera':(('ROOF_Opera_Mansard','ROOF_Opera_Lantern','ROOF_Opera_Campanile'),
                 '新古典音乐宫：双层檐廊、铜绿鼓座穹顶、四座通透柱亭和弦琴山花。'),
 'lucent-ocean':(('ROOF_Surf',),'鲸骨玻璃馆：弯曲肋拱、双曲玻璃帆和沿街海浪回廊，保留鲸形风标。'),
 'lucent-arcade':(('ROOF_Arcade_Marquee','ROOF_Arcade_Dome'),
                   '机械游艺工坊：六跨锯齿采光顶、钢桁架、铜齿轮和错层排风塔。'),
 'social-teahouse':(('ROOF_Teahouse_Eaves','ROOF_Teahouse_Ridge','ROOF_Teahouse_Ridge_Crest'),
                     '东方棋茶楼：重檐、斗拱挑梁、翘角瓦垄和通长木格窗。'),
 'lucent-curio':(('ROOF_Souvenir','ROOF_Souvenir_Belfry'),
                 '热气球行栈：彩布曲面伞亭、半圆廊、铆接环梁和系泊气球。')}

def _palette():
    global CREST,FOAM,BELL,FIR,JADE,BLUE,SKIN,ICE,EMBER,SUN,PORT,SILK,PEAR
    CREST=mat('V5_weathered_copper','#39796E',.53,.35)
    FOAM=mat('V5_sea_foam','#B1D8D5',.24,.165)
    BELL=mat('V5_chased_brass','#BC8A49',.68,.25)
    FIR=mat('V5_pinewood','#713E2E',.05,.5)
    JADE=mat('V5_tile_celadon','#1E5455',.28,.27)
    BLUE=mat('V5_lagoon_dark','#12607B',.38,.17)
    ICE=mat('V5_blue_glass','#62C4C9',.16,.15)
    SKIN=mat('V5_dichroic_glass','#359AAA',.20,.14)
    for m,a in [(ICE,.72),(SKIN,.82)]:
        m.diffuse_color=(*m.diffuse_color[:3],a)
        b=m.node_tree.nodes.get('Principled BSDF')
        if b:
            b.inputs['Alpha'].default_value=a
            if b.inputs.get('Coat Weight'):b.inputs['Coat Weight'].default_value=.54
        if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
    EMBER=mat('V5_furnace_enamel','#BD4434',.27,.34)
    SUN=mat('V5_sunflower_enamel','#EE9F3D',.31,.28)
    PORT=mat('V5_cabernet','#882F45',.12,.41)
    SILK=mat('V5_ivory_canvas','#F3D7A5',.05,.62)
    PEAR=mat('V5_warm_opal','#FFC070',roughness=.25,emission=1.42)

def _kit(c,title,roof=True):
    return _Kit(c,('ROOF_' if roof else '')+'V5 '+title,c['anchor_x'],c['anchor_y'])

def _finish(b):
    ob=b.done();ob['variant']=VERSION
    return ob

def _line(b,pts,r,m,k=7):
    for a,d in zip(pts,pts[1:]):b.rod(a,d,r,m,k)

def _quad(b,a,d,f,g,m):
    b.poly([a,d,f,g],[(0,1,2),(0,2,3)],m)

def _polar(u,v,z,r,t,ys=1):
    return u+r*cos(t),v+ys*r*sin(t),z

def _circle(b,u,v,z,r,th,m,n=48,ys=1):
    if ys==1:b.hoop(u,v,z,r,th,m,'Z',n,6)
    else:_line(b,[_polar(u,v,z,r,tau*j/n,ys) for j in range(n+1)],th,m,6)

def _surface(b,u,v,profile,materials,n=48,ys=1,rib=0,trim='brass',th=.09,pleat=0):
    # True meridian profile shell; panels can be detached by material.
    def p(i,j):
        z,r=profile[i]
        return _polar(u,v,z,r*(1+pleat*sin(pi*(j%4)/4)),tau*j/n,ys)
    for j in range(n):
        for i in range(len(profile)-1):
            _quad(b,p(i,j),p(i,j+1),p(i+1,j+1),p(i+1,j),
                  materials[(j//4)%len(materials)])
            if rib and j%rib==0:b.rod(p(i,j),p(i+1,j),th,trim,7)

def _arch(b,u,v,base,rx,rz,th,face='Y',m='cream',n=18):
    pts=[]
    for i in range(n+1):
        t=pi*i/n
        pts.append((u+rx*cos(t),v,base+rz*sin(t)) if face=='Y' else
                   (u,v+rx*cos(t),base+rz*sin(t)))
    _line(b,pts,th,m)

def _opera(c):
    # A low stone cornice and a prism rear fly loft, instead of a single hip.
    b=_kit(c,'Belvedere | limestone cornices and fly loft')
    b.cube(0,0,18.13,82.81,70.84,.31,'darkwood')
    for w,d,z,h,m in [(83.1,71.1,18.43,.42,'ivory'),(83.74,71.72,18.77,.26,'brass'),
                       (83.15,71.12,19.13,.53,'limestone'),(81.8,70.1,19.49,.21,'slate')]:
        b.cube(0,0,z,w,d,h,m)
    for side in (-1,1):
        # Narrow green lead-clad, barrel-vaulted side roofs.
        for j in range(16):
            a=pi*j/16;d=pi*(j+1)/16
            f=lambda t,v:(side*30.3+7.22*cos(t),v,19.55+4.88*sin(t))
            _quad(b,f(a,-23.9),f(a,23.9),f(d,23.9),f(d,-23.9),CREST)
            for v in (-23.9,-16,-8,0,8,16,23.9):b.rod(f(a,v),f(d,v),.101,'copper',6)
        for v in (-23.9,23.9):
            b.poly([f(pi*i/16,v) for i in range(17)],[tuple(range(17))],'ivory')
        if side>0:continue
        for k in (-1,1):
            v=k*34.85
            for z,r,m in ((19.69,.19,'cream'),(20.95,.139,'gold')):
                b.rod((-30.71,v,z),(30.71,v,z),r,m)
            for j in range(49):
                u=(j-24)*1.27
                b.post(u,v,19.58,.18,1.36,'cream',8,.13)
                b.post(u,v,19.89,.235,.479,'ivory',8,.143)
    b.cube(0,27,21.6,40.8,12.6,4.13,'sandstone')
    b.cube(0,27,23.74,41.7,13.56,.34,'gold')
    b.cube(0,27,24.02,41.34,13.11,.29,CREST)
    for i in range(13):
        b.cube((i-6)*3,33.34,21.67,2.34,.19,2.69,'navy')
        b.cube((i-6)*3,33.51,21.67,.13,.24,2.81,'brass')
    _finish(b)
    b=_kit(c,'Belvedere | oval copper cupola and carved drum')
    u,v=0,-2.42
    _surface(b,u,v,[(19.39,23.2),(20.4,22.95),(21.1,21.02),(25.,20.92),(25.4,21.45)],
             ['limestone'],80,.89)
    for i in range(32):
        a=tau*i/32
        x,y,_=_polar(u,v,0,21.17,a,.89)
        b.post(x,y,20.55,.383,4.54,'cream',9,.302)
        b.post(x,y,24.44,.475,.55,'gold',9)
        t=a+pi/32
        x,y,_=_polar(u,v,0,21.06,t,.89)
        ang=pi/2+atan2(sin(t),.89*cos(t))
        b.cube(x,y,22.95,2.66,.26,2.977,'navy',ang)
        b.cube(x,y,22.89,.175,.315,3.07,'gold',ang)
        b.cube(x,y,23.43,2.68,.32,.108,'brass',ang)
    for r,z,m in [(23.09,20.3,'gold'),(21.39,21.11,'cream'),(21.55,25.36,'brass')]:
        _circle(b,u,v,z,r,.232,m,80,.89)
    _surface(b,u,v,[(25.4,21.44),(26.22,21.12),(28.62,20.2),(31.46,17.93),
                     (34.4,13.45),(36.1,8.72),(36.35,4.31)], [CREST,'deep_jade'],80,.89,4,'brass',.166)
    _circle(b,u,v,34.41,13.43,.155,'copper',72,.89)
    b.post(u,v,36.27,4.89,.62,'gold',24,4.53)
    b.post(u,v,36.88,3.49,3.21,'glass',24)
    for j in range(12):
        x,y,_=_polar(u,v,0,3.69,j*pi/6)
        b.post(x,y,36.88,.186,3.17,'cream',8)
    b.post(u,v,40.,4.42,.46,'brass',20)
    b.post(u,v,40.46,4.22,2.11,CREST,20,1.514)
    b.post(u,v,42.54,1.54,1.4,'gold',16,.32)
    b.ball(0,v,44.4,.71,PEAR,12)
    _finish(b)
    for s in (-1,1):
        b=_kit(c,'Belvedere | open rotundas '+str(s))
        for k in (-1,1):
            u,v=s*36,k*30
            b.post(u,v,17.93,6.27,1.84,'cream',24)
            b.post(u,v,19.74,6.36,.48,BELL,24)
            for j in range(12):
                x,y,_=_polar(u,v,0,4.96,j*pi/6)
                b.post(x,y,20.2,.399,5.29,'ivory',10,.282)
                b.post(x,y,24.98,.523,.51,'cream',10)
            b.post(u,v,25.45,5.87,.69,'limestone',24)
            _surface(b,u,v,[(26.11,5.95),(27.34,5.51),(28.76,4.52),(29.8,2.86),(30.2,.6)],
                     [CREST],36,1,3,'gold',.101)
            b.post(u,v,30.19,.76,1.2,'copper',12,.24);b.ball(u,v,31.67,.542,PEAR)
        _finish(b)
    b=_kit(c,'Belvedere | twin arcades and Orpheus pediment',False)
    for s in (-1,1):
        for j in range(4):
            u=s*(14.16+j*4.92)
            _arch(b,u,-38.,10.7,2.42,3.74,.386)
            _arch(b,u,-38.39,10.72,2.417,3.721,.076,m='gold')
            b.cube(u,-38.275,14.75,.593,.779,.981,'limestone')
        for j in range(11):
            u=s*(11.9+j*1.8)
            b.cube(u,-39.68,16.13,.81,.47,.706,'cream')
        for j in range(8):
            y=-24.36+6.96*j
            b.post(s*41.355,y,.204,.823,1.23,'stone',10,.669)
            b.post(s*41.355,y,1.42,.576,15.26,'ivory',10,.423)
            b.post(s*41.355,y,16.54,.56,1.52,'cream',10,.933)
            if j<7:_arch(b,s*41.352,y+3.48,11.42,3.48,4.33,.312,'X','cream')
        _line(b,[(s*.212,-40.06,16.31),(s*1.81,-40.06,16.67),(s*2.66,-40.06,17.89),
                 (s*2.873,-40.06,18.71),(s*3.31,-40.06,19.22)],.193,'gold')
        b.ball(s*3.31,-40.06,19.219,.301,BELL)
    b.rod((-2.86,-40.02,18.73),(2.86,-40.02,18.73),.168,'brass')
    for j in range(-4,5):
        b.rod((j*.442,-40.08,16.36+.12*abs(j)),(j*.442,-40.08,18.73),.038,PEAR,6)
    _finish(b)

def _ocean(c):
    b=_kit(c,'Cetacea | silver lined vault and main whale saddle')
    b.cube(0,0,14.881,80.54,68.63,.219,'navy')
    def pt(u,v):
        wave=(1-u*u)**.61*(1-.86*v*v)**.55
        return (41.32*u+.87*u*(1-v*v),35.22*v+v*(1-u*u)*1.57,
                14.995+(9.937-.64*u+.59*sin(2*pi*u)*sin(pi*v))*wave)
    for i in range(28):
        for j in range(20):
            a,d=pt(i/14-1,j/10-1),pt((i+1)/14-1,j/10-1)
            f,g=pt((i+1)/14-1,(j+1)/10-1),pt(i/14-1,(j+1)/10-1)
            _quad(b,a,d,f,g,[ICE,SKIN,BLUE,SKIN][(i//2+j//5)%4])
            if i%2==0:b.rod(a,g,.082,'copper',6)
            if j%2==0:b.rod(a,d,.284 if j%4==0 else .148,FOAM,8)
    for s in (-1,1):
        for j in range(28):
            a,d=pt(j/14-1,s),pt((j+1)/14-1,s)
            f,g=(d[0],34.04*s,14.85),(a[0],34.04*s,14.85)
            _quad(b,a,d,f,g,ICE)
            b.rod(a,d,.289,'ivory',7);b.rod(a,g,.097,'brass',6)
        _line(b,[pt(s,j/10-1) for j in range(21)],.307,FOAM)
        for j in range(10):
            v=pt(s,j*.2-.9)[1]
            _line(b,[(s*40.22,v,14.74),(s*43.11,v,16.38),(s*42.57,v,18.003),
                     (s*39.18,v,18.99),(s*36.17,v,19.37)],.215,'ivory')
            b.rod((s*41.94,v,15.03),(s*42.537,v,17.987),.12,'gold')
    b.post(0,0,24.58,1.68,.49,BELL,20,.96)
    _finish(b)
    b=_kit(c,'Cetacea | tidal curtain wall and lateral whale ribs',False)
    for s in (-1,1):
        # Clear width at ground kept outside the existing 12 m portal.
        def front(t,q):
            x=10.22+29.69*t
            h=11.07+3.34*(.5+.5*cos(t*2*pi+.34))+1.24*t
            return (s*(x+.78*sin(pi*q)),-35.35-(2.6+1.09*sin(pi*t))*sin(pi*q*.89),.29+q*h)
        for i in range(16):
            for j in range(6):
                u,v=i/16,j/6;U,V=(i+1)/16,(j+1)/6
                a,d,f,g=front(u,v),front(U,v),front(U,V),front(u,V)
                _quad(b,a,d,f,g,[SKIN,ICE,BLUE,ICE][(i//2+j//3)%4])
                b.rod(a,g,.157 if i%2==0 else .063,'cream' if i%2==0 else 'brass',6)
                if j in (0,2,4):b.rod(a,d,.125 if not j else .069,'gold' if not j else FOAM,6)
                if j==5:b.rod(g,f,.268,'ivory',8)
        _line(b,[front(1,j/6) for j in range(7)],.17,'cream')
        for i in range(9):
            u=i/8;p=front(u,1)
            b.rod(p,(p[0],-34.18,14.72),.206,FOAM)
            x,y,z=front(u,0);b.post(x,y,.13,.49,.71,'stone',12,.368)
        for j in range(11):
            v=-32.24+j*6.448
            q=[(s*(40.65+(2.91 if s>0 else 1.06)*sin(pi*k/8)),v+.63*sin(k*pi/8),.29+14.62*k/8) for k in range(9)]
            _line(b,q,.263,'ivory')
            b.post(s*40.65,v,.155,.638,.72,'stone',9,.491)
            if j<10:
                for k in (2,5,7):
                    a=q[k];b.rod(a,(a[0],a[1]+6.448,a[2]),.113,'brass')
        # Blue fins rise over the street-side canopy, not across its sign or doors.
        _line(b,[(s*12.4,-37.2,13.2),(s*8.2,-38.73,12.41),(s*4.9,-39.24,12.12),
                 (s*2.1,-39.29,12.5),(0,-39.33,13.41)],.31,FOAM)
    _finish(b)

def _gear(b,u,y,z,r,m,n):
    # Hollow, toothed gear; both side webs, outer ring and bore wall are built.
    def P(k,v,a):return (u+r*k*cos(a),y+v,z+r*k*sin(a))
    for j in range(n*4):
        a=j*tau/(4*n);d=(j+1)*tau/(4*n)
        r0=1 if j%4 in (1,2) else .879
        r1=1 if (j+1)%4 in (1,2) else .879
        for h in (-.417,.417):
            _quad(b,P(.66,h,a),P(r0,h,a),P(r1,h,d),P(.66,h,d),m)
        for p,q in ((r0,r1),(.66,.66)):
            _quad(b,P(p,-.417,a),P(p,.417,a),P(q,.417,d),P(q,-.417,d),m)
    for j in range(8):
        t=tau*j/8
        b.rod(P(.12,0,t),P(.694,0,t),r*.059,m,8)
        b.ball(*P(.77,.47,t),r*.039,'cream',8,4)
    b.rod((u,y-.53,z),(u,y+.53,z),r*.262,m,16)
    b.rod((u,y-.63,z),(u,y+.71,z),r*.147,'ink',12)
    b.hoop(u,y+.473,z,r*.696,r*.022,'brass','Y',40)

def _arcade(c):
    b=_kit(c,'Gearworks | daylight sawtooth monitor hall')
    b.cube(0,0,11.833,84.96,48.61,.156,'navy')
    for j in range(6):
        x=-42.6+j*14.2
        h=16.01+[.46,1.26,2.77,2.77,1.26,.46][j]
        def p(i,v):return ((x,x+10.86,x+14.2)[i],v,(11.902,h,11.902)[i])
        for k in range(10):
            y=-24.89+4.978*k;d=y+4.978
            _quad(b,p(0,y),p(1,y),p(1,d),p(0,d),EMBER if j%2 else 'terra')
            _quad(b,p(1,y),p(2,y),p(2,d),p(1,d),SKIN if k%2 else BLUE)
            for i in range(2):b.rod(p(i,y),p(i+1,y),.118,'brass',6)
        for y in (-24.75,24.75):
            b.poly([p(i,y) for i in range(3)],[(0,1,2)],'slate')
            _line(b,[p(i,y) for i in range(3)],.326,SUN)
            for k in range(5):
                X=x+1.26+2.068*k
                b.post(X,y*1.004,11.91,.108,(h-11.91)*(X-x)/10.86,'brass',6)
        b.rod(p(1,-24.95),p(1,24.95),.266,'ink',9)
        for i in range(1,4):
            x0=x+i*2.715;z0=11.905+(h-11.902)*i*.25
            b.rod((x0,-24.91,z0),(x0,24.91,z0),.083,'copper',6)
    for s in (-1,1):
        for j in range(2):
            x=s*(32.4+j*4.56);v=-15.31+j*2.17;h=25.83-4.946*j+(s+1)*1.18
            b.post(x,v,12,1.941,h-12,EMBER if j else 'ink',16,1.52)
            for k in range(4):b.post(x,v,h-.91-1.176*k,1.76,.306,BELL if k%2 else SUN,16)
            b.post(x,v,h-.08,1.98,.69,'ink',16)
            b.post(x,v,h+.61,1.47,.16,'navy',16)
            for k in range(8):
                t=k*pi/4
                b.post(x+1.412*cos(t),v+1.412*sin(t),h+.64,.071,1.31,'brass',7)
            b.post(x,v,h+1.928,2.12,.69,SUN,16,.643)
    _finish(b)
    b=_kit(c,'Gearworks | exposed drive wheels and bridge truss')
    for v in (-24.74,24.74):
        b.cube(0,v,12.04,85.16,.659,.496,'ink')
        for z in (12.27,14.01):b.cube(0,v+.15, z,85.381,.271,.226,SUN)
        for j in range(38):
            a=-42.574+j*2.24
            b.rod((a,v+.137,12.283 if j%2 else 13.998),(a+2.24,v+.137,13.998 if j%2 else 12.283),.108,'ivory')
    for u,v,z,r,m,n in [(-4.66,26.37,18.88,7.36,SUN,20),(6.64,26.77,17.21,4.78,EMBER,13)]:
        b.rod((u,22.79,z),(u,v+.22,z),.66,'ink',12)
        for k in (-1,1):b.rod((u,25.36,z),(u+k*4.72,24.57,12.12),.292,'ink',8)
        _gear(b,u,v,z,r,m,n)
    _finish(b)
    b=_kit(c,'Gearworks | piston colonnade and shop bays',False)
    for s in (-1,1):
        for j in range(6):
            x=s*(10.57+j*6.262)
            b.post(x,25.27,.149,.694,1.44,'ink',10)
            b.post(x,25.27,1.538,.519,10.624,EMBER,10,.355)
            for z in (1.52,2.27,8.22,8.69,11.37):b.post(x,25.27,z,.633,.151,SUN,10)
            if j<5:
                b.cube(x+s*3.131,25.78,8.29,6.277,2.6,.212,SUN)
                for d in (0,1):
                    xx=x+s*(.611+d*5.04)
                    b.rod((xx,24.93,6.396),(xx,26.88,8.264),.091,'ink')
                for i in range(6):b.ball(x+s*(.63+1.023*i),27.044,8.17,.164,PEAR,8,4)
        for j in range(7):
            u=s*42.644;v=-21+j*7
            b.post(u,v,.14,.59,11.88,'ink',8,.353)
            for z in (1.72,5.72,9.72):b.post(u,v,z,.592,.194,SUN,8)
            if j<6:b.rod((u,v,2.234 if j%2 else 9.48),(u,v+7,9.48 if j%2 else 2.234),.226,EMBER)
    _finish(b)

def _flying(b,span,depth,base,high,neck,steps,upper=False):
    # Slightly concave tile courses, rising corner rafters and four hip spines.
    # At the upper level the hip spines converge on a long straight beam.
    def ring(q,t,s,front):
        a=span-(span-neck)*(q**1.16)
        d=depth-(depth*(.975 if upper else .658))*q
        z=base+high*(q**1.64)+(1.52 if upper else 1.78)*(abs(t)**5)*(1-q)**2
        return (t*a,s*d,z) if front else (s*a,t*d,z)
    for front in (True,False):
        N=steps if front else int(.58*steps)
        for s in (-1,1):
            for i in range(N):
                a=-1+2*i/N;d=-1+2*(i+1)/N
                for j in range(6):
                    t=j/6;r=(j+1)/6
                    A,B,C,D=ring(t,a,s,front),ring(t,d,s,front),ring(r,d,s,front),ring(r,a,s,front)
                    if (s>0)==front:_quad(b,A,D,C,B,JADE if i%4 else 'deep_jade')
                    else:_quad(b,A,B,C,D,JADE if i%4 else 'deep_jade')
                    b.rod(A,D,.065 if i%4 else .094,'teal' if i%4 else CREST,6)
                    if not j:
                        b.rod(A,B,.112,'brass')
                        x,y,z=A;b.ball(x,y,z-.037,.112,CREST,7,4)
                    if j==5:b.rod(C,D,.14,'gold')
            if front:
                for d in (-1,1):
                    pts=[ring(k/6,d,s,True) for k in range(7)]
                    _line(b,pts,.152,'brass')
                    x,y,z=pts[0]
                    _line(b,[(x,y,z),(x+d*.17,y+s*.08,z+.33),
                           (x+d*.235,y+s*.066,z+.89)],.122,CREST)
                    b.ball(x+d*.235,y+s*.066,z+.91,.132,'gold')
                    b.post(x-d*.45,y-s*.38,z-1.17,.032,.898,'copper',6)
                    b.ball(x-d*.45,y-s*.38,z-1.23,(.145,.145,.188),BELL,8,5)
    b.cube(0,0,base+high-.009,neck*2,depth*(.05 if upper else .684),.101,JADE)

def _teahouse(c):
    b=_kit(c,'Song | reclaimed timber clerestory and turned hip tiles')
    b.cube(0,0,6.461,37.99,20.61,.177,'darkwood')
    _flying(b,20.25,12.01,6.601,2.83,13.7,48)
    b.cube(0,0,10.133,26.79,7.84,1.635,FIR)
    for s in (-1,1):
        for j in range(12):
            u=(j-5.5)*2.212
            b.cube(u,s*3.955,10.134,1.971,.126,1.26,'mint')
            for i in range(-2,3):b.cube(u+i*.373,s*4.05,10.15,.067,.1,1.269,'darkwood')
            for z in (9.816,10.437):b.cube(u,s*4.056,z,2.08,.112,.064,'wood')
        for j in range(4):
            v=(j-1.5)*1.864
            b.cube(s*13.45,v,10.12,.167,1.51,1.3,'mint')
            for i in range(-2,3):b.cube(s*13.576,v+.267*i,10.12,.088,.06,1.33,FIR)
        b.cube(0,s*4.016,10.929,27.633,.43,.265,'brass')
    _flying(b,15.021,6.221,11.019,3.997,9.38,40,True)
    _line(b,[(-10.558,0,16.148),(-10.113,0,15.39),(-8.671,0,15.108),
             (8.671,0,15.108),(10.113,0,15.39),(10.558,0,16.148)],.256,CREST)
    for s in (-1,1):
        b.ball(10.558*s,0,16.211,.27,'gold')
        for j in range(4):
            b.post(s*(7.16+j*.481),0,15.091,.145,.41+j*.085,BELL,8,.105)
    _finish(b)
    b=_kit(c,'Song | bracket sets and cloud fret windows',False)
    for s in (-1,1):
        for u in (-18.268,-13.263,-8.125,-3.28,3.28,8.125,13.263,18.268):
            # Existing enamel sign is at x=0, y=-10.82. Keep its face clear.
            b.post(u,s*10.394,.14,.309,5.748,FIR,10,.229)
            b.post(u,s*10.394,.14,.408,.468,'limestone',10,.341)
            for i in range(3):
                z=5.31+.391*i
                b.cube(u,s*(10.432+.091*i),z,.66+i*.57,.436,.207,FIR)
                b.cube(u,s*(10.48+.136*i),z+.162,.263,1.038+.481*i,.19,CREST)
                for d in (-1,1):
                    b.cube(u+d*(.26+.284*i),s*(10.433+.091*i),z+.157,.183,.413,.216,'wood')
            b.post(u,s*10.394,5.044,.324,.12,'gold',9)
        for d in (-1,1):
            for u in (5.58,10.75,15.92):
                U=u*d
                for z in (1.69,2.27,3.407,3.991):
                    b.cube(U,s*10.62,z,3.88,.083,.071,FIR)
                for j in range(-3,4):
                    b.cube(U+j*.544,s*10.63,2.84,.055,.084,2.33,FIR)
                    for z in (1.99,3.69):
                        b.cube(U+j*.544,s*10.682,z,.227,.041,.234,'gold')
        for j in range(4):
            y=(j-1.5)*4.373;u=s*19.017
            b.cube(u,y,3.113,.162,4.29,5.77,'ivory')
            b.rod((u,y,3.179),(u+s*.104,y,3.179),1.574,JADE,24)
            b.hoop(u+s*.157,y,3.179,1.569,.121,FIR,'X',32)
            for k in range(-4,5):
                h=sqrt(1.552**2-(.313*k)**2)
                b.cube(u+s*.188,y+.313*k,3.179,.049,.047,2*h,'lightwood')
            b.cube(u+s*.216,y,3.179,.073,3.081,.071,'wood')
    _finish(b)

def _curio(c):
    # A Moorish arcaded balloon exchange; the full podium follows the room
    # perimeter. Three independent canvas cupolas replace the long gable roof.
    b=_kit(c,'Aerostat | frilled bazaar and triple silk domes')
    b.cube(0,0,9.595,35.03,49.04,.255,'wood')
    b.cube(0,0,9.83,35.64,49.62,.284,'teal')
    b.cube(0,0,10.024,35.27,49.21,.122,'brass')
    for y,r,z in ((-15.34,8.91,14.79),(.15,12.779,18.26),(16.31,8.16,14.61)):
        ys=.756 if abs(y)>3 else .659
        _surface(b,0,y,[(10.063,r),(10.77,r*.983),(z-1.955,r*.796),
                       (z-.652,r*.483),(z,r*.182)], [PORT,SILK,'teal',SILK],64,ys,4,'gold',.088,.031)
        _circle(b,0,y,10.329,r,.15,'brass',64,ys)
        b.post(0,y,z-.078,r*.213,.614,BELL,16,r*.196)
        if abs(y)>3:
            b.post(0,y,z+.496,1.15,1.61,'gold',10,.061)
            b.ball(0,y,z+2.167,.289,PEAR)
    for s in (-1,1):
        b.cube(s*15.832,0,10.33,2.28,48.54,.591,CREST)
        for j in range(19):
            y=-23.088+j*2.561
            b.post(s*15.88,y,10.342,.171,.898,'brass',9)
            b.ball(s*15.88,y,11.26,.273,PEAR,9,4)
            if j:b.rod((s*15.88,y-2.561,11.174),(s*15.88,y,11.174),.096,BELL)
    _finish(b)
    b=_kit(c,'Aerostat | tethered striped balloon finial')
    y=.15
    b.post(0,y,18.692,1.91,1.493,'wood',12,2.274)
    for z in (19.21,20.16):b.hoop(0,y,z,2.094 if z<20 else 2.293,.134,'brass')
    for i in range(12):
        t=i*pi/6
        b.rod(_polar(0,y,19.864,2.191,t),_polar(0,y,23.638,4.481,t),.079,'gold',6)
    _surface(b,0,y,[(21.486,1.48),(22.764,3.67),(24.447,5.758),(27.539,7.339),
                    (30.09,7.181),(32.846,5.71),(34.402,3.629),(35.161,1.038)],
             [PORT,SILK,'teal',SILK],48,1,4,'brass',.076,.039)
    b.post(0,y,35.093,1.178,.352,'brass',12,.779)
    b.post(0,y,35.429,.114,2.245,'brass',7)
    b.poly([(0,y,37.514),(2.764,y+.434,37.221),(4.5,y-.533,36.78),
            (2.139,y+.214,36.474),(0,y,36.538)],[(0,1,3,4),(1,2,3)],PORT)
    _finish(b)
    b=_kit(c,'Aerostat | garden arcade and fluted corner pavilions',False)
    for s in (-1,1):
        for d in (-1,1):
            x=17.165*s;y=23.64*d
            b.post(x,y,.147,.77,.679,'limestone',10,.676)
            b.post(x,y,.82,.521,8.96,'teal',12,.438)
            for z in (1.15,6.42,8.872):b.post(x,y,z,.622,.196,'brass',12)
        for j in range(8):
            y=(j-3.5)*5.836
            u=s*18.33
            b.post(u,y,.145,.514,.716,'stone',10,.413)
            b.post(u,y,.85,.28,7.77,'ivory',10,.212)
            b.post(u,y,8.212,.533,.545,'gold',10,.583)
            if j<7:
                _arch(b,u,y+2.918,5.521,2.918,3.138,.236,'X',PORT)
                _arch(b,u+s*.148,y+2.918,5.521,2.918,3.404,.078,'X','gold')
                b.rod((u,y+2.918,8.71),(u,y+2.918,7.936),.05,'gold')
                b.ball(u,y+2.918,7.814,(.235,.233,.369),PEAR,9,6)
        b.cube(s*17.929,0,9.216,2.095,46.216,.722,CREST)
        for j in range(8):
            y=(j-3.5)*5.836;b.rod((s*17.2,y,9.633),(s*18.617,y,9.404),.127,'brass')
    _finish(b)

def build():
    """Idempotent. Returns the IDs actually redesigned in this scene."""
    applied=[]
    _palette()
    for key,fn in zip(IDS,(_opera,_ocean,_arcade,_teahouse,_curio)):
        c=bpy.data.collections.get('asset__'+key)
        if c is None or c.get('exterior_variant')==VERSION:continue
        prefixes,caption=RECIPES[key]
        old=[o for o in c.objects if o.name.split('.')[0] in prefixes]
        if not old:raise RuntimeError('Missing previous exterior for '+key)
        fn(c)
        for o in old:
            if len(o.users_collection)!=1 or o.animation_data or o.parent:
                raise RuntimeError('External or moving element in static roof '+o.name)
            bpy.data.objects.remove(o,do_unlink=True)
        c['exterior_variant']=VERSION;c['variant_description']=caption
        c['description']=c.get('description','').rstrip('。')+'。'+caption
        applied.append(key)
    return applied
