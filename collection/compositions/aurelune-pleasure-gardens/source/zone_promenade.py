"""Aurelune | eight street-scale family attractions. Local -Y faces the avenue."""
from park_common import *
from random import Random
T=2*pi
ZONE='promenade-attractions'

class Bay:
    def __init__(self,x,y,slug,title,kind,desc):
        self.x=x;self.y=y;self.s=1 if y>0 else -1
        self.c=c=asset(ZONE,'promenade-'+slug,title,kind,(x,y,0),desc)
        c['entry_x']=float(x);c['entry_y']=float(y-self.s*9);c['entry_z']=.18
        c['entry_dir']='N' if self.s>0 else 'S';c['entry_width']=3.6
        self.B('Arcade | dressed stone edge',0,0,.067,22.28,19.7,.134,'sandstone')
        self.B('Arcade | inset paving',0,0,.155,21.86,19.21,.05,'limestone')
        for s in (-1,1):
            self.B('Arcade | gate wing',s*6.42,-9.21,.33,8.26,.46,.3,'ivory')
            self.C('Arcade | gate lamp base',s*2.4,-9.17,.93,.24,1.51,'jade',10)
            self.C('Arcade | gate lamp collar',s*2.4,-9.17,1.66,.33,.17,'brass',10)
            self.I('Arcade | lamp pearl',s*2.4,-9.17,2.01,.36,'light')
            self.B('Arcade | guide stripe',s*1.96,-8.05,.193,.1,3.05,.023,'brass')
    def p(self,x,y,z):return self.x+x*self.s,self.y+y*self.s,z
    def B(self,n,x,y,z,w,d,h,m,a=0,b=0):
        rot=(0,0,a) if isinstance(a,(int,float)) else a
        return box(n,self.p(x,y,z),(w,d,h),m,self.c,bevel=b,rot=(rot[0],rot[1],rot[2]+(pi if self.s<0 else 0)))
    def C(self,n,x,y,z,r,h,m,k=16,r2=None):return cyl(n,self.p(x,y,z),r,h,m,self.c,k,r2)
    def I(self,n,x,y,z,r,m,a=0):
        o=ico(n,self.p(x,y,z),r,m,self.c,2);o.rotation_euler[2]=a;return o
    def L(self,n,a,b,r,m):return beam(n,self.p(*a),self.p(*b),r,m,self.c,8)
    def R(self,n,x,y,z,r,t,m,axis='Z'):return ring(n,self.p(x,y,z),r,t,m,self.c,axis,n=32)
    def W(self,n,pts,r,m):return tube(n,[self.p(*p) for p in pts],r,m,self.c)
    def roof(self,x,y,h,r,m):
        self.C('Copper shade | valance',x,y,h,r,.24,'brass',12)
        self.C('Copper shade | hood',x,y,h+.74,r,1.32,m,12,.32)
        self.I('Copper shade | pearl',x,y,h+1.62,.28,'gold')
    def back(self):
        for s in (-1,1):bench('Arcade | waiting seat',*self.p(9.27*s,5.81,.18),self.c,s*pi/2)
        for i in (-1,1):
            self.C('Arcade | planter',9.16*i,-5.48,.56,1.15,.75,'ivory',12)
            tree('Arcade | shrub',*self.p(9.16*i,-5.48,.92),3.75,self.c,3 if i>0 else 1)

