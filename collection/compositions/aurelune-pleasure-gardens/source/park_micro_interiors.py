"""Cabinet of tiny curios | original tabletop models for LYTHOMERE.

These are separate 1:1 metre Blender assets: the origin of each group is its
actual support plane, NOT the parent venue's ground datum. Parent-prop linkage
is metadata only, so a case, a lamp or an entire tea service exports by itself.
All decoration is editable model geometry, including legible baked lettering.
"""
import bpy
import math
from math import sqrt,hypot,pi,tau,cos,sin,atan2
from mathutils import Vector
from random import Random
from park_common import asset,mat,M
import indoor_detail as D

def _surfaces():
    global IV,TEAL,INK,CHERRY,HONEY,PAPER,WALNUT,SKY,SHINE,ICE,BRONZE,FOAM,OCEAN,OLIVE,BISQUE
    D._palette()
    IV=mat('Porceleine_Bone','#F6E7CF',.035,.204,.038)
    TEAL=mat('Porceleine_Celadon','#3A8D7E',.19,.215,.036)
    INK=mat('Enamel_Azul','#1E283B',.125,.25,.018)
    CHERRY=mat('Enamel_Cinnabar','#BB4B43',.083,.31,.042)
    HONEY=mat('Amber_Tea','#B3541E',.073,.147,.057)
    PAPER=mat('Printed_Ivory','#F0E0BB',.025,.62,.085)
    WALNUT=mat('Carved_Rosewood','#653931',.009,.42,.026)
    SKY=mat('Enamel_Birdsong','#69B9BC',.14,.207,.082)
    SHINE=mat('Cabinet_Lantern','#FFD18A',.031,.36,1.32)
    ICE=mat('Cabinet_Lens','#C2E4D7',.18,.109,.031)
    ICE.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.146
    ICE.diffuse_color=(*ICE.diffuse_color[:3],.146)
    if hasattr(ICE,'surface_render_method'):ICE.surface_render_method='DITHERED'
    BRONZE=mat('Cabinet_Ormolou','#D59853',.69,.227,.079)
    FOAM=mat('Porceleine_Milk','#FAF0DB',.02,.412,.094)
    OCEAN=mat('Cabinet_Seaglass','#2D6583',.16,.217,.093)
    OLIVE=mat('Cabinet_Matcha','#80944A',.013,.51,.054)
    BISQUE=mat('Cabinet_Shortcake','#DE945B',.016,.49,.084)

class _Small(D.Kit):
    """Local origin is the contact point. Profiles can return inside a vessel."""
    def __init__(self,c,label):
        super().__init__(c,'Cabinet | '+label,h=c['anchor_z'])
    def stroke(self,pts,r,m,n=7):
        # Swept, variable-width circular tubing. Transport the previous normal
        # to keep a kettle or jug handle continuous through vertical tangents.
        p=[Vector(q) for q in pts];v=[];f=[];s=None
        for j,q in enumerate(p):
            a=(p[min(j+1,len(p)-1)]-p[max(0,j-1)]).normalized()
            if s is None:
                s=a.cross(Vector((0,1,0)) if abs(a.y)<.84 else Vector((0,0,1))).normalized()
            s=(s-a*a.dot(s)).normalized();t=a.cross(s)
            R=r if isinstance(r,(int,float)) else r[j]
            v.extend(tuple(q+R*(s*cos(k*tau/n)+t*sin(k*tau/n))) for k in range(n))
            if j:
                for k in range(n):
                    u=(j-1)*n+k;w=(j-1)*n+(k+1)%n;f.append((u,w,w+n,u+n))
        f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
        self.poly(v,f,m)
    def turn(self,x,y,z,profile,m,n=24):
        self.lathe(x,y,z,profile,m,n)
    def lining(self,x,y,z,r,m= None,th=.0015,n=28):
        self.hoop(x,y,z,r,th,BRONZE if m is None else m,'Z',n,5)
    def border(self,x,y,z,w,h,r,m,rot=0):
        # A pair of fillets, inlaid into the horizontal surface.
        for j in (-1,1):
            self.cube(x-j*h*.5*sin(rot),y+j*h*.5*cos(rot),z,w+r,r,r,m,rot)
            self.cube(x+j*w*.5*cos(rot),y+j*w*.5*sin(rot),z,r,h,r,m,rot)
    def arc(self,x,y,z,r,a,b,th,m,n=16):
        self.stroke([(x+r*cos(a+(b-a)*i/n),y+r*sin(a+(b-a)*i/n),z) for i in range(n+1)],th,m,5)
    def finish(self,label=None,a=0):
        o=self.done()
        if o is None:return
        if a:o.rotation_euler.z=a
        o['anchor_surface']='tabletop'
        if label:o['function']=label
        # Smooth curved silversmith forms but retain crisp vertical edges.
        for p in o.data.polygons:
            if len(p.vertices)==4 and abs(p.normal.z)>.001 and abs(p.normal.z)<.998:p.use_smooth=True
        return o

def _new(host,slug,title,pos,caption,side=-1,span=.50):
    anchor=(host['anchor_x']+pos[0],host['anchor_y']+pos[1],pos[2])
    c=asset('interior-props','mini-'+slug,title,'prop',anchor,caption)
    c['host_asset_id']=host['asset_id'];c['surface']='counter';c['anchor_kind']='support plane'
    c['independent_prop']=True;c['is_micro']=True;c['mount']='tabletop'
    c['prop_type']={'social-teahouse':'茶具','social-mooncourt':'陈设','social-cardroom':'桌游',
                    'lucent-ocean':'海洋展件','lucent-palm':'餐饮','lucent-museum':'机械展件',
                    'lucent-orrery':'票务用品'}.get(host['asset_id'],'室内陈设')
    x,y,z=anchor
    c['camera_xyz']=[x-.54*span,y+side*1.26*span,z+.82*span]
    c['look_at']=[x,y,z+.215*span]
    c['lens_mm']=56.;c['suggested_dof']=4.
    return c

def _sign(B,x,y,z,text,width,m,side=-1):
    B.text(x,y,z,text,width/(len(text)*1.10),m,side)

def _tea_leaf(B,p,a,L,col,q=.004):
    v=Vector((L*cos(a),L*sin(a),q));b=Vector((-L*sin(a)*.15,L*cos(a)*.15,0))
    p=Vector(p);V=[p,p+v*.34+b,p+v*.72+b*.92,p+v,p+v*.72-b,p+v*.34-b,p+v*.42+Vector((0,0,.0023))]
    B.poly([tuple(u) for u in V],[(6,(j+1)%6,j) for j in range(6)],col)
    B.rod(p,p+v*.74+Vector((0,0,.0024)),.0007,BRONZE,5,.0003)

def _spoon(B,x,y,z,a,scale=1):
    def pt(u,v,w):
        return x+scale*(u*cos(a)-v*sin(a)),y+scale*(u*sin(a)+v*cos(a)),z+scale*w
    B.stroke([pt(t,0,k) for t,k in ((-.044,.003),(-.038,.005),(.016,.005),(.035,.011),(.041,.012))],
             [.004*scale,.0047*scale,.0024*scale,.0028*scale,.0026*scale],BRONZE,7)
    B.ball(*pt(.058,0,.008),(.022*scale,.013*scale,.0067*scale),BRONZE,12,5,a)
    B.ball(*pt(.058,0,.012),(.018*scale,.010*scale,.003*scale),'gold',12,4,a)

def _present(B,x,y,z,w,d,h,m,a=0,edge=.004):
    B.soft(x,y,z+h/2,w,d,h,edge,m,a)
    B.border(x,y,z+h+.00052,w-.019,d-.019,.0015,BRONZE,a)

