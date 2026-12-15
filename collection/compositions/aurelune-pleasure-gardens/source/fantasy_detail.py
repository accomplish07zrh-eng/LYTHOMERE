"""Close-view pass for the Wonder Gardens. Built on the original collection pivots.
The additions are local meshes, not a second version of the park. No new facility
counts, proxy backdrops, pre-baked photo planes or camera-dependent billboards.
"""
from zone_fantasy import Work,TAU,seq,point
from park_common import *
from math import sqrt, atan2
from random import Random

CAMERAS={
    'palace':((-229,161,32),(-270,283,32),32),
    'throne':((-270,292.73,3.14),(-270,311.4,7.23),25),
    'portico':((-265.2,226,4.5),(-270,256,13.6),24),
    'carousel':((-337.3,168.1,5.25),(-321,192,6.6),29),
}
def _palette():
    # Dielectric inlays and satin glints. The same colors survive the GLB tier.
    for k,c,r,t,e in [
        ('wg_lapis','#203950',.33,.20,0),('wg_night','#233849',.43,.24,0),
        ('wg_azure','#295B76',.37,.18,0),('wg_enamel','#477F81',.33,.2,0),
        ('wg_plum','#733640',.83,.02,0),('wg_velvet','#954751',.74,0,0),
        ('wg_oxblood','#AF595D',.75,.06,0),('wg_merino','#E2C6A5',.68,.02,0),
        ('wg_alabaster','#E5D4BA',.61,0,0),('wg_slate','#78878C',.66,.03,0),
        ('wg_ashlar','#D1BB9B',.68,.02,0),('wg_stone','#C3AC90',.72,0,0),
        ('wg_orichalcum','#CC9648',.31,.63,0),('wg_palegold','#E7BC6C',.26,.51,0),
        ('wg_sunset','#FFB36C',.3,.05,1.1),('wg_moon','#FFE3AC',.33,.12,1.85),
        ('wg_twilight','#4FA4AA',.26,.13,.36),('wg_skyglass','#8BC1C5',.21,.16,.45),
        ('wg_honey','#D9944D',.62,.02,0),('wg_blush','#F7C9BB',.65,0,0),
        ('wg_boxwood','#436E5F',.76,0,0),('wg_cornflower','#7B86AA',.61,0,0)]:
        mat(k,color=c,roughness=r,metallic=t,emission=e)

def _burst(o,x,y,z,r,m='gold',n=8,ang=0,depth=.045,flat=False,q=.36):
    pts=[((r if j%2==0 else r*q)*cos(t+ang),(r if j%2==0 else r*q)*sin(t+ang)) for j,t in enumerate(seq(2*n))]
    if flat:o.extrude(pts,z-depth*.5,z+depth*.5,m,'xy',0,x,y)
    else:o.extrude([(x+u,z+v) for u,v in pts],y-depth*.5,y+depth*.5,m)
def _line(o,p,q,b,m,n=6):o.rod(p,q,b,m,n)
def _arc(o,x,y,z,r,s=0,a=TAU,w=.06,m='gold',n=24,ry=1,flat=False):
    pts=[(x+r*cos(t),y+r*ry*sin(t),z) if flat else (x+r*cos(t),y,z+r*ry*sin(t)) for t in (s+a*j/n for j in range(n+1))]
    o.line(pts,w,m,6)