def _bees():
    b=Bay(-404,36,'honey-lift','蜜羽升降巢','ride','六艘蜂形座舱围绕蜂巢上下起伏，带翼片、座位、压杠和独立连杆。')
    for r,z,h,m in ((8.65,.27,.18,'jade'),(8.23,.39,.11,'mint'),(7.91,.48,.09,'cream'),(2.25,.86,.81,'brass')):
        b.C('Honey | landing',0,.63,z,r,h,m,48)
    b.C('Honey | spindle',0,.63,3.57,.92,5.36,'jade',12,.71)
    for j in range(6):
        r=2.04-.084*(j-2)**2
        b.C('Honey | hive course',0,.63,5.12+j*.49,r,.53,'peach' if j%2 else 'gold',24,r*.96)
    b.I('Honey | crown pearl',0,.63,8.14,.44,'light')
    for j in range(6):
        a=j*T/6;z=1.43+1.24*(1+sin(2*a))
        def P(u,v,w):return (u*cos(a)-v*sin(a),.63+u*sin(a)+v*cos(a),w)
        for s in (-1,1):
            b.L('Honey | articulated arm',P(.66,s*.36,3.21),P(5.75,s*.36,z-.13),.14,'brass')
            b.L('Honey | piston',P(.96,s*.36,1.5),P(3.65,s*.36,3.21+(z-3.34)*.59),.104,'deep_jade')
        b.I('Honey | hull',*P(5.92,0,z),(1.08,1.72,.68),'peach',a)
        b.I('Honey | black band',*P(5.92,-.53,z),(1.1,.28,.68),'ink',a)
        b.I('Honey | face',*P(5.92,1.17,z+.27),(.86,.77,.83),'gold',a)
        b.B('Honey | seat',*P(5.92,-.27,z+.66),1.41,1.11,.18,'coral',a,.07)
        b.B('Honey | back',*P(5.92,-.84,z+1.05),1.49,.21,.89,'terra',a,.07)
        b.L('Honey | restraint',P(5.1,.32,z+1.07),P(6.74,.32,z+1.07),.083,'brass')
        for s in (-1,1):
            b.I('Honey | wing',*P(5.92+s*1.07,-.32,z+.73),(.68,.92,.18),'glass',a+s*.34)
            b.I('Honey | eye',*P(5.92+s*.36,1.78,z+.55),.17,'ink')
            b.L('Honey | antenna',P(5.92+s*.26,1.08,z+.93),P(5.92+s*.56,1.22,z+1.45),.04,'ink')
            b.I('Honey | antenna tip',*P(5.92+s*.56,1.22,z+1.45),.11,'light')
    for s in (-1,1):
        p=[(s*8.4*cos(t),.63+8.4*sin(t),.37) for t in [-1.26+i*.234 for i in range(13)]]
        for h in (.48,1.14):b.W('Honey | queue rail',[(x,y,z+h) for x,y,z in p],.068,'jade')
        for x,y,z in p:b.C('Honey | post',x,y,z+.59,.08,1.19,'copper',8)
    b.B('Honey | entry step',0,-8.21,.262,4.45,.77,.17,'ivory')

def _maze():
    b=Bay(-150,36,'myrtle-maze','桃金娘寻径园','experience','七乘五格活篱迷宫；南门寻路，找到北岸铃铛再从外侧回廊返程。')
    rng=Random(6347);stack=[(3,0)];seen=set(stack);openings=set()
    while stack:
        x,y=stack[-1]
        cand=[p for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if 0<=p[0]<7 and 0<=p[1]<5 and p not in seen]
        if not cand:stack.pop();continue
        q=rng.choice(cand);openings.add(frozenset(((x,y),q)));seen.add(q);stack.append(q)
    assert len(seen)==35 and len(openings)==34
    def hedge(u,v,vert):
        w,d=(.55,2.61) if vert else (2.52,.55)
        b.B('Myrtle | edging',u,v,.38,w+.08,d+.08,.39,'sandstone')
        b.B('Myrtle | clipped hedge',u,v,1.11,w,d,1.31,'grass_dark' if vert else 'leaf',0,.105)
        for k in (-1,0,1):
            b.I('Myrtle | soft top',u+(0 if vert else .78*k),v+(.78*k if vert else 0),1.72,(.29,.55,.22) if vert else (.55,.29,.22),'leaf' if vert else 'leaf_light')
    for x in range(7):
        for y in range(6):
            if (x,y) in ((3,0),(5,5)):continue
            if frozenset(((x,y-1),(x,y))) not in openings:hedge((x-3)*2.5,-5.82+y*2.55,False)
    for x in range(8):
        for y in range(5):
            if frozenset(((x-1,y),(x,y))) not in openings:hedge((x-3.5)*2.5,-4.545+y*2.55,True)
    for x,y in ((0,-5.82),(5,6.93)):
        for s in (-1,1):
            b.C('Myrtle | portal pier',x+s*1.22,y,1.56,.15,2.8,'wood',10)
        b.W('Myrtle | arch',[(x+1.21*cos(t),y,2.94+1.22*sin(t)) for t in [i*pi/20 for i in range(21)]],.128,'brass')
    b.C('Myrtle | finish bell',5,6.93,3.56,.36,.58,'gold',16,.18)
    b.I('Myrtle | clapper',5,6.93,3.19,.13,'darkwood')
    b.c['maze_cells']=35