def _reading(c,label,title,x,y,z,dx,dy,tint,power,col):
    # A functional downsized desk luminaire. Its editable shade travels with
    # the prop; the actual photometric light belongs to its original venue.
    a=_new(c,'lamp-'+label,title,(x,y,z),'黄铜座、珐琅灯罩、弯颈与拉绳，供桌面展品阅读照明。',-1,.63)
    a['prop_type']='台灯'
    B=_Small(a,'adjustable reading light | '+label)
    B.turn(0,0,0,[(.059,0),(.064,.006),(.063,.011),(.044,.024),(.024,.026),(.022,.039),(.012,.051)],BRONZE,19)
    B.turn(0,0,.049,[(.018,0),(.017,.018),(.012,.042),(.011,.328),(.018,.344),(.018,.369),(.011,.383)],tint,15)
    B.stroke([(0,0,.418),(dx*.07,dy*.07,.514),(dx*.23,dy*.23,.601),(dx*.51,dy*.51,.650),
              (dx*.82,dy*.82,.656),(dx,dy,.640),(dx,dy,.602)],.0114,BRONZE,10)
    B.ball(0,0,.456,.022,BRONZE,11,6)
    B.turn(dx,dy,.535,[(.097,0),(.102,.007),(.083,.026),(.051,.055),(.025,.066),(.023,.081)],tint,22)
    B.post(dx,dy,.533,.090,.003,SHINE,22)
    B.lining(dx,dy,.540,.101,BRONZE,.0028,22)
    B.post(dx+.044,dy,.425,.0017,.107,BRONZE,6)
    B.ball(dx+.044,dy,.420,.0064,tint,8,4)
    B.finish()
    D._softbox(c,'Cabinet_'+label,(x+dx,y+dy,z+.517),(x+dx,y+dy,z-.05),power,col,.188)

def _tea(c):
    # Between the existing three counters: a 0.54 m bay. The three objets
    # stand on the original counter, not on another detachable asset.
    t,x,y=1.289,-1.276,8.085
    a=_new(c,'celadon-pot','初霁·青瓷扁圆壶与温茶盘',(x,y+.085,t),'弧面镂空执把、簪花钮盖、玉色圆腹与乌木沥水盘。',-1,.38)
    B=_Small(a,'rosewood infusion tray')
    _present(B,0,0,0,.447,.253,.019,WALNUT,0,.021)
    B.soft(0,0,.0209,.397,.218,.004,.013,INK)
    for k in range(23):
        B.soft(.0169*(k-11),0,.024,.0132,.207,.005,.0023,'wood')
    for i in (-1,1):
        B.rod((i*.215,-.084,.020),(i*.215,.084,.020),.0043,BRONZE,7)
        B.cube(0,i*.124,.019,.393,.005,.006,BRONZE)
    B.finish()
    B=_Small(a,'celadon teapot | lid, handle, spout, fine filigree')
    o=.0265
    B.turn(0,0,o,[(.047,0),(.052,.004),(.052,.009),(.064,.014),(.082,.031),(.088,.052),(.083,.073),(.071,.088),(.049,.095),(.045,.101),(.046,.108),(.041,.108),(.041,.092)],TEAL,32)
    B.turn(0,0,o+.102,[(.045,0),(.053,.004),(.050,.010),(.038,.017),(.016,.023),(.010,.029)],IV,28)
    for r,z in ((.052,.006),(.049,.098),(.053,.106),(.017,.126)):B.lining(0,0,o+z,r)
    B.turn(0,0,o+.126,[(.009,0),(.008,.006),(.014,.013),(.010,.015)],BRONZE,18)
    B.ball(0,0,o+.143,.009,TEAL,12,6)
    B.post(.029,.007,o+.122,.0024,.0018,INK,9)
    for i in range(18):
        u=tau*i/18
        B.stroke([((r+.0004)*cos(u),(r+.0004)*sin(u),z+o) for r,z in ((.064,.014),(.082,.031),(.088,.052),(.083,.073),(.071,.088))],.00097,SKY,5)
    B.stroke([(.061,0,o+.034),(.095,0,o+.046),(.112,0,o+.064),(.125,0,o+.090),(.153,0,o+.109),(.161,0,o+.116)],[.026,.020,.016,.011,.011,.013],TEAL,14)
    B.rod((.159,0,o+.114),(.163,0,o+.118),.013,BRONZE,14)
    B.rod((.163,0,o+.118),(.1638,0,o+.1188),.009,INK,14)
    B.stroke([(-.073-.063*sin(pi*i/16),0,o+.055+.042*cos(pi*i/16)) for i in range(17)],[.0085+.0023*sin(pi*i/16) for i in range(17)],TEAL,11)
    for i in (0,16):B.ball(-.072,0,o+.055+.042*cos(pi*i/16),(.012,.014,.012),BRONZE,10,5)
    B.finish('removable kettle')
    a=_new(c,'tea-flight','点翠·三盏试茶席',(x,y-.172,t),'三色茶汤、镶金瓷口、薄壁茶盏与箸形竹匙。',-1,.40)
    B=_Small(a,'lacquered tasting rail')
    _present(B,0,0,0,.426,.169,.013,TEAL,0,.017)
    for j in (-1,0,1):
        B.turn(.131*j,.017,.013,[(.034,0),(.052,.002),(.056,.008),(.057,.010),(.054,.010),(.046,.006),(.031,.005)],IV,18)
        B.lining(.131*j,.017,.022,.055,th=.00085,n=18)
    _spoon(B,-.042,-.056,.0134,pi-.055,.93);B.finish()
    for j in range(3):
        B=_Small(a,'porcelain tasting cup %02d'%(j+1));u=(j-1)*.131;v=.017
        B.turn(u,v,.018,[(.018,0),(.020,.003),(.020,.007),(.027,.010),(.034,.019),(.036,.034),(.039,.042),(.038,.044),(.036,.044),(.034,.034),(.029,.017),(.02,.010)],IV,19)
        B.lining(u,v,.061,.038,th=.0011,n=20)
        B.lining(u,v,.028,.026,TEAL,.0013,19)
        B.post(u,v,.051,.033,.0035,(OLIVE,HONEY,CHERRY)[j],20,.034)
        _tea_leaf(B,(u-.013,v-.004,.0547),.267+j,.021,OLIVE,.0004)
        B.finish()
    a=_new(c,'tea-caddies','节气·听竹茶罐与量匙',(x,y+.452,t),'青茶、红茶、白茶三只施釉茶罐和扁头量匙。',-1,.49)
    for j,m in enumerate((TEAL,CHERRY,OCEAN)):
        B=_Small(a,'seasonal tea canister %02d'%(j+1));u=(j-1)*.147;h=(.173,.209,.191)[j]
        B.turn(u,0,0,[(.046,0),(.056,.005),(.059,.017),(.059,h-.035),(.055,h-.024),(.044,h-.017),(.044,h-.012)],m,24)
        B.turn(u,0,h-.018,[(.047,0),(.051,.009),(.051,.022),(.047,.025),(.032,.028)],BRONZE,20)
        B.post(u,0,h+.010,.014,.013,INK,12,.018)
        B.lining(u,0,.021,.059,th=.0021,n=20)
        B.lining(u,0,h-.041,.059,th=.0012,n=20)
        B.cube(u,-.059,h*.46,.051,.005,.074,PAPER)
        for i,ch in enumerate(('青茶','红茶','白茶')[j]):
            B.text(u,-.0618,h*.46+.015-.03*i,ch,.024,INK)
        B.finish()
    B=_Small(a,'bamboo measurer');_spoon(B,-.012,-.096,.0008,.025,1.42);B.finish()
    a=_new(c,'blossom-vase','晚樱·开片釉小花器',(1.27,7.95,t),'五瓣花簇、手绘金色裙边、叠搭青叶与水滴。',-1,.41)
    B=_Small(a,'reed vase')
    B.turn(0,0,0,[(.046,0),(.053,.012),(.067,.038),(.071,.081),(.062,.118),(.032,.143),(.025,.163),(.024,.214),(.029,.223),(.024,.223),(.021,.207)],IV,25)
    for z,r in ((.013,.053),(.155,.028),(.222,.028)):B.lining(0,0,z,r,BRONZE,.0016,18)
    B.finish()
    B=_Small(a,'paper-thin petals')
    for j in range(7):
        theta=tau*j/7;a1=.068+.043*cos(j*3.15);z=.314+.086*(.5+.5*sin(j*2.4));u=a1*cos(theta);v=a1*sin(theta)
        B.stroke([(0,0,.186),(.009*cos(theta),.009*sin(theta),.214),(u*.75,v*.76,z-.037),(u,v,z)],.0025,OLIVE,5)
        _tea_leaf(B,(u*.75,v*.76,z-.037),theta+.831,.074,'leaf',.023)
        for j1 in range(5):
            a2=j1*tau/5
            B.ball(u+.018*cos(a2),v+.018*sin(a2),z,(.021,.014,.012),('flower','peach',IV)[j%3],8,4,a2)
        B.ball(u,v,z+.008,.008,BRONZE,7,4)
    B.finish()

