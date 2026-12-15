"""Misted quay, four independent, two-storey station-front traders, metres."""
from park_common import *
from zone_central import _Part
from random import Random

def _shop(i,slug,title,word,x,y,deg,stucco,roof,awning):
    a=math.radians(deg)
    def W(u,v,h):return (x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v,h)
    c=asset('park-infrastructure','mist-'+slug,title,'service',(x,y,0),
            ['手装书、明信片与书墙，木梯上阅览阁。','临街面包架、烤箱和取餐台，楼上有用餐座。','沿窗茶座、茶罐墙与点茶吧台，二层小茶阁。','小火车模型、陈列柜和包装台，楼上旅人休息区。'][i])
    c['entry_x'],c['entry_y'],c['entry_z']=W(0,-5,.21)
    c['entry_width']=2.20;c['entry_dir']='N';c['bearing_deg']=float(deg)
    c['camera_xyz']=W(-1.35,-3.8,1.76);c['look_at']=W(2.6,2.45,1.43);c['lens_mm']=26.
    p=_Part();r=_Part();f=_Part();q=_Part();rng=Random(31+i)
    def B(m,*args):p.B(m,*args)
    def sign(txt,u,v,z,sz):
        label('Mist • enamel lettering',txt,W(u,v,z),sz,'light',c,(pi/2,0,a))
    B('wood',0,0,.105,13.6,10.2,.21)
    for j in range(25):B('lightwood',0,-4.8+j*.4,.211,13.36,.009,.002)
    H=[7.25,6.84,7.51,6.92][i]
    B(stucco,0,5,H/2,13.6,.2,H)
    for s in [-1,1]:
        B(stucco,s*6.7,0,H/2,.2,10,H)
        for u in (-6.47,-1.38):
            B('darkwood',s*u,-5,1.98,.3,.34,3.56)
            B('stone',s*u,-5,.41,.41,.44,.44)
        B(stucco,s*3.95,-5,.44,5.5,.2,.46)
        B('wood',s*3.95,-5.03,.71,5.5,.41,.13)
        for j in range(4):
            u=s*(2.14+1.21*j)
            B('mist_honey',u,-5,1.852,1.203,.044,2.18)
            B('darkwood',u+s*.601,-5,1.85,.069,.165,2.24)
            B('brass',u,-5,2.48,1.22,.15,.042)
        for j in range(9):
            u=s*(1.75+.56*j)
            col=awning if j%2==0 else 'linen'
            q.strip(col,[[(u+t,-5.13,3.17),(u+t,-6.45,2.797),(u+t,-6.45,2.635)] for t in [-.28,.28]])
            q.P('brass',(u-.28,-5.13,3.154),(u-.28,-6.45,2.774),.021)
        for u in [1.57,6.32]:
            q.P('ink',(s*u,-5.13,2.32),(s*u,-6.414,2.783),.032)
        B('jade',s*1.262,-4.39,1.483,.066,1.22,2.54)
        B('gold',s*1.218,-3.935,1.336,.048,.08,.32)
        q.B('ink',s*1.42,-5.26,2.06,.215,.253,.51)
        q.B('light',s*1.42,-5.33,2.07,.177,.18,.396)
        q.C('brass',s*1.42,-5.3,2.354,.211,.167,6,.036)
    B('darkwood',0,-5,3.31,13.39,.23,.73)
    B('deep_jade',0,-5.19,3.33,7.32,.185,.69)
    for z in (3.022,3.635):B('brass',0,-5.288,z,7.33,.054,.038)
    sign(word,0,-5.298,3.335,.451)
    # Pierced upper frontage with sash lights, canopies, planting troughs.
    B(stucco,0,-5,4.025,13.38,.2,.71)
    B(stucco,0,-5,(6.27+H)/2,13.38,.2,H-6.27)
    for j in range(5):
        u=-5.24+2.62*j
        B('mist_apricot' if (j+i)%3 else 'mist_honey',u,-5,5.325,1.59,.07,1.89)
        for t in (-1,1):
            B(stucco,u+t*1.07,-5,5.325,.548,.2,1.89)
            B('cream',u+t*.81,-5.098,5.325,.116,.15,2.02)
            B('cream',u,-5.098,5.325+t*.952,1.869,.21,.103)
            B('darkwood',u+t*1.185,-5.123,5.325,.095,.1,3.1)
        B('jade',u,-5.08,5.325,.072,.104,1.89)
        B('jade',u,-5.08,5.537,1.63,.11,.069)
        if j%2==i%2:
            q.B('terra',u,-5.274,4.248,1.78,.432,.226)
            for k in range(11):
                xx=u-.72+k*.144
                q.orb('leaf',xx,-5.34,4.402,.145,.16,.137,7,4)
                q.orb(rng.choice(['rose','peach','cream']),xx,-5.433,4.53+rng.random()*.11,.077,n=6,rings=3)
    for z in (3.74,H):B('darkwood',0,-5.096,z,13.74,.45,.161)
    for s in [-1,1]:
        for v in [-4.78,-2.43,0,2.43,4.78]:
            B('darkwood',s*6.82,v,H/2,.125,.158,H)
        for z in (.371,3.723,H-.37):B('wood',s*6.84,0,z,.126,10,.15)
    # Walkable gallery floor has a continuous landing at the top of the stairs.
    # Long skylit void over the shop counter, bounded by a gallery balustrade.
    for l,h in ((-4.85,-1.14),(1.14,6.65)):
        B('wood',(l+h)/2,0,3.636,h-l,9.82,.148)
    for v in (-3.605,3.605):
        B('wood',0,v,3.636,2.28,2.61,.148)
    for s in (-1,1):
        B('darkwood',1.187*s,0,4.72,.074,4.69,.071)
        B('darkwood',0,2.34*s,4.72,2.38,.073,.071)
        for n in range(23):B('brass',1.187*s,-2.31+n*.21,4.212,.034,.034,1.005)
        for n in range(11):B('brass',-1.05+n*.21,2.34*s,4.212,.034,.034,1.005)
    B('wood',-5.735,3.93,3.636,1.77,1.96,.148)
    for j in range(20):
        v=-2.85+j*.3;z=.21+(j+1)*.175
        B('lightwood',-5.704,v,z-.0875,1.691,.3,.175)
        if j%2==0:p.P('darkwood',(-4.925,v,z),(-4.925,v,z+.925),.041)
    p.P('darkwood',(-4.925,-2.85,1.31),(-4.925,2.95,4.694),.054)
    for j in range(18):B('darkwood',-4.825,-4.82+j*.45,4.2,.051,.053,.98)
    B('brass',-4.825,-.987,4.69,.073,7.79,.069)
    # Roofs: paired gable streets and offset hips; standing seam metalwork.
    if i%2==0:
        for s in [-1,1]:
            r.strip(roof,[[(0,v,H+2.64),(s*7.275,v,H),(s*7.275,v,H-.18),(0,v,H+2.46)] for v in (-5.66,5.61)])
            for v in [-5.66+j*.574 for j in range(20)]+[5.61]:
                r.P('ink',(0,v,H+2.655),(s*7.274,v,H+.021),.032)
            r.P('darkwood',(0,-5.66,H+2.602),(s*7.274,-5.66,H-.055),.122)
        for v in [-5,5]:
            r.raw(stucco,[(-6.82,v,H-.025),(6.82,v,H-.025),(0,v,H+2.45)],[(0,1,2)])
        r.R('gold',0,-5.1,H+1.036,.65,.074,32,'Y')
        for j in range(8):
            t=j*pi/4
            r.P('brass',(0,-5.13,H+1.036),(.635*cos(t),-5.13,H+1.036+.635*sin(t)),.031)
    else:
        r.roof(roof,0,0,[(H-.13,14.77,11.57),(H+.06,14.77,11.57),(H+1.91,9.43,.63)])
        for k in range(21):
            t=(k-10)/10
            for s in [-1,1]:r.P('ink',(t*7.385,s*5.785,H+.065),(t*4.715,s*.315,H+1.931),.029)
        r.B('copper',0,0,H+1.998,9.81,.73,.176)
    r.B('terra',4.45,1.7,H+1.426,.88,.84,2.852)
    r.B('stone',4.45,1.7,H+2.861,1.095,1.06,.181)
    for u in (4.25,4.65):r.C('darkwood',u,1.7,H+3.047,.158,.23,12)
    # Shop craft, all positionable within the shop separately from structure.
    for j in range(3):
        u=1.33*j+1.031
        f.B('darkwood',u,4.54,1.54,1.33,.456,2.66)
        for k in range(5):
            z=.61+.434*k
            f.B('lightwood',u,4.302,z-.03,1.326,.414,.06)
            for b in range(8):
                xx=u-.549+.156*b
                col=rng.choice(['rose','navy','cream','terra','jade','copper'])
                if i==0:
                    h=rng.uniform(.21,.36)
                    f.B(col,xx,4.2,z+h/2,.134,.186,h)
                    f.B('gold',xx,4.101,z+.074,.126,.009,.011)
                elif i==1:f.orb('peach',xx,4.192,z+.073,.07,.11,.072,7,4)
                elif i==2:
                    f.C(col,xx,4.212,z+.109,.065,.218,10)
                    f.C('brass',xx,4.212,z+.226,.069,.019,10)
                elif b%2==0:
                    f.B(col,xx,4.224,z+.11,.251,.214,.22)
                    f.B('linen',xx,4.112,z+.11,.038,.015,.223)
    f.B('jade',2.18,2.47,.664,4.4,.87,.909)
    f.B('lightwood',2.18,2.47,1.147,4.6,1.006,.063)
    f.B('ink',.486,2.4,1.271,.37,.363,.183)
    f.B('gold',.486,2.205,1.313,.295,.041,.061)
    if i==1:
        f.B('ink',-1.83,4.198,1.087,2,1.236,1.754)
        for z in [.71,1.463]:
            f.B('copper',-1.83,3.56,z,1.852,.097,.634)
            f.B('mist_apricot',-1.83,3.501,z,1.435,.035,.386)
    for j in range(7):
        u=1.259+j*.439
        if i==3:
            f.B('jade' if j else 'terra',u,2.283,1.36,.392,.196,.214)
            f.B('cream',u,2.283,1.485,.408,.218,.054)
            for s in [-1,1]:
                f.R('ink',u+s*.123,2.198,1.24,.049,.012,10,'Y')
                f.B('light',u+s*.093,2.18,1.39,.103,.019,.066)
        elif i==1:f.orb('lightwood',u,2.276,1.268,.178,.121,.091,9,4)
        elif i==0:f.B('coral' if j%2 else 'cream',u,2.302,1.209,.25,.354,.061,.077*j)
        else:
            f.C('cream',u,2.264,1.246,.063,.135,12,.083)
            f.R('brass',u+.087,2.264,1.25,.042,.008,12,'Y')
    for u,v,z in [(3.35,-2.39,.21),(-2.239,-1.392,.21),(-2.78,1.54,3.71),(3.48,-1.981,3.71),(2.82,2.35,3.71)]:
        f.C('darkwood',u,v,z+.36,.085,.72)
        f.C('wood',u,v,z+.748,.624,.064)
        for s in [-1,1]:
            f.C('jade',u+s*.979,v,z+.438,.225,.066,12)
            for d in [-1,1]:
                f.C('darkwood',u+s*.979,v+d*.142,z+.21,.046,.42,7)
            f.C('cream',u+.291*s,v,z+.824,.044,.088,12,.056)
        f.prof('mint',u,v,[(z+.78,.068),(z+.91,.103),(z+1.022,.033)],9)
        for k in [-1,0,1]:f.orb('rose',u+.073*k,v,z+1.054+.045*(k%2),.058,n=7,rings=4)
    for u in (-2.68,2.73):
        for z in (.21,3.71):
            h=3.56 if z<1 else H
            f.P('ink',(u,0,h),(u,0,z+2.58),.019)
            f.C('brass',u,0,z+2.535,.367,.244,12,.086)
            f.orb('light',u,0,z+2.394,.167,n=9,rings=5)
    ld=bpy.data.lights.new('Mist • honey glow','POINT');ld.energy=340;ld.color=(1,.601,.298);ld.shadow_soft_size=1.3
    link('Mist • shop glow',ld,c,W(.05,-1.24,2.72))
    p.put(c,'Mist • joinery and stairs',(x,y,0),a);r.put(c,'ROOF_Mist • ridge',(x,y,0),a)
    q.put(c,'Mist • awnings and flower boxes',(x,y,0),a);f.put(c,'Mist • wares and gallery',(x,y,0),a)