def _climb():
    b=Bay(150,36,'rope-orchard','云果绳网谷','experience','两棵攀爬树屋、带扶手的悬索桥、绳梯、彩色攀岩墙与返程滑坡。')
    b.B('Orchard | springy surface',0,.77,.23,20.43,16.02,.096,'mint',0,.04)
    for x in (-5.71,5.71):
        b.B('Orchard | high deck',x,2.4,3.25,4.75,4.68,.39,'lightwood')
        for s in (-1,1):
            for t in (-1,1):
                b.C('Orchard | timber',x+2.12*s,2.4+2.09*t,3.38,.188,6.21,'wood',10)
                b.C('Orchard | sleeve',x+2.12*s,2.4+2.09*t,1.07,.245,1.6,'jade',10)
        b.roof(x,2.4,6.4,3.39,'coral' if x<0 else 'jade')
        for k in range(10):
            b.L('Orchard | baluster',(x-2.1+.466*k,4.5,3.39),(x-2.1+.466*k,4.5,4.91),.062,'cream')
        b.L('Orchard | rail',(x-2.17,4.5,4.9),(x+2.17,4.5,4.9),.095,'brass')
    for i in range(17):
        t=i/16;x=-3.42+6.84*t;z=3.42-.76*sin(pi*t)
        b.B('Orchard | bridge slat',x,2.4,z,.38,2.68,.14,'wood',(0,.324*cos(pi*t),0))
        for s in (-1,1):b.L('Orchard | woven tie',(x,2.4+s*1.3,z),(x,2.4+s*1.3,z+1.4),.045,'linen')
    for s in (-1,1):
        for h in (0,.69,1.42):
            b.W('Orchard | bridge line',[(-3.42+6.84*i/16,2.4+s*1.3,3.42+h-.76*sin(pi*i/16)) for i in range(17)],.072,'brass')
    for i in range(7):
        b.L('Orchard | vertical net',(-7.71+i*.66,-2.64,.28),(-7.71+i*.66,.21,3.46),.061,'cream')
        b.L('Orchard | cross net',(-7.71,-2.64+i*.475,.28+.53*i),(-3.75,-2.64+i*.475,.28+.53*i),.061,'cream')
    b.B('Orchard | slide',5.71,-2.91,1.89,2.45,7.17,.18,'peach',(.462,0,0))
    for s in (-1,1):b.L('Orchard | slide guard',(5.71+1.19*s,-6.14,.69),(5.71+1.19*s,.29,3.86),.2,'terra')
    b.B('Orchard | climbing wall',-8.67,2.4,1.86,.24,3.62,3.61,'cream',(0,.42,0))
    for j in range(6):
        for k in range(3):b.I('Orchard | grip',-9.42+.211*j,1.15+1.14*k+.36*(j%2),.58+.48*j,(.17,.25,.145),('jade','terra','peach')[(j+k)%3])

