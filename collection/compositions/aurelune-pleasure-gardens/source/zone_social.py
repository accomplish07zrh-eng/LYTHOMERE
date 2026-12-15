"""Mooncourt, Stones & Tea and the Three Leaves club, social interiors.
Independent Blender collections. Physical open doors. Hide ROOF_* for cutaway.
Shared ornament kit: park_common.py and zone_interiors.py; no paid/external art.
These are social board games only. No stakes, payouts, wagering or game logic.
"""
from park_common import *
import zone_interiors as I
from zone_interiors import _Kit as Kit
from math import tau
from random import Random

CAMERAS={
    'social-mooncourt':((-283.6,-29.2,2.68),(-286,-39.8,1.85)),
    'social-teahouse':((202.7,29.4,2.68),(210,38.4,1.46)),
    'social-cardroom':((337.1,-29.3,2.42),(330,-39.4,1.33))
}

def _hall(slug,title,x,y,desc,wall,trim,floor,labeltext,h):
    c=asset('social-quarter',slug,title,'experience',(x,y,0),desc)
    c['camera_xyz']=list(CAMERAS[slug][0]);c['look_at']=list(CAMERAS[slug][1])
    c['cutaway']='Hide ROOF_* objects in this collection'
    s=1 if y<0 else -1
    I._shell(c,x,y,37,20,h,s,wall,trim,floor,6,'bright' if s<0 else 'dark')
    B=Kit(c,'Invitation | recessed threshold and scalloped lightbox',x,y)
    B.cube(0,s*11.08,.078,8.1,2.08,.156,'limestone')
    B.cube(0,s*11.01,4.54,9.72,2.61,.31,trim)
    B.cube(0,s*11.02,4.32,9.79,2.66,.14,'brass')
    B.cube(0,s*12.03,5.04,9.56,.26,1.08,'deep_jade')
    B.cube(0,s*12.08,5.63,9.84,.34,.16,'gold')
    for j in (-1,1):
        B.post(j*3.53,s*11.46,.156,.26,4.21,'wood',10,.21)
        B.post(j*3.53,s*11.46,.156,.39,.46,'brass',10,.32)
        B.ball(j*4.15,s*11.96,3.71,(.30,.30,.51),'light',10,6)
        B.post(j*4.15,s*11.96,4.13,.32,.15,'copper')
        B.star(j*4.11,s*12.19,5.03,.33,'gold',True,5)
        for k in range(4):
            u=j*(5.65+3.5*k)
            B.cube(u,s*10.81,4.01,.19,.23,2.0,'gold')
            B.ball(u,s*11.0,3.11,(.31,.31,.56),'light',8,6)
            B.post(u,s*11,3.61,.39,.135,'brass')
            B.post(u,s*11,2.58,.27,.143,'brass')
    B.done()
    I._sign(c,x,y+s*12.19,5.04,labeltext,.628,s)
    return c

def _chair(B,u,v,a,m,high=False):
    # Facing the centre; local positive Y is the player's back.
    def p(dx,dy):return (u+dx*sin(a)+dy*cos(a),v-dx*cos(a)+dy*sin(a))
    for i in (-1,1):
        for t in (-1,1):B.post(*p(i*.264,t*.244),.186,.047,.52,'darkwood',6)
    B.cube(u,v,.674,.71,.73,.124,'darkwood',a-pi/2)
    B.cube(u,v,.758,.679,.68,.101,m,a-pi/2)
    z=1.67 if high else 1.399
    for i in (-1,1):B.post(*p(i*.30,.311),.70,.047,z-.67,'wood',6)
    B.cube(*p(0,.315),(z+.89)/2,.65,.095,z-.89,m,a-pi/2)
    B.cube(*p(0,.315),z,.725,.134,.093,'gold',a-pi/2)
    if high:B.ball(*p(0,.315),z,(.32,.072,.19),m,9,5,a-pi/2)