def build():
    mat('mist_honey','#FFC280',roughness=.23,emission=.98)
    mat('mist_apricot','#F5A65B',roughness=.27,emission=1.72)
    shops=[
        ('paper','北岸·藤纸书房','PAPER  &  INK',139.3,358.55,-4.5,'cream','deep_jade','jade'),
        ('oven','北岸·暖麦面包铺','AMBER  OVEN',155.66,357.81,2.4,'peach','slate','red'),
        ('tea','北岸·雾凇茶舍','WILLOW  TEA',176.46,359.21,6.6,'ivory','navy','mint'),
        ('rail','北岸·月台纪念商店','RAIL  GIFTS',193.62,357.97,-3.1,'mint','terra','jade')]
    for i,params in enumerate(shops):_shop(i,*params)
    c=asset('park-infrastructure','mist-street','雾岸站前小街','scenery',(165,348,0),'双向花岗岩步街，三条石板路接北岸环线；铸铁路灯、街树、窗下木凳与导视。')
    p=_Part()
    p.B('sandstone',178.5,348.83,.094,133,8.96,.188)
    for j in range(66):
        u=113.52+j*2
        for v in (345.41,351.056):
            p.B('ivory',u,v,.193,1.976,.218,.01)
        for k in range(3):
            p.B('stone',u+.155*k,346.59+k*1.62,.19,1.973,1.598,.004)
    for u,v in ((118.,120.),(166.,166.34),(229.,238.)):
        path_strip('Mist • station approach',[(u,350),(u,356),((u+v)/2,362),(v,367.4)],5.22,.19,'sandstone',c)
    for _,_,_,x,y,deg,*_ in shops:
        a=math.radians(deg)
        p.B('limestone',x+5.54*sin(a),y-5.54*cos(a),.1,13.79,4.227,.2,a)
    for j,u in enumerate([121.6,131.2,147.43,162.16,170.55,185.67,201.8,224.3,239.2]):
        v=345.05 if j%2 else 350.67
        p.prof('ink',u,v,[(.188,.278),(.24,.278),(.335,.153),(.77,.126),(.86,.088),(3.264,.069),(3.428,.17)],9)
        p.C('gold',u,v,3.472,.263,.094,8)
        p.C('light',u,v,3.828,.206,.625,8,.29)
        p.C('ink',u,v,4.25,.41,.29,8,.069)
        for j in range(4):
            t=j*pi/2
            p.P('ink',(u+.198*cos(t),v+.198*sin(t),3.49),(u+.28*cos(t),v+.28*sin(t),4.15),.026)
        p.orb('brass',u,v,4.419,.087)
        if u in (147.43,170.55,185.67):
            l=bpy.data.lights.new('Misted quay sodium','POINT');l.energy=150;l.color=(1,.567,.244);l.shadow_soft_size=.71
            link('Mist • pavement glow',l,c,(u,v-.316,3.72))
    for j,(u,v,h) in enumerate([(125.4,355.8,7),(128.31,361.3,9.2),(135.2,365.47,4.33),(152.2,365.53,4.28),(186.07,365.73,3.59),(204.28,360.9,6.51),(211.7,355,7.63),(219.2,359,8.32),(225.7,364,5.83),(242,358,7.08)]):
        p.C('limestone',u,v,.191,1.59,.382,16)
        p.C('leaf',u,v,.411,1.432,.182,16)
        tree('Mist • dusk maple',u,v,.502,h,c,[0,3,1][j%3])
    for u in (124.2,146.7,182.8,202.7,218.2,235.94):
        bench('Mist • cast iron seat',u,345.03,.19,c,pi)
    for u in (126,206.5,214.2,218.6):
        v=353.61 if u!=214.2 else 360.73
        p.C('jade',u,v,.14,.312,.28,10)
        p.C('ink',u,v,1.52,.055,3.04,9)
        p.C('linen',u,v,2.64,1.79,.856,12,.141)
        for j in range(12):
            t=j*pi/6
            p.P('terra',(u,v,3.103),(u+1.79*cos(t),v+1.79*sin(t),2.246),.046)
        p.C('darkwood',u,v,.721,.79,.082)
        for j in range(4):
            t=j*pi/2+.45
            p.C('wood',u+1.13*cos(t),v+1.13*sin(t),.262,.159,.524,10,.084)
            p.C('teal',u+1.13*cos(t),v+1.13*sin(t),.56,.25,.072,10)
    p.put(c,'Misted quay • lanterns and paving',(0,0,0))