def _drum():
    b=Bay(404,36,'dawn-zoetrope','晨雀走马灯','experience','手摇十六格视觉转鼓，透过观察缝看晨雀飞行的分解姿态；四处独立手柄。')
    b.back()
    for r,h,d,m in ((6.63,.31,.24,'sandstone'),(6.02,.51,.17,'jade'),(4.8,.91,.79,'copper'),(4.54,1.39,.22,'wood')):
        b.C('Zoetrope | turntable',0,1,h,r,d,m,48)
    for i in range(16):
        a=T*i/16
        def p(u,v,h):return (u*cos(a)-v*sin(a),1+u*sin(a)+v*cos(a),h)
        b.B('Zoetrope | slit drum',*p(4.42,0,2.39),.18,1.49,1.86,'jade' if i%2 else 'navy',a,.03)
        b.B('Zoetrope | border',*p(4.53,0,1.78),.06,1.32,.15,'brass',a)
        # Each bird phase is a distinct three-dimensional pose.
        b.I('Zoetrope | body',*p(3.66,0,2.42),(.21,.45,.22),'cream',a)
        b.I('Zoetrope | head',*p(3.66,.35,2.59),.21,'light',a)
        for s in (-1,1):b.L('Zoetrope | wing',p(3.66,.05,2.48),p(3.66+s*.5,-.18,2.49+.49*sin(a*2)),.123,'peach')
        b.C('Zoetrope | rim light',*p(4.54,0,3.33),.097,.19,'light',8)
    for h in (1.54,3.35):b.R('Zoetrope | hoop',0,1,h,4.47,.11,'brass')
    b.C('Zoetrope | spindle',0,1,3.28,.51,5.71,'darkwood')
    for x in (-3.7,3.7):
        for y in (-3.69,5.69):
            b.C('Zoetrope | crank pillar',x,y,.97,.23,1.46,'jade')
            b.R('Zoetrope | crank',x,y,1.66,.58,.06,'brass','Y')
            for s in (-1,1):b.L('Zoetrope | spoke',(x,y,1.66),(x+.48*s,y,1.66+.29*s),.062,'brass')
            b.L('Zoetrope | handle',(x+.48,y,1.95),(x+.48,y-.35,1.95),.088,'wood')
    for i in range(8):
        a=i*pi/4
        b.L('Zoetrope | roof strut',(4.4*cos(a),1+4.4*sin(a),3.35),(0,1,5.52),.106,'gold')
    b.roof(0,1,5.41,5.65,'terra')

def _organ():
    b=Bay(-404,-36,'tide-organ','溪声脚踏琴','experience','八个彩色踏键对应八支不同高度的音管和水流；并肩踩踏组合音阶。')
    b.back()
    b.B('Hydraulis | basin',0,3.31,.56,16.66,8.09,.72,'ivory',0,.12)
    b.B('Hydraulis | water',0,3.31,.94,16,7.51,.11,'water',0,.04)
    for i in range(8):
        x=(i-3.5)*1.85;h=3.52+.56*(7-i)
        m=('coral','terra','peach','gold','mint','teal','jade','navy')[i]
        b.C('Hydraulis | pipe',x,5.84,.98+h/2,.48,h,'copper',20)
        b.C('Hydraulis | bell',x,5.84,1.35+h,.48,.76,'gold',20,.82)
        b.C('Hydraulis | bore',x,5.84,1.74+h,.69,.024,'ink',20)
        for z in (1.18,h+.85):b.R('Hydraulis | pipe band',x,5.84,z,.494,.08,'brass')
        b.B('Hydraulis | mouth',x,5.35,2.31,.52,.065,.48,'ink')
        b.B('Hydraulis | key bed',x,-2.76,.311,1.69,4.31,.258,'deep_jade')
        b.B('Hydraulis | pedal key',x,-2.68,.53,1.48,3.88,.24,m,(.025,0,0),.084)
        b.C('Hydraulis | inlay',x,-3.68,.641,.365,.043,'cream',16)
        b.C('Hydraulis | nozzle',x,.32,1.03,.23,.24,'brass',10)
        b.W('Hydraulis | water arc',[(x,.32+4.89*t,1.131+4*(h*.56)*t*(1-t)) for t in [j/18 for j in range(19)]],.117,'glass')
        b.I('Hydraulis | splash',x,5.21,1.094,(.32,.26,.19),'white')
    for side in (-1,1):
        b.L('Hydraulis | handrail',(side*7.81,-5.29,1.33),(side*7.81,-.74,1.33),.095,'brass')
        for y in (-5.29,-.74):b.C('Hydraulis | post',side*7.81,y,.74,.097,1.16,'jade',8)