def _rack(c,x,y,s,books=False,name='Lending library'):
    R=Random(int(abs(x)*100));B=Kit(c,name,x,y)
    B.cube(0,-s*.46,2.03,5.62,.175,3.76,'darkwood')
    for j in (-1,0,1):B.cube(j*2.78,0,2.03,.14,1.04,3.76,'wood')
    for j in range(5):
        h=.46+.84*j
        B.cube(0,0,h,5.72,1.06,.119,'lightwood')
        if j==4:break
        for k in (-1,1):
            n=7 if books else 4
            for i in range(n):
                u=k*(.15+(i+.5)*2.47/n)
                v=R.uniform(.44,.71)
                m=R.choice(['coral','teal','jade','navy','copper','lavender','cream','terra'])
                B.cube(u,0,h+.06+v*.5,2.38/n,.67,v,m)
                B.cube(u,s*.342,h+.13+v*.22,1.98/n,.037,.046,'gold')
                if not books:B.star(u,s*.369,h+.1+v*.58,.13,'cream',True,5)
    B.cube(0,0,3.96,5.91,1.11,.17,'brass')
    B.done()

def _pendant(B,u,v,h,z,m='light'):
    B.rod((u,v,z+.45),(u,v,h),.043,'brass',6)
    B.ball(u,v,z,(.43,.43,.51),m,10,6)
    B.post(u,v,z+.29,.57,.39,'brass',12,.17)
    B.post(u,v,z-.44,.24,.08,'brass')