def _moon(c):
    # North-facing lectern for the narrator, outside the players' sightline.
    z=1.615;y=-7.19
    a=_new(c,'folio','夜谈·烫金剧本与火漆笺',(-.110,y+.029,z),'压花书脊、卷页、亚麻书签和封蜡的角色信笺。',1,.41)
    B=_Small(a,'linen-bound chronicle')
    B.soft(0,0,.0035,.238,.316,.007,.006,INK)
    B.soft(.001,0,.023,.225,.304,.033,.004,PAPER)
    for j in range(4):
        B.soft(.001,0,.011+j*.008,.226,.305,.001,.004,'linen')
    B.soft(0,0,.043,.238,.316,.007,.006,INK)
    B.rod((.116,-.157,.023),(.116,.157,.023),.023,INK,14)
    for t in (-.125,-.112,.112,.125):
        B.rod((.116,t-.0023,.0235),(.116,t+.0023,.0235),.0234,BRONZE,14)
    B.border(0,0,.047,.210,.291,.0019,BRONZE)
    B.border(0,0,.047,.193,.271,.0008,BRONZE)
    for i in (-1,1):
        for j in (-1,1):B.star(.094*i,.133*j,.048,.011,BRONZE,False,4)
    B.post(0,-.013,.0467,.059,.0013,BRONZE,28)
    B.post(.015,-.021,.048,.053,.0012,INK,28)
    B.star(.019,-.013,.050,.026,IV,False,5)
    B.text(0,.087,.048,'月隐纪',.033,PAPER,0,pi)
    B.cube(-.061,.125,.018,.018,.159,.001,CHERRY,.09)
    B.finish()
    B=_Small(a,'wax-sealed role envelope',)
    B.soft(.015,-.105,.050,.136,.072,.004,.002,PAPER,-.135)
    B.poly([(-.048,-.060,.0522),(.082,-.078,.0522),(.012,-.116,.0524)],[(2,1,0)],IV)
    B.post(.010,-.111,.052,.0144,.005,CHERRY,15)
    B.lining(.010,-.111,.057,.0105,CHERRY,.0017,15)
    B.star(.010,-.111,.0576,.0082,BRONZE,False,5)
    B.finish()
    a=_new(c,'moon-lamp','栖月·黄铜提灯',(.359,y-.156,z),'八边玻璃、格栅、透光灯芯、镂空灯罩和弧形环柄。',1,.46)
    B=_Small(a,'octagonal brass wick lantern')
    B.turn(0,0,0,[(.074,0),(.079,.009),(.073,.018),(.057,.023),(.061,.035),(.072,.039)],BRONZE,8)
    B.turn(0,0,.039,[(.070,0),(.069,.184)],ICE,8)
    B.turn(0,0,.039,[(.040,0),(.038,.027),(.021,.036),(.022,.052)],WALNUT,16)
    B.ball(0,0,.143,(.029,.029,.066),SHINE,16,8)
    B.turn(0,0,.221,[(.074,0),(.083,.006),(.083,.014),(.055,.028),(.041,.042),(.019,.045),(.018,.068)],BRONZE,8)
    B.turn(0,0,.278,[(.024,0),(.023,.021),(.031,.024),(.026,.029),(.009,.035)],INK,12)
    for j in range(8):
        t=tau*j/8;u=.069*cos(t);v=.069*sin(t)
        B.post(u,v,.031,.0038,.202,BRONZE,7)
        B.ball(u,v,.041,.0062,INK,7,4)
        B.ball(u,v,.221,.0064,INK,7,4)
        B.stroke([(u,v,.043),(.069*cos(t+pi/8),.069*sin(t+pi/8),.115),(.069*cos(t+pi/4),.069*sin(t+pi/4),.043)],.0018,BRONZE,5)
    B.hoop(0,0,.132,.069,.0023,BRONZE,'Z',8,5)
    B.hoop(0,0,.341,.038,.0044,BRONZE,'Y',20,6)
    for i in (-1,1):
        B.stroke([(.109*i*sin(j*pi/10)+.062*i*cos(j*pi/10),0,.129-.115*cos(j*pi/10)) for j in range(6)],.0047,BRONZE,7)
        B.stroke([(.109*i*cos(j*pi/10),0,.129+.129*sin(j*pi/10)) for j in range(6)],.0047,BRONZE,7)
    B.finish()
    a=_new(c,'sandglass','流沙·胡桃木计时沙漏',(.188,y+.136,z),'沙线、上下双锥砂堆、铜制扭柱和玻璃腰。',1,.25)
    B=_Small(a,'turned walnut minute glass')
    for j in range(3):
        t=j*tau/3+.37
        B.turn(.056*cos(t),.056*sin(t),.011,[(.007,0),(.007,.011),(.004,.023),(.0038,.143),(.006,.156),(.006,.167)],BRONZE,10)
    for t in (0,.177):
        B.turn(0,0,t,[(.062,0),(.065,.003),(.065,.011),(.059,.014)],WALNUT,22)
        B.lining(0,0,t+.006,.065,BRONZE,.0013,22)
    B.turn(0,0,.014,[(.034,0),(.041,.009),(.041,.028),(.032,.045),(.009,.072),(.0044,.081),(.010,.090),(.036,.126),(.041,.148),(.036,.163)],ICE,24)
    B.turn(0,0,.015,[(.034,0),(.038,.009),(.038,.016),(.020,.029),(.001,.035)],BISQUE,18)
    B.turn(0,0,.096,[(.002,0),(.019,.026),(.030,.039),(.031,.048)],BISQUE,20)
    B.post(0,0,.049,.00094,.051,HONEY,6)
    B.star(0,0,.1916,.03,BRONZE,False,8)
    B.finish()
    a=_new(c,'quill','羽信·墨水瓶与蘸水笔',(-.364,y+.095,z),'玻璃绿墨瓶、铜笔尖、双色分节羽片和小墨滴。',1,.29)
    B=_Small(a,'ink pot and quill pen')
    B.soft(0,0,.039,.095,.088,.078,.011,TEAL)
    B.turn(0,0,.078,[(.039,0),(.033,.009),(.022,.017),(.022,.027),(.026,.028),(.026,.036),(.018,.036)],BRONZE,13)
    B.post(0,0,.111,.018,.001,INK,16)
    B.cube(0,.045,.041,.063,.003,.036,PAPER)
    B.text(0,.047,.041,'墨',.029,INK,1)
    p=Vector((0,0,.107));w=Vector((-.098,-.041,.236));h=Vector((.042,0,.019))
    B.rod(p,p+w,.0041,BRONZE,7,.0018)
    for k in range(10):
        a0=.24+k*.073;a1=a0+.066;g=.84*sin(pi*(k+1)/11)**.61
        for s in (-1,1):
            vs=[tuple(p+w*a0),tuple(p+w*(a0+.096)+s*h*g),tuple(p+w*(a1+.071)+s*h*g*.95),tuple(p+w*a1)]
            B.poly(vs,[(0,1,2,3) if s<0 else (3,2,1,0)],IV if k%3 else SKY)
    B.finish()