def _derby():
    b=Bay(-150,-36,'pebble-derby','山涧弹珠赛','experience','三条并排的蛇形滚珠赛道，入口有手摇提升轮，末端设回球槽和分色球篮。')
    for x,m in ((-6.48,'terra'),(0,'teal'),(6.48,'gold')):
        b.B('Derby | game tray',x,1,.94,5.87,12.41,.34,'wood',(-.043,0,0))
        b.B('Derby | green baize',x,1,1.13,5.64,12.24,.09,'grass_dark',(-.043,0,0))
        def point(t,offset=0):return (x+1.64*sin(4*pi*t)+offset,-4.32+10.41*t,1.71+2.03*t)
        for side in (-1,1):
            b.W('Derby | return rail',[point(i/100,.19*side) for i in range(101)],.074,'cream')
            b.W('Derby | color rail',[point(i/100,.38*side) for i in range(101)],.083,m)
            for t in (0,1):
                b.C('Derby | trestle',x+side*2.31,-4.37+t*10.81,.6,.187,.87,'jade',10)
        for j in range(12):
            t=j/11;xx,yy,zz=point(t)
            b.L('Derby | rail tie',(xx-.43,yy,zz-.11),(xx+.43,yy,zz-.11),.078,'brass')
            b.L('Derby | support',(xx,yy,1.1-.22*t),(xx,yy,zz-.11),.086,'wood')
        for t in (.21,.54,.93):b.I('Derby | rolling marble',*point(t),.292,'peach')
        b.R('Derby | hand wheel',x,-5.36,1.19,.76,.092,'brass','Y')
        b.L('Derby | axle',(x,-5.44,1.19),(x,-4.71,1.19),.11,'jade')
        b.L('Derby | handle',(x+.76,-5.36,1.19),(x+.76,-5.79,1.19),.106,'wood')
        for j in range(5):
            a=j*T/5;b.L('Derby | spoke',(x,-5.36,1.19),(x+.76*cos(a),-5.36,1.19+.76*sin(a)),.059,'brass')
        b.C('Derby | pocket',x+2.05,-4.1,1.67,.61,.59,m,12,.78)
        for j in range(4):b.I('Derby | waiting marble',x+2.05+.37*cos(j*pi/2),-4.1+.37*sin(j*pi/2),1.98,.26,'white')
        b.W('Derby | ball lift',[(x-2.36,-4.15,1.54),(x-2.36,6.92,3.25),(x-2.06,6.92,3.89),(x,6.92,3.89),(x,6.07,3.85)],.132,m)
        for side in (-1,1):b.C('Derby | finish post',x+side*1.05,6.27,3.04,.073,4.71,'brass',8)
        for j in range(6):b.B('Derby | pennant',x+(j-2.5)*.35,6.27,5.04,.35,.082,.67,m if j%2 else 'white')

def _whales():
    b=Bay(150,-36,'whale-rockers','鲸歌跷跷湾','ride','三对鲸鱼座椅围绕独立摇轴上下跷动，配有扶手、靠背、脚蹬和缓冲墩。')
    b.B('Whales | rubber pad',0,1,.245,19.78,14.86,.127,'mint',0,.05)
    for j,y in enumerate((-4.,1.,6.)):
        a=(.12,-.097,.05)[j]
        def z(x):return 1.58+x*sin(a)
        for s in (-1,1):
            b.C('Whales | mount',0,y+s*1.13,.93,.41,1.29,'coral',10,.233)
            b.C('Whales | buffer',s*5.87,y,.54,.49,.48,'rubber',12)
        b.L('Whales | pivot',(0,y-1.52,1.58),(0,y+1.52,1.58),.262,'brass')
        for s in (-1,1):
            b.L('Whales | beam',(0,y+s*.68,1.58),(-6.2,y+s*.68,z(-6.2)),.17,'deep_jade')
            b.L('Whales | beam',(0,y+s*.68,1.58),(6.2,y+s*.68,z(6.2)),.17,'deep_jade')
        for s in (-1,1):
            x=s*5.5;h=z(x);m=('teal','navy','coral')[j]
            b.I('Whales | painted body',x,y,h+.27,(2.16,1.06,.76),m)
            b.I('Whales | nose',x-s*1.26,y,h+.53,(.96,1.03,.91),m)
            for side in (-1,1):
                b.I('Whales | eye',x-s*1.61,y+.91*side,h+.82,.129,'ink')
                b.I('Whales | tail fluke',x+s*2.31,y+side*.44,h+.81,(.8,.38,.23),m,s*side*.56)
                b.L('Whales | grab rail stanchion',(x-s*.77,y+.46*side,h+.9),(x-s*.77,y+.46*side,h+1.59),.067,'brass')
            b.L('Whales | grab rail',(x-s*.77,y-.46,h+1.59),(x-s*.77,y+.46,h+1.59),.076,'cream')
            b.L('Whales | foot bar',(x-s*.48,y-1.23,h-.17),(x-s*.48,y+1.23,h-.17),.085,'wood')
            b.B('Whales | saddle',x+.27*s,y,h+1.04,1.11,1.43,.21,'peach',0,.074)
            b.B('Whales | backrest',x+.91*s,y,h+1.34,.21,1.42,.87,'wood',0,.076)