def _court():
    x,y=-286,-37
    c=_hall('social-mooncourt','月隐狼人杀会馆',x,y,
        '十二人叙事圆桌与身份卡、主持台、月相时钟、双侧讨论包厢和角色书架。',
        'stone','navy','darkwood','MOONCOURT',7.32)
    c['discussion_seats']=12
    I._hip(c,x,y,37,20,7.32,4.12,'navy',.67,'Mooncourt_Slate')
    for i in (-1,1):I._corner(c,x+14*i,y+5.6,7.32,2.74,8.73,'deep_jade','Mooncourt_Spire')
    B=Kit(c,'ROOF_Mooncourt_Lunar_Clock',x,y,11.47)
    B.post(0,0,0,2.26,1.56,'jade',12,1.91)
    B.hoop(0,0,4.6,3.59,.19,'gold','Y',40)
    B.ball(0,0,4.6,(2.96,.48,2.96),'light',24,13)
    B.ball(-.64,.36,5.22,(2.7,.31,2.7),'navy',24,13)
    B.star(-1.0,.69,5.2,1.06,'gold',True,4)
    B.done()
    B=Kit(c,'Council | twelve individual seats, role cards and wax seals',x,y-.72)
    B.post(0,0,.19,5.73,.057,I.PLUM,48)
    B.hoop(0,0,.248,5.21,.039,'gold','Z',48)
    B.post(0,0,.252,1.72,.18,'brass',24,1.49)
    B.post(0,0,.43,1.38,.63,'wood',20,1.66)
    B.post(0,0,1.06,3.28,.19,'lightwood',48)
    B.post(0,0,1.25,3.10,.048,I.CELESTIAL,48)
    B.hoop(0,0,1.308,3.14,.039,'brass','Z',48)
    B.hoop(0,0,1.306,1.87,.027,'gold','Z',48)
    B.star(0,0,1.313,1.72,'brass',False,12)
    B.post(0,0,1.319,.42,.11,'brass',12)
    B.ball(0,0,1.68,.31,I.STAR,14,8)
    for j in range(12):
        a=tau*(j+.5)/12;u,v=cos(a),sin(a)
        _chair(B,3.87*u,3.87*v,a,I.VEL if j%2 else 'teal',True)
        B.cube(2.68*u,2.68*v,1.325,.36,.51,.041,'cream',a-pi/2)
        B.cube(2.68*u,2.68*v,1.352,.315,.466,.018,'navy' if j%2 else I.VEL,a-pi/2)
        B.star(2.68*u,2.68*v,1.364,.122,'gold',False,5,a)
        p=2.48*u+.44*v;q=2.48*v-.44*u
        B.post(p,q,1.299,.097,.209,'brass',10,.13)
        B.post(p,q,1.509,.097,.006,'darkwood',10)
        B.rod((2.28*u-.44*v,2.28*v+.44*u,1.308),(2.28*u-.44*v,2.28*v+.44*u,1.566),.064,'linen',8)
        B.ball(2.28*u-.44*v,2.28*v+.44*u,1.641,(.049,.049,.104),'light',6,4)
    B.done()
    B=Kit(c,'Night theatre | moon phases, pine relief and narrator dais',x,y)
    B.cube(0,-9.40,3.54,15.27,.32,6.73,I.CELESTIAL)
    B.rod((0,-9.19,4.11),(0,-9.03,4.11),2.24,'light',36)
    B.rod((-.54,-9.02,4.44),(-.54,-8.94,4.44),2.0,I.CELESTIAL,36)
    B.hoop(0,-8.91,4.11,2.47,.075,'brass','Y',48)
    B.star(-.71,-8.88,4.72,.65,'gold',True,4)
    for i in range(26):
        u=-7.18+.56*i;h=1.4+1.37*(1+cos(i*1.4))*(abs(u)/7)**.56
        B.post(u,-8.59,.20,.071,h*.67,'wood',6)
        for j in range(2):B.post(u,-8.57,.56+j*h*.28,.54,h*.68,'jade' if i%2 else 'deep_jade',5,.015)
        B.star(u,-9.01,5.64+.68*sin(i*6.82),.155,'gold',True,4)
    B.cube(0,-7.21,.335,6.18,1.69,.33,'wood')
    B.cube(0,-7.19,.94,1.95,1.09,.97,'jade')
    B.cube(0,-7.19,1.51,2.21,1.16,.21,'brass')
    for s in (-1,1):
        for j in range(7):B.post(s*(6.32+.224*j),-8.83+.14*(j%2),.22,.23,6.37,I.VEL if j%2 else I.PLUM,8,.21)
        B.cube(s*8.11,-5.94,2.13,.27,7.14,3.87,'wood')
        B.cube(s*8.11,5.91,2.13,.27,7.21,3.87,'wood')
        B.hoop(s*8.11,0,2.09,2.45,.155,'brass','X',20,6,pi)
        B.cube(s*13,1.76,.208,7.61,6.54,.052,'navy')
        B.post(s*13,1.76,.24,.56,.74,'brass',10,.31)
        B.post(s*13,1.76,.98,1.46,.16,'lightwood',20)
        for k in range(5):
            a=tau*k/5;_chair(B,s*13+2.01*cos(a),1.76+2.01*sin(a),a,I.VEL)
        _rack(c,x+s*13,y-8.35,1,True,'Mooncourt | folios and role archive')
        I._palm(c,x+16*s,y+6.82,3.96)
    B.done()
    B=Kit(c,'ROOF_Mooncourt_Orrery_Lights',x,y-.72)
    B.hoop(0,0,4.15,3.22,.087,'brass','Z',36)
    for k in range(12):
        a=tau*k/12
        _pendant(B,3.22*cos(a),3.22*sin(a),7.4,4.04 if k%2 else 4.41)
    B.done()

def _table(B,u,v,cloth,side=1.12):
    for i in (-1,1):
        for j in (-1,1):B.post(u+i*side*.79,v+j*side*.79,.17,.069,.82,'darkwood',6,.115)
    B.cube(u,v,1.022,side*2,side*2,.164,'wood')
    B.cube(u,v,1.117,side*1.89,side*1.89,.038,cloth)
    for j in (-1,1):
        B.cube(u+j*side,v,1.159,.082,side*2+.081,.1,'brass')
        B.cube(u,v+j*side,1.159,side*2,.082,.1,'brass')
    for k in range(4):
        a=k*pi/2
        _chair(B,u+(side+.54)*cos(a),v+(side+.54)*sin(a),a,'jade' if k%2 else 'teal')