def _board(c):
    # On the lending counter, to the left of its monitor when viewed from the
    # lobby. These are non-monetary table games, owls, boats and story cards.
    z=1.665
    a=_new(c,'boardcase','云海邮局·桌游盒套装',(11.865,5.180,z),'双层桌游盒、烫金封面、漂浮邮船与横向封套。',1,.47)
    B=_Small(a,'sky mail lower box')
    _present(B,0,0,0,.302,.306,.063,INK,0,.006)
    B.soft(0,0,.049,.307,.309,.047,.006,TEAL)
    B.cube(0,.155,.049,.261,.002,.033,INK)
    _sign(B,0,.1564,.049,'云海邮局',.132,PAPER,1)
    B.finish()
    B=_Small(a,'sky mail upper box')
    B.soft(0,0,.092,.277,.282,.039,.007,PAPER)
    _present(B,0,0,.116,.282,.286,.042,CHERRY,0,.007)
    B.soft(0,0,.159,.250,.254,.002,.009,INK)
    B.cube(0,.144,.117,.247,.002,.032,INK)
    _sign(B,0,.1454,.117,'云海邮局',.130,PAPER,1)
    B.text(0,.082,.1608,'云海邮局',.043,IV,0,pi)
    B.post(.031,-.037,.160,.069,.001,BRONZE,30)
    B.post(.043,-.042,.161,.057,.001,CHERRY,26)
    for j in range(5):B.star(.069*cos(j*2.4),-.033+.051*sin(j*2.4),.1625,.006,'gold',False,4)
    B.poly([(-.096,-.003,.163),(.059,-.003,.163),(.041,-.036,.163),(-.066,-.036,.163)],[(3,2,1,0)],SKY)
    for j in range(4):B.post(-.049+j*.024,-.017,.1633,.005,.0008,PAPER,8)
    B.poly([(-.024,.002,.163),(.052,.002,.163),(-.024,.055,.163)],[ (0,1,2) ],IV)
    B.cube(-.029,.024,.1636,.005,.075,.0012,BRONZE)
    B.finish(a=-.093)
    a=_new(c,'pocket-xiangqi','楚汉·榉木旅行象棋',(11.884,5.647,z),'折叠棋盘、黄铜插销与三十二枚独立带字棋子，均按格点放置。',1,.372)
    a['pieces']=32
    B=_Small(a,'portable wood board | 9 files and 10 ranks')
    for j in (-1,1):
        B.soft(0,.075*j,.010,.286,.148,.020,.004,WALNUT)
        B.soft(0,.075*j,.021,.277,.147,.003,.003,'lightwood')
        B.rod((j*.118,0,.018),(j*.090,0,.018),.0031,BRONZE,8)
        B.cube(0,.149*j,.011,.026,.002,.012,BRONZE)
    d=.0274
    for j in range(10):B.cube(0,d*(j-4.5),.02277,d*8+.0007,.00077,.00056,WALNUT)
    for j in range(-4,5):
        for k in (-1,1):B.cube(j*d,d*k*2.5,.02277,.00077,4*d,.00056,WALNUT)
    for j in (-1,1):
        B.cube(j*4*d,0,.0228,.00077,d,.00056,WALNUT)
        B.text(j*.055,0,.0236,'楚河' if j>0 else '汉界',.0179,WALNUT,0,pi,1.45)
        for k in (-1,1):B.cube(0,j*d*3.5,.0228,d*sqrt(8),.00082,.0006,WALNUT,k*pi/4)
        for k in (-1,1):B.star(.126*k,.138*j,.02277,.0042,BRONZE,False,4)
    B.finish()
    for s in (-1,1):
        txt='车马相仕帅仕相马车炮炮兵兵兵兵兵' if s>0 else '车马象士将士象马车炮炮卒卒卒卒卒'
        for i,ch in enumerate(txt):
            x=d*(i-4 if i<9 else (6*(i-9.5) if i<11 else 2*(i-13)))
            y=s*d*(4.5 if i<9 else (2.5 if i<11 else 1.5))
            B=_Small(a,('red' if s>0 else 'black')+' xiangqi %02d '%(i+1)+ch)
            col=CHERRY if s>0 else INK
            B.turn(x,y,.023,[(.010,0),(.011,.001),(.011,.0045),(.010,.0057)],IV,14)
            B.lining(x,y,.0288,.0092,col,.00041,14)
            B.text(x,y,.0293,ch,.0127,col,0,pi if s>0 else 0)
            B.finish('xiangqi disk')
    a=_new(c,'petal-markers','风帆·木雕桌游棋子',(11.530,5.605,z),'星形木章、四枚弧形木雕棋子、风帆和凹槽收纳盘。',1,.266)
    B=_Small(a,'fitted counter tray')
    _present(B,0,0,0,.210,.174,.014,TEAL,0,.009)
    B.soft(0,0,.0144,.187,.151,.001,.008,INK)
    for j in (-1,1):B.cube(0,j*.081,.020,.187,.006,.015,BRONZE)
    B.finish()
    for j,m in enumerate((SKY,CHERRY,OLIVE,'gold')):
        B=_Small(a,'four winds marker %d'%(j+1));u=-.0684+.0456*j
        B.turn(u,-.031,.015,[(.016,0),(.016,.007),(.011,.010),(.009,.017),(.006,.035),(.011,.040)],m,11)
        B.ball(u,-.031,.063,.0124,m,10,6)
        B.lining(u,-.031,.054,.011,BRONZE,.0012,10)
        B.post(u,.033,.015,.018,.004,m,8)
        B.star(u,.033,.0194,.014,IV,False,5)
        B.finish()
    a=_new(c,'playing-cards','三叶·袖珍纸牌与牌套',(11.512,5.838,z),'花色和角码均为几何刻印的原画纸牌，附金边牌套。',1,.236)
    B=_Small(a,'sleeved deck with cut thumb slit')
    _present(B,.046,-.018,0,.072,.101,.021,TEAL,.0,.005)
    B.cube(.046,.032,.0104,.060,.002,.014,PAPER)
    B.lining(.046,-.028,.022,.019,BRONZE,.00063,22)
    B.star(.046,-.028,.0224,.015,IV,False,5)
    B.text(.046,.010,.0224,'三叶',.013,PAPER,0,pi)
    B.finish()
    for k in range(3):
        x=-.048+.019*(k-1);y=.022+(.005 if k==1 else -.006);r=(k-1)*.21
        B=_Small(a,'souvenir pip card '+str(k+1))
        z0=.00063*k
        B.soft(x,y,z0+.00028,.063,.088,.00056,.0034,PAPER,r)
        def pt(dx,dy):return (x+dx*cos(r)-dy*sin(r),y+dx*sin(r)+dy*cos(r))
        ink=INK if k==1 else CHERRY
        for j in (-1,1):
            B.text(*pt(.022*j,.032*j),z0+.00061,('A','7','K')[k],.012,ink,0,r+(pi if j>0 else 0))
        if k==2:
            B.cube(x,y,z0+.00059,.017,.017,.000066,CHERRY,r+pi/4)
        elif k==1:
            for j in range(7):
                B.post(*pt(.011*(-1 if j%2 else 1) if j<6 else 0,.020*(j//2-1) if j<6 else .009),z0+.00055,.0038,.000056,INK,7)
        else:
            pts=[(-.014,.006),(-.01,.012),(-.006,.013),(0,.008),(.006,.013),(.01,.012),(.014,.006),(.012,0),(0,-.013),(-.012,0)]
            B.poly([(*pt(u,v),z0+.00061) for u,v in pts],[tuple(reversed(range(10)))],ink)
        B.finish()

    _reading(c,'library','橘红·借阅台灯',11.536,5.064,z,.189,.475,CHERRY,10.6,(1.,.826,.623))

def _sea(c):
    z=1.665
    a=_new(c,'tide-globe','鲸歌·潮汐玻璃罩',(19.88,-28.948,z),'玻璃钟罩内的两只小鲸、分层浪花、细铜水泡和刻字底座。',-1,.36)
    B=_Small(a,'porcelain whale bell | carved wood footing')
    B.turn(0,0,0,[(.123,0),(.128,.008),(.128,.019),(.121,.024),(.118,.035),(.113,.046)],WALNUT,36)
    B.lining(0,0,.019,.127,BRONZE,.0028,32)
    B.lining(0,0,.046,.111,BRONZE,.0027,36)
    B.cube(0,-.126,.024,.122,.008,.028,BRONZE)
    B.cube(0,-.1306,.023,.110,.0018,.023,INK)
    B.text(0,-.1318,.023,'鲸歌',.0172,IV)
    B.turn(0,0,.046,[(.106,0),(.106,.006),(.091,.012)],TEAL,32)
    B.finish()
    B=_Small(a,'rolling ocean and gold bubbles')
    for j in range(-3,4):
        v=.022*j;w=sqrt(.092**2-v**2)
        pts=[(-w+2*w*k/16,v,.061+.007*sin(k*.825+j*.83)) for k in range(17)]
        B.stroke(pts,.005,SKY if j%2 else OCEAN,6)
        B.stroke([(u,t-.002,h+.004) for u,t,h in pts],.0014,IV,5)
    B.post(.017,.013,.061,.0023,.081,BRONZE,7)
    B.post(-.011,-.046,.060,.0017,.034,BRONZE,7)
    for j in range(8):
        a0=j*3.973
        B.ball(.070*cos(a0),.035*sin(a0),.153+j*.009,.0025+.002*sin(j*1.27)**2,'gold',8,4)
    B.finish()
    for j,(x,y,h,k) in enumerate(((.003,.013,.146,1.),(.010,-.045,.097,-.52))):
        B=_Small(a,'whale calf' if j else 'humpback')
        # The larger whale is 16 cm long. The flukes turn up out of the sea.
        sections=[(-.079,.001,.030),(-.062,.006,.012),(-.039,.011,.001),(-.013,.022,-.002),
                  (.022,.028,.002),(.049,.026,.004),(.064,.019,.001),(.073,.008,.001),(.074,.001,.002)]
        def p(u,v,w):return x+u*k,y+v*abs(k),h+w*abs(k)
        rings=[[p(u,r*cos(i*tau/16),w+r*.78*sin(i*tau/16)) for i in range(16)] for u,r,w in sections]
        for q,r in zip(rings,rings[1:]):
            for i in range(16):
                f=(i+1)%16
                B.poly([q[i],q[f],r[f],r[i]],[(0,1,2,3) if k>0 else (3,2,1,0)],IV if 8<=i<15 else OCEAN)
        for s in (-1,1):
            B.ball(*p(.043,.025*s,.003),.0037*abs(k),INK,8,4)
            B.ball(*p(.044,.0278*s,.004),.0013*abs(k),IV,6,4)
            B.ball(*p(-.077,s*.012,.027),(.010*abs(k),.020*abs(k),.0025*abs(k)),OCEAN,10,5,.54*s)
            B.ball(*p(.006,.023*s,-.008),(.026*abs(k),.009*abs(k),.0042*abs(k)),SKY,10,4,-s*.67)
            for i in range(4):
                B.stroke([p(.019+.008*i,.018*s,-.015),p(.029+.008*i,.012*s,-.017)],.00057,BRONZE,5)
        B.finish()
    B=_Small(a,'whale cloche with brass finial')
    B.turn(0,0,.046,[(.108,0),(.108,.127)]+[(.108*cos(pi*t/24),.127+.108*sin(pi*t/24)) for t in range(1,12)],ICE,32)
    B.turn(0,0,.277,[(.020,0),(.021,.005),(.013,.010),(.008,.016)],BRONZE,16)
    B.ball(0,0,.299,.012,TEAL,12,6)
    B.finish()
    a=_new(c,'nautilus','洄游·鹦鹉螺标本',(20.197,-28.904,z),'弯曲截面放样的珍珠母螺壳、金色壳纹、标签与双铜托。',-1,.29)
    B=_Small(a,'specimen footing')
    _present(B,0,0,0,.224,.139,.024,INK,0,.009)
    for s in (-1,1):
        B.turn(.046*s,0,.024,[(.014,0),(.009,.008),(.004,.014),(.004,.043),(.006,.046)],BRONZE,10)
        B.hoop(.046*s,0,.103,.036,.0032,BRONZE,'X',14,5,2*pi,pi)
    B.cube(0,-.072,.012,.145,.005,.022,BRONZE)
    B.text(0,-.075,.012,'鹦鹉螺',.0168,INK)
    B.finish()
    B=_Small(a,'banded logarithmic spiral')
    n=84;K=18
    def ring(t):
        f=t*tau*1.93+.38;r=.0059*math.exp(2.391*t)
        return [(-.008+(r+.58*r*cos(k*tau/K))*cos(f),.62*r*sin(k*tau/K),
                 .122+(r+.58*r*cos(k*tau/K))*sin(f)) for k in range(K)]
    loops=[ring(u/n) for u in range(n+1)]
    for j in range(n):
        for k in range(K):
            t=(k+1)%K
            B.poly([loops[j][k],loops[j][t],loops[j+1][t],loops[j+1][k]],[(0,1,2,3)],
                   HONEY if j%5==1 else (BISQUE if j%5 in (0,2) else IV))
    p=loops[-1];q=sum((Vector(v) for v in p),Vector((0,0,0)))/K
    inside=[tuple(q+(Vector(v)-q)*.895) for v in p]
    B.poly(p+inside,[(k,(k+1)%K,(k+1)%K+K,k+K) for k in range(K)],IV)
    B.poly(inside,[tuple(reversed(range(K)))],WALNUT)
    B.finish()
    a=_new(c,'pocket-compass','北辰·袖珍罗盘',(20.085,-29.193,z),'弧面黄铜罗盘、双向指针、刻度、四向文字与凸起镜片。',-1,.192)
    B=_Small(a,'compass case')
    B.turn(0,0,0,[(.066,0),(.072,.003),(.073,.017),(.07,.025),(.065,.027),(.063,.023)],BRONZE,38)
    B.post(0,0,.0225,.063,.0015,INK,44)
    B.lining(0,0,.0244,.053,BRONZE,.00062,36)
    for i in range(48):
        a1=i*tau/48;d=.008 if i%3==0 else .004
        B.cube(.058*cos(a1),.058*sin(a1),.0245,d,.0012,.00064,PAPER if i%3 else BRONZE,a1)
    for j,ch in enumerate('东北西南'):
        t=tau*j/4
        B.text(.042*cos(t),.042*sin(t),.0249,ch,.013,IV,0)
    B.star(0,0,.0247,.031,SKY,False,8)
    B.poly([(-.006,0,.026),(.013,.040,.026),(.006,0,.026),(-.013,-.040,.026)],[(2,1,0)],CHERRY)
    B.poly([(-.006,0,.026),(.013,.040,.026),(.006,0,.026),(-.013,-.040,.026)],[(0,3,2)],PAPER)
    B.ball(0,0,.027,.004,BRONZE,10,5)
    B.ball(0,0,.027,(.065,.065,.0048),ICE,32,6)
    B.hoop(0,.085,.011,.015,.0041,BRONZE,'Z',18,6)
    B.finish(a=.12)
    a=_new(c,'viewfinder','曦光·复古旁轴相机',(19.614,-29.083,z),'皮纹彩色相机，金属取景窗、拨轮、镜筒、镜片与手绳。',-1,.233)
    B=_Small(a,'camera body with shutter and winding dials')
    B.soft(0,0,.047,.151,.067,.086,.012,TEAL)
    for i in (0,.078):B.soft(0,0,i+.006,.154,.069,.012,.010,BRONZE)
    B.cube(-.029,-.035,.075,.050,.011,.021,INK)
    B.cube(-.033,-.041,.075,.022,.003,.014,SKY)
    B.cube(.053,-.035,.073,.026,.005,.019,PAPER)
    for j in range(5):B.cube(.044+j*.0044,-.038,.073,.0011,.001,.017,IV)
    B.cube(-.059,-.035,.041,.021,.007,.051,WALNUT)
    for j in range(5):B.cube(-.067+j*.004,-.039,.041,.001,.0017,.048,BRONZE)
    for i,(u,r) in enumerate(((-.050,.015),(.027,.011),(.055,.009))):
        B.post(u,0,.09,r,.008,INK if not i else BRONZE,18)
        B.post(u,0,.098,.006,.003,CHERRY if i==2 else WALNUT,13)
        for j in range(12):
            q=tau*j/12
            B.post(u+r*cos(q),r*sin(q),.090,.00071,.008,BRONZE,5)
    B.finish(a=-.18)
    B=_Small(a,'nested lens barrel and wrist cord')
    for j,(r,v,m) in enumerate(((.036,.037,INK),(.034,.047,BRONZE),(.032,.051,INK),(.032,.064,BRONZE),(.028,.069,INK),(.022,.071,OCEAN))):
        B.rod((.006,-v+.005,.043),(.006,-v-.006,.043),r,m,26)
    B.ball(.006,-.077,.043,(.019,.0021,.019),ICE,22,9)
    B.ball(.015,-.079,.051,.0028,IV,8,4)
    for j in range(32):
        t=tau*j/32
        B.rod((.006+.032*cos(t),-.048,.043+.032*sin(t)),(.006+.032*cos(t),-.061,.043+.032*sin(t)),.00092,BRONZE,5)
    B.stroke([(-.076,0,.069),(-.093,.016,.058),(-.125,.011,.009),
              (-.157,.014,.0035),(-.182,-.026,.0035),(-.149,-.059,.0035),
              (-.110,-.032,.0035),(-.089,-.015,.029),(-.076,0,.069)],.0029,WALNUT,7)
    B.finish(a=-.18)

    _reading(c,'marine','碧海·螺纹灯',20.491,-28.906,z,-.392,-.211,TEAL,12.35,(.712,.881,1.))

def _cafe(c):
    x,y,z=5.45,-16.87,1.210
    a=_new(c,'cafe-latte','秋屿·拿铁与杯碟',(x+.795,y-.083,z),'金色圈口、漏光弯月杯把、叶形奶泡、细勺和调糖块。',-1,.221)
    B=_Small(a,'lacquer saucer and gold tablespoon')
    B.turn(0,0,0,[(.050,0),(.074,.003),(.089,.009),(.096,.014),(.095,.016),(.089,.014),(.068,.009),(.041,.007)],TEAL,28)
    B.lining(0,0,.015,.095,BRONZE,.0012,28)
    B.lining(0,0,.009,.045,BRONZE,.0010,23)
    _spoon(B,-.063,.004,.011,1.514,.825)
    for j in (-1,1):B.soft(.012*j,.066,.021,.020,.019,.018,.0026,FOAM,.089*j)
    B.finish()
    B=_Small(a,'porcelain latte cup and milk feather')
    B.turn(0,0,.007,[(.026,0),(.031,.004),(.031,.009),(.040,.019),(.044,.033),(.046,.059),(.047,.071),(.043,.071),(.043,.060),(.040,.034),(.032,.019)],IV,27)
    B.lining(0,0,.076,.047,BRONZE,.0014)
    B.lining(0,0,.027,.040,TEAL,.0011)
    B.hoop(.049,0,.049,.019,.0053,IV,'Y',19,6,pi*.62,-pi*.62)
    B.post(0,0,.064,.043,.005,HONEY,27)
    B.lining(0,0,.069,.039,BISQUE,.0011)
    for s in (-1,1):
        for i in range(5):
            y0=(i-2)*.009
            B.ball((.008+.003*cos(i*1.31))*s,y0,.06965,(.012-.0012*abs(i-2),.0037,.00071),FOAM,11,4,.35*s)
    B.rod((0,-.026,.0699),(0,.023,.0699),.001,FOAM,6,.00051)
    B.finish(a=-.23)
    a=_new(c,'berry-tart','夏日·浆果塔与金叉',(x+.455,y+.018,z),'烤制波纹塔皮、柠檬凝乳、蓝莓、覆盆子、鲜薄荷与糖珠。',-1,.239)
    B=_Small(a,'bone china dessert plate')
    B.turn(0,0,0,[(.042,0),(.077,.003),(.105,.011),(.112,.016),(.110,.018),(.104,.017),(.083,.009),(.061,.007)],IV,34)
    B.lining(0,0,.018,.109,BRONZE,.0011)
    B.lining(0,0,.012,.090,TEAL,.0014)
    for j in range(13):
        t=tau*j/13
        B.star(.097*cos(t),.097*sin(t),.0164,.0039,BRONZE,False,5,t)
    B.finish()
    B=_Small(a,'fluted pâte sucrée and lemon custard')
    B.turn(0,0,.007,[(.043,0),(.052,.002),(.058,.018),(.057,.024),(.052,.026),(.049,.023)],BISQUE,33)
    for i in range(27):
        t=tau*i/27
        B.rod((.051*cos(t),.051*sin(t),.010),(.057*cos(t),.057*sin(t),.028),.0028,BISQUE,6,.0035)
    B.post(0,0,.027,.050,.006,FOAM,28)
    for i in range(20):
        t=tau*i/20
        B.ball(.043*cos(t),.043*sin(t),.034,(.009,.0069,.006),FOAM,8,4,t)
    B.finish()
    B=_Small(a,'blueberries, raspberries and torn mint leaves')
    for j in range(7):
        t=tau*j/7;u=.029*cos(t);v=.029*sin(t)
        if j%3==0:
            B.ball(u,v,.047,(.014,.014,.012),CHERRY,11,6)
            for k in range(8):
                angle=tau*k/8
                B.ball(u+.011*cos(angle),v+.011*sin(angle),.053,.0048,CHERRY,6,4)
                B.ball(u+.006*cos(angle),v+.006*sin(angle),.058,.0034,CHERRY,6,3)
        else:
            B.ball(u,v,.044,.0115,OCEAN,12,6)
            B.star(u,v,.056,.0041,INK,False,6)
    B.ball(0,0,.049,.0144,CHERRY,10,6)
    for angle in (-.18,1.154,2.82):_tea_leaf(B,(0,0,.059),angle,.035,OLIVE,.008)
    B.finish()
    a=_new(c,'citrus','青柠·气泡汽水',(x+.742,y+.152,z),'透明高脚玻璃杯、青柠切片、气泡、冰块和条纹搅拌棒。',-1,.259)
    B=_Small(a,'footed soda glass')
    B.lining(0,0,.004,.043,ICE,.0022)
    B.turn(0,0,0,[(.039,0),(.044,.003),(.038,.006),(.015,.009),(.007,.016),(.006,.049),(.022,.054),(.035,.064),(.043,.083),(.046,.152),(.048,.167),(.046,.168),(.044,.150),(.041,.084),(.033,.065)],ICE,25)
    B.lining(0,0,.167,.047,BRONZE,.0011,22)
    B.turn(0,0,.059,[(.025,0),(.039,.025),(.043,.090)],mat('Cabinet_Lime_Soda','#DCB565',.093,.239,.071),23)
    for i in range(7):
        t=tau*i/7
        B.soft(.024*cos(t),.024*sin(t),.147,.018,.021,.019,.004,ICE,t)
    for t in range(19):
        p=(t*3.731)%tau;hi=.086+.054*(t%5)/5
        B.ball(.042*cos(p),.042*sin(p),hi,.00157+.0005*cos(t*3.58),FOAM,6,4)
    B.finish()
    B=_Small(a,'citrus wheel, syrup and striped straw')
    B.rod((.030,.009,.167),(.030,.019,.167),.038,OLIVE,22)
    B.rod((.030,.007,.167),(.030,.021,.167),.0339,BISQUE,22)
    for k in range(10):
        t=tau*k/10
        B.rod((.030,.006,.167),(.030+.0329*cos(t),.006,.167+.0329*sin(t)),.00097,IV,6)
    for k in range(12):
        def p(i):return (-.009-.0032*i,.003,.111+.0105*i)
        B.rod(p(k),p(k+1),.0033,IV if k%2==0 else CHERRY,7)
    B.finish()
    a=_new(c,'napkin','午后·餐巾、印花纸卡与甜点叉',(x+.599,y-.282,z),'亚麻折巾、香槟金甜点叉、带几何字的餐笺。',-1,.233)
    B=_Small(a,'folded linen and pastry fork')
    B.soft(0,0,.003,.195,.096,.006,.003,TEAL)
    B.soft(0,-.005,.007,.193,.079,.003,.003,IV)
    for j in (-1,1):B.cube(0,.029*j-.005,.0088,.191,.0017,.00061,TEAL)
    B.cube(.008,.004,.011,.112,.006,.004,BRONZE,.02)
    B.soft(.069,.006,.011,.026,.011,.004,.004,BRONZE)
    B.soft(-.047,.004,.012,.015,.022,.004,.004,BRONZE)
    for j in range(4):B.rod((-.053,.004+(j-1.5)*.006,.012),(-.078,.004+(j-1.5)*.006,.014),.00124,BRONZE,6,.00083)
    B.finish(a=-.052)
    B=_Small(a,'printed tea-room card')
    B.soft(.037,-.001,.016,.050,.080,.0016,.003,PAPER,-.118)
    B.border(.037,-.001,.017,.044,.074,.00083,BRONZE,-.118)
    B.text(.037,.006,.0177,'午茶',.017,TEAL,0,-.118)
    B.star(.035,-.016,.0177,.0062,CHERRY,False,5)
    B.finish()

def _museum(c):
    x,y,z=16.,-28.,1.665
    a=_new(c,'dirigible','云汐号·黄铜浮空艇模型',(x,y+.087,z),'与头顶主展品呼应的微缩浮空艇，黄铜箍、吊舱、悬索、细小螺旋桨。',-1,.442)
    B=_Small(a,'display trestle | striped mahogany and bronze')
    B.soft(0,0,.008,.339,.142,.016,.029,WALNUT)
    B.soft(0,0,.0175,.325,.130,.003,.024,BRONZE)
    B.soft(0,0,.022,.317,.122,.006,.022,INK)
    for s in (-1,1):
        B.turn(s*.074,0,.025,[(.018,0),(.016,.006),(.012,.009),(.006,.015),(.005,.099),(.008,.106),(.012,.109)],BRONZE,12)
        for k in (-1,1):B.star(s*.129,k*.034,.0256,.009,BRONZE,False,4)
    B.cube(0,-.0715,.012,.144,.003,.019,BRONZE)
    _sign(B,0,-.0732,.012,'云汐号',.049,INK)
    B.finish()
    B=_Small(a,'silk envelope and copper lifting ribs')
    B.ball(0,0,.188,(.153,.058,.057),PAPER,36,17)
    for j in range(-3,4):
        u=.037*j;r=.05843*sqrt(1-(u/.154)**2)
        B.hoop(u,0,.188,r,.0021,BRONZE,'X',25,6)
    for k in range(8):
        t=tau*k/8
        B.stroke([(.153*sin(i*pi/24),.0582*cos(t)*cos(i*pi/24),.188+.0573*sin(t)*cos(i*pi/24)) for i in range(-12,13)],.0014,TEAL,5)
    for i in (-1,1):
        B.ball(-.127,.035*i,.188,(.044,.035,.004),CHERRY,13,6,.22*i)
        B.rod((.049*i,-.047,.164),(.034*i,-.015,.112),.00117,BRONZE,5)
        B.rod((.049*i,.047,.164),(.034*i,.015,.112),.00117,BRONZE,5)
    B.ball(-.124,0,.216,(.035,.004,.044),CHERRY,14,8)
    B.rod((.144,0,.188),(.172,0,.188),.0046,BRONZE,10)
    B.hoop(.165,0,.188,.037,.0019,INK,'X',18,4)
    B.ball(.165,0,.188,(.0036,.008,.035),WALNUT,10,5)
    B.finish()
    B=_Small(a,'lantern gondola')
    B.soft(0,0,.097,.104,.041,.024,.009,TEAL)
    B.soft(0,0,.111,.108,.044,.005,.011,BRONZE)
    for j in range(7):
        for s in (-1,1):B.cube((j-3)*.013,s*.0208,.097,.008,.0016,.011,SHINE)
    B.finish()
    a=_new(c,'star-atlas','星轨·手摇黄道仪',(x-.312,y+.064,z),'黄道带、双轴环、玻璃地球、星点刻度与行星。',-1,.324)
    B=_Small(a,'horoscope | turned brass pedestal')
    B.turn(0,0,0,[(.072,0),(.078,.004),(.078,.010),(.067,.013),(.065,.019),(.039,.023),(.024,.029)],WALNUT,25)
    B.turn(0,0,.029,[(.025,0),(.022,.006),(.011,.015),(.009,.041),(.019,.047),(.019,.053)],BRONZE,15)
    B.lining(0,0,.015,.067,BRONZE,.0018,24)
    B.hoop(0,0,.173,.099,.0036,BRONZE,'Y',32,7)
    B.hoop(0,0,.173,.090,.0021,BRONZE,'X',32,6)
    B.lining(0,0,.173,.101,TEAL,.0041,34)
    B.rod((-.052,0,.096),(.052,0,.25),.0029,BRONZE,8)
    for i in range(24):
        t=tau*i/24
        B.rod((.087*cos(t),0,.173+.087*sin(t)),(.095*cos(t),0,.173+.095*sin(t)),.0014,'gold',5)
    B.finish()
    B=_Small(a,'blue enamel terrestrial globe')
    B.ball(0,0,.173,.045,OCEAN,22,12)
    for j in range(-2,3):
        B.lining(0,0,.173+.015*j,sqrt(.045**2-(.015*j)**2),BRONZE,.00083,20)
    B.hoop(0,0,.173,.045,.00084,PAPER,'Y',20,4)
    B.hoop(0,0,.173,.045,.00084,PAPER,'X',20,4)
    B.stroke([(.077*cos(tau*j/28),.070*sin(tau*j/28),.173-.040*sin(tau*j/28)) for j in range(29)],.0014,BRONZE,6)
    B.ball(0,-.070,.213,.011,TEAL,11,6);B.ball(0,.070,.133,.013,BRONZE,11,6)
    B.finish()
    a=_new(c,'railway-toy','环岛线·发条小火车',(x+.034,y-.159,z),'独立车轮、连杆、铜铃、仪表、车灯与胡桃木轨座。',-1,.337)
    B=_Small(a,'nine sleepers on a rosewood tray')
    B.soft(0,0,.005,.297,.095,.010,.010,INK)
    for j in range(11):
        B.cube((j-5)*.025,0,.012,.013,.087,.005,WALNUT)
    for i in (-1,1):
        B.rod((-.142,i*.031,.016),(.142,i*.031,.016),.0026,BRONZE,7)
    B.finish()
    B=_Small(a,'clockwork train | coach and boiler')
    B.soft(0,0,.061,.226,.069,.015,.004,CHERRY)
    B.cube(-.068,0,.098,.069,.065,.069,TEAL)
    B.soft(-.068,0,.136,.083,.084,.009,.008,INK)
    B.cube(-.092,0,.077,.017,.072,.009,BRONZE)
    for s in (-1,1):
        for k in (-1,1):B.cube(-.068+k*.013,s*.033,.109,.020,.0018,.025,SHINE)
        B.cube(-.068,s*.033,.085,.047,.002,.0036,BRONZE)
        B.cube(.109,s*.023,.057,.018,.011,.011,INK)
    B.rod((-.027,0,.092),(.095,0,.092),.0265,TEAL,15)
    for u in (-.021,.016,.053,.092):B.hoop(u,0,.092,.0268,.0025,BRONZE,'X',16,5)
    B.turn(.067,0,.115,[(.008,0),(.009,.015),(.014,.024),(.014,.032)],INK,12)
    B.lining(.067,0,.147,.014,BRONZE,.0019,13)
    B.turn(.019,0,.117,[(.010,0),(.010,.013),(.008,.017),(.006,.018)],BRONZE,12)
    B.rod((.095,0,.092),(.101,0,.092),.023,INK,13)
    B.ball(.101,0,.092,.011,SHINE,9,5)
    B.finish()
    B=_Small(a,'running gear and spoke wheels')
    for s in (-1,1):
        for u in (-.071,-.016,.04,.083):
            r=.021 if u>.016 else .024
            B.rod((u,s*.025,.018+r),(u,s*.035,.018+r),r,INK,17)
            B.hoop(u,s*.036,.018+r,r*.90,.0019,BRONZE,'Y',16,5)
            for k in range(6):
                t=tau*k/6
                B.rod((u,s*.036,.018+r),(u+r*.811*cos(t),s*.036,.018+r+r*.811*sin(t)),.0017,CHERRY,6)
            B.rod((u,s*.036,.018+r),(u,s*.042,.018+r),.0042,BRONZE,8)
        B.rod((-.075,s*.043,.041),(.084,s*.043,.040),.0028,BRONZE,7)
    B.finish()
    _reading(c,'aerium','夜航·馆藏展签灯',x+.355,y+.121,z,-.256,-.105,OCEAN,11.27,(1.,.865,.671))

def _tickets(c):
    # Real counter on the west side of the south entrance. All artifacts
    # are invented decor; there is no scannable code or admission credential.
    x,y,z=-6.,-28.64,1.143
    a=_new(c,'paper-stars','风邮·星轨影院纪念纸笺',(x-.826,y-.865,z),'月牙、星轨、点线撕口、几何字与叠放在托盘上的票根。',-1,.235)
    B=_Small(a,'receipts tray with bronze fillets')
    _present(B,0,0,0,.218,.162,.010,INK,0,.009)
    B.soft(0,0,.0103,.191,.135,.002,.008,TEAL)
    B.finish()
    for i in range(5):
        B=_Small(a,'cinematic souvenir leaf %d'%(i+1))
        X=-.006+.003*i;Y=.018-.008*i;Z=.0113+.00114*i
        B.soft(X,Y,Z+.0004,.174,.078,.0008,.005,PAPER)
        B.soft(X-.022,Y,Z+.00089,.119,.067,.000116,.003,INK)
        B.soft(X+.065,Y,Z+.00089,.036,.067,.000116,.002,CHERRY)
        if i==4:
            B.post(X-.054,Y,Z+.001,.019,.00007,SHINE,18)
            B.post(X-.047,Y+.004,Z+.00109,.016,.00014,INK,18)
            B.star(X-.053,Y,Z+.00127,.008,IV,False,4)
            B.text(X+.001,Y+.012,Z+.00104,'星轨影院',.016,IV,0,0,1.05)
            B.cube(X-.001,Y-.003,Z+.00103,.061,.001,.0001,BRONZE)
            B.text(X+.002,Y-.015,Z+.00118,'纪念笺',.010,PAPER,0)
            B.text(X+.065,Y,Z+.00113,'璃境',.013,IV,0,pi/2)
            for j in range(10):B.post(X+.042,Y+(j-4.5)*.007,Z+.0008,.0011,.00021,INK,7)
            for j in range(6):
                t=j*pi/3
                B.star(X-.054+.023*cos(t),Y+.023*sin(t),Z+.00116,.0025,BRONZE,False,4)
        B.finish(a=.061*i-.065)
    a=_new(c,'ink-seal','晚星·铜印章和印泥盒',(x-1.071,y-.868,z),'车木手柄、铜印底座、漆盒和软绒印泥。',-1,.202)
    B=_Small(a,'lacquered stamp and wood handle')
    B.soft(-.045,.018,.006,.065,.055,.012,.004,WALNUT)
    B.soft(-.045,.018,.015,.062,.052,.006,.004,BRONZE)
    B.turn(-.045,.018,.018,[(.021,0),(.023,.005),(.014,.013),(.011,.029),(.013,.046),(.022,.061),(.018,.072),(.007,.076)],TEAL,19)
    B.lining(-.045,.018,.030,.014,BRONZE,.0019,15)
    B.lining(-.045,.018,.077,.021,BRONZE,.0018,17)
    B.finish()
    B=_Small(a,'crimson stamp pad with fitted lid')
    _present(B,.033,-.021,0,.089,.071,.012,INK,0,.007)
    B.soft(.033,-.021,.013,.076,.058,.007,.005,CHERRY)
    _present(B,.033,.055,0,.091,.073,.009,WALNUT,0,.007)
    B.star(.033,.055,.0099,.019,BRONZE,False,7);B.finish()
    a=_new(c,'film-reel','光匣·小型电影胶卷',(x-.568,y-.839,z),'六辐片盘、转轴、黑色片带与连续齿孔。',-1,.196)
    B=_Small(a,'rewind stand with six-spoke reel')
    B.soft(0,0,.006,.139,.078,.012,.007,INK)
    B.post(0,.015,.012,.006,.069,BRONZE,10)
    B.rod((0,-.025,.08),(0,.031,.08),.008,BRONZE,14)
    B.rod((0,-.008,.08),(0,.008,.08),.0535,INK,29)
    for s in (-1,1):
        B.hoop(0,s*.012,.080,.061,.0037,BRONZE,'Y',28,5)
        B.hoop(0,s*.012,.080,.054,.0032,BRONZE,'Y',28,5)
        B.rod((0,s*.008,.080),(0,s*.015,.080),.020,BRONZE,19)
        for j in range(6):
            t=tau*j/6
            B.rod((.013*cos(t),s*.012,.080+.013*sin(t)),(.060*cos(t),s*.012,.080+.060*sin(t)),.005,BRONZE,6)
    B.rod((0,-.029,.080),(0,-.025,.080),.010,CHERRY,11)
    B.finish()
    B=_Small(a,'film leader | paired perforation rows')
    pts=[(.050,-.018,.054),(.065,-.035,.028),(.071,-.046,.010),(.064,-.073,.002),
         (.042,-.098,.002),(-.004,-.112,.002),(-.055,-.112,.002)]
    for q,r in zip(pts,pts[1:]):
        d=(Vector(r)-Vector(q));w=d.cross(Vector((0,0,1))).normalized()*.0094
        B.poly([tuple(Vector(p)+w*s) for s,p in ((1,q),(1,r),(-1,r),(-1,q))],[(0,1,2,3)],INK)
        for j in range(5):
            for g in (-1,1):
                u=Vector(q)+d*((j+.5)/5)+w*(g*.789)
                B.cube(u.x,u.y,u.z+.00053,.0018,.0021,.00063,PAPER,atan2(d.y,d.x))
    B.finish()
    _reading(c,'orrery','星窗·柜台阅读灯',x-1.299,y-.765,z,.188,-.076,INK,6.61,(1.,.813,.552))

def build():
    """Add only in-situ props whose host venue exists. Repeated calls are safe."""
    _surfaces();D._font()
    try:
        for tag,fn in [('social-teahouse','_tea'),('social-mooncourt','_moon'),('social-cardroom','_board'),
                       ('lucent-ocean','_sea'),('lucent-palm','_cafe'),('lucent-museum','_museum'),('lucent-orrery','_tickets')]:
            host=bpy.data.collections.get('asset__'+tag)
            if not host or host.get('miniatures_added') or fn not in globals():continue
            globals()[fn](host);host['miniatures_added']=True
        bpy.context.view_layer.update()
        for c in bpy.data.collections:
            if c.get('zone')!='interior-props' or not c.get('is_micro'):continue
            coords=[o.matrix_world@Vector(p) for o in c.objects if o.type=='MESH' for p in o.bound_box]
            delta=[max(p[i] for p in coords)-min(p[i] for p in coords) for i in range(3)]
            c['footprint_m']=[round(m,4) for m in delta[:2]]
            c['height_m']=round(delta[2],5)
            # The authored target is on the object, not in the air above
            # a flat playing card. A tall cup must not hide a folded napkin.
            z=c['anchor_z'];x=c['anchor_x'];y=c['anchor_y']
            c['look_at']=[x,y,z+delta[2]*.445]
            key=c['asset_id']
            if key=='mini-napkin':
                c['camera_xyz']=[x+.139,y-.224,z+.252];c['lens_mm']=51.
            if key=='mini-paper-stars':
                c['camera_xyz']=[-392.871,-141.857,1.504];c['look_at']=[-392.821,-141.537,1.163];c['lens_mm']=62.
            if key=='mini-celadon-pot':
                c['camera_xyz']=[203.507,44.289,1.687];c['look_at']=[203.725,45.146,1.407];c['lens_mm']=60.
            if key=='mini-folio':
                c['camera_xyz']=[-285.873,-43.57,2.143];c['look_at']=[-286.13,-44.14,1.697];c['lens_mm']=56.
            c['focus_distance_m']=round((Vector(c['camera_xyz'])-Vector(c['look_at'])).length,5)
    finally:
        D._letter.cache_clear()
        if D._fontfile is not None:D._fontfile.close()