def _botany():
    b=Bay(404,-36,'leaf-laboratory','叶脉配对工坊','experience','三组花叶果实翻转配对板，配合真实造型的花圃、触感样本台和手持观察镜架。')
    for j,x in enumerate((-6.4,0,6.4)):
        m=('coral','gold','lavender')[j]
        b.B('Botany | garden box',x,5.6,.62,5.63,4.92,.88,'wood',0,.09)
        b.B('Botany | soil',x,5.6,1.085,5.38,4.75,.085,'grass_dark')
        for i in range(5):
            angle=T*i/5;u=x+1.61*cos(angle);v=5.6+1.52*sin(angle);h=2.76+.72*cos(angle)
            b.L('Botany | stem',(u,v,1.12),(u,v,h),.077,'jade')
            for s in (-1,1):b.I('Botany | leaf',u+s*.34,v,1.84,(.58,.22,.15),'leaf_light',.47*s)
            for k in range(4+j):
                a=k*T/(4+j)
                b.I('Botany | petal',u+.41*cos(a),v+.41*sin(a),h,(.43,.24,.2),m,a)
            b.I('Botany | pollen',u,v,h+.12,.27,'peach')
        for s in (-1,1):
            b.C('Botany | frame',x+s*2.56,1.36,1.74,.145,3.12,'jade',10)
            b.I('Botany | copper cap',x+s*2.56,1.36,3.36,.217,'brass')
        for k in range(2):
            h=1.17+1.27*k
            b.L('Botany | turn axle',(x-2.64,1.36,h),(x+2.64,1.36,h),.081,'brass')
            for i in range(3):
                xx=x+1.56*(i-1);col=(i+j+k)%3
                b.B('Botany | flip tile',xx,1.36,h,1.34,.31,1.08,'cream',0,.07)
                for p in range(3+col):
                    a=T*p/(3+col)
                    b.I('Botany | raised glyph',xx+.26*cos(a),1.16,h+.26*sin(a),(.162,.088,.147),('coral','gold','lavender')[col],a)
                b.I('Botany | glyph heart',xx,1.124,h,.129,'jade')
        b.B('Botany | sample table',x,-3.37,1.01,4.79,1.74,.22,'lightwood',0,.06)
        for s in (-1,1):b.C('Botany | table leg',x+s*1.97,-3.37,.58,.145,.85,'brass',10)
        for i in range(3):b.I('Botany | leaf sample',x+1.42*(i-1),-3.37,1.211,(.55,.26,.107),('leaf','jade','leaf_light')[i],.54*i)
        b.C('Botany | magnifier post',x+1.25,-3.11,1.45,.053,.69,'ink',8)
        b.L('Botany | magnifier arm',(x+1.25,-3.11,1.74),(x+.68,-3.37,1.74),.065,'ink')
        b.R('Botany | magnifier',x,-3.37,1.74,.65,.077,'brass')
        b.C('Botany | lens',x,-3.37,1.74,.59,.048,'glass',24)

def build():
    _bees();_maze();_climb();_drum()
    _organ();_derby();_whales();_botany()