def _lamp(c,label,p,aim,power,hue,width):
    l=bpy.data.lights.new('WG • '+label,'AREA')
    l.energy=power;l.shape='DISK';l.size=width;l.color=hue
    obj=bpy.data.objects.new(l.name,l);c.objects.link(obj)
    obj.location=p;obj.rotation_euler=(Vector(aim)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    obj['purpose']='Render light aimed from the authored architectural fixture'
    return obj

def _curtain(o,u0,u1,y,z0,z1,amp,folds,co,side=0):
    """Folded fabric with a gathered waist; hemline sampled from the same surface."""
    rows=10;cols=folds*6;n=cols+1
    def pt(i,j):
        u=i/cols;v=j/rows
        gather=math.exp(-((v-.3)*4.2)**2)
        x=u0+(u1-u0)*u +side*1.22*gather*((1-u) if side>0 else u)
        z=z0+(z1-z0)*v+.17*cos(u*TAU*folds)*(1-v)**5
        return (x,y+amp*(1-.65*gather)*cos(u*TAU*folds)-.14*sin(pi*v),z)
    vs=[pt(i,j) for j in range(rows+1) for i in range(cols+1)]
    fs=[(i+j*n,i+j*n+1,i+(j+1)*n+1,i+(j+1)*n) for j in range(rows) for i in range(cols)]
    o.form(vs,fs,co,True)
    for i in (0,cols):o.line([pt(i,j) for j in range(rows+1)],.054,'wg_palegold')
    for j in (0,3):o.line([pt(i,j) for i in range(cols+1)],.071 if j==3 else .044,'wg_palegold')
    for i in range(2,cols,6):
        x,q,z=pt(i,0);o.rod((x,q,z),(x,q,z-.25),.037,'wg_palegold',6,.088)

def _royal_frieze(c):
    """North backdrop: carved orrery, gathered stage velvet and astral canopy."""
    x,y=-270,305.3
    o=Work(c,'Solstice • midnight apse',x,y)
    o.block(0,9.54,9.91,20.95,.43,18.74,'wg_night')
    for s in (-1,1):
        o.block(8.84*s,9.22,9.7,2.84,.29,18.25,'wg_azure')
        for u in (7.4,10.29):
            o.block(s*u,9.03,9.54,.18,.23,17.87,'wg_orichalcum')
        _curtain(o,-7.5 if s<0 else 3.35,-3.35 if s<0 else 7.5,8.52,1.23,17.49,.28,5,'wg_velvet',s)
        for j in range(8):
            z=2.74+j*1.89
            _burst(o,s*8.86,8.97,z,.56 if j%2 else .33,'wg_sunset' if j%3==0 else 'brass',4,pi*.5)
            o.orb(s*8.86,8.95,z,.124,.13,.14,'wg_moon',8,4)
    for z,w,h,col in ((.94,20.76,.49,'wg_stone'),(1.26,20.99,.18,'wg_palegold'),(16.77,20.46,.25,'wg_orichalcum'),(17.11,21.21,.39,'wg_alabaster'),(17.48,21.56,.28,'wg_palegold'),(18.5,20.75,.27,'wg_orichalcum')):
        o.block(0,8.91,z,w,.73,h,col)
    for u in range(-9,10):
        o.block(u,8.64,17.94,.43,.68,.4,'wg_alabaster')
    for j in range(3):
        u=-4.4+4.4*j
        p=[(u-2.18+4.36*k/22,8.05-.76*sin(pi*k/22),16.83-1.78*sin(pi*k/22)) for k in range(23)]
        for i in range(22):
            a,b=p[i:i+2]
            o.form([a,b,(b[0],8.01,17.02),(a[0],8.01,17.02)],[(0,1,2,3)],'wg_velvet' if j%2 else 'wg_oxblood')
        o.line(p,.086,'wg_palegold')
        for i,v in enumerate(p[1::2]):o.orb(v[0],v[1],v[2]-.09,.092,.092,.133,'wg_palegold',7,4)
    o.finish()
    o=Work(c,'Solstice • jewelled sun atlas',x,y+8.34,10.62)
    # The front of the relief faces south.
    o.rod((0,.93,0),(0,.45,0),4.6,'wg_lapis',64)
    o.rod((0,.45,0),(0,.3,0),3.54,'wg_azure',56)
    for r,z,w,col in ((4.56,.42,.095,'wg_orichalcum'),(4.25,.4,.055,'wg_palegold'),(3.48,.27,.069,'wg_palegold'),(2.18,.29,.047,'wg_orichalcum'),(1.37,.21,.078,'wg_palegold')):
        _arc(o,0,z,0,r,w=w,m=col,n=56)
    for i,t in enumerate(seq(24)):
        u,v=cos(t),sin(t)
        o.rod((3.69*u,.27,3.69*v),(4.09*u,.27,4.09*v),.05 if i%2 else .084,'wg_palegold',7)
        if i%2==0:
            _burst(o,2.86*u,.19,2.86*v,.37,'wg_moon',4,t)
            o.orb(4.52*u,.35,4.52*v,.148,.148,.148,'wg_moon' if i%4 else 'wg_twilight',8,4)
    _burst(o,0,.12,0,3.29,'wg_orichalcum',12,pi/12,.072,q=.28)
    _burst(o,0,.04,0,2.56,'wg_palegold',8,pi/4,.08,q=.39)
    _burst(o,0,-.04,0,1.97,'wg_moon',4,0,.11,q=.31)
    o.orb(0,-.12,0,.72,.32,.72,'wg_enamel',18,9)
    _burst(o,0,-.46,0,.5,'wg_moon',8,pi/8)
    # A few small constellations outside the central seal.
    for s in (-1,1):
        o.line([(s*1.6,.73,4.31),(s*2.36,.73,4.81),(s*2.77,.73,5.69),(s*1.2,.73,5.99)],.026,'wg_palegold')
        for u,v in ((1.6,4.31),(2.36,4.81),(2.77,5.69),(1.2,5.99)):o.orb(s*u,.72,v,.084,.07,.084,'wg_moon',7,4)
    o.finish()

def _chair_detail(c):
    x,y=-270,305.3
    o=Work(c,'Solstice • throne carving',x,y)
    o.extrude([(-1.86,5.94),(1.86,5.94),(1.09,6.84),(0,7.58),(-1.09,6.84)],6.94,7.41,'wg_orichalcum')
    o.extrude([(-1.44,6.06),(1.44,6.06),(0,7.3)],6.85,6.96,'wg_lapis')
    _burst(o,0,6.78,6.53,.544,'wg_moon',6,pi*.5)
    for s in (-1,1):
        u=1.76*s
        o.rod((u,6.96,2.04),(u,6.96,6.44),.129,'wg_palegold',10)
        o.orb(u,6.96,6.61,.24,.24,.34,'wg_palegold',9,6)
        o.rod((u,6.96,6.75),(u,6.96,7.26),.147,'brass',9,.014)
        o.block(s*1.61,6.07,3.51,.47,2.09,.105,'wg_palegold')
        o.orb(s*1.61,4.95,3.36,.29,.34,.32,'wg_orichalcum',12,6)
        o.orb(s*1.61,4.69,3.36,.13,.14,.15,'wg_twilight',10,6)
        o.rod((s*1.61,5.02,1.83),(s*1.61,5.02,3.28),.16,'wg_palegold',10,.098)
        o.line([(s*1.51,6.58,3.1),(s*1.51,6.58,5.88),(s*.33,6.59,6.06)],.046,'wg_palegold')
    for j in range(4):
        for k in range(-2,3):
            v=k*.543+(.264 if j%2 else 0)
            if abs(v)<.85 and j>1:continue
            o.orb(v,6.634,3.36+j*.67,.074,.095,.074,'wg_palegold',7,4)
    for u in (-1.52,-.98,-.49,0,.49,.98,1.52):
        o.orb(u,5.13,2.61,.115,.096,.118,'wg_palegold',7,4)
    o.block(0,5.15,1.94,3.21,.23,.21,'wg_palegold')
    o.block(0,5.09,2.08,2.96,.19,.09,'wg_plum')
    for i in range(4):
        zz=.805+.33*i;w=12-.55*i;d=6.28-.72*i;front=5.74-d*.5
        o.block(0,front-.03,zz-.054,w+.075,.14,.089,'wg_palegold')
        for s in (-1,1):
            o.block(s*(w*.5-.03),5.74,zz-.054,.154,d,.089,'wg_palegold')
        # The embroidered path continues across the four risers.
        o.block(0,front-.106,zz-.156,3.41,.052,.318,'wg_velvet')
        o.block(0,front+.149,zz+.012,3.41,.423 if i<3 else .68,.025,'wg_velvet')
        o.block(0,front-.143,zz-.035,3.59,.062,.047,'wg_palegold')
        for s in (-1,1):
            o.block(s*1.56,front-.134,zz-.156,.081,.052,.318,'wg_palegold')
            o.block(s*1.56,front+.149,zz+.031,.081,.425,.018,'wg_palegold')
    o.finish()
    o=Work(c,'Solstice • runner and lapidary',x,y)
    for s in (-1,1):
        for side in (.0,.22):
            o.block(s*(2.76-side),-3.78,.586,.058,12.17,.022,'wg_palegold')
        for i in range(14):
            u=s*2.64;v=-9.55+i*.872
            o.block(u,v,.594,.14,.14,.021,'wg_palegold',pi*.25)
        for j in range(8):
            u=3.66+j*.919
            if u>10.36:continue
            for i in range(18):
                v=-8.84+i*.997
                if u<6.18 and v>2.1:continue
                col='wg_alabaster' if (j+i)%2 else 'limestone'
                o.block(s*u,v,.525,.91,.984,.028,col)
                if j%3==1 and i%3==1:
                    _burst(o,s*u,v,.547,.37,'wg_enamel',4,pi/4,.018,True)
    for i in range(3):
        v=-7.85+i*3.96
        _burst(o,0,v,.589,1.53,'wg_palegold',8,0,.022,True)
        _burst(o,0,v,.603,1.19,'wg_velvet',8,0,.015,True)
        o.band(0,v,.589,1.01,.044,.02,'wg_palegold',32)
        _burst(o,0,v,.617,.65,'wg_merino',4,pi*.25,.015,True)
    o.finish()

def _lancet(c,x,y,z,angle,index):
    """A jewel-inlaid wall panel; not a door or a false walk-through aperture."""
    o=Work(c,'Solstice • cloisonné landscape '+str(index),x,y,z,angle)
    rr=1.65;h=5.29
    p=[(-rr,0),(rr,0)]+[(rr*cos(pi*i/16),h+rr*sin(pi*i/16)) for i in range(17)]
    o.extrude(p,-.081,.036,'wg_lapis')
    for s in (-1,1):o.block(s*rr,-.126,h*.5,.11,.16,h,'wg_palegold')
    _arc(o,0,-.125,h,rr,0,pi,.072,'wg_palegold',22)
    for r,m in ((1.41,'wg_orichalcum'),(.89,'wg_moon')):
        _arc(o,0,-.214,4.66,r,w=.041,m=m,n=24)
    for j in range(12):
        t=j*pi/6
        _burst(o,1.17*cos(t),-.236,4.66+1.17*sin(t),.164,'wg_palegold',4,t)
    o.rod((0,-.17,4.66),(0,-.223,4.66),.73,'wg_twilight' if index%2 else 'wg_sunset',24)
    _burst(o,0,-.271,4.66,.63,'wg_moon',6,pi/6)
    for i,m in enumerate(('wg_skyglass','wg_twilight','wg_azure')):
        ridge=[(-1.54+j*3.08/9,2.72-i*.57+.39*sin(j*1.1+i*1.7+.25*index)) for j in range(10)]
        o.extrude([(-1.54,.13),(1.54,.13)]+ridge[::-1],-.176-.036*i,-.15-.036*i,m)
        o.line([(u,-.186-i*.036,v) for u,v in ridge],.035,'wg_palegold',5)
    for j in range(4):
        o.rod((-1.53,-.277,.34+j*.241),(1.53,-.277,.34+j*.241),.041,'wg_twilight',6)
    o.block(0,-.144,.02,3.78,.39,.18,'wg_ashlar')
    o.finish()

def _rib(o,points,w,col):
    o.line(points,w,col,7)
    o.line([(x,y,z-w*.68) for x,y,z in points],w*.5,'wg_orichalcum',6)

def _vault(c):
    x,y=-270,305.3
    o=Work(c,'Solstice • clustered shafts and capitals',x,y)
    for s in (-1,1):
        for j in range(5):
            v=-8.52+j*4.28;u=s*10.24
            o.block(u,v,.89,1.42,1.34,.71,'wg_ashlar')
            o.block(u,v,1.31,1.52,1.47,.18,'wg_palegold')
            for t in seq(7):
                uu=u+.41*cos(t);vv=v+.41*sin(t)
                o.rod((uu,vv,1.37),(uu,vv,12.86),.21,'wg_alabaster',8,.162)
                o.rod((uu,vv,12.5),(uu,vv,13.09),.17,'wg_palegold',8,.309)
            for zz,rr,co in ((1.54,.69,'wg_ashlar'),(3.41,.63,'wg_palegold'),(11.51,.63,'wg_palegold'),(13.15,.81,'wg_ashlar'),(13.47,.93,'wg_palegold')):
                o.rod((u,v,zz-.109),(u,v,zz+.109),rr,co,12)
            if j<4:_lancet(c,x+s*10.86,y+v+2.14,3.47,s*-pi/2,j)
        o.block(s*10.69,.03,2.91,.37,18.72,.39,'wg_ashlar')
        o.block(s*10.61,.03,3.12,.41,18.88,.09,'wg_palegold')
        o.block(s*10.69,.03,13.82,.55,18.72,.57,'wg_palegold')
    o.finish()
    o=Work(c,'Solstice • celestial rib vault',x,y)
    o.block(0,0,19.49,21.57,19.41,.35,'wg_night')
    for j in range(5):
        v=-8.52+j*4.28
        _rib(o,[(10.21*cos(a),v,13.53+5.47*sin(a)) for a in (pi*k/26 for k in range(27))],.182,'wg_alabaster')
        if j<4:
            for s in (-1,1):
                _rib(o,[(s*10.19*cos(a),v+4.28*a/pi,13.53+5.47*sin(a)) for a in (pi*k/20 for k in range(21))],.105,'wg_ashlar')
            o.orb(0,v+2.14,18.83,.49,.49,.34,'wg_palegold',12,6)
            _burst(o,0,v+2.14,18.58,1.03,'wg_moon',8,pi/4,.084,True)
    for s in (-1,1):
        for j in range(4):
            for i in range(7):
                u=s*(.84+i*1.33);v=-6.38+j*4.28
                _burst(o,u,v,19.27,.321 if i%2 else .22,'wg_palegold' if i%2 else 'wg_moon',4,0,.054,True)
    o.finish()
    for j in (0,1):
        cy=y-5.4+j*8
        o=Work(c,'Solstice • starfall pendant',x,cy,12.28)
        o.band(0,0,-.2,2.6,.16,.258,'wg_orichalcum',40)
        for i,t in enumerate(seq(8)):
            o.rod((.27*cos(t),.27*sin(t),-.56),(2.58*cos(t),2.58*sin(t),0),.076,'wg_palegold',7)
            pts=[(2.53*cos(t+k*pi/32),2.53*sin(t+k*pi/32),-.151-.55*sin(pi*k/8)) for k in range(9)]
            o.line(pts,.041,'wg_palegold')
            for k in (0,4):
                u,v,h=pts[k]
                o.orb(u,v,h-.132,.102,.102,.212,'wg_moon',7,4)
        o.orb(0,0,-.54,.62,.62,.61,'wg_palegold',14,6)
        o.orb(0,0,-.93,.48,.48,.73,'wg_moon',14,7)
        o.rod((0,0,-1.42),(0,0,-2.1),.204,'wg_palegold',9,.012)
        o.finish()
        _lamp(c,'Chandelier south' if j==0 else 'Chandelier north',(x,cy,11.2),(x,y+(5.87 if j else .2),2.4),1490 if j else 1160,(1.0,.755,.516),4.61)
    _lamp(c,'Portal skylight',(x,y-9.28,8.21),(x,y+5,5.63),1870,(.64,.84,1),7.7)

def _arch_braid(c):
    """True depth: the open portcullis leaves tuck against the two reveals."""
    x,y=-270,259
    o=Work(c,'Clock gate • open ironwork',x,y)
    z0=.57;spring=7.51
    for sign in (-1,1):
        u=sign*5.49
        for j in range(11):
            v=-4.08+j*.541
            o.rod((u,v,z0+.12),(u,v,spring-.27),.074,'wg_night',7)
            o.orb(u,v,spring-.26,.122,.122,.141,'wg_palegold',7,4)
            o.rod((u,v,spring-.16),(u,v,spring+.35),.117,'wg_orichalcum',7,.01)
        for z in (.82,1.23,3.37,4.22,6.54,6.88):
            o.block(u,-1.38,z,.199,5.69,.169,'wg_night')
        for k in range(5):
            t=-3.54+1.08*k
            for z in (2.26,5.38):
                o.line([(u-sign*.092,t-.49,z),(u-sign*.092,t,z+.86),(u-sign*.092,t+.49,z),(u-sign*.092,t,z-.86)],.064,'wg_orichalcum',6,True)
                o.orb(u-sign*.132,t,z,.154,.173,.17,'wg_palegold',8,4)
        for t in (-4.07,1.33):
            o.rod((u,t,z0),(u,t,7.16),.18,'wg_night',10)
            for z in (.82,1.23,3.37,4.22,6.54,6.88):
                o.rod((u,t,z-.13),(u,t,z+.13),.249,'wg_orichalcum',10)
        for k in range(8):
            z=.93+k*.846
            o.block(sign*6.37,-4.38,z,1.13,.29,.775,'wg_ashlar' if k%2 else 'wg_alabaster')
        for u0 in (6.07,6.68):
            u=sign*u0
            o.rod((u,-4.56,.75),(u,-4.56,7.33),.131,'wg_alabaster',9)
            for z in (1.19,6.91,7.28):
                o.rod((u,-4.56,z-.094),(u,-4.56,z+.094),.192,'wg_orichalcum',9)
    for v in (-3.76,0,3.76):
        _arc(o,0,v,spring,5.77,0,pi,.103,'wg_orichalcum',26)
    for sign in (-1,1):
        _arc(o,0,-4.61,spring,6.92 if sign>0 else 6.01,0,pi,.094,'wg_palegold',44)
    for j in range(25):
        a=(j+.034)*pi/25;b=(j+.966)*pi/25
        r0,r1=6.09,6.86+(.26 if j==12 else 0)
        o.extrude([(r*cos(t),spring+r*sin(t)) for r,t in ((r0,a),(r1,a),(r1,b),(r0,b))],-4.64,-4.27,'wg_alabaster' if j%2==0 else 'wg_ashlar')
        t=(a+b)*.5
        if j%2==0:_burst(o,6.52*cos(t),-4.706,spring+6.52*sin(t),.26,'wg_orichalcum',4,t)
    for sign in (-1,1):
        u=sign*4.16;v=-1.63
        top=spring+sqrt(5.8**2-u**2)
        o.rod((u,v,top+.03),(u,v,8.37),.064,'brass',8)
        o.rod((u,v,8.41),(u,v,8.08),.161,'wg_orichalcum',10,.514)
        o.orb(u,v,7.68,.39,.39,.61,'wg_moon',12,7)
        o.rod((u,v,7.4),(u,v,6.91),.389,'wg_orichalcum',10,.04)
        for a in seq(6):o.rod((u+.424*cos(a),v+.424*sin(a),7.36),(u+.424*cos(a),v+.424*sin(a),8.12),.033,'brass')
    o.finish()

def _clockwork(c):
    # Roman dial, pierced cap, short ticks, wreath and gilded fascia.
    o=Work(c,'Clock gate • engraved chapter ring',-270,254.62,18.2)
    for r,b,col in ((3.55,.089,'wg_palegold'),(3.26,.052,'wg_moon'),(2.41,.055,'wg_orichalcum')):
        _arc(o,0,-.36,0,r,w=b,m=col,n=60)
    for i,a in enumerate(seq(60)):
        if i%5==0:continue
        o.rod((3.04*cos(a),-.42,3.04*sin(a)),(3.21*cos(a),-.42,3.21*sin(a)),.024,'wg_merino',5)
    roman=('XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI')
    for i,g in enumerate(roman):
        a=pi/2-i*pi/6;u=cos(a);v=sin(a)
        for j,ch in enumerate(g):
            base=(j-(len(g)-1)/2)*.255
            def p(q,h):return (u*(2.03+h)+v*(base+q),-.431,v*(2.03+h)-u*(base+q))
            if ch=='I':o.rod(p(0,-.218),p(0,.218),.034,'wg_merino',5)
            elif ch=='X':
                for s in (-1,1):o.rod(p(.098*s,-.218),p(-.098*s,.218),.034,'wg_merino',5)
            else:
                for s in (-1,1):o.rod(p(0,-.218),p(.098*s,.218),.034,'wg_merino',5)
        o.orb(3.55*u,-.38,3.55*v,.124,.138,.14,'wg_palegold',8,4)
    _burst(o,0,-.759,0,.393,'wg_palegold',8,pi/8)
    for s in (-1,1):
        for j in range(6):
            a=s*(.17+.174*j)+pi/2
            u=3.991*cos(a);v=3.991*sin(a)
            o.rod((u,-.116,v),(u+.45*cos(a+.53*s),-.13,v+.45*sin(a+.53*s)),.144,'wg_orichalcum',7,.008)
            o.rod((u,-.116,v),(u+.38*cos(a-.57*s),-.13,v+.38*sin(a-.57*s)),.13,'wg_palegold',7,.016)
            if j:o.rod(prev,(u,-.12,v),.043,'wg_orichalcum')
            prev=(u,-.12,v)
    o.finish()
    o=Work(c,'Clock gate • carved machicolation',-270,254.7,22.43)
    for k in range(15):
        u=(k-7)*1.127
        o.block(u,-.154,0,.5,.47,.53,'wg_alabaster')
        o.rod((u,-.06,-.83),(u,-.26,-.21),.106,'wg_ashlar',8,.244)
    o.block(0,-.256,.27,16.22,.57,.175,'wg_orichalcum')
    o.finish()

def _masonry(c,u,v,r,h,z=.4):
    """Thin, staggered stone voussoirs follow the exact faceted drum below."""
    o=Work(c,'Solstice • coursed limestone',u,v,z)
    rng=Random(int(abs(u)*10+v))
    def brick(a,b,z0,z1,r0,r1,material):
        # Interleave one mid-facet point so joints shift but never float.
        q=TAU/24
        ts=[a]+[q*j for j in range(math.floor(a/q)+1,math.ceil(b/q)) if a+.003<q*j<b-.003]+[b]
        side=[]
        for t in ts:
            coeff=cos(q*.5)/cos(t%q-q*.5)
            side.append([((R*coeff+w)*cos(t),(R*coeff+w)*sin(t),dz) for R,w,dz in ((r0,-.03,z0),(r0,.054,z0),(r1,.054,z1),(r1,-.03,z1))])
        vs=sum(side,[]);end=len(vs)-4
        fs=[(0,1,2,3),(end+3,end+2,end+1,end)]
        for i in range(len(ts)-1):
            for k in range(4):
                p=i*4+k;q=i*4+(k+1)%4
                fs.append((p,p+4,q+4,q))
        o.form(vs,fs,material)
    for level in range(4):
        z0=.813+level*.566;z1=z0+.529
        R0=r*(1.17-.15*z0/3.2);R1=r*(1.17-.15*z1/3.2)
        for i in range(24):
            a=(i+.5*(level%2))*TAU/24
            brick(a+.003,a+TAU/24-.003,z0,z1,R0,R1,rng.choice(['wg_stone','wg_ashlar','wg_ashlar','sandstone']))
    for p in (3.47,h*.482,h-2.24):
        o.band(0,0,p,r+.134,.221,.102,'wg_ashlar' if p<4 else 'wg_alabaster',24)
    for i,t in enumerate(seq(32)):
        u1,v1=r*cos(t),r*sin(t)
        o.block(u1,v1,h-1.1,.39,.42,.36,'wg_alabaster',t)
        if i%4==0:
            o.rod((u1,v1,h-2.19),(u1,v1,h-1.29),.102,'wg_orichalcum',7,.235)
    o.finish()

def _balustrade(c,x,y,s):
    o=Work(c,'Solstice • pierced court balustrade',x+s*20.971,y-2.6,8.29)
    for z,w,h,col in ((.09,.34,.182,'wg_alabaster'),(.32,.15,.116,'wg_palegold'),(1.25,.211,.155,'brass'),(1.39,.31,.165,'wg_alabaster')):
        o.block(0,0,z,w,32.73,h,col)
    for j in range(17):
        v=(j-8)*2.032
        o.rod((0,v,.12),(0,v,1.4),.13,'wg_stone',8,.088)
        for z in (.33,.67,1.21):o.orb(0,v,z,.158,.158,.137,'wg_alabaster',7,4)
        if j%4==0:
            o.block(0,v,.818,.43,.43,1.588,'wg_ashlar')
            o.block(0,v,1.61,.55,.55,.147,'wg_palegold')
            o.orb(0,v,1.87,.211,.211,.229,'wg_moon',8,5)
        if j<16:
            for sign in (-1,1):
                o.line([(0,v+1.016+sign*(.92-.037*k)*cos(t),.78+.41*sin(t)) for k,t in enumerate([TAU*n/11 for n in range(12)])],.048,'wg_orichalcum',5)
            o.orb(0,v+1.016,.78,.107,.112,.116,'wg_palegold',7,4)
    o.finish()

def _court(c):
    x,y=-270,286
    for s in (-1,1):
        for dx,dy,r,h in ((13.2,-27,5.12,30.8),(31,-21,6.6,23.9),(29.5,20,7.45,40.8)):
            _masonry(c,x+s*dx,y+dy,r,h)
        _balustrade(c,x,y,s)
        o=Work(c,'Solstice • rose hedges',x+s*15,y,.51)
        for q in (-1,1):
            v=q*7
            o.band(0,v,.03,2.15,.21,.36,'wg_ashlar',20)
            o.rod((0,v,.05),(0,v,.339),1.967,'wg_boxwood',20)
            for i,a in enumerate(seq(12)):
                u1=1.49*cos(a);v1=v+1.49*sin(a)
                o.orb(u1,v1,.55,.61,.61,.43,'wg_boxwood' if i%2 else 'leaf',8,4)
                for k,t in enumerate(seq(4)):
                    x1=u1+.196*cos(t);y1=v1+.196*sin(t)
                    o.orb(x1,y1,.981,.154,.163,.148,'wg_blush' if i%3 else 'coral',6,4)
                o.orb(u1,v1,1.068,.109,.109,.115,'wg_honey',6,4)
        o.finish()
    o=Work(c,'Solstice • sun compass mosaics',x,y-4,.573)
    for i,t in enumerate(seq(48)):
        u=8.159*cos(t);v=8.159*sin(t)
        if i%6==0:continue
        o.block(u,v,.027,.47,.33,.033,'wg_azure' if i%2 else 'wg_merino',t)
    o.band(0,0,.014,7.91,.119,.044,'wg_enamel',64)
    o.band(0,0,.014,8.49,.104,.044,'wg_orichalcum',64)
    o.finish()

def _entry(c,p,width,direction,camera=None):
    c['entry_x'],c['entry_y'],c['entry_z']=p;c['entry_width']=width;c['entry_dir']=direction
    if camera:
        c['camera_xyz']=list(camera[0]);c['look_at']=list(camera[1])

def _copper_eaves(c):
    o=Work(c,'Solstice • standing seam gatehouse',-270,259,22.88)
    for sign in (-1,1):
        for j in range(15):
            x=(j-7)/7
            o.rod((10.53*x,sign*5.266,.02),(6.6*x,sign*2.264,6.49),.079,'wg_enamel',6)
        for j in range(9):
            x=(j-4)/4
            o.rod((sign*10.642,5.22*x,.02),(sign*6.69,2.21*x,6.5),.073,'wg_enamel',6)
        for j in range(2):
            u=(10.62 if j==0 else 6.69);v=(5.24 if j==0 else 2.235)
            o.rod((u,sign*v,6.46*j),(-u,sign*v,6.46*j),.106,'wg_palegold',8)
        # Acroteria and ridge pinnacles.
        o.rod((sign*6.26,0,6.55),(sign*6.26,0,8.62),.155,'brass',8,.065)
        o.orb(sign*6.26,0,7.77,.257,.257,.31,'wg_moon',9,5)
        o.rod((sign*6.26,0,8.34),(sign*6.26,0,9.03),.133,'wg_palegold',8,.014)
    o.finish()
    for sign in (-1,1):
        u=-270+sign*13.2
        o=Work(c,'Solstice • woven pennant braid',u,253.69)
        o.line([(-1.09,0,19.26),(-1.09,0,14.18),(0,0,13.51),(1.09,0,14.18),(1.09,0,19.26)],.052,'wg_palegold')
        _arc(o,0,-.024,16.41,.99,0,TAU,.036,'wg_palegold',28)
        for i in (-1,1):
            o.orb(.015,-.03,16.41+i*1.52,.126,.098,.152,'wg_palegold',7,5)
        o.finish()

def _arcade_shop(c,food):
    x,y=c['anchor_x'],c['anchor_y'];s=1 if food else -1;a=-s*pi/2
    co='wg_velvet' if food else 'wg_lapis'
    o=Work(c,'Confectionery • patisserie counter' if food else 'Curios • display counter',x,y,.19,a)
    for side in (-1,1):
        # Hinged accessible display fronts, warm downlights and brass borders.
        u=side*4.84
        for d in (.0,1.0):
            o.block(u,-2.943,.47+d*.87,3.65,.053,.053,'wg_palegold')
            o.block(u+(d-.5)*3.57,-2.95,.91,.056,.061,.88,'wg_palegold')
        _burst(o,u,-2.987,.9,.35,'wg_palegold',6)
        for j in (-1,1):
            o.rod((u+2.13*j,-2.63,1.69),(u+2.13*j,-2.63,2.83),.066,'wg_orichalcum')
            o.orb(u+2.13*j,-2.63,2.87,.116,.116,.137,'wg_palegold',8,4)
        o.block(u,-2.68,2.76,4.31,.148,.126,'wg_orichalcum')
        for j in range(4):
            t=side*(3.46+.88*j)
            o.rod((t,-2.16,1.724),(t,-2.16,1.771),.366,'wg_alabaster',14)
            o.band(t,-2.16,1.76,.376,.053,.072,'wg_palegold',14)
            if food:
                for n in range(3):
                    o.orb(t+.142*cos(n*TAU/3),-2.16+.142*sin(n*TAU/3),2.198,.103,.102,.125,'wg_merino',7,4)
                o.orb(t,-2.16,2.31,.104,.102,.111,'wg_oxblood',8,5)
            else:
                o.band(t,-2.16,1.88,.314,.054,.094,'wg_lapis',12)
                o.orb(t,-2.16,2.39,.084,.084,.1,'wg_moon',7,4)
            o.block(t,-2.725,1.934,.47,.052,.26,'wg_lapis')
            for h in (1.89,1.975):o.block(t,-2.76,h,.276,.041,.023,'wg_merino')
        o.rod((u,-2.18,6.35),(u,-2.18,4.22),.046,'brass')
        o.orb(u,-2.18,4.09,.29,.29,.48,'wg_moon',10,5)
        o.rod((u,-2.18,4.46),(u,-2.18,4.06),.143,'wg_palegold',12,.518)
        for k in range(3):
            u0=side*(2.65+k*2.18)
            o.rod((u0,-5.96,6.29),(u0,-5.96,5.17-.27*k),.047,'brass',7)
            o.orb(u0,-5.96,5.1-.27*k,.221,.221,.25,'wg_moon',9,4)
        # Hand-painted ledge over the back wall shelf.
        for k in range(4):
            o.block(side*(k*1.91+.96),5.36,5.25,1.69,.145,1.02,co)
            _burst(o,side*(k*1.91+.96),5.244,5.25,.355,'wg_palegold',4 if food else 6)
    # A little striped till on the rear service station. Forecourt axis kept open.
    o.block(0,3.28,.75,3.47,.79,1.11,'wood')
    o.block(0,3.28,1.33,3.68,.94,.143,'wg_orichalcum')
    o.block(.73,3.24,1.59,1.08,.63,.47,'wg_night')
    o.block(.73,2.888,1.63,.81,.078,.29,'wg_skyglass')
    for j in range(4):o.rod((-.24-j*.28,3.21,1.4),(-.24-j*.28,3.21,1.69),.097,'wg_merino',8,.133)
    o.finish()
    # Crown signs are physical extruded motifs: a sheaf / wind rose, no texture cards.
    o=Work(c,'Market • overdoor medallion',x,y,.19,a)
    o.rod((0,-6.92,6.6),(0,-7.22,6.6),1.38,'wg_palegold',28)
    o.rod((0,-7.22,6.6),(0,-7.31,6.6),1.23,co,28)
    if food:
        for j in range(3):
            u=(j-1)*.39
            o.rod((0,-7.42,5.72),(u,-7.43,7.43-.22*abs(j-1)),.043,'wg_palegold')
            for k in range(3):
                v=6.43+k*.251
                o.orb(u*.76-.085,-7.413,v,.101,.088,.149,'wg_merino',8,5)
                o.orb(u*.76+.085,-7.413,v+.089,.105,.088,.151,'wg_palegold',8,5)
    else:
        _burst(o,0,-7.352,6.6,1.04,'wg_palegold',8)
        _burst(o,0,-7.406,6.6,.672,'wg_moon',4)
    for u in (-4.82,4.82):
        o.block(u,-7.05,6.51,4.86,.186,.118,'wg_palegold')
        _burst(o,u,-7.2,6.51,.37,'wg_palegold',4)
    o.finish()
    _entry(c,(x-s*5.45,y,.39),4.97,'E' if food else 'W')
    c['description']='敞开式双柜台；原木货架、瓷盘陈列、挂灯、定制门徽与后场收银台。'

def _ride_inlay(c):
    # A segmented acoustic ceiling made with the canopy's exact radial pitch.
    o=Work(c,'WG Carousel • celestial soffit',c['anchor_x'],c['anchor_y'])
    for j,t in enumerate(seq(20)):
        a=t+pi/10
        o.form([(r*cos(q),r*sin(q),z) for r,q,z in ((5.25,t,8.56),(16.5,t,9.05),(16.5,a,9.05),(5.25,a,8.56))],[(0,3,2,1)],'wg_enamel' if j%2 else 'wg_azure')
        for k in (0,1,2):
            r=(7.1,10.54,14.54)[k];q=t+pi/20
            u,v=r*cos(q),r*sin(q)
            z=8.36+(r-5.25)*.041
            _burst(o,u,v,z,.57 if k!=1 else .94,'wg_palegold',6,q,.072,True)
            o.orb(u,v,z-.057,.153,.153,.136,'wg_moon',8,4)
        q=t+pi/20
        x,y=16.5*cos(q),16.5*sin(q)
        o.orb(x,y,8.18,.244,.244,.306,'wg_moon',8,4)
    for k in range(2):
        r=(5.31,16.11)[k];base=(8.18,8.64)[k]
        o.band(0,0,base,r,.136,.186,'wg_palegold',60)
        for j,t in enumerate(seq(40)):
            o.orb(r*cos(t),r*sin(t),base-.17,.13,.13,.16,'wg_moon',8,4)
    o.finish()

def _blade_tips(c):
    # Keep all moving geometry in the original, independently pivoted sail mesh.
    # A hand-crank and rotating cap are decorative; no extension of swept radius.
    o=Work(c,'Mill • stone stoop and hop barrels',c['anchor_x'],c['anchor_y'])
    for i in range(3):
        o.block(0,-8.15+i*.39,.326+i*.114,3.64,.45,.29+.23*i,'wg_alabaster')
    for s in (-1,1):
        for j in range(2):
            u=s*(3.53+j*1.13);v=-6.99-j*.41
            o.rod((u,v,.18),(u,v,1.51),.554,'wood',14,.495)
            o.rod((u,v,1.51),(u,v,1.55),.452,'lightwood',14)
            for z in (.35,1.27):o.band(u,v,z,.573,.086,.117,'wg_night',14)
    o.finish()

def build():
    _palette()
    c=bpy.data.collections.get('asset__solstice-palace')
    if c is not None and not c.get('wg_detail'):
        _royal_frieze(c);_chair_detail(c);_vault(c)
        _arch_braid(c);_clockwork(c);_court(c);_copper_eaves(c)
        _entry(c,(-270,295.48,.51),10.5,'N',CAMERAS['throne'])
        c['gate_clear_width_m']=10.6
        c['wg_detail']=True
    for name in ('almond-kitchen','travellers-curios','winged-courser','valley-mill','starwind-arch','apricot-loggia'):
        c=bpy.data.collections.get('asset__'+name)
        if c is None or c.get('wg_detail'):continue
        if name=='winged-courser':_ride_inlay(c)
        elif name=='valley-mill':_blade_tips(c)
        elif name=='starwind-arch':_entry(c,(-270,80,.178),17.3,'N')
        elif name=='apricot-loggia':_entry(c,(-176.4,105.36,.25),5.2,'N')
        else:_arcade_shop(c,name=='almond-kitchen')
        c['wg_detail']=True