def _board(B,go):
    if go:
        B.cube(0,0,1.177,1.60,1.60,.076,'lightwood')
        for j in range(-9,10):
            B.cube(j*.081,0,1.22,.006,1.465,.006,'darkwood')
            B.cube(0,j*.081,1.22,1.465,.006,.006,'darkwood')
        for j in range(48):
            u=(((j*71)%17)-8)*.081;v=(((j*37)%19)-9)*.081
            B.post(u,v,1.227,.036,.031,'ink' if j%2 else 'white',8)
        for i in (-1,1):B.post(i*.89,0,1.15,.114,.13,'darkwood',10,.15)
    else:
        B.cube(0,0,1.177,1.56,1.73,.076,'lightwood')
        for j in range(10):B.cube(0,-.72+j*.16,1.22,1.288,.011,.009,'darkwood')
        for a in (-1,1):
            for j in range(9):B.cube(-.64+j*.16,.40*a,1.22,.012,.643,.009,'darkwood')
            B.cube(.64*a,0,1.22,.012,.16,.009,'darkwood')
            for k in (-1,1):B.cube(0,.56*a,1.221,.456,.012,.009,'darkwood',pi/4*k)
            for j in range(16):
                u=-.64+j*.16 if j<9 else ((j-9.5)*.96 if j<11 else (j-13)*.32)
                v=a*(.72 if j<9 else (.4 if j<11 else .24))
                B.post(u,v,1.227,.071,.052,'cream',12)
                ink='terra' if a>0 else 'ink'
                B.hoop(u,v,1.282,.058,.006,ink,'Z',10,3)
                B.cube(u,v,1.284,.071,.013,.009,ink,j*pi/7)
                B.cube(u,v,1.284,.011,.061,.009,ink,j*pi/7)

def _tilewall(B):
    for k in range(4):
        a=tau*k/4;u,v=cos(a),sin(a)
        for i in range(17):
            t=(i-8)*.083
            for j in (0,1):
                U=u*.774+t*v;V=v*.774-t*u
                B.cube(U,V,1.182+.086*j,.079,.119,.082,'ivory',a-pi/2)
                B.cube(U,V,1.220+.086*j,.078,.118,.016,'teal',a-pi/2)
        for i in range(4):
            t=(i-1.5)*.141
            U=u*.381+t*v;V=v*.381-t*u
            B.cube(U,V,1.181,.107,.167,.09,'white',a-pi/2)
            for j in range(i+1):
                B.post(U+u*(j-i/2)*.032,V+v*(j-i/2)*.032,1.227,.014,.008,'red' if i%2 else 'jade',6)

def _tea():
    x,y=205,37
    c=_hall('social-teahouse','竹影棋牌茶室',x,y,
        '四方麻将桌、象棋河界与围棋棋盘；茶席、竹隔扇、陈列柜和温壶台。',
        'cream','jade','lightwood','STONES  &  TEA',6.38)
    I._hip(c,x,y,37,20,6.38,3.23,'jade',.51,'Teahouse_Eaves',2.38)
    I._hip(c,x,y,22,8.2,9.64,3.81,'deep_jade',.91,'Teahouse_Ridge',1.89)
    B=Kit(c,'ROOF_Teahouse_Ridge_Crest',x,y)
    B.rod((-10.45,0,13.53),(10.45,0,13.53),.29,'gold')
    for s in (-1,1):
        B.rod((s*10.26,0,13.53),(s*11.74,0,14.70),.27,'brass',8,.07)
        B.ball(s*11.76,0,14.75,.29,'light')
    B.done()
    c['mahjong_tables']=4;c['xiangqi_tables']=2;c['go_tables']=2
    for s in (-1,1):
        for i in range(2):
            for j in range(2):
                u=s*(4.18+7.15*i);v=-3.98+7.67*j
                B=Kit(c,'Tea room | '+('mahjong' if i else ('Go' if j else 'xiangqi')),x+u,y+v)
                B.cube(0,0,.204,5.58,5.58,.026,'sandstone')
                _table(B,0,0,'jade' if i else 'sand')
                if i:_tilewall(B)
                else:_board(B,j==1)
                B.done()
        _rack(c,x+s*12.72,y+8.87,-1,False,'Tea archive | ceramic canisters and boxes')
        I._palm(c,x+16.41*s,y-6.58,4.18)
        B=Kit(c,'Tea room | open bamboo screen with circular window',x+s*7.85,y)
        for j in (-1,1):
            B.cube(0,6.03*j,1.81,.20,5.96,3.28,'linen')
            for k in range(11):B.post(0,j*(3.1+k*.554),.17,.057,3.61,'wood',6)
            for v in (.58,2.66,3.61):B.cube(0,6.02*j,v,.258,6.01,.108,'brass')
        B.done()
    B=Kit(c,'Tea service | tasting counter, porcelain and moon window',x,y)
    B.cube(0,8.09,.67,8.74,1.55,1.0,'jade');B.cube(0,8.09,1.224,8.89,1.71,.13,'wood')
    B.rod((0,9.56,3.35),(0,9.41,3.35),2.4,'mint',36)
    B.hoop(0,9.31,3.35,2.39,.11,'brass','Y',36)
    for i in range(7):
        u=(i-3)*.48
        B.post(u,9.19,1.64,.052,2.8+.73*sin(i*.72),'deep_jade',6)
        for j in range(3):
            a=2.56+.6*j+.39*sin(i)
            B.rod((u,9.20,a),(u+.33*(-1)**j,9.18,a+.24),.073,'jade',6,.016)
    for j in (-1,0,1):
        u=j*2.55;B.cube(u,8.1,1.32,2.01,.98,.071,'brass')
        B.ball(u+.44,8.24,1.60,(.26,.25,.24),'cream',10,6)
        B.rod((u+.55,8.24,1.59),(u+.82,8.25,1.86),.091,'white',7,.065)
        B.post(u+.44,8.24,1.82,.178,.07,'gold',10)
        for k in range(3):B.post(u-.65+k*.274,7.99,1.36,.083,.175,'white',8,.12)
    B.done()
    B=Kit(c,'ROOF_Teahouse_Silk_Lanterns',x,y)
    for u in (-11.33,-4.18,4.18,11.33):
        for v in (-3.98,3.69):_pendant(B,u,v,6.47,3.46)
    B.done()

def _hand(B,u,v,z,a,i,back=False):
    B.cube(u,v,z,.145,.208,.009,'cream',a)
    if back:
        B.cube(u,v,z+.008,.13,.191,.006,'teal' if i%2 else 'terra',a)
        B.star(u,v,z+.012,.047,'gold',False,6,a)
    else:
        m='terra' if i%2 else 'ink'
        if i%4==0:B.star(u,v,z+.006,.041,m,False,4,a)
        elif i%4==1:B.cube(u,v,z+.006,.048,.048,.004,m,a+pi/4)
        elif i%4==2:
            for k in range(3):B.post(u+.021*cos(k*tau/3+a),v+.021*sin(k*tau/3+a),z+.005,.021,.005,m,7)
        else:B.post(u,v,z+.005,.029,.005,m,7)

def _cards():
    x,y=335,-37
    c=_hall('social-cardroom','三叶斗地主与桌游馆',x,y,
        '六张三人斗地主牌桌、三张底牌与手牌，四人策略桌游、借阅书墙、游戏盒与迎宾台。',
        'ivory','terra','limestone','THREE  LEAVES',6.61)
    c['three_player_tables']=6;c['boardgame_tables']=2
    I._hip(c,x,y,37,20,6.61,3.72,'terra',.69,'Three_Leaves')
    for u in (-10.88,10.88):I._dome(c,x+u,y,10.35,3.77,3.1,'copper','Cardroom_Skylight',10)
    B=Kit(c,'ROOF_Three_Leaves_Fan',x,y,10.39)
    for i in range(3):
        u=(i-1)*2.14
        B.cube(u,0,1.78,2.36,.58,3.48,'cream')
        B.cube(u,.33,1.78,2.11,.19,3.19,['teal','navy','terra'][i])
        B.star(u,.44,1.92,.83,'light',True,i+4)
        B.post(u,0,3.47,.15,.76,'brass',8)
        B.ball(u,0,4.37,.22,'light')
    B.done()
    for s in (-1,1):
        for i,(a,b) in enumerate(((4.42,3.58),(5.33,-3.68),(11.26,-3.86))):
            B=Kit(c,'Three Leaves | 3 chairs, 3 hands and centre cards',x+a*s,y+b)
            B.post(0,0,.179,2.43,.032,'sandstone',24)
            B.hoop(0,0,.215,2.28,.037,'gold','Z',24)
            B.post(0,0,.213,.55,.124,'ink',12,.38)
            B.post(0,0,.337,.195,.656,'brass',10,.31)
            B.post(0,0,.992,1.25,.113,'darkwood',32)
            B.post(0,0,1.106,1.19,.046,'teal' if i%2 else 'jade',32)
            B.hoop(0,0,1.144,1.191,.041,'brass','Z',32)
            for j in range(3):
                t=tau*j/3+pi*.5
                _chair(B,1.68*cos(t),1.68*sin(t),t,'coral' if not j else 'teal')
                for k in range(17):
                    g=t+(k-8)*.061
                    _hand(B,.891*cos(g),.891*sin(g),1.16+k*.005,g-pi/2,k,j==1)
                _hand(B,(j-1)*.176,0,1.166,0,i+j)
            B.done()
        B=Kit(c,'Strategy | four-player landscape tile game',x+s*15.44,y+.15)
        _table(B,0,0,'cream')
        for i in range(-2,3):
            for j in range(-2,3):
                if abs(i+j)>2:continue
                u=i*.334+j*.167;v=j*.29
                B.post(u,v,1.14,.188,.035,['teal','sandstone','mint','grass','peach'][(i+2*j)%5],6,None,pi/6)
                if (i+j)%3==0:
                    B.post(u,v,1.175,.057,.142,'terra',6,.028)
                    B.ball(u,v,1.326,.061,'coral',6,4)
        B.done()
        _rack(c,x+s*7.17,y-8.62,1,True,'Club | illuminated bookcase')
        _rack(c,x+s*13.44,y-8.62,1,False,'Club | board game display')
        I._palm(c,x+s*16.35,y+6.82,4.61)
    I._desk(c,x+11.25,y+5.41,5.56,1,'terra','Three Leaves | reservations and borrow desk')
    B=Kit(c,'Club | window bench, pillows and back-wall mosaic',x,y)
    B.cube(-11.78,5.42,.50,5.26,1.54,.64,'wood')
    B.cube(-11.78,5.42,.88,5.18,1.45,.22,'peach')
    B.cube(-11.78,6.07,1.23,5.19,.39,.8,'rose')
    for i in range(4):B.ball(-13.51+i*1.17,5.74,1.31,(.48,.21,.45),'cream' if i%2 else 'teal')
    for i in range(3):
        u=(i-1)*2.31
        B.cube(u,-9.46,3.11,2.19,.31,3.55,'wood')
        B.cube(u,-9.27,3.11,2.03,.16,3.31,['rose','jade','navy'][i])
        B.star(u,-9.18,3.11,.77,'light',True,i+4)
    B.done()
    B=Kit(c,'ROOF_Club_Lanterns',x,y)
    for s in (-1,1):
        for u,v in ((4.42,3.58),(5.33,-3.68),(11.26,-3.86),(15.44,.15)):_pendant(B,s*u,v,6.68,3.74)
    B.done()

def build():
    I._pal()
    _court()
    _tea()
    _cards()
