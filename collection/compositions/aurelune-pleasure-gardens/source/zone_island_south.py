"""LYTHOMERE · Cloud Mirror, southern islet / 云镜万象 · 光影文化岛.
Metres, Blender +Z up. A collection per independent ride, venue or streetscape.
No external geometry. Three dramatic traditions: paper folding, patinated ritual
brass and illuminated silk. The two mazes are real path graphs with solved routes.
"""
from park_common import *
from zone_fantasy import Work,point,seq,TAU,rail_points
from math import sqrt,atan2
from collections import deque
from random import Random
import json

ZONE='island-south'
ROOT='cloud-'
def _group(slug):return bpy.data.collections.get('asset__'+ROOT+slug)
def _make(slug,title,kind,x,y,desc):
    return asset(ZONE,ROOT+slug,title,kind,(x,y,0),desc)
def _door(c,x,y,z,width,dir='N',cam=None,aim=None):
    c['entry_x']=float(x);c['entry_y']=float(y);c['entry_z']=float(z)
    c['entry_width']=float(width);c['entry_dir']=dir
    if cam:c['camera_xyz']=list(cam)
    if aim:c['look_at']=list(aim)
def palette():
    for key,co,metal,rough,lit in [
        ('cs_honey','#C88958',.05,.53,0),('cs_silk','#D5B8A0',0,.88,0),('cs_cinnabar','#AB5146',.04,.55,0),
        ('cs_rouge','#843B3D',.05,.66,0),('cs_lotus','#D69086',0,.57,0),
        ('cs_amber','#D9A257',.61,.27,0),('cs_flax','#ECDAB0',.05,.69,0),
        ('cs_tea','#86614A',.11,.45,0),('cs_lacquer','#512F2E',.19,.22,0),
        ('cs_glaze','#32635F',.11,.34,0),('cs_moss','#456D5C',.02,.72,0),
        ('cs_blue','#254559',.15,.35,0),('cs_sky','#53818A',.11,.43,0),
        ('cs_indigo','#283747',.12,.51,0),('cs_saffron','#E9B859',.18,.43,0),
        ('cs_china','#E8DFC6',.12,.36,0),('cs_pearl','#F7E0A8',.06,.37,.71),
        ('cs_dawn','#FFC072',.05,.32,1.68),('cs_orange','#FC8053',.06,.49,.67),
        ('cs_moon','#87CACA',.1,.42,.74),('cs_paper','#F4D59B',.0,.75,.73),
        ('cs_shadow','#3A2531',.1,.49,.0),('cs_celadon','#75AAA0',.05,.41,.1)]:
        mat(key,color=co,metallic=metal,roughness=rough,emission=lit)

def _panel(o,u,v,z,w,d,h,t,co):
    o.block(u,v,z,w,d,h,co,t)
def _orn(o,x,y,z,r,m='cs_amber',n=6,a=0,flat=False):
    poly=[((r if i%2==0 else r*.47)*cos(t+a),(r if i%2==0 else r*.47)*sin(t+a)) for i,t in enumerate(seq(2*n))]
    if flat:o.extrude(poly,z-.023,z+.023,m,'xy',0,x,y)
    else:o.extrude([(u+x,w+z) for u,w in poly],y-.048,y+.048,m)
def _hoop(o,u,v,z,r,w,m,n=28,ax='Y',a=0,s=TAU):
    def p(t):
        f,g=r*cos(t),r*sin(t)
        return (u+f,v,z+g) if ax=='Y' else (u,v+f,z+g) if ax=='X' else (u+f,v+g,z)
    o.line([p(a+s*i/n) for i in range(n+1)],w,m,6)
def _lantern(o,x,y,z,h=1.4,col='cs_dawn',susp=None):
    r=h*.375
    if susp is not None:o.rod((x,y,z+.48*h),(x,y,susp),max(.027,.028*h),'cs_lacquer',6)
    o.orb(x,y,z,r,r,.464*h,col,12,7)
    for a in seq(6):
        o.line([(x+r*cos(t)*cos(a),y+r*cos(t)*sin(a),z+.464*h*sin(t)) for t in (-1.13,-.54,0,.54,1.13)],.018*h,'cs_amber',5)
    for side in (-1,1):
        o.rod((x,y,z+side*.393*h),(x,y,z+side*.5*h),r*.65,'cs_lacquer',10,r*.62)
        o.band(x,y,z+side*.473*h,r*.681,.075*h,.052*h,'cs_amber',10)
    o.rod((x,y,z-.47*h),(x,y,z-.69*h),.026*h,'cs_amber',6)
    o.rod((x,y,z-.68*h),(x,y,z-.93*h),.031*h,'cs_cinnabar',7,.079*h)
def _light(c,n,p,q,w,color,size):
    d=bpy.data.lights.new('Cloud • '+n,'AREA');d.shape='DISK';d.energy=w;d.color=color;d.size=size
    o=bpy.data.objects.new(d.name,d);c.objects.link(o);o.location=p
    o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return o
def _pot(o,x,y,z,scale=1.0):
    r=scale
    o.rod((x,y,z),(x,y,z+.75*r),.43*r,'cs_celadon',10,.73*r)
    o.band(x,y,z+.69*r,.79*r,.16*r,.14*r,'cs_amber',10)
    o.orb(x,y,z+.83*r,.68*r,.68*r,.29*r,'cs_moss',9,4)
    for j,t in enumerate(seq(7)):
        u=x+.49*r*cos(t);v=y+.49*r*sin(t);k=z+r*(1.01+.29*(j%3))
        o.rod((x,y,z+.83*r),(u,v,k),.049*r,'cs_moss')
        o.orb(u,v,k,.203*r,.204*r,.182*r,'cs_lotus' if j%3 else 'cs_flax',7,4)
def _sign(c,text,x,y,z,w,h=1.58):
    o=Work(c,'Shopfront • carved nameboard',x,y,z)
    o.block(0,.12,0,w,.37,h,'cs_lacquer')
    o.block(0,-.09,0,w-.34,.16,h-.29,'cs_glaze')
    for s in (-1,1):
        o.block(0,-.172,s*(h*.5-.105),w-.17,.058,.064,'cs_amber')
        _orn(o,s*(w*.5-.56),-.19,0,.302,'cs_amber',5)
    o.finish()
    label('Carved • '+text,text,(x,y-.233,z),min((w-1.7)/(.7*len(text)),h*.579),'cs_pearl',c)
def _cornice(o,w,d,z,rise,m='cs_glaze',ridge=.36,wing=1.42):
    # Four nested, slightly concave surfaces with true upturned corners.
    def p(i,t,k):
        ax=w*.5*(1-k)+ridge*w*.5*k;ay=d*.5*(1-k)+.53*k
        x=(1-2*t)*ax if i==0 else (-ax if i==1 else ((2*t-1)*ax if i==2 else ax))
        y=ay if i==0 else ((1-2*t)*ay if i==1 else (-ay if i==2 else (2*t-1)*ay))
        return (x,y,z+rise*(.24*k+.76*k*k)+wing*(1-k)**3*abs(2*t-1)**4)
    for i in range(4):
        n=max(8,int(w/1.25) if i%2==0 else int(d/1.25))
        for j in range(n):
            t=j/n;q=(j+1)/n
            for k in range(5):
                g=k/5;v=(k+1)/5
                o.form([p(i,t,g),p(i,q,g),p(i,q,v),p(i,t,v)],[(0,1,2,3)],m)
            o.rod(p(i,t,0),p(i,q,0),.143,'cs_amber',8)
            if j%2==0:o.line([p(i,t,k/5) for k in range(6)],.072,'cs_sky' if m!='terra' else 'cs_cinnabar',5)
        o.line([p(i,0,k/5) for k in range(6)],.187,'cs_amber',8)
        u,v,h=p(i,0,0);o.orb(u,v,h+.12,.294,.294,.377,'cs_amber',9,5)
    o.block(0,0,z+rise,ridge*w+.25,1.31,.49,'cs_lacquer')
    o.block(0,0,z+rise+.24,ridge*w+.59,1.44,.26,'cs_amber')
    for s in (-1,1):
        u=s*ridge*w*.5
        o.line([(u,0,z+rise+.27),(u+s*.88,0,z+rise+.36),(u+s*1.77,0,z+rise+1.26)],.19,'cs_amber')
        o.orb(u+s*1.77,0,z+rise+1.33,.31,.31,.37,'cs_pearl',9,5)
def _roof(c,key,x,y,w,d,h,rise=6.25,co='cs_glaze',lantern=False):
    o=Work(c,'ROOF_Cloud_'+key,x,y)
    o.block(0,0,h+.19,w+.56,d+.56,.46,'darkwood')
    for j in range(7):
        v=(j-3)*(d-1.11)/6
        o.block(0,v,h-.226,w+.69,.46,.53,'cs_lacquer')
        for s in (-1,1):o.block(s*(w*.5-.91),v,h-.524,1.95,.72,.45,'brass')
    if key=='Workshop':
        _kiln_roof(o,w,d,h);return o.finish()
    if key=='Kitchen':
        _lotus_kitchen(o,w,d,h);return o.finish()
    _cornice(o,w+3.56,d+3.47,h+.48,rise,co,.45,1.66)
    if key=='ShadowTheatre':_flyhouse(c,x,y,h)
    elif lantern:
        # Roof lantern above the crossing, visually separate from the ridge.
        for s in (-1,1):
            for j in (-1,1):o.rod((s*4.61,j*3.25,h+rise-2.91),(s*4.61,j*3.25,h+rise+3.19),.27,'cs_lacquer',9)
        o.block(0,0,h+rise+.62,9.21,6.44,5.17,'cs_paper')
        for s in (-1,1):
            for j in range(-5,6):o.block(j*.84,s*3.29,h+rise+1.52,.092,.17,3.35,'cs_lacquer')
        _cornice(o,13.24,10.43,h+rise+3.21,3.42,co,.32,.96)
    return o.finish()
def _shell(c,x,y,w,d,h,title,key,back=False,co='ivory',roof='cs_glaze',gap=6.4,lantern=False):
    """Sealed hall walls except front entry and optional opposing exit.
    The lintel is a beam across an open void; there is no wall hidden in the door.
    """
    o=Work(c,'Timber frame • '+key,x,y)
    o.block(0,0,.113,w+.47,d+.47,.226,'stone')
    o.block(0,0,.243,w-.32,d-.38,.059,'lightwood')
    for s in (-1,1):
        o.block(s*(w*.5-.24),0,h*.5+.11,.48,d,h-.22,co)
        o.block(s*(w*.5-.24),0,.793,.72,d+.27,1.18,'cs_lacquer')
        v=s*(d*.5-.24)
        if s<0 or back:
            for j in (-1,1):
                o.block(j*(gap+w)*.25,v,h*.5+.11,(w-gap)*.5,.48,h-.22,co)
                o.block(j*(gap*.5+.126),v,2.68,.29,.91,5.04,'cs_lacquer')
            o.block(0,v,(h+5.13)*.5,gap,.48,h-5.13,co)
            o.block(0,v,5.12,gap+.95,.93,.33,'cs_amber')
        else:o.block(0,v,h*.5+.11,w,.48,h-.22,co)
        for j in range(7):
            u=(j/6-.5)*(w-.64)
            if j==3 and (s<0 or back):continue
            o.rod((u,s*d*.5,.18),(u,s*d*.5,h),.31,'cs_lacquer',10)
            o.rod((u,s*d*.5,.18),(u,s*d*.5,.91),.51,'sandstone',10,.42)
            o.rod((u,s*d*.5,h-.95),(u,s*d*.5,h-.45),.39,'cs_amber',10,.50)
        for k in range(5):
            a=(k/4-.5)*(d-1.26)
            o.rod((s*w*.5,a,.23),(s*w*.5,a,h),.289,'cs_lacquer',10)
            o.block(s*(w*.5-.43),a,h-.97,1.12,.75,.51,'cs_amber')
        for z in (1.43,h-1.62,h-.76):o.block(s*w*.5,0,z,.54,d+.63,.156,'cs_amber')
        o.block(0,s*d*.5,h-1.23,w+.67,.66,.24,'cs_lacquer')
    # Facade lattice and translucent ceramic backing, with sills and projecting eaves.
    for s in (-1,1):
        for j in range(2):
            u=s*(w*(.245+.1667*j));v=-d*.5
            o.block(u,v-.066,3.67,w*.121,.224,3.88,'cs_paper')
            for k in range(7):o.block(u+(k-3)*w*.0197,v-.23,3.67,.083,.152,3.86,'cs_lacquer')
            for z in (1.76,2.48,4.79,5.55):o.block(u,v-.24,z,w*.126,.176,.145,'cs_lacquer')
            o.block(u,v-.3,1.61,w*.139,.72,.26,'sandstone')
    # Wide open entrance apron and parallel lintel canopy.
    o.block(0,-d*.5-2.04,.112,14.47,4.12,.224,'limestone')
    for j in (-1,1):
        o.pier(j*6.23,-d*.5-3.5,.22,6.87,.33,'cs_cinnabar')
        _pot(o,j*5.01,-d*.5-3.12,.218,1.05)
    o.block(0,-d*.5-1.94,7.14,14.91,4.85,.38,'cs_glaze')
    o.block(0,-d*.5-4.29,6.97,15.34,.37,.41,'cs_amber')
    for s in (-1,1):_lantern(o,s*5.38,-d*.5-3.92,5.31,1.46,'cs_orange',6.89)
    o.finish()
    _sign(c,title,x,y-d*.5-4.64,6.12,9.14,1.32)
    _door(c,x,y-d*.5,.271,gap-.1)
    c['cutaway']='Hide ROOF_ objects for the open-top view'
    _roof(c,key,x,y,w,d,h,6.64,roof,lantern)
    if key=='SilkPavilion':_lantern_tower(c,x,y)
    path_strip('South stone approach',[(x,y-d*.5-3.22),(x,-180 if y>-180 else -250)],10.92,.148,'limestone',c)

def _maze(nx,ny,seed):
    rng=Random(seed);start=(nx//2,0);target=(nx//2,ny-1)
    stack=[start];visited={start};adj={start:set()};edges=set()
    while stack:
        u,v=stack[-1];choices=[]
        for a,b in ((1,0),(0,1),(-1,0),(0,-1)):
            p=(u+a,v+b)
            if p not in visited and 0<=p[0]<nx and 0<=p[1]<ny:choices.append(p)
        if not choices:stack.pop();continue
        p=rng.choice(choices)
        adj[u,v].add(p);adj[p]={(u,v)};edges.add(frozenset(((u,v),p)))
        stack.append(p);visited.add(p)
    prev={start:None};q=deque([start])
    while q:
        v=q.popleft()
        for k in adj[v]:
            if k not in prev:prev[k]=v;q.append(k)
    sol=[target]
    while sol[-1]!=start:sol.append(prev[sol[-1]])
    assert len(prev)==nx*ny and len(edges)==nx*ny-1
    return edges,sol[::-1],adj
def _lab(c,x,y,nx,ny,cell,seed,inside):
    W,D=nx*cell,ny*cell
    o=Work(c,'Silk partitions' if inside else 'Living hedge walls',x,y)
    edges,sol,adj=_maze(nx,ny,seed)
    def loc(p):return ((p[0]+.5)*cell-W*.5,(p[1]+.5)*cell-D*.5)
    def wall(a,b,t):
        if inside:
            o.block(a,b,1.94,cell+.11,.24,3.35,'cs_silk',t)
            for z,ma in ((.56,'cs_lacquer'),(2.85,'cs_amber'),(3.56,'cs_lacquer')):o.block(a,b,z,cell+.14,.356,.195,ma,t)
            for j in range(-2,3):
                u,v,_=point(a,b,t,j*cell*.23,0)
                o.block(u,v,1.94,.127,.352,3.31,'cs_glaze',t)
            for j in (-1,1):
                u,v,_=point(a,b,t,0,.129*j)
                o.block(u,v,1.74,.85,.083,.85,'cs_lotus',t)
        else:
            o.block(a,b,.4,cell+.23,1.06,.59,'sandstone',t)
            o.block(a,b,1.368,cell+.23,1.04,1.77,'cs_moss',t)
            o.block(a,b,2.29,cell+.33,1.21,.32,'leaf',t)
            for j in range(4):
                u,v,_=point(a,b,t,(j-1.5)*cell/4,0)
                o.orb(u,v,2.42,.81,.599,.24,'leaf_light' if j%3==0 else 'leaf',7,4,t)
    for i in range(nx):
        for j in range(ny):
            u,v=loc((i,j))
            if i<nx-1 and frozenset(((i,j),(i+1,j))) not in edges:wall(u+cell*.5,v,pi/2)
            if j<ny-1 and frozenset(((i,j),(i,j+1))) not in edges:wall(u,v+cell*.5,0)
            if not inside:
                if i==0:wall(u-cell*.5,v,pi/2)
                if i==nx-1:wall(u+cell*.5,v,pi/2)
                if j==0 and i!=nx//2:wall(u,v-cell*.5,0)
                if j==ny-1 and i!=nx//2:wall(u,v+cell*.5,0)
    o.finish()
    o=Work(c,'Inlaid solved thread',x,y,.288 if inside else .216)
    pts=[(0,-D*.5)]+[loc(p) for p in sol]+[(0,D*.5)]
    for (u,v),(q,r) in zip(pts,pts[1:]):
        d=math.hypot(q-u,r-v);ang=atan2(r-v,q-u)
        o.block((q+u)/2,(r+v)/2,.012,d,.155,.025,'cs_amber' if inside else 'wgSolution',ang)
        for z in (.28,.72):
            a=u+z*(q-u);b=v+z*(r-v)
            o.extrude([(.294,0),(-.23,.23),(-.23,-.23)],.035,.064,'cs_amber' if inside else 'terra','xy',ang,a,b)
    for u,v in pts[1:-1]:
        o.rod((u,v,.031),(u,v,.055),.487,'cs_glaze' if inside else 'wgSolution',12)
        _orn(o,u,v,.083,.392,'cs_flax',6,0,True)
    o.finish()
    c['maze_size']=f'{nx} x {ny}';c['reachable_cells']=nx*ny;c['solution_cells']=len(sol)
    c['solution_world_xy']=json.dumps([[round(u+x,3),round(v+y,3)] for u,v in pts],separators=(',',':'))
    return loc,sol,adj

def lantern():
    x,y=570,-137
    c=_make('lantern-trails','灯影长街 · 流光谜廊','experience',x,y,'35 格贯通灯谜路径，前后门、分色绢灯、榫卯隔扇和地面解谜金线。')
    _shell(c,x,y,34.16,47.36,8.67,'LANTERN TRAILS','SilkPavilion',True,'ivory','terra',6.88,True)
    loc,sol,adj=_lab(c,x,y,5,7,6.64,948,True)
    path_strip('Lantern north approach',[(x,-114.1),(x,-100)],8.1,.142,'limestone',c)
    o=Work(c,'ROOF_Cloud_SilkLanterns',x,y)
    for i in range(5):
        for j in range(7):
            u,v=loc((i,j))
            for k in range(3):
                t=k*TAU/3+.71*(i+j)
                hh=1.27 if k else 2.08
                _lantern(o,u+1.24*cos(t),v+1.24*sin(t),5.21+k*.62,hh,('cs_dawn','cs_orange','cs_moon')[(i+2*j+k)%3],8.68)
            if len(adj[i,j])==1 and (i,j) not in (sol[0],sol[-1]):
                o.rod((u,v,4.46),(u,v,8.71),.086,'cs_amber',6)
                _orn(o,u,v,4.37,.81,'cs_pearl',8)
    o.finish()
    for i in (-1,1):_light(c,'Lantern silk',(x,y+10*i,7.73),(x,y+10*i,.31),1260,(1,.72,.51),10)
    c['camera_xyz']=[x,y-22.71,2.44];u,v=loc(sol[1]);c['look_at']=[x+u,y+v,3.21]

def hedge():
    x,y=716,-215
    c=_make('osmanthus-maze','桂影花径 · 露天迷园','experience',x,y,'63 格通路的活篱迷宫，树篱、落花、小径导向和多处尽头休息点。')
    mat('wgSolution',color='#B88A58',roughness=.61)
    box('Maze court',(x,y,.107),(57.83,45.67,.214),'limestone',c)
    loc,sol,adj=_lab(c,x,y,9,7,6.18,762,False)
    for s in (-1,1):
        v=y+22.07*s
        o=Work(c,'Osmanthus trellis',x,v)
        for t in (-1,1):
            o.pier(t*2.86,0,.2,4.27,.211,'cs_glaze')
            _pot(o,t*3.81,0,.214,1.22)
        for j in range(7):o.block((j-3)*1.15,0,4.52,.213,2.13,.24,'lightwood')
        for k in (-1,1):o.block(0,.731*k,4.37,8.28,.25,.27,'cs_lacquer')
        _lantern(o,0,0,3.76,1.03,'cs_dawn',4.56)
        o.finish()
        path_strip('Fragrant trail',[(x,v),(x,y+35*s)],7.8,.151,'limestone',c)
    for i,p in enumerate([p for p,a in adj.items() if len(a)==1 and p not in (sol[0],sol[-1])]):
        u,v=loc(p);q=next(iter(adj[p]));a=p[0]-q[0];b=p[1]-q[1]
        tree('Osmanthus',x+u+1.53*a-1.22*b,y+v+1.53*b+1.22*a,.214,3.75+i%3*.115,c,(3,1,0)[i%3])
    _sign(c,'GARDEN MAZE',x,y-23.08,4.46,7.76,1.12)
    _door(c,x,y-21.63,.214,4.74)

def _bird(c,x,y,z,s=1):
    # A jointed cut-paper phoenix in front of the luminous theatre screen.
    o=Work(c,'Shadow • phoenix body',x,y,z)
    o.orb(0,0,.04,1.55,.087,.66,'cs_shadow',18,7)
    o.line([(.78,0,.15),(1.64,0,.55),(1.83,0,1.39),(2.32,0,1.68)],.237,'cs_shadow',8)
    o.orb(2.39,0,1.74,.47,.136,.398,'cs_shadow')
    o.extrude([(2.69,1.57),(3.58,1.76),(2.7,1.89)],-.105,.08,'cs_shadow')
    o.orb(2.51,-.142,1.81,.074,.047,.068,'cs_dawn',7,4)
    for j in range(4):
        o.rod((2.16,0,1.96),(1.49+j*.172,0,2.23+j*.16),.071,'cs_shadow',6,.023)
        o.line([(-.99,0,.18),(-2.01,0,.16-j*.22),(-3.67,0,.42-j*.58),(-5.56+j*.52,0,1.18-j*1.21)],.145,'cs_shadow')
    # Hand-cut plumage edging and small brass rivets read at theatre distance.
    o.line([(1.11,-.206,.41),(1.76,-.211,.83),(1.97,-.197,1.45),(2.26,-.171,1.56)],.043,'cs_amber',6)
    for i in range(8):
        t=i/7
        u=-1.24+2.45*t;v=-.502*math.sin(pi*t)-.086
        o.orb(u,-.105,v,.072,.031,.048,'cs_amber',6,4)
    for i in range(4):
        u=-5.56+i*.52;h=1.18-i*1.21
        o.extrude([(u+.47,h-.04),(u+.21,h-.24),(u-.39,h-.096),(u-.63,h+.16),(u-.19,h+.228)],-.122,-.031,'cs_shadow')
        o.orb(u-.09,-.143,h,.144,.039,.103,'cs_amber',8,4)
    for s in (-1,1):
        o.rod((1.66+s*.079,0,2.21),(1.18+s*.27,0,2.78),.046,'cs_cinnabar',6,.033)
        o.orb(1.18+s*.27,-.033,2.78,.119,.061,.108,'cs_shadow',8,4)
    o.finish()
    for sign in (-1,1):
        o=Work(c,'Shadow • articulated wing '+('high' if sign==1 else 'low'),x-.19,y-.25,z)
        for j in range(7):
            px=-3.91+.509*j;py=sign*(1.64+1.21*sin(j*pi/7));lx=px*.52-.32
            poly=[(.293,-.134),(-1.06,sign*.19),(lx-.439,py*.713),(px-.19,py*.956),(px,py),(px+.281,py*.944),(lx+.465,py*.64)]
            o.extrude(poly if sign<0 else poly[::-1],-.051-j*.003,.037-j*.003,'cs_shadow')
            o.line([(lx*.46,-.122,py*.22),(lx,-.127,py*.638),(px+.034,-.132,py*.93)],.024,'cs_amber',5)
            o.orb(px*.91,-.117,py*.89,.081,.034,.079,'cs_cinnabar' if j%2 else 'cs_amber',7,4)
        o.orb(0,-.151,0,.238,.067,.238,'cs_amber',10,4)
        o.orb(0,-.216,0,.089,.047,.089,'cs_shadow',8,4)
        o.finish()
def shadow():
    x,y=787,-137
    c=_make('shadow-theatre','青鸾戏台 · 皮影剧场','experience',x,y,'凤鸟剪影双翼、背光幕、台口侧幔、乐池和 96 席阶梯观众厅。')
    _shell(c,x,y,38.42,47,11.2,'SHADOW THEATRE','ShadowTheatre',False,'cs_silk','cs_glaze',7.36,True)
    o=Work(c,'Stage • lacquer proscenium',x,y)
    o.block(0,14.96,1.02,30.32,13.31,1.57,'cs_lacquer')
    o.block(0,14.96,1.84,30.64,13.41,.14,'lightwood')
    o.block(0,18.26,6.2,25.6,.34,8.48,'cs_paper')
    for s in (-1,1):
        o.block(s*13.24,18.16,6.16,1.01,.76,8.8,'cs_lacquer')
        o.block(0,18.12,6.16+s*4.22,26.75,.62,.33,'cs_amber')
        for j in range(6):
            u=s*(10.9+.581*j)
            o.rod((u,12.64+.187*(j%2),1.91),(u,12.43,10.47),.448,'cs_rouge' if j%2 else 'cs_cinnabar',8,.41)
        for j in range(5):o.block(s*13.01,7.12+j*.46,.438+j*.154,3.28,.52,.34+j*.31,'lightwood')
        for i in range(3):_lantern(o,s*(10.73+i*1.39),11.66,8.35-i*.41,1.48,'cs_orange',10.31)
        o.rod((s*14.03,11.81,1.91),(s*14.03,11.81,10.65),.36,'cs_lacquer',10)
    o.block(0,11.87,10.48,29.07,1.14,.741,'cs_amber')
    o.rod((5.74,17.98,7.39),(5.74,17.73,7.39),1.68,'cs_orange',34)
    for j in range(3):
        ridge=[(-12+24*k/24,3.53-j*.45+.61*sin(k*.72+.88*j)) for k in range(25)]
        o.extrude([(-12,2.06),(12,2.06)]+ridge[::-1],17.97-.19*j,18.06-.19*j,('cs_cinnabar','cs_rouge','cs_shadow')[j])
    # Layers of persimmon, mulberry and ink set the paper screens apart.
    for k,(u,v,a) in enumerate([(-8.1,7.68,1.),(-4.21,9.27,.64),(8.39,5.71,.63)]):
        pts=[(-2.18,-.11),(-1.78,-.04),(-1.37,.19),(-.98,.18),(-.77,.47),(-.46,.681),(-.071,.724),(.351,.458),(.552,.16),(.861,.318),(1.27,.224),(1.64,-.008),(2.43,-.087)]
        o.line([(u+q*a,17.89,v+t*a) for q,t in pts],.056*a,'cs_honey',6)
        for j in range(2):
            o.rod((u-1.87*a+j*.646,17.876,v-.171-j*.213),(u+1.84*a-j*.416,17.876,v-.171-j*.213),.047*a,'cs_honey',6)
    for x0,h0,sg in [(-10.41,2.48,1),(-9.72,1.46,1),(9.72,1.98,-1),(8.28,1.29,-1)]:
        pts=[(x0+.281*sg*sin(j),17.32,2.78+h0*j/4) for j in range(5)]
        o.line(pts,.084,'cs_shadow',6)
        for j in range(1,5):
            u,a0,v=pts[j];q=(1.-.113*j)*h0*.477
            o.orb(u+.12*sg,a0,v,q,.082,.317*q,'cs_shadow',10,5)
            o.orb(u-.19*sg,a0,v-.11,q*.76,.079,.299*q,'cs_shadow',10,5)
    for side in (-1,1):
        for j in range(6):
            u=side*(1.32+2.15*j)
            # Shallow scallops of a silk valance tied back from the puppet.
            o.line([(u+.969*cos(q),11.24,10.48+.357*sin(q)) for q in (pi+pi*k/10 for k in range(11))],.067,'cs_cinnabar',6)
            o.orb(u+side*1.05,11.215,10.233,.106,.093,.132,'cs_amber',7,4)
    for j in range(15):
        u=(j-7)*1.923
        o.block(u,8.217,1.079,1.744,.183,.921,'cs_rouge')
        _orn(o,u,8.097,1.083,.294,'cs_amber',6,pi/6)
    o.block(0,8.092,1.624,30.01,.12,.087,'cs_amber')
    o.block(0,8.092,.489,30.01,.12,.091,'cs_amber')
    o.finish();_bird(c,x+.91,y+17.12,6.47)
    o=Work(c,'Auditorium • 96 folding seats',x,y)
    for j in range(8):
        v=4.47-j*2.56;z=.277+.244*j
        for s in (-1,1):
            o.block(s*7.98,v,.14+.5*z,11.54,2.57,max(.038,z-.28),'cs_tea')
            for i in range(6):
                u=s*(3.17+1.92*i)
                o.block(u,v,z+.325,1.48,1.23,.573,'cs_lacquer')
                o.block(u,v,z+.624,1.46,1.22,.162,'cs_cinnabar')
                o.block(u,v-.57,z+.91,1.49,.212,1.22,'cs_rouge')
                o.block(u,v-.57,z+1.56,1.55,.25,.15,'cs_amber')
                for sign in (-1,1):o.block(u+.772*sign,v,z+.833,.141,1.17,.17,'cs_lacquer')
        for k in (-1,1):
            h=z+.061-k*.061
            o.block(0,v+k*.64,.149+h*.5,4.48,1.3,max(.063,h-.248),'cs_lacquer')
            o.block(0,v+k*.64+.55,h+.053,4.03,.089,.035,'cs_saffron')
    # Back landing and descending stairs to entrance.
    o.block(0,-15.29,1.19,4.6,1.41,1.858,'cs_tea')
    for j in range(9):
        v=-16.16-.527*j;h=2.12-j*.217
        o.block(0,v,(h+.258)*.5,4.6,.547,max(.047,h-.253),'cs_tea')
        o.block(0,v+.19,h+.015,4.51,.07,.036,'cs_amber')
    o.finish()
    for i in (-1,1):
        for j in range(5):
            o=Work(c,'Wall • theatre sconce',x+17.64*i,y-16+j*7,0)
            _lantern(o,0,0,5.73,1.9,'cs_orange',9.51)
            o.block(i*.57,0,9.43,1.37,.28,.31,'cs_amber');o.finish()
    _light(c,'Footlights',(x,y+8,8.9),(x,y+16.1,3.71),2050,(1,.78,.51),8)
    _light(c,'House chandelier',(x,y-7.1,10.3),(x,y-3,2.46),1710,(1,.69,.44),12)
    c['camera_xyz']=[x-.44,y-12.1,4.24];c['look_at']=[x,y+16.4,5.88];c['seats']=96

def _vase(o,x,y,z,s,co,shape=0):
    pr=([(0,0),(.41,.04),(.51,.37),(.56,.63),(.38,.91),(.21,1.08),(.21,1.42),(.31,1.51),(.235,1.53),(.174,1.45),(.17,1.21)]
         if not shape else [(0,0),(.38,.04),(.42,.18),(.66,.54),(.68,.91),(.41,1.16),(.41,1.32),(.5,1.39),(.375,1.39),(.36,1.12)])
    o.lathe(x,y,[(r*s,z+v*s) for r,v in pr],co,14,True)
    o.band(x,y,z+s*(.46 if shape else .61),(.655 if shape else .578)*s,.115*s,.084*s,'cs_amber',14)
    o.band(x,y,z+s*(1.35 if shape else 1.48),(.513 if shape else .321)*s,.15*s,.048*s,'cs_amber',14)
    o.rod((x,y,z+.46*s),(x,y,z+.65*s),.332*s,'cs_indigo',12)
def _stool(o,x,y,z=.273,h=.63,co='cs_rouge'):
    for a in seq(3):
        o.rod((x+.369*cos(a),y+.369*sin(a),z),(x+.26*cos(a),y+.26*sin(a),z+h),.059,'wood',7)
    o.rod((x,y,z+h-.1),(x,y,z+h),.44,'cs_lacquer',12)
    o.rod((x,y,z+h),(x,y,z+h+.073),.44,co,12,.421)
def _shelves(c,x,y,rot=0):
    o=Work(c,'Kiln • celadon collection',x,y,0,rot)
    for i in (-1,0,1):o.block(i*4.25,0,2.84,.21,1.44,5.21,'cs_lacquer')
    for j in range(4):o.block(0,0,.48+j*1.67,8.61,1.39,.167,'cs_tea')
    for j in range(3):
        for i in range(6):
            u=1.36*(i-2.5);h=.617+.093*((j+i)%3)
            _vase(o,u,0,.564+j*1.67,h,('cs_flax','cs_celadon','cs_blue','terra')[(j+2*i)%4],(j+i)%2)
    o.finish()
def atelier():
    x,y=570,-215
    c=_make('makers-hall','青釉工坊 · 陶艺木版馆','experience',x,y,'釉色样架与拉坯工作台、木版印刷长桌、手摇压印机、晾纸架和开放陈列区。')
    _shell(c,x,y,38.35,41.06,8.74,'CERAMIC STUDIO','Workshop',False,'ivory','cs_glaze',7.1,False)
    o=Work(c,'Craft • inlaid route and floor mats',x,y)
    o.block(0,-.64,.284,4.45,39.01,.019,'cs_silk')
    for s in (-1,1):
        o.block(2.23*s,-.64,.296,.13,39.01,.027,'cs_amber')
        for j in range(4):
            u=9.3*s;v=-13.47+j*8.29
            o.block(u,v,.281,11.83,6.79,.017,'cs_silk' if j%2 else 'sandstone')
    o.finish()
    for j in range(4):
        v=-13.22+j*7.69
        o=Work(c,'Potting bench • wheel and clay tools '+str(j+1),x-8.76,y+v)
        for h in (-1,1):
            for g in (-1,1):
                o.block(h*2.59,g*.86,.82,.17,.21,1.08,'darkwood')
        o.block(0,0,1.388,5.85,2.13,.197,'wood')
        o.block(0,0,1.516,5.66,2.04,.083,'lightwood')
        o.rod((0,0,1.57),(0,0,1.66),.97,'cs_lacquer',20,.94)
        o.rod((0,0,1.66),(0,0,1.77),.831,'stone',22)
        _vase(o,0,0,1.773,.81,('cs_celadon','terra','cs_flax','cs_blue')[j],j%2)
        o.rod((-2.03,.23,1.56),(-2.03,.23,2.19),.294,'cs_glaze',12,.33)
        for k in range(6):
            a=k*TAU/6
            o.rod((-2.03,.23,1.75),(-2.03+.292*cos(a),.23+.27*sin(a),2.53+.18*sin(a)),.046,'lightwood',5)
        for k in range(3):
            o.orb(1.66+k*.301,-.32+k*.21,1.77,.281,.241,.227,'cs_honey' if k==0 else 'terra',8,4)
        for h in (-1,1):_stool(o,0,1.97*h,.296,.71,'cs_glaze')
        o.rod((2.1,.57,.28),(2.1,.57,.59),.491,'cs_amber',12)
        o.finish()
    for i in (-1,1):
        _shelves(c,x+8.91*i,y+18.89)
        for j in range(2):_shelves(c,x+17.76*i,y-9.59+j*15.92,-pi*i/2)
    for j in range(3):
        v=-12.76+j*10.47
        o=Work(c,'Printmaker • handwheel press '+str(j+1),x+9.17,y+v)
        for s in (-1,1):
            for k in (-1,1):o.block(s*3.59,k*1.08,.875,.216,.243,1.15,'cs_lacquer')
            o.rod((s*1.87,.58,1.44),(s*1.87,.58,3.88),.139,'cs_indigo',9)
            for k in range(2):_stool(o,s*(1.4+1.84*k),-2.26,.289,.717,'cs_lacquer')
        o.block(0,0,1.489,7.96,2.75,.19,'lightwood')
        o.block(0,.58,3.84,4.37,.52,.28,'cs_lacquer')
        o.block(0,.32,1.661,3.69,1.72,.178,'cs_blue')
        o.block(0,.32,1.771,3.31,1.55,.048,'cs_flax')
        o.block(0,.32,2.53,3.67,1.72,.223,'cs_lacquer')
        o.rod((0,.39,2.45),(0,.39,4.17),.131,'cs_amber',10)
        _hoop(o,0,.557,3.61,.73,.091,'cs_amber',20)
        for q in seq(4):o.rod((0,.557,3.61),(.73*cos(q),.557,3.61+.73*sin(q)),.057,'cs_amber')
        for k in range(3):
            u=2.26+.578*k
            o.rod((u,-.368,1.58),(u,-.368,1.71),.255,('cs_blue','cs_rouge','cs_glaze')[k],10)
            o.rod((-u,.68,1.58),(-u,.68,1.93),.163,'cs_lacquer',9)
            o.rod((-u,.68,1.93),(-u,.68,2.07),.195,'cs_amber',9)
        _orn(o,0,.32,1.817,.612,'cs_cinnabar',8,pi/4,True)
        o.finish()
    o=Work(c,'Printmaker • drying line and paper impressions',x,y+14.94)
    for s in (-1,1):
        o.rod((s*14,0,.27),(s*14,0,5.74),.144,'cs_lacquer',8)
        _pot(o,s*14,0,.27,1.25)
    o.rod((-14,0,5.21),(14,0,5.21),.05,'cs_amber',7)
    for i in range(9):
        u=(i-4)*2.98
        o.block(u,0,4.06,2.11,.064,2.27,'cs_flax')
        _orn(o,u,-.099,4.07,.768,('cs_glaze','cs_cinnabar','cs_blue')[i%3],5+i%4,pi/2)
        for k in (-1,1):o.block(u+.79*k,-.054,5.16,.12,.12,.302,'wood')
    o.finish()
    for j in (-1,1):
        o=Work(c,'ROOF_Cloud_WorkshopPendant',x+j*8.9,y)
        for k in range(4):_lantern(o,0,-12.36+k*7.82,5.96,1.72,'cs_dawn',8.76)
        o.finish()
        _light(c,'Atelier pendant',(x+j*8.9,y-1.2,7.46),(x+j*8.9,y-1.2,.93),1550,(1,.845,.66),10.81)
    c['camera_xyz']=[x-.7,y-17.53,2.83];c['look_at']=[x-8.76,y-.61,2.27];c['potters_wheels']=4;c['print_presses']=3

def restaurant():
    x,y=787,-215
    c=_make('poem-kitchen','杏雨食集 · 手作茶点堂','service',x,y,'十席围桌、六十张凳、茶具点心、蒸笼明档及后场取餐台。')
    _shell(c,x,y,38.18,41.08,8.78,'APRICOT KITCHEN','Kitchen',False,'cs_silk','terra',7.62,True)
    for si in (-1,1):
        for j in range(5):
            u=si*(7.53 if j%2==0 else 12.38);v=-15.21+j*6.67
            o=Work(c,'Dining room • sharing table '+str(j+1),x+u,y+v)
            o.rod((0,0,.276),(0,0,.318),3.093,'cs_glaze' if j%2 else 'cs_rouge',24)
            o.band(0,0,.329,2.86,.112,.037,'cs_amber',24)
            o.rod((0,0,.32),(0,0,.58),.72,'cs_lacquer',12,.557)
            o.rod((0,0,.58),(0,0,1.26),.362,'cs_lacquer',12,.507)
            o.rod((0,0,1.25),(0,0,1.44),1.79,'wood',22,1.84)
            o.rod((0,0,1.44),(0,0,1.47),1.76,'lightwood',22)
            o.rod((0,0,1.471),(0,0,1.57),.81,'cs_glaze',18)
            for i,t in enumerate(seq(6)):
                _stool(o,2.43*cos(t),2.43*sin(t),.318,.69)
                u1=1.28*cos(t);v1=1.28*sin(t)
                o.rod((u1,v1,1.47),(u1,v1,1.58),.19,'cs_china',10,.32)
                o.rod((u1,v1,1.58),(u1,v1,1.6),.27,'cs_amber',10)
                o.rod((u1-.43*sin(t),v1+.43*cos(t),1.47),(u1-.43*sin(t),v1+.43*cos(t),1.71),.138,'cs_celadon',9,.181)
                o.orb(.44*cos(t),.44*sin(t),1.71,.18,.161,.154,('cs_flax','cs_lotus','cs_saffron')[i%3],7,4)
            _vase(o,0,0,1.57,.362,'cs_china')
            o.finish()
            ro=Work(c,'ROOF_Cloud_PaperPendulum',x+u,y+v)
            _lantern(ro,0,0,4.89,1.73,'cs_orange' if j%2 else 'cs_dawn',8.75);ro.finish()
        o=Work(c,'Dining room • standing screen',x+17.65*si,y)
        for j in range(6):
            v=-15.15+j*5.62
            o.block(0,v,2.31,.31,4.66,4.03,'cs_flax')
            for k in range(7):o.block(-si*.201,v+(k-3)*.737,2.31,.093,.071,4.08,'cs_lacquer')
            _hoop(o,-si*.29,v,2.47,1.36,.071,'cs_amber',18,'X')
        o.finish()
    o=Work(c,'Kitchen • bamboo steamer and tea counter',x,y+15.25)
    o.block(0,-.36,1.06,25.31,2.87,1.59,'cs_lacquer')
    o.block(0,-.36,1.93,25.55,2.96,.17,'lightwood')
    o.block(0,-1.85,1.1,24.88,.127,.92,'cs_cinnabar')
    for i in range(10):
        u=(i-4.5)*2.5
        _orn(o,u,-1.94,1.09,.326,'cs_amber',6,0)
        if i<5:
            for k in range(2+i%2):
                z=2.02+k*.387
                o.rod((u,0,z),(u,0,z+.355),.89,'lightwood',16)
                o.band(u,0,z+.282,.91,.095,.108,'wood',16)
            o.orb(u,0,z+.39,.87,.87,.156,'cs_honey',12,5)
            o.block(u,0,z+.61,.56,.144,.154,'wood')
        else:
            o.rod((u,0,2.01),(u,0,2.19),.819,'brass',14)
            o.orb(u,0,2.75,.662,.662,.742,'cs_glaze',14,8)
            o.rod((u,0,3.34),(u,0,3.51),.49,'cs_amber',12,.34)
            o.rod((u,-.316,2.76),(u,-.932,3.14),.178,'cs_amber',9,.109)
            _hoop(o,u,0,3.41,.711,.069,'cs_amber',16,'Y',0,pi)
    for s in (-1,1):
        _pot(o,s*13.99,-2.11,.281,1.29)
        _light(c,'Dining light',(x+8.34*s,y-2.9,7.67),(x+8.34*s,y,1.31),1310,(1,.81,.59),11)
    o.finish();_sign(c,'TEA  &  STEAM',x,y+19.23,5.79,13.8,1.74)
    c['camera_xyz']=[x-.65,y-17.8,2.32];c['look_at']=[x+5.72,y+7.72,2.54];c['seats']=60

def _fence(c,x,y,r,z=.19,opening=.262):
    o=Work(c,'Inlaid perimeter rail',x,y,z)
    for s in (-1,1):
        t=pi if s<0 else 0
        for h in (.31,1.18):o.band(0,0,h,r,.159,.129,'cs_amber',32,t+opening-pi/2,pi-2*opening)
        for j in range(29):
            u=t+opening-pi/2+(pi-2*opening)*j/28
            a,b=(r-.055)*cos(u),(r-.055)*sin(u)
            o.rod((a,b,0),(a,b,1.27),.086,'cs_lacquer',7)
            if j%4==0:o.orb(a,b,1.39,.141,.141,.179,'cs_pearl',8,4)
    o.finish()
def _queue(c,x,y,w,d,rot=0):
    o=Work(c,'Braided entry lane',x,y,.155,rot)
    o.block(0,0,0,w+.58,d+.64,.054,'limestone')
    for j in range(4):
        u=(j/3-.5)*w
        v0=-d*.5+(2.13 if j==2 else .0);v1=d*.5-(2.13 if j==1 else .0)
        for k in range(5):
            v=v0+k*(v1-v0)*.25
            o.rod((u,v,.0),(u,v,1.22),.068,'ink',7)
            o.orb(u,v,1.24,.112,.112,.141,'cs_amber',7,4)
        for z in (.37,1.12):o.rod((u,v0,z),(u,v1,z),.042,'cs_amber')
    o.finish()
def music():
    x,y=637,-215
    c=_make('sky-harp','风筝弦歌 · 云端秋千','ride',x,y,'十二组双座彩翼悬椅、中心共鸣柱、放射状纸鸢乐冠和地面音阶纹饰。')
    for i,(r,co) in enumerate(((23.27,'limestone'),(21.04,'sandstone'),(19.84,'cs_glaze'),(19.23,'cs_flax'))):
        cyl('Harp plaza',(x,y,.091+i*.116),r,.164,co,c,56)
    _fence(c,x,y,21.9,.17)
    o=Work(c,'Harp • fixed bell and floor scale',x,y)
    o.lathe(0,0,[(4.7,.51),(4.7,.92),(4.4,1.3),(3.4,1.76),(2.03,3.68),(1.47,7.9),(2.55,11.52),(3.53,13.38)],'cs_glaze',32)
    for z,r in ((.71,4.89),(1.71,3.73),(7.77,1.86),(11.56,2.78),(13.16,3.72)):
        o.band(0,0,z,r,.53,.268,'cs_amber',32)
    for j,t in enumerate(seq(24)):
        o.line([(r*cos(t),r*sin(t),z) for r,z in ((4.74,.91),(3.53,1.77),(2.08,3.72),(1.55,7.92),(2.62,11.58),(3.61,13.37))],.071,'cs_amber')
        o.block(14.93*cos(t),14.93*sin(t),.538,5.94,2.37,.027,'cs_china' if j%3 else 'cs_celadon',t)
        if j%3:o.block(13.15*cos(t+pi/24),13.15*sin(t+pi/24),.559,3.45,1.21,.028,'cs_indigo',t+pi/24)
    o.finish()
    o=Work(c,'Cloud harp • moving crown',x,y,13.41)
    o.rod((0,0,0),(0,0,2.11),4.33,'cs_cinnabar',32,3.97)
    o.band(0,0,.27,4.41,.41,.41,'cs_amber',32)
    for i,t in enumerate(seq(12)):
        a=t+pi/6;mid=t+pi/12
        def p(r,t,z):return (r*cos(t),r*sin(t),z)
        # Raised spines give each paper kite its folded geometry.
        v=[p(3.68,t,1.17),p(12.36,t,1.61),p(15.13,mid,1.01),p(12.36,a,1.61),p(3.68,a,1.17),p(9.97,mid,4.48)]
        for j in range(5):o.form([v[j],v[(j+1)%5],v[5]],[(0,1,2)],('cs_lotus','cs_saffron','cs_celadon','cs_flax')[(i+j)%4])
        o.line(v[:5],.146,'cs_amber',7,True)
        for j in (0,2,4):o.rod(v[j],v[5],.116,'cs_amber',6)
        o.rod(p(3.66,mid,.28),p(14.99,mid,.89),.24,'cs_blue',8)
        o.rod(p(5.21,mid,.3),p(9.97,mid,4.48),.22,'cs_lacquer',8)
        o.orb(*v[5],.337,.337,.424,'cs_dawn',9,6)
        # Double suspension rods meet the splayed two-person shell.
        for s in (-1,1):
            u=14.35+.86*s;v0=16.72+.86*s
            for k in (-1,1):
                o.rod(point(0,0,mid,u,k*.26,.85),point(0,0,mid,v0,k*.496,-9.22),.078,'cs_amber',6)
        r=16.72
        def p2(u,v,z):return point(0,0,mid,r+u,v,z)
        co=('cs_cinnabar','cs_glaze','cs_lotus','cs_blue')[i%4]
        o.block(*p2(0,0,-9.51),2.44,1.78,.42,co,mid)
        o.block(*p2(0,-.74,-8.74),2.47,.33,1.62,co,mid)
        for j in (-1,1):
            o.orb(*p2(.566*j,0,-9.23),.52,.62,.19,'cs_flax',10,5,mid)
            o.rod(p2(j*1.22,-.68,-8.39),p2(j*1.22,.71,-8.69),.086,'cs_amber')
            for k in range(3):
                o.rod(p2(j*1.1,-.21,-9.11),p2(j*(1.41+.14*k),-1.37,-8.8+.414*k),.195,'cs_flax' if k%2 else 'cs_saffron',7,.035)
        o.rod(p2(-1.2,.68,-8.71),p2(1.2,.68,-8.71),.095,'cs_lacquer')
    o.rod((0,0,1.97),(0,0,5.39),3.91,'cs_glaze',24,.58)
    o.rod((0,0,5.33),(0,0,9.12),.186,'cs_amber',8)
    _hoop(o,0,0,7.28,1.84,.139,'cs_amber',26,'Y')
    o.orb(0,0,7.27,.94,.94,.94,'cs_dawn',16,8)
    o.finish()
    _queue(c,x,y-27.4,8.72,8.05)
    path_strip('Harp arrival',[(x,-250),(x,-237)],11.1,.151,'limestone',c)
    path_strip('Harp exit',[(x,-194),(x,-180)],9.37,.151,'limestone',c)
    c['seats']=24

# A continuous centreline, independent of the 295 m steel railway on the main
# island. The low crossing runs under an elevated timber span, not through it.
PINE_KEYS=[(-44,-24,1.64),(-35,-24,1.64),(-22,-24,1.64),(-15,-24,1.64),
           (-6,-11,2.29),(3,7,4.42),(17,25,13.51),(37,28,18.6),
           (55,20,23.5),(62,2,16.71),(55,-17,8.27),(43,-26,6.55),
           (25,-26,10.95),(12,-12,15.14),(-4,4,16.94),(-19,22,9.91),
           (-39,28,8.3),(-55,20,14.62),(-62,7,15.3),(-60,-11,7.22),
           (-54,-21,2.63),(-49,-24,1.64)]
def _bar(o,a,b,w,timber,h=None):
    # Explicit rectangular sections for woodwork rather than cylindrical supports.
    a=Vector(a);b=Vector(b)
    if (a-b).length<.004:return
    v=(b-a).normalized();h=h or w
    n=Vector((1,0,0)) if abs(v.z)>.999 else v.cross(Vector((0,0,1))).normalized()
    q=v.cross(n)
    o.form([tuple(p+.5*(i*w*n+j*h*q)) for p in (a,b) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],
           [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],timber)
def _pine_track(c,x,y):
    pts=rail_points(PINE_KEYS,18);n=len(pts)
    axes=[(pts[(i+1)%n]-p).cross(Vector((0,0,1))).normalized() for i,p in enumerate(pts[-1:]+pts[:-1])]
    o=Work(c,'Timber mountain • doubled running rails',x,y)
    ties=Work(c,'Timber mountain • planks and sleepers',x,y)
    dist=0;last=-4.2;tie=-.71;bents=[]
    for i,p in enumerate(pts):
        v=axes[i];q=pts[(i+1)%n];v2=axes[(i+1)%n]
        for s in (-1,1):
            a=p+.834*s*v;b=q+.834*s*v2
            o.rod(a,b,.106,'cs_amber',8)
            _bar(o,a-Vector((0,0,.224)),b-Vector((0,0,.224)),.27,'cs_lacquer',.252)
            _bar(o,p+v*1.36*s-Vector((0,0,.61)),q+v2*1.36*s-Vector((0,0,.61)),.29,'wood',.32)
        if dist-tie>.67:
            tie=dist;h=Vector((0,0,.41))
            _bar(ties,p-v*1.72-h,p+v*1.72-h,.207,'lightwood',.218)
        # Clear both the low track and all five passenger envelopes at the crossing.
        if dist-last>3.96 and i<n-3:
            lower=any(abs(p.x-r.x)<5.88 and abs(p.y-r.y)<5.88 and p.z-r.z>4.3 for r in pts)
            # Hold back the lower trestle on both sides of the pedestrian exit.
            # The longer top chord and paired diagonals bridge the clear span.
            portal=(abs(p.x+14.)<7.37 and p.y>4.2)
            if not (lower or portal):bents.append((p.copy(),v,dist));last=dist
        dist+=(q-p).length
    o.finish();ties.finish()
    c['track_length_m']=round(dist,2);c['track_peak_m']=round(max(p.z for p in pts),2)
    c['trestle_bents']=len(bents);c['coaches']=5
    base=Work(c,'Timber mountain • trestle bents and spread footings',x,y)
    braces=Work(c,'Timber mountain • diagonal bracing',x,y)
    for j,(p,v,s0) in enumerate(bents):
        q,v2,s1=bents[(j+1)%len(bents)]
        if j==len(bents)-1:s1=dist
        # Anchor coordinates measured along the axle, keeping a constant top gauge.
        def pt(p,v,s,z):
            f=max(0,min(1.,(p.z-.77-z)/max(.3,p.z-.77)))
            return Vector((p.x,p.y,z))+v*s*(1.36+f*min(1.66,p.z*.087))
        z=p.z-.72;z2=q.z-.72
        _bar(base,pt(p,v,-1,z),pt(p,v,1,z),.355,'wood',.348)
        for k in (-1,1):
            a=pt(p,v,k,.03);b=pt(p,v,k,z)
            base.block(a.x,a.y,.181,.87,.87,.362,'sandstone',atan2(v.y,v.x))
            _bar(base,a,b,.345,'cs_tea')
            _bar(base,pt(p,v,k,z-.11),pt(q,v2,k,z2-.11),.269,'cs_lacquer',.368)
            if s1-s0>6.6:
                # Top truss spans the lower route; all diagonals are above it.
                _bar(base,pt(p,v,k,z-.11),pt(q,v2,k,z2-2.5),.33,'wood')
                _bar(base,pt(q,v2,k,z2-.11),pt(p,v,k,z-2.5),.33,'wood')
                _bar(base,pt(p,v,k,z-2.5),pt(q,v2,k,z2-2.5),.362,'cs_tea')
                continue
            m=max(1,round(min(z,z2)/3.12))
            for i in range(m):
                lo=.38+(min(z,z2)-.53)*i/m;hi=.38+(min(z,z2)-.53)*(i+1)/m
                a1=pt(p,v,k,lo);a2=pt(p,v,k,hi);b1=pt(q,v2,k,lo);b2=pt(q,v2,k,hi)
                _bar(braces,a1,b2,.183,'wood')
                _bar(braces,b1,a2,.161,'lightwood')
                _bar(braces,a2,b2,.197,'cs_tea')
                if i%2==0:_bar(braces,a1,pt(p,v,-k,hi),.172,'wood')
        levels=max(1,int(z/3.28))
        for l in range(1,levels):
            h=z*l/levels
            _bar(base,pt(p,v,-1,h),pt(p,v,1,h),.26,'cs_tea')
    base.finish();braces.finish()
    return pts
def _pine_car(c,x,y,i):
    o=Work(c,'Cloud pine • coach '+str(i+1),x,y,1.64)
    o.block(0,0,.422,3.11,2.058,.438,'cs_lacquer')
    o.block(0,0,.713,3.17,2.21,.196,'cs_amber')
    o.block(0,0,.921,3.19,2.28,.28,'cs_cinnabar' if i%2 else 'cs_glaze')
    for side in (-1,1):
        for d in (-1.047,1.047):
            o.rod((d,.64*side,.268),(d,1.073*side,.268),.236,'ink',14)
            o.rod((d,.985*side,.268),(d,1.096*side,.268),.126,'brass',12)
        o.block(-.041,1.059*side,1.204,2.86,.178,.66,'cs_glaze' if i%2 else 'cs_cinnabar')
        o.block(-.031,1.059*side,1.564,2.95,.204,.094,'cs_amber')
        for j in range(3):
            o.rod((-.96+j*.96,1.174*side,1.14),(-.96+j*.96,1.232*side,1.14),.161,'cs_amber',8)
        for k in (-1,1):
            u=k*.704;v=side*.512
            o.block(u,v,1.151,.91,.821,.213,'cs_flax')
            o.block(u-.46,v,1.532,.211,.846,.864,'cs_indigo')
            o.block(u-.46,v,1.999,.231,.7,.166,'cs_flax')
            o.line([(u+.37,v-.354,1.161),(u+.38,v-.349,1.591),(u+.38,v+.349,1.591),(u+.37,v+.354,1.161)],.061,'cs_amber',6)
    if i==0:
        o.rod((1.56,0,1.13),(1.88,0,1.16),.649,'cs_amber',16,.41)
        o.orb(1.89,0,1.16,.185,.353,.348,'cs_dawn',12,6)
        for s in (-1,1):
            for k in range(3):
                o.rod((1.54,.24*s,1.31),(1.13,(.76+.11*k)*s,1.92+.18*k),.152,'cs_amber' if k%2 else 'cs_flax',7,.024)
    o.finish()
def pine():
    x,y=678,-123
    c=_make('pine-run','松岚木谷 · 双层木架列车','ride',x,y,'木格构门架、双层跨越梁、五节木纹列车、雕花站棚和独立上下客站台。')
    _pine_track(c,x,y)
    for i in range(5):_pine_car(c,x-27.16-i*3.91,y-24,i)
    u=x-34.6;v=y-24
    o=Work(c,'Pine station • side platforms and steps',u,v)
    for s in (-1,1):
        o.block(0,s*4.31,.969,22.74,5.28,1.938,'sandstone')
        o.block(0,s*4.31,2.027,22.81,5.28,.178,'lightwood')
        for j in range(5):
            t=(j-2)*5.34
            o.pier(t,s*6.11,2.11,7.16,.213,'cs_lacquer')
            o.rod((t,s*6.11,5.42),(t+1.31*(-1 if j>2 else 1),s*6.11,7.08),.127,'wood')
        for k in range(11):
            q=11.74-k*.459;h=.258+.174*k
            o.block(0,s*q,h*.5,6.18,.511,h,'limestone')
        for a in (-1,1):
            o.rod((a*3.17,s*11.87,1.29),(a*3.17,s*6.96,3.08),.098,'cs_amber')
            for k in range(4):
                o.rod((a*3.17,s*(11.77-k*1.55),.257+.58*k),(a*3.17,s*(11.77-k*1.55),1.29+.58*k),.092,'cs_lacquer')
    o.finish()
    o=Work(c,'Pine • station ridge and platform lanterns',u,v)
    _cornice(o,25.59,16.36,7.12,4.58,'cs_glaze',.67,1.11)
    for k in range(5):_lantern(o,(k-2)*5.31,-6.93,5.91,1.2,'cs_dawn',7.66)
    o.finish();_sign(c,'PINE RUN',u,v-8.09,7.16,10.51,1.54)
    _queue(c,u,-165.86,8.36,11.27)
    path_strip('Queue arrival',[(u,-180),(u,-158.87)],10.61,.143,'pave',c)
    _pine_trail(c,[(u,v+11.72),(u,-122.8),(x-14,-112.7),(x-14,-77)])
    rng=Random(714)
    _spring(c,x+35.22,y-.37)
    for side in (-1,):
        for n in range(21):
            xx=x+side*(24+21*rng.random());yy=y-9.1+18*rng.random()
            # Exclude the full tapered tree envelope from the station exit.
            if side<0:
                def offset(a,q):
                    a,q=Vector(a),Vector(q);p=Vector((xx,yy));d=q-a
                    return (p-a-d*max(0,min(1,(p-a).dot(d)/d.length_squared))).length
                ks=[(u,v+11.72),(u,-122.8),(x-14,-112.7),(x-14,-77)]
                if min(offset(a,b) for a,b in zip(ks,ks[1:]))<5.43:continue
            h=4.9+rng.random()*4.7
            if min(math.hypot(xx-636.44,yy+108.66),math.hypot(xx-656.17,yy+130.91))<6.49:continue
            cyl('Pine glade trunk',(xx,yy,.242*h),.231,.484*h,'wood',c,8)
            for j in range(3):cone('Pine glade bough',(xx,yy,(.41+j*.19)*h),(.25-.055*j)*h,.07,h*.45,('cs_moss','leaf','grass_dark')[j],c,9)
    o=Work(c,'Pine mountain • rolling fence',x,y)
    for v in (-34,33):
        for i in range(-16,17):
            u=i*3.83
            if (v<0 and -41.6<u<-28.7) or (v>0 and -19.5<u<-9.5): continue
            o.rod((u,v,.0),(u,v,1.314),.107,'wood',6)
            if i<16 and not ((v<0 and -44<u<-28.7) or (v>0 and -23.1<u<-9.5)):
                for z in (.42,1.07):o.rod((u,v,z),(u+3.83,v,z),.096,'lightwood',6)
    o.finish()

SKY_A=30.75;SKY_R=20.73;SKY_LENGTH=4*SKY_A+TAU*SKY_R
def sky_point(k):
    """Tangent-continuous oval. Units are metres, +X is the car's forward axis."""
    a,r=SKY_A,SKY_R;s=k%SKY_LENGTH
    if s<2*a:return (-a+s,r,0.)
    s-=2*a
    if s<pi*r:return (a+r*sin(s/r),r*cos(s/r),-s/r)
    s-=pi*r
    if s<2*a:return (a-s,-r,-pi)
    t=(s-2*a)/r
    return (-a-r*sin(t),-r*cos(t),-pi-t)
def sky_cabin(c,x,y,t,k):
    o=Work(c,'Cloud scroll • cabin '+str(k+1),x,y,7.81,t)
    co=('cs_glaze','cs_cinnabar','cs_blue','cs_tea')[k%4]
    # Suspended bamboo baskets with curved prows, brass canopy and split bench.
    o.block(0,0,.139,1.78,.69,.393,'cs_lacquer')
    for s in (-1,1):
        o.rod((.61*s,0,.02),(1.75*s,0,-2.58),.116,'ink',8)
        o.rod((s*.61,.37,.324),(s*.61,-.37,.324),.21,'brass',10)
    o.hip(0,0,-3.19,4.39,2.62,2.48,1.17,.76,co)
    o.block(0,0,-2.43,3.73,1.82,.122,'cs_amber')
    o.block(0,0,-6.51,5.01,2.51,.292,'wood')
    for s in (-1,1):
        o.block(s*2.26,0,-5.84,.21,2.62,1.341,co)
        o.block(s*1.81,0,-5.77,.69,2.24,.426,'cs_flax')
        for j in (-1,1):
            o.rod((s*2.26,j*1.14,-6.59),(s*2.26,j*1.14,-3.1),.097,'cs_amber',7)
        o.block(0,s*1.25,-6.18,5.09,.17,.57,co)
        o.rod((-2.34,s*1.25,-5.32),(2.34,s*1.25,-5.32),.08,'cs_amber',7)
        for k in (-1,0,1):
            o.rod((k*1.21,s*1.25,-6.1),(k*1.21,s*1.25,-5.32),.068,'cs_lacquer')
        _lantern(o,s*2.61,0,-3.94,.91,'cs_pearl',-3.17)
        o.line([(s*1.06,0,-6.62),(s*2.6,0,-6.55),(s*3.22,0,-6.11),(s*3.48,0,-5.31)],.159,'cs_amber')
    o.finish()
def _folded_peak(o,x,y,z,r,h,k):
    pr=[]
    for j,t in enumerate(seq(9)):
        q=r*(.82+.21*sin(j*3.43+k))
        pr.append((x+q*cos(t),y+q*sin(t),z))
    crown=(x+.23*r*cos(k),y+.28*r*sin(k),z+h)
    line=[(x+.62*(u-x),y+.63*(v-y),z+h*(.38+.065*sin(j*2.1))) for j,(u,v,w) in enumerate(pr)]
    for i in range(9):
        j=(i+1)%9
        o.form([pr[i],pr[j],line[j],line[i],crown],[(0,1,2,3)],('cs_glaze','cs_sky','cs_celadon')[(i+k)%3])
        o.form([line[i],line[j],crown],[(0,1,2)],('cs_flax','cs_china','ivory')[(i+k)%3])
        if i%3==0:o.line([pr[i],line[i],crown],.066,'cs_amber',6)
def scroll():
    x,y=606,-291
    c=_make('sky-scroll','纸山云舫 · 悬空绘卷','ride',x,y,'八只吊舱从屋檐下掠过一卷微缩山水；双层环轨、单边悬臂、纸山和小桥水村。')
    c['track_length_m']=round(SKY_LENGTH,2);c['cabins']=8
    o=Work(c,'Cloud scroll • overhead guide beam',x,y)
    def p(t,off,z):
        u,v,a=sky_point(t);return (u-off*sin(a),v+off*cos(a),z)
    for i in range(168):
        a=SKY_LENGTH*i/168;b=SKY_LENGTH*(i+1)/168
        _bar(o,p(a,0,8.42),p(b,0,8.42),.664,'cs_glaze',.517)
        for g in (-.309,.309):o.rod(p(a,g,8.09),p(b,g,8.09),.105,'cs_amber',7)
    for i in range(24):
        t=SKY_LENGTH*(i+.5)/24
        u,v,a=sky_point(t)
        o.rod(p(t,-4.38,.01),p(t,-4.38,8.53),.327,'cs_lacquer',10,.28)
        o.rod(p(t,-4.38,.01),p(t,-4.38,1.11),.651,'sandstone',10,.49)
        _bar(o,p(t,-4.82,8.81),p(t,.566,8.81),.421,'cs_glaze',.463)
        _bar(o,p(t,-4.3,6.16),p(t,-2.21,8.79),.27,'cs_amber')
        o.orb(*p(t,-4.38,9.21),.326,.326,.413,'cs_dawn',9,5)
    o.finish()
    for i in range(8):
        u,v,a=sky_point(SKY_A+i*SKY_LENGTH/8)
        sky_cabin(c,x+u,y+v,a,i)
    o=Work(c,'Cloud scroll • mooring veranda',x,y+SKY_R)
    o.block(0,4.03,.603,23.6,4.79,1.2,'sandstone')
    o.block(0,4.03,1.263,23.74,4.82,.143,'lightwood')
    for j in range(6):
        h=1.24-.194*j
        o.block(0,6.68+j*.432,h*.5,8.43,.484,h,'limestone')
    for u in (-10.7,-5.4,5.4,10.7):
        o.pier(u,5.87,1.3,10.18,.236,'cs_cinnabar')
        o.pier(u,-5.88,.0,10.18,.25,'cs_lacquer')
        _lantern(o,u,6.36,7.88,1.32,'cs_orange',10.66)
    _cornice(o,25.83,15.24,10.14,4.16,'cs_glaze',.63,1.19)
    o.finish()
    path_strip('Mooring arrival',[(x,-250),(x,-261.51)],10.96,.163,'limestone',c)
    _queue(c,x+18.34,-262.14,8.71,8.81)
    path_strip('Mooring queue',[(x,-259.37),(x+6.1,-255.94),(x+15.44,-255.94),(x+15.44,-258.25)],3.45,.158,'pave',c)
    path_strip('Mooring queue entrance',[(x+21.24,-249.26),(x+21.24,-258.16)],3.84,.161,'limestone',c)
    o=Work(c,'Scroll landscape • river and paper peaks',x,y)
    # River sweeps below the elevated line; continuous banks along the miniature.
    for i in range(47):
        def vertex(k,q):
            t=k/47;return (-46+92*t,5.13*sin(9.73*t)+q*(2.16+.97*sin(t*16)**2),.13)
        o.form([vertex(i,-1),vertex(i+1,-1),vertex(i+1,1),vertex(i,1)],[(0,1,2,3)],'water')
        for side in (-1,1):o.rod(vertex(i,side),vertex(i+1,side),.117,'sandstone')
    for i,(u,v,r,h) in enumerate(((-36,5,8.46,13.44),(-28,9,7.31,9.12),(-16,9,6.81,17.13),(-9,7,5.19,9.33),(-6,-10,6.16,12.34),(7,8,7.51,10.38),(16,9,6.38,15.26),(35,-8,7.4,10.46),(37,9,7.08,14.69))):
        _folded_peak(o,u,v,.02,r,h,i)
    for i in range(9):
        u=(-31+i*2.91 if i<5 else 11.84+(i-5)*4.23);v=-7.96-2.27*sin(i)
        o.block(u,v,1.33,2.43,2.88,2.64,'cs_flax' if i%2 else 'cs_silk')
        for j in (-1,1):o.block(u+.588*j,v-1.48,1.56,.51,.103,.86,'cs_lacquer')
        o.hip(u,v,2.61,2.14,2.59,1.51,.286,1.18,'cs_glaze' if i%3 else 'cs_cinnabar')
        o.block(u,v,3.77,2.24,.45,.156,'cs_amber')
    for q in (-16.28,5.41,26.83):
        v=5.13*sin((q+46)/92*9.73)
        for j in range(9):
            t=(j-4)/4
            o.block(q,v+4*t,.89-.54*t*t,2.74,1.09,.27,'lightwood')
            for g in (-1,1):
                o.rod((q+1.28*g,v+4*t,.9-.54*t*t),(q+1.28*g,v+4*t,1.56-.54*t*t),.059,'cs_cinnabar')
    o.finish()
    for i in range(14):
        u=x-50+i*7.63
        tree('Mulberry crown',u,y-26.62,0,5.2+1.88*sin(i),c,(3,0,1)[i%3])

def fan_stage():
    x,y=716,-279
    c=_make('silk-amphitheatre','百鸟归巢 · 云扇剧场','experience',x,y,'金扇敞台、双侧编磬和鼓架，面向舞台的弧形座区由中央阶梯与侧通道贯通。')
    cyl('Audience roundel',(x,y,.088),25.73,.177,'limestone',c,56)
    o=Work(c,'Silk fan • raised thrust stage',x,y)
    o.rod((0,0,.17),(0,0,1.65),12.33,'cs_lacquer',42)
    o.rod((0,0,1.66),(0,0,1.81),12.52,'lightwood',42)
    o.band(0,0,1.24,12.44,.28,.192,'cs_amber',42)
    for j,t in enumerate(seq(28)):
        u,v=12.31*cos(t),12.31*sin(t)
        o.orb(u,v,.814,.183,.183,.216,'cs_dawn',7,4)
    o.block(0,7.52,.995,33.38,13.08,1.65,'wood')
    o.block(0,7.52,1.89,33.62,13.26,.17,'cs_tea')
    for s in (-1,1):
        for j in range(8):
            h=.25+.233*j
            o.block(s*14.36,-3.28+j*.538,(h+.178)*.5,3.48,.58,h-.17,'lightwood')
        for j in range(6):
            u=s*(13.88+.88*j);v=11.81+.21*j;h=8.41+1.64*j
            o.rod((u,v,.02),(u,v,h),.353,'cs_amber' if j%2 else 'cs_glaze',10)
            o.rod((u,v,h-.78),(u,v,h+.05),.41,'cs_amber',12,.53)
            o.orb(u,v,h+.211,.437,.437,.549,'cs_pearl',9,4)
            o.rod((u,v,h*.58),(u,v+3.33,.01),.211,'cs_lacquer',7)
    o.finish()
    # The pleats of the paper fan are spatially folded, not a painted panel.
    o=Work(c,'Silk fan • folded feathers',x,y+9.8,1.92)
    def p(i,r):
        a=.164+(.5*i)*(pi-.328)/19
        return (r*cos(a),(.09 if i%2 else -.031)*r+.024*r*sin(a),r*sin(a))
    for i in range(38):
        r=20.32+.79*sin((i+.5)*pi/38)
        q=20.32+.79*sin((i+1.5)*pi/38)
        for j,(a,b) in enumerate(((1.9,7.13),(7.13,17.27),(17.27,18),(18,r))):
            o.form([p(i,a),p(i,b),p(i+1,q if j==3 else b),p(i+1,a)],[(0,1,2,3)],
                   (('cs_rouge','cs_cinnabar'),('cs_lotus','cs_flax'),('cs_amber','cs_saffron'),('cs_glaze','cs_celadon'))[j][i%2])
        o.rod(p(i,1.01),p(i,r+.68),.123 if i%2 else .179,'cs_amber',7)
        if i%2==0:
            u,v,z=p(i,r+.76)
            o.orb(u,v,z,.268,.268,.316,'cs_dawn',8,5)
            u,v,z=p(i,15.56);_orn(o,u,v-.146,z,.71,'cs_rouge',6,pi*.5)
    o.rod(p(38,1.01),p(38,20.71),.14,'cs_amber')
    o.rod((0,.24,1.87),(0,-.851,1.87),2.56,'cs_glaze',32)
    o.rod((0,-.86,1.87),(0,-.94,1.87),2.27,'cs_amber',32)
    _orn(o,0,-1.04,1.87,1.88,'cs_rouge',8,0)
    _orn(o,0,-1.15,1.87,1.21,'cs_pearl',8,pi/8)
    o.finish()
    # A matched pair of graduated stone bell racks and hourglass drums.
    for s in (-1,1):
        o=Work(c,'Stage • bronze court ensemble',x+s*9.82,y+3.21,1.98)
        for j in (-1,1):
            o.rod((j*3.05,0,0),(j*3.05,0,5.83),.175,'cs_lacquer',8)
            o.rod((j*3.05,-.965,.11),(j*3.05,.965,.11),.159,'cs_amber',8)
        for k in (0,1):
            h=2.91+2.51*k
            o.rod((-3.49,0,h),(3.49,0,h),.146,'cs_lacquer',8)
            for j in range(6):
                u=(j-2.5)*.948
                o.rod((u,0,h),(u,0,h-.486),.051,'cs_amber',6)
                o.rod((u,0,h-.437),(u,0,h-1.8+.144*j),.271,'cs_amber',9,.372)
                o.orb(u,0,h-1.84+.144*j,.136,.136,.147,'cs_glaze',7,4)
        o.finish()
        o=Work(c,'Stage • two drums',x+s*6.94,y-3.9,1.81)
        for j in range(2):
            u=j*2.06*s;h=1.93-.36*j
            for k,t in enumerate(seq(3)):
                o.rod((u+.86*cos(t),.86*sin(t),.0),(u+.33*cos(t),.33*sin(t),h*.81),.094,'cs_lacquer')
            o.rod((u,0,h*.429),(u,0,h),.57,'cs_cinnabar',16,.93)
            o.rod((u,0,h),(u,0,h+.105),.94,'cs_flax',16)
            o.band(u,0,h-.069,.946,.072,.132,'cs_amber',16)
        o.finish()
    o=Work(c,'Fan house • split circular audience',x,y,.14)
    count=0
    for i in range(8):
        r=14.13+2.392*i;h=.24+i*.37
        for s in (-1,1):
            a=-pi/2+(.104 if s>0 else -1.031);span=.927
            o.band(0,0,.0,r+1.169,2.4,h,'limestone' if i%2 else 'sandstone',28,a,span)
            n=int(r*span/1.36)
            for j in range(n):
                v=a+span*(j+.5)/n
                o.block(r*cos(v),r*sin(v),h+.291,1.048,.82,.59,'cs_tea',v+pi/2)
                o.block((r+.364)*cos(v),(r+.364)*sin(v),h+.881,1.068,.173,.775,('cs_rouge','cs_cinnabar','cs_glaze')[i%3],v+pi/2)
                count+=1
        for s in (-1,1):
            o.band(0,0,.0,r+.594+s*.598,1.205,h-.09+s*.09,'stone',6,-pi/2-.105,.21)
    o.finish();c['seats']=count
    o=Work(c,'Fan house • outer access stair',x,y)
    for i in range(14):
        v=-32.24-.44*i;h=2.93-i*.209
        o.block(0,v,h*.5,6.56,.474,h,'limestone')
        for s in (-1,1):
            o.rod((s*3.12,v,h),(s*3.12,v,h+1.17),.062,'cs_lacquer',6)
    for s in (-1,1):o.rod((s*3.12,-32.24,4.09),(s*3.12,-37.96,1.38),.087,'cs_amber')
    o.finish()
    path_strip('Feather walk',[(x,-329),(x,-316.86)],8.42,.156,'limestone',c)
    for s in (-1,1):
        path_strip('Stage wing path',[(x+s*21,-250),(x+s*21,-265),(x+s*28.7,-273.41),(x+s*33.34,-282.41),(x+s*34.12,-293.47),(x+s*31.64,-303.4),(x+s*25.32,-311.71),(x+s*13.43,-319.33),(x,-321.47)],5.1,.143+.003*s,'limestone',c)
        for k in range(3):tree('Autumn stage trees',x+s*(9.8,15.4,26.0)[k],-260.95,0,6.21+1.14*k,c,3 if k%2 else 1)

def chimes():
    x,y=787,-291
    c=_make('echo-court','风磬水庭 · 声景花园','experience',x,y,'水中日晷和二十一支铜管风磬、步行环廊、可近观的击槌台和四座聆听亭。')
    cyl('Listening court',(x,y,.085),23.82,.17,'limestone',c,56)
    cyl('Sound well',(x,y,.219),19.82,.189,'sandstone',c,56)
    cyl('Resonance pool',(x,y,.335),19.36,.079,'water',c,56)
    o=Work(c,'Echo court • circular walk',x,y)
    for r in (13.22,17.85):
        o.band(0,0,.318,r,.32,.319,'cs_amber',56)
        for i,a in enumerate(seq(40)):
            if abs(sin(a))<.17 or abs(cos(a))<.17:continue
            u,v=(r-.12)*cos(a),(r-.12)*sin(a)
            o.rod((u,v,.423),(u,v,1.734),.097,'cs_lacquer',7)
            if i%2==0:o.orb(u,v,1.819,.157,.157,.177,'cs_dawn',8,4)
        for t in seq(4):o.band(0,0,1.562,r,.151,.14,'cs_amber',12,t+.265,pi/2-.53)
    o.band(0,0,.411,17.91,4.92,.216,'lightwood',56)
    for s in (-1,1):
        for t in (-1,1):
            o.block(15.81*s,15.81*t,.227,7.33,7.33,.447,'sandstone')
            for j in (-1,1):o.block(15.81*s,15.81*t+2.36*j,.789,4.41,.793,.689,'wood')
            for j in (-1,1):
                for k in (-1,1):o.pier(15.81*s+3*j,15.81*t+3*k,.43,5.62,.211,'cs_lacquer')
            o.hip(15.81*s,15.81*t,5.61,6.29,6.29,.5,.5,3.41,'cs_glaze')
            o.orb(15.81*s,15.81*t,9.25,.391,.391,.45,'cs_amber',8,5)
    for t in seq(4):
        # Four gently graded bridges meet the walk at the same elevation.
        o.block(16.03*cos(t),16.03*sin(t),.354,3.81,4.22,.571,'lightwood',t)
        for v in (-2.11,2.11):
            o.rod(point(0,0,t,17.87,v,.668),point(0,0,t,23.39,v,.217),.049,'cs_amber',6)
        for j in range(14):
            r=17.83+5.56*j/14;s1=r+5.559/14
            def q(r1,v):return point(0,0,t,r1,v,.643-.469*(r1-17.83)/5.56)
            o.form([q(r,-2.11),q(s1,-2.11),q(s1,2.11),q(r,2.11)],[(0,1,2,3)],'lightwood' if j%2 else 'cs_honey')
            for v in (-2.11,2.11):
                o.form([q(r,v),q(s1,v),point(0,0,t,s1,v,.08),point(0,0,t,r,v,.08)],[(0,1,2,3)],'wood')
    o.rod((0,0,.28),(0,0,.882),7.21,'sandstone',40)
    o.rod((0,0,.862),(0,0,1.24),5.52,'cs_glaze',36)
    o.rod((0,0,1.21),(0,0,1.53),4.76,'cs_amber',36)
    o.finish()
    # Wind harp ribs rise from the island, all with an actual floor contact.
    o=Work(c,'Echo court • harp and sundial',x,y)
    for i,t in enumerate(seq(21)):
        h=9.05+4.31*(1+sin(t*2.0+.73))+2.7*sin(t+.42)
        u,v=6.41*cos(t),6.41*sin(t)
        a,b=9.11*cos(t),9.11*sin(t)
        o.line([(u,v,.82),(u,v,h*.55),(u*.94,v*.94,h-.86),(a,b,h)],.133,'cs_lacquer',8)
        o.rod((a,b,h),(a,b,h-1.14),.056,'cs_amber',7)
        o.rod((a,b,h-1.01),(a,b,2.74+.53*(i%5)),.316,'cs_amber',14,.453)
        o.band(a,b,2.65+.53*(i%5),.514,.124,.232,'cs_glaze',14)
        o.orb(a,b,2.47+.53*(i%5),.233,.233,.289,'cs_dawn',9,4)
        if i%3==0:_lantern(o,u*.939,v*.939,h*.43,1.11,'cs_moon',h*.57)
    _hoop(o,0,0,9.41,7.91,.246,'cs_amber',48,'Y')
    _hoop(o,0,0,9.41,7.29,.148,'cs_glaze',40,'X')
    o.rod((0,0,1.45),(0,0,16.83),.239,'brass',10)
    o.orb(0,0,9.41,2.61,2.61,2.61,'cs_dawn',20,10)
    o.finish()
    o=Work(c,'Listening • four mallet keyboards',x,y,.648)
    for t in seq(4):
        a=t+pi/4
        for i in (-1,1):
            o.rod(point(0,0,a,13.88,1.68*i,0),point(0,0,a,13.88,1.68*i,1.05),.104,'cs_lacquer',7)
        o.block(*point(0,0,a,13.88,0,1.02),1.17,4.14,.28,'wood',a)
        for i in range(8):
            p=point(0,0,a,13.88,(i-3.5)*.47,1.244)
            o.block(*p,1.16-.06*i,.319,.138,'cs_amber' if i%3 else 'cs_glaze',a)
        for i in (-1,1):
            o.rod(point(0,0,a,14.34,i*1.81,1.17),point(0,0,a,13.76,i*1.42,1.55),.055,'cs_lacquer')
            o.orb(*point(0,0,a,13.76,i*1.42,1.55),.128,.138,.147,'cs_saffron',8,4)
    o.finish()
    for s in (-1,1):
        path_strip('Acoustic promenade',[(x,y+23.19*s),(x,y+38*s)],7.42,.159,'limestone',c)
        path_strip('Lateral listening path',[(x+23.19*s,y),(x+32*s,y)],6.66,.169,'limestone',c)

def promenade():
    c=_make('southern-lanes','云镜万象 · 绢灯路网','scenery',675,-180,'云镜南岸主街、东西桥接路、林荫连廊，以及工坊与舞台之间的引导灯列。')
    rng=Random(7351)
    # Continuously cambered plan splines replace a rectangular street grid.
    # End tangents are constrained to align with the neighbouring district.
    def winding(name,keys,width,z,m,accent,apron=.32):
        p=list(map(Vector,keys))
        track=[]
        for i in range(len(p)-1):
            a=p[i];b=p[i+1];r=(a-p[i-1] if i else b-a);s=(p[i+2]-b if i+2<len(p) else b-a)
            length=(b-a).length
            f=((b-a).normalized()+r.normalized()).normalized()*length
            g=((b-a).normalized()+s.normalized()).normalized()*length
            steps=max(5,math.ceil(length/1.85))
            for k in range(steps):
                t=k/steps
                track.append((1-t)*(1-t)*((1+2*t)*a+t*f)+t*t*((3-2*t)*b+(t-1)*g))
        track.append(p[-1])
        o=Work(c,name,675,-180)
        last=None;distance=0
        for i,a in enumerate(track):
            d=(track[i+1]-track[i-1] if 0<i<len(track)-1 else p[1]-p[0] if not i else p[-1]-p[-2]).normalized()
            n=Vector((-d.y,d.x));w=width*.5
            if i:distance+=(a-track[i-1]).length
            # Widen the path into a sequence of bays and taper it for bridges.
            w+=min(1,distance/17,(track[-1]-a).length/17)*(.43*sin(distance*.112)+.33*sin(distance*.067)+.24)
            row=[]
            for q,h in ((-w,.009),(-w+apron,.009),(-w+apron+.084,.003),
                        (-w+2*apron,.001),(w-2*apron,.001),(w-apron-.084,.003),
                        (w-apron,.009),(w,.009)):
                b=a+n*q
                row.append((b.x-675,b.y+180,z+h))
            if last:
                for j,co in enumerate((accent,'cs_tea','cs_silk',m,'cs_silk','cs_tea',accent)):
                    o.form([last[j],row[j],row[j+1],last[j+1]],[(0,1,2,3)],co)
            last=row
        o.finish()
    def weave(name,points,w,z=.118,m='pave',trim='cs_china'):
        winding('Winding gallery • '+name,points,w,z,m,trim)
    weave('Bridged silk gate',[(530,-100),(539,-100),(555,-97.7),(575,-101.51),(591,-102.6),(604,-99.3)],10.5)
    weave('Inner silk gate',[(752,-100),(765,-98.48),(791,-101.92),(814,-100),(825,-100)],10.5)
    weave('Paper market',[(530,-180),(539,-180),(550,-177.5),(571,-179),(610,-183.15),(647,-181.4),
        (668,-177.2),(691,-181.5),(711,-183),(731,-181.14),(756,-176.4),(786,-179.8),(805,-181.8),(817,-180),(825,-180)],11.84,.121,'sandstone','cs_china')
    weave('Willow walk',[(530,-250),(538,-250),(560,-248.01),(585,-251.92),(607,-251.2),(633,-248.84),(658,-249.1),
        (683,-253.48),(710,-250.68),(745,-247.53),(765,-251.31),(791,-250),(805,-247.85),(817,-250),(825,-250)],10.57,.123)
    weave('Heron bay',[(538.1,-72),(570,-69),(600,-69),(626,-74.28),(648,-79.4),(665,-82.65),
        (675,-84),(692,-80.16),(718,-74.43),(755,-69.43),(782,-73.48),(803,-70.64),(816,-72)],10.64,.114,'limestone','cs_honey')
    weave('Sound walk',[(539,-329),(570,-325.91),(594,-327.52),(611,-325.97),(639,-330.36),(675,-329),(692,-331.56),
        (708,-326.29),(735,-330.84),(755,-329.51),(774,-325.52),(790,-326.2),(816,-330)],10.63,.114,'limestone','cs_honey')
    weave('West shoreline',[(539,-332),(541.52,-309),(538.5,-279),(540.28,-241),(537.41,-213),
        (540.66,-183),(537.64,-147),(540.37,-109),(538.89,-69)],8.96,.102)
    weave('East shoreline',[(816,-332),(814.71,-302),(817.4,-264),(813.75,-239),(816.61,-202),
        (815.19,-172),(817.78,-136),(813.8,-108),(816.24,-70)],8.91,.103)
    weave('Western ridge',[(600,-253),(598.38,-217),(604.46,-188),(600.2,-162),(604.4,-130),(601.44,-95.8),(600,-68),(600,-55)],9.88,.109)
    weave('The apricot bend',[(755,-340),(755,-329),(752.2,-304),(755.47,-277.8),(756.81,-260.42),(753.75,-229),
        (756.24,-201),(754.5,-181),(750.94,-161),(754.54,-128),(751.28,-94),(755,-68),(755,-55)],9.74,.106)
    weave('The high bows',[(675,-340),(675,-330),(678.34,-311.42),(672.3,-279),(675,-250),(671.42,-230),
        (674.86,-204),(669.36,-181),(662.44,-174.88),(654.63,-172.3),(647.81,-172.11)],10.11,.105,'pave','cs_flax')
    weave('North arch',[(675,-85.42),(675,-72),(675,-55)],11.42,.107)
    weave('Dock',[(600,-340),(600,-333),(599.91,-324.25)],9.84,.112)
    # Spacious northern terrace with two open timber alleys.
    for u in (570,787):
        o=Work(c,'Paper gates • pilaster walk',u,-86)
        o.block(0,0,.078,44.17,12.24,.159,'limestone')
        for s in (-1,1):
            for j in range(8):
                v=(j-3.5)*5.63
                o.pier(v,4.44*s,.156,5.61,.228,'cs_lacquer')
                _lantern(o,v+1.31,4.41*s,4.34,1.19,'cs_dawn' if j%2 else 'cs_orange',5.73)
            o.block(0,4.44*s,5.79,43.81,.35,.34,'cs_cinnabar')
            o.block(0,4.44*s,6.07,44.03,.45,.21,'cs_amber')
        for i in range(17):o.block((i-8)*2.64,0,6.26,.23,10.38,.241,'cs_lacquer')
        o.finish()
        path_strip('Paper gates approach',[(u,-100),(u,-72)],8.54,.139,'limestone',c)
    # Lanterns and seats are gathered into overlooks, not two regimented rows.
    for i,(u,v,a) in enumerate([(548.6,-169.6,.27),(585.3,-171.89,-.13),(611.7,-175.1,-.28),(632.61,-174.,-.11),(656.5,-170.71,.31),
        (678.91,-172.8,-.18),(699.21,-174.6,-.097),(721.73,-174.67,.16),(743.11,-171.62,.22),(770.32,-170.8,-.109),
        (801.4,-173.62,-.096),(585.91,-186.93,3.21),(623.08,-190.7,3.08),(651.81,-187.77,2.91),(699.81,-188.86,3.25),
        (740.71,-185.83,2.78),(772.38,-186.27,3.29),(799.41,-188.83,3.05),(553.4,-240.6,-.24),(583.71,-243.8,-.17),
        (619.18,-242.71,.16),(650.86,-241.01,.21),(693.07,-243.67,-.17),(736.57,-241.37,.11),(772.62,-243.59,-.19),(800.11,-241.4,.13),
        (559.36,-255.59,3.07),(585.29,-259.32,3.33),(630.71,-257.3,3.11),(658.79,-257.93,2.9),(765.18,-259.1,3.23),(805.4,-255.71,3.31)]):
        lamp('Southern pearl',u,v,.0,c,4.17+rng.random()*.76)
        if i%3!=1:bench('Southern respite',u+1.88*cos(a),v+1.88*sin(a),.0,c,a)
    for u,v,n,r in ((604.37,-182.61,7,4.91),(752.41,-176.44,9,4.52),(673.91,-252.59,5,4.27)):
        o=Work(c,'Street inlay • compass',u,v)
        o.rod((0,0,.122),(0,0,.159),r,'limestone',37)
        o.band(0,0,.158,r-.109,.248,.013,'cs_glaze',38)
        _orn(o,0,0,.177,r*.82,'cs_glaze',n,.14,True)
        _orn(o,0,0,.223,r*.48,'cs_flax',n,.33,True)
        o.finish()
    _landscape(c);_flanking_gardens(c)

def build():
    palette()
    lantern();pine();shadow()
    atelier();music();hedge();restaurant()
    scroll();fan_stage();chimes();promenade();fine_market();heron_gate();_setouts()

# --------------------------------------------------------------------------
# Small things matter: boutique interiors and correctly dimensioned, separately
# anchored exhibits. Each carries a contact-plane pivot for direct GLB reuse.
# --------------------------------------------------------------------------
def _micro(host,key,title,typ,description,loc,category='craft',mount='counter',framing=.6):
    x,y,z=loc
    c=asset(ZONE,ROOT+'prop-'+key,title,'prop',(x,y,z),description)
    c['host_asset_id']=host['asset_id'];c['prop_type']=typ;c['prop_category']=category
    c['mount']=mount;c['placement']='Attachment plane is local Z=0; front is -Y. Independently removable.'
    c['camera_xyz']=[x+framing*.69,y-framing*1.52,z+framing*.87]
    c['look_at']=[x,y,z+framing*.279];c['lens_mm']=42.
    return Work(c,title,x,y,z)
def _small_star(o,x,y,z,r,n=5,co='cs_amber',t=pi/2):
    o.extrude([(x+(r if i%2==0 else r*.412)*cos(a+t),z+(r if i%2==0 else r*.412)*sin(a+t)) for i,a in enumerate(seq(2*n))],y-.0025,y+.0025,co)
def _dish(o,x,y,z,r,col='cs_china'):
    o.rod((x,y,z),(x,y,z+.031),.75*r,col,18,r)
    o.band(x,y,z+.027,r,.013,.009,'cs_amber',18)
def _toy_horse(o):
    # 34 cm rocking toy; rails are two laminated arcs rather than a box base.
    for s in (-1,1):
        o.line([(.171*sin(t),s*.054,.011+.044*(1-cos(t))) for t in (-pi/2+i*pi/16 for i in range(17))],.011,'wood')
        for j in (-1,1):
            o.rod((j*.081,s*.053,.021),(j*.063,s*.032,.144),.015,'cs_honey',8)
        o.rod((s*.136,.057,.031),(s*.136,-.058,.031),.009,'cs_amber',7)
    o.orb(0,0,.156,.112,.055,.056,'cs_silk',16,8)
    o.rod((.062,0,.161),(.094,0,.246),.041,'cs_silk',10,.026)
    o.orb(.115,0,.249,.048,.028,.032,'cs_silk',12,7)
    o.orb(.146,0,.235,.025,.024,.023,'wood',9,5)
    o.orb(-.025,0,.204,.054,.051,.013,'cs_cinnabar',14,6)
    o.rod((.063,-.077,.222),(.063,.077,.222),.008,'cs_glaze',8)
    for s in (-1,1):
        o.orb(.12,s*.026,.254,.006,.005,.006,'cs_indigo',8,4)
        o.rod((.092,s*.018,.261),(.089,s*.022,.296),.011,'cs_tea',8,.002)
    o.line([(-.087,0,.18),(-.144,0,.143),(-.147,0,.097),(-.159,0,.087)],.012,'cs_tea')
    # Tufted mane and an embroidered leather saddle; dimensions are in metres.
    o.orb(-.014,0,.193,.073,.061,.021,'cs_blue',14,7)
    for i in range(6):
        q=i/5;u=.031+.037*q;z=.196+.076*q
        o.orb(u,0,z,.017-.004*q,.029-.009*q,.018,'cs_tea' if i%2 else 'cs_honey',10,6)
    for side in (-1,1):
        o.orb(.123,side*.031,.256,.002,.001,.002,'cs_pearl',8,4)
        o.orb(.151,side*.0198,.2371,.0032,.0017,.0031,'cs_lacquer',8,4)
        o.rod((.084,side*.029,.243),(.122,side*.029,.226),.0032,'cs_glaze',7)
        o.rod((.122,side*.029,.226),(.151,side*.019,.233),.00262,'cs_amber',7)
        o.rod((.087,side*.03,.241),(.049,side*.046,.197),.0029,'cs_glaze',6)
        o.orb(.12,side*.029,.227,.0053,.0037,.0053,'cs_amber',8,5)
        # Narrow stirrup rings and a tooled saddle blanket.
        y=side*.0562
        poly=[(-.071,.193),(-.055,.161),(-.026,.143),(-.003,.151),(.009,.183),(-.03,.203)]
        o.extrude(poly,y-.0041,y+.0041,'cs_blue')
        o.line([(u,side*.06152,z) for u,z in poly],.00246,'cs_amber',6,True)
        o.rod((-.031,side*.063,.195),(-.028,side*.065,.148),.0036,'cs_honey',7)
        _hoop(o,-.028,side*.066,.132,.0167,.0028,'cs_amber',18)
        o.rod((-.045,side*.066,.119),(-.011,side*.066,.119),.0034,'cs_amber',8)
        o.orb(.04,side*.052,.168,.0127,.0031,.0127,'cs_glaze',12,5)
        _small_star(o,.04,side*.055,.168,.0074,5,'cs_amber')
        for u in (-.081,.081):
            o.orb(u,side*.067,.028,.007,.003,.007,'cs_amber',8,4)
        o.line([(-.097,side*.007,.183),(-.149,side*.015,.157),(-.151,side*.012,.117),(-.138,side*.021,.099)],.0066,'cs_honey')
    o.orb(-.149,0,.106,.013,.014,.018,'cs_tea',10,5)
    o.finish()
def _burr(o):
    # Notched timber puzzle with an open central clearance.
    o.block(0,0,.012,.334,.279,.024,'wood')
    o.block(0,0,.027,.305,.251,.006,'cs_glaze')
    for s in (-1,1):
        for i in (-1,1):
            o.block(s*.089,i*.029,.142,.074,.052,.051,'cs_honey' if i<0 else 'cs_flax')
            o.block(i*.029,s*.089,.142,.052,.074,.051,'cs_cinnabar')
            o.block(i*.027,.0,.142+s*.074,.047,.052,.094,'wood')
        o.block(.0,s*.029,.113,.124,.051,.023,'cs_honey')
        o.block(s*.028,.0,.168,.05,.125,.023,'cs_cinnabar')
    for u in (-.138,.138):o.rod((u,-.098,.029),(u,-.098,.033),.009,'cs_amber',10)
    o.finish()
def _pinwheel(o):
    o.rod((0,0,0),(0,0,.026),.084,'wood',16,.074)
    o.rod((0,0,.026),(0,0,.326),.009,'cs_amber',8)
    o.rod((0,.016,.326),(0,-.069,.326),.011,'cs_glaze',8)
    o.orb(0,-.072,.326,.017,.021,.017,'cs_saffron')
    for i,t in enumerate(seq(6)):
        u=cos(t);v=sin(t)
        def p(q,r,y):return (q*u-r*v,y,.326+q*v+r*u)
        vs=[p(.009,0,-.04),p(.131,-.011,-.031),p(.126,.067,-.029),p(.076,.039,-.078),p(.041,.021,-.052)]
        o.form(vs,[(0,1,3),(1,2,3),(0,3,4)],('cs_lotus','cs_saffron','cs_celadon')[i%3])
        o.rod(vs[0],vs[1],.0019,'cs_amber',5)
    o.finish()
def _articulated_toy(o):
    o.block(0,0,.016,.354,.199,.032,'darkwood')
    o.block(0,0,.039,.326,.178,.018,'cs_lacquer')
    o.rod((0,.038,.047),(0,.038,.393),.008,'cs_amber',7)
    o.extrude([(-.116,.161),(.114,.161),(.048,.277),(.079,.342),(-.079,.342),(-.048,.277)],-.023,.023,'cs_cinnabar')
    o.block(0,-.023,.276,.131,.008,.024,'cs_amber')
    o.orb(0,0,.386,.059,.038,.071,'cs_flax',12,6)
    for s in (-1,1):
        o.orb(.021*s,-.037,.388,.006,.004,.007,'cs_indigo',7,4)
        o.rod((.039*s,0,.155),(.054*s,0,.077),.012,'cs_glaze')
        o.orb(.064*s,0,.065,.026,.019,.016,'cs_lacquer')
        pts=[(.068*s,-.011,.332),(.132*s,-.024,.291),(.181*s,-.023,.36+.027*s)]
        o.line(pts,.017,'cs_glaze')
        for p in pts:o.orb(p[0],-.043,p[2],.009,.008,.009,'cs_amber',8,4)
        o.rod(pts[-1],(.124*s,-.049,.052),.004,'cs_tea')
        o.orb(s*.056,.0,.431,.031,.031,.036,'cs_indigo')
    o.rod((0,0,.433),(0,0,.476),.072,'cs_indigo',12,.041)
    _small_star(o,0,-.062,.454,.021)
    _small_star(o,0,-.028,.213,.041,6)
    o.finish()
def _robe(o,col='cs_glaze',fold='cs_cinnabar'):
    # Full-size embroidered opera robe (1.68 m): gathered lower pleats and
    # flared rectangular sleeves are closed around an actual display stand.
    o.rod((0,0,0),(0,0,.077),.342,'cs_lacquer',18,.31)
    o.rod((0,0,.077),(0,0,1.589),.043,'brass',10)
    o.orb(0,0,1.63,.112,.078,.115,'lightwood',14,6)
    levels=[(.42,.246,.161,.071),(.417,.239,.201,.071),(.249,.183,.79,.026),(.199,.15,.95,.016),(.215,.141,1.013,.011),(.286,.156,1.39,.008),(.258,.128,1.491,.006),(.097,.086,1.558,.003)]
    def pt(k,t):
        r,d,h,b=levels[k];f=cos(10*t)
        return ((r+b*f)*cos(t),(d+b*.72*f)*sin(t),h)
    for k in range(len(levels)-1):
        for j in range(40):
            a=j*TAU/40;b=(j+1)*TAU/40
            o.form([pt(k,a),pt(k,b),pt(k+1,b),pt(k+1,a)],[(0,1,2,3)],'cs_amber' if k in (0,3) else col,True)
    for s in (-1,1):
        # Bordered hanging sleeve, the two shoulder faces close toward the body.
        a=[(.181,1.459),(.732,1.17),(.738,.529),(.494,.617),(.355,.978),(.229,1.082)]
        poly=[(s*x,z) for x,z in a]
        o.extrude(poly[::-1] if s>0 else poly,-.114,.117,fold)
        o.line([(s*x,-.123,z) for x,z in a],.016,'cs_amber',7,True)
        o.line([(s*.193,-.125,1.436),(s*.658,-.122,1.131),(s*.663,-.122,.612)],.019,'cs_flax')
        for j in range(3):
            _small_star(o,s*(.49+.049*j),-.137,1.052-.138*j,.043,6,'cs_flax',pi/6)
        o.line([(.106*s,-.082,1.542),(.02*s,-.171,1.411),(-.192*s,-.111,1.102)],.013,'cs_amber')
        for j in range(4):
            x=.149*s+.036*cos(j*1.76);v=-.222+.017*sin(j*2)
            _small_star(o,x,v,.322+.119*j,.048,5,'cs_amber')
        o.rod((.052*s,-.182,.984),(.149*s,-.308,.324),.012,'cs_flax')
        o.orb(.15*s,-.311,.312,.026,.026,.04,'cs_amber',8,4)
    _small_star(o,0,-.179,1.218,.088,7,'cs_flax')
    o.finish()
def _mask(o):
    o.rod((0,0,0),(0,0,.026),.096,'cs_lacquer',12,.086)
    o.rod((0,.028,.026),(0,.028,.231),.007,'cs_amber',7)
    o.orb(0,-.013,.223,.105,.059,.124,'cs_china',20,10)
    for s in (-1,1):
        o.extrude([(s*.041,.302),(s*.112,.382),(s*.083,.267)][::s],-.021,.027,'cs_china')
        o.extrude([(s*.061,.302),(s*.098,.351),(s*.079,.282)][::s],-.03,-.023,'cs_cinnabar')
        o.line([(.019*s,-.074,.225),(.046*s,-.069,.236),(.073*s,-.057,.252)],.008,'cs_indigo')
        o.line([(.018*s,-.072,.263),(.041*s,-.067,.285),(.07*s,-.058,.276)],.006,'cs_cinnabar')
        for i in range(3):
            o.rod((.047*s,-.061,.203-i*.013),(.09*s,-.046,.222-i*.012),.0037,'cs_cinnabar',6)
        o.rod((s*.096,0,.199),(s*.114,-.004,.134),.003,'cs_amber',5)
        o.rod((s*.114,-.004,.134),(s*.114,-.004,.068),.005,'cs_cinnabar',7,.012)
    _small_star(o,0,-.068,.287,.022,4,'cs_amber')
    o.orb(0,-.077,.183,.016,.009,.011,'cs_indigo')
    o.finish()
def _hairpin(o):
    o.block(0,0,.012,.237,.142,.024,'cs_lacquer')
    for s in (-1,1):
        o.rod((s*.059,.01,.019),(s*.059,.01,.123),.008,'wood',7)
        o.block(s*.059,.01,.122,.032,.021,.022,'cs_amber')
    o.rod((-.139,.01,.134),(.09,.01,.134),.001,'cs_amber',8,.007)
    for i,t in enumerate(seq(6)):
        o.orb(.073+.031*cos(t),-.004,.149+.03*sin(t),.019,.013,.021,'cs_lotus',9,5)
    o.orb(.073,-.013,.149,.017,.013,.016,'cs_amber')
    for k in range(3):
        for j in range(4+k):
            o.orb(.088+.013*k,-.013,.119-j*.012,.0046,.0046,.0058,'cs_amber',7,4)
        o.orb(.088+.013*k,-.013,.119-(4+k)*.012,.007,.006,.011,'cs_celadon',7,4)
    o.finish()
def _handfan(o):
    o.block(0,0,.012,.328,.115,.024,'wood')
    for s in (-1,1):o.rod((s*.079,.017,.023),(s*.121,.017,.147),.007,'cs_lacquer',7)
    def q(i,r):
        t=pi*.158+i*.684*pi/16
        return(r*cos(t),-.012+(i%2)*.009,.044+r*sin(t))
    for i in range(17):
        o.rod((0,0,.044),q(i,.252),.0039,'cs_amber',6)
        if i==16:continue
        o.form([q(i,.081),q(i,.248),q(i+1,.248),q(i+1,.081)],[(0,1,2,3)],'cs_silk' if i%2 else 'cs_flax')
        o.rod(q(i,.224),q(i+1,.224),.007,'cs_cinnabar',6)
        if i%3==1:
            a=q(i,.175);_small_star(o,a[0],-.019,a[2],.013,5,'cs_glaze')
    o.rod((0,.021,.04),(0,-.024,.04),.016,'cs_amber',12)
    o.finish()
def _inkpot(o):
    o.block(0,0,.014,.502,.239,.028,'cs_lacquer')
    o.block(0,0,.029,.473,.216,.006,'cs_tea')
    o.orb(-.131,0,.043,.083,.071,.019,'ink',14,6)
    o.orb(-.131,0,.057,.059,.051,.007,'cs_indigo',14,5)
    o.rod((.146,.028,.029),(.146,.028,.171),.052,'cs_celadon',14,.059)
    o.band(.146,.028,.161,.062,.008,.018,'cs_amber',14)
    for i,t in enumerate(seq(5)):
        p=(.146+.058*cos(t),.028+.058*sin(t),.263+.035*cos(t))
        o.rod((.146,.028,.079),p,.006,'lightwood',7)
        o.rod(p,(p[0],p[1],p[2]+.047),.008,'cs_lacquer',7,.001)
    for i in (-1,1):o.block(-.012,i*.063,.053,.041,.024,.041,'cs_china')
    o.rod((-.107,-.061,.081),(.13,-.061,.081),.007,'lightwood')
    o.rod((-.107,-.061,.081),(-.158,-.061,.081),.009,'cs_indigo',8,.001)
    o.finish()
def _scrollpaper(o):
    o.block(0,0,.013,.651,.389,.026,'cs_glaze')
    o.block(0,0,.03,.62,.357,.01,'cs_flax')
    for s in (-1,1):
        o.rod((s*.312,-.225,.043),(s*.312,.225,.043),.022,'cs_tea',9)
        for j in (-1,1):o.rod((s*.312,.196*j,.043),(s*.312,.211*j,.043),.028,'cs_amber',10)
    for i in range(3):
        q=[(-.277+k*.0277,.041-.038*i+.055*sin(k*.771+1.2*i)+.032*sin(1.811*k)) for k in range(21)]
        o.extrude([(-.277,-.148),(.277,-.148)]+q[::-1],.036+i*.003,.038+i*.003,('cs_celadon','cs_sky','cs_blue')[i],'xy')
    o.rod((.191,.107,.036),(.191,.107,.04),.034,'cs_cinnabar',18)
    o.finish()
def _carved_block(o):
    o.block(0,0,.022,.381,.249,.044,'wood')
    o.block(0,0,.046,.349,.217,.008,'cs_lacquer')
    for s in (-1,1):
        o.block(0,s*.097,.056,.331,.007,.014,'cs_honey')
        o.block(s*.163,0,.056,.007,.198,.014,'cs_honey')
        for j in range(4):
            t=j*.042
            o.line([(s*.038,-.078+t,.056),(s*.117,-.072+t,.056),(s*.139,-.057+t,.056)],.0033,'cs_honey')
    for j in range(7):
        t=j*TAU/7
        o.rod((.039*cos(t),.039*sin(t),.051),(.039*cos(t),.039*sin(t),.063),.02,'cs_honey',9)
    o.rod((0,0,.051),(0,0,.065),.022,'cs_amber',12)
    o.finish()
def _seal(o):
    o.block(0,0,.008,.188,.144,.016,'cs_tea')
    o.block(-.042,0,.053,.058,.056,.075,'cs_celadon')
    o.block(-.042,0,.021,.06,.06,.011,'cs_cinnabar')
    o.rod((-.042,0,.091),(-.042,0,.118),.041,'cs_glaze',7,.021)
    o.orb(-.042,0,.134,.024,.024,.027,'cs_amber',10,5)
    _hoop(o,-.042,0,.159,.013,.003,'cs_amber',10)
    o.rod((.046,0,.016),(.046,0,.052),.038,'cs_china',18)
    o.rod((.046,0,.052),(.046,0,.054),.033,'cs_cinnabar',18)
    o.band(.046,0,.047,.038,.004,.011,'cs_amber',18)
    o.finish()
def _steamer(o):
    o.rod((0,0,0),(0,0,.032),.159,'cs_honey',22)
    o.band(0,0,.019,.161,.012,.082,'lightwood',22)
    for h in (.021,.091):o.band(0,0,h,.163,.008,.009,'cs_tea',22)
    for i,t in enumerate(seq(7)):
        u=.106*cos(t);v=.106*sin(t)
        o.orb(u,v,.071,.041,.041,.033,'cs_flax',12,6)
        o.orb(u,v,.097,.016,.016,.017,'cs_china',9,5)
        for a in seq(8):o.rod((u+.012*cos(a),v+.012*sin(a),.105),(u+.036*cos(a+.3),v+.036*sin(a+.3),.084),.0024,'cs_china',5)
    o.orb(0,0,.067,.044,.044,.034,'cs_silk',12,6)
    o.finish()
def _teaset(o):
    o.block(0,0,.013,.464,.266,.026,'cs_lacquer')
    o.block(0,0,.028,.451,.25,.009,'cs_amber')
    o.block(0,0,.034,.438,.242,.008,'wood')
    o.orb(-.087,.027,.097,.075,.073,.071,'cs_celadon',15,8)
    o.rod((-.087,.027,.154),(-.087,.027,.169),.051,'cs_amber',14,.046)
    o.orb(-.087,.027,.177,.021,.021,.014,'cs_glaze',10,6)
    _hoop(o,-.087,.027,.147,.085,.007,'cs_tea',20,'Y',-.28,pi+.56)
    o.rod((-.051,.027,.089),(.015,.027,.14),.019,'cs_celadon',10,.01)
    for j in range(3):
        u=.056+.056*j;v=-.042+.091*(j%2)
        o.rod((u,v,.038),(u,v,.097),.026,'cs_china',12,.04)
        o.rod((u,v,.097),(u,v,.099),.032,'cs_honey',12)
        o.band(u,v,.094,.041,.006,.005,'cs_amber',12)
    o.finish()
def _chime(o):
    o.rod((0,0,.0),(0,0,.029),.127,'cs_lacquer',16,.121)
    o.line([(0,.1,.029),(0,.1,.539),(0,0,.539)],.01,'cs_amber')
    o.rod((0,0,.506),(0,0,.531),.091,'cs_glaze',14,.073)
    for i,a in enumerate(seq(7)):
        u=.071*cos(a);v=.071*sin(a);h=.154+.024*i
        o.rod((u,v,.419),(u,v,.509),.002,'lightwood',5)
        o.rod((u,v,.419),(u,v,h),.013,'cs_amber',8,.019)
        o.band(u,v,h,.022,.007,.017,'cs_celadon',9)
    o.rod((0,0,.503),(0,0,.136),.003,'cs_lacquer')
    o.orb(0,0,.17,.033,.033,.062,'cs_cinnabar')
    o.finish()
def _plane(o):
    o.block(0,0,.018,.315,.172,.036,'wood')
    o.block(0,0,.049,.282,.133,.026,'cs_tea')
    o.block(-.062,0,.074,.091,.116,.037,'lightwood')
    o.rod((.021,0,.064),(.082,0,.133),.029,'ink',8,.024)
    o.rod((.048,-.168,.097),(.048,.168,.097),.014,'lightwood',8)
    o.rod((-.092,0,.081),(-.111,0,.144),.022,'cs_lacquer')
    o.orb(-.111,0,.146,.027,.026,.023,'wood',8,5)
    o.finish()
def _mallet(o):
    o.block(0,0,.008,.477,.238,.016,'cs_lacquer')
    for j in range(4):
        x=.011+.051*j
        o.rod((x,-.089,.026),(x,.025,.026),.011,'lightwood',8,.015)
        o.rod((x,.025,.026),(x,.042,.026),.014,'cs_amber',8)
        o.block(x,.065,.024,.024,.048,.007,'slate')
    o.rod((-.206,-.072,.037),(-.061,.071,.037),.013,'cs_honey')
    o.rod((-.109,.1,.044),(-.026,.017,.044),.029,'wood',9)
    o.finish()

def _workbench(o,u,v,z,w=3.83,d=1.14,co='cs_glaze',top=1.13):
    for j in (-1,1):
        for k in (-1,1):
            o.block(u+j*(w*.5-.121),v+k*(d*.5-.107),.5*(z+top-.088),.121,.124,top-z-.082,'cs_lacquer')
    o.block(u,v,top-.042,w,d,.084,'lightwood')
    o.block(u,v-d*.5+.122,top-.472,w-.196,.107,.776,co)
    o.block(u,v-d*.5+.031,top-.856,w-.148,.11,.096,'cs_amber')
    for i in range(11):
        q=(i/10-.5)*(w-.31)
        o.block(u+q,v-d*.5+.044,top-.472,.053,.067,.727,'cs_lacquer')
def _pulls(o,x,y,z,w,n):
    for k in range(n):
        u=x+(k-(n-1)/2)*w
        o.block(u,y,z,w-.03,.081,.293,'cs_tea')
        o.rod((u,y-.04,z),(u,y-.084,z),.039,'cs_amber',9)
def _store(case):
    x=(690.,711.3,732.6)[case];y=-165.15
    slug,title,head,co,roof=(
        ('wood-toys','木趣铺 · 榫卯玩具','WIND   &   WOOD','cs_glaze','cs_blue'),
        ('costume-studio','霓羽社 · 戏装选配','FEATHER   ROBES','cs_rouge','terra'),
        ('ink-station','纸砚间 · 文房印趣','PAPER   &   INK','cs_blue','cs_glaze'))[case]
    descriptions=(
        '开放式木玩陈列和动手体验区，含独立摇马、风车、六方榫锁与提线木偶。',
        '可进入的戏装店，陈列织锦袍、绣花面具、折扇和垂珠发簪，设独立试衣角。',
        '文房器具与小幅作品、印章陈列，沿墙设宣纸卷架和临摹桌。')
    c=_make(slug,title,'service',x,y,descriptions[case])
    o=Work(c,'Lane • open store and carved front',x,y)
    o.block(0,0,.087,17.12,11.73,.174,'sandstone')
    o.block(0,0,.182,16.78,11.45,.018,'lightwood')
    o.block(0,5.21,2.61,15.99,.38,4.89,'cs_silk')
    for s in (-1,1):
        o.block(s*7.87,1.39,2.61,.31,7.74,4.89,'cs_silk')
        for v in (-4.81,-1.73,1.61,4.91):
            o.rod((s*7.75,v,.185),(s*7.75,v,5.22),.166,'cs_lacquer',9)
            o.rod((s*7.75,v,.194),(s*7.75,v,.59),.25,'cs_amber',9,.214)
        o.pier(s*2.63,-4.77,.19,5.01,.19,'cs_lacquer')
        for j in range(3):
            v=-1.19+j*2.53
            o.block(s*7.627,v,2.68,.19,1.95,2.72,co)
            for k in range(5):
                o.block(s*7.513,v+(k-2)*.421,2.68,.092,.062,2.56,'cs_amber')
        _workbench(o,s*4.91,-3.51,.191,4.23,1.17,co)
        for j in (-1,1):
            o.rod((s*4.91+j*1.86,-3.51,1.12),(s*4.91+j*1.86,-3.51,2.07),.036,'cs_amber')
        o.block(s*4.91,-3.51,2.12,4.09,.127,.128,'cs_lacquer')
        _lantern(o,s*6.37,-4.66,3.81,1.24,'cs_orange' if case==1 else 'cs_dawn',4.96)
        _pot(o,s*7.06,-4.94,.19,.81)
    for v in (-4.83,4.89):o.block(0,v,4.92,16.11,.35,.28,'cs_amber')
    for u in (-6,-3,0,3,6):o.block(u,4.91,2.71,.13,.33,4.53,'cs_lacquer')
    # Printed wall panels and merchandise shelving in the back.
    if case!=1:
        for side in (-1,1):
            u=side*4.46
            for j in range(3):
                o.block(u+2.31*(j-1),4.419,2.11,.123,.751,3.65,'cs_lacquer')
            for j in range(5):
                h=.37+j*.842
                o.block(u,4.39,h,4.72,.837,.115,'wood')
                if j==4:break
                for k in range(6):
                    q=u+(k-2.5)*.722
                    if case==0:
                        o.block(q,4.39,h+.283,.516,.471,.433,('cs_flax','cs_glaze','cs_lotus')[(j+k)%3])
                        o.block(q,4.39,h+.498,.541,.502,.055,'cs_amber')
                        _small_star(o,q,4.141,h+.261,.13,5,'cs_rouge')
                    else:
                        for n in (-1,1):
                            r=q+.154*n
                            o.rod((r,4.37,h+.057),(r,4.37,h+.63),.129,'cs_flax' if k%2 else 'cs_silk',10)
                            o.band(r,4.37,h+.39,.133,.024,.079,co,10)
                            o.rod((r,4.37,h+.63),(r,4.37,h+.747),.057,'darkwood',8)
        _workbench(o,.0,1.77,.191,5.31,1.24,co)
        for k in (-1,0,1):_stool(o,k*1.43,.468,.19,.436,'cs_glaze')
        for j in range(3):
            u=(j-1)*1.43
            if case==0:
                for k in range(4):
                    o.block(u+.25*cos(k*pi*.5),1.77+.24*sin(k*pi*.5),1.22,.162,.16,.18,('cs_flax','cs_cinnabar','cs_saffron','cs_glaze')[k])
            else:
                o.block(u,1.77,1.144,.663,.471,.027,'cs_flax')
                for k in range(3):o.block(u+.477,1.66+k*.07,1.153,.186,.024,.02,'cs_lacquer')
    else:
        # A suspended garment rail and a real, open fitting alcove.
        for u in (-1.92,2.49):o.rod((u,4.17,.19),(u,4.17,2.67),.061,'cs_amber')
        o.rod((-2.08,4.17,2.68),(2.72,4.17,2.68),.071,'cs_amber')
        for j in range(5):
            u=-1.42+j*.873
            o.line([(u-.351,4.17,2.35),(u,4.17,2.68),(u+.351,4.17,2.35)],.023,'wood')
            o.extrude([(u-.349,.49),(u+.349,.49),(u+.235,2.141),(u+.38,2.286),(u,2.511),(u-.38,2.286),(u-.235,2.141)],4.069,4.263,('cs_glaze','cs_cinnabar','cs_flax','cs_lotus','cs_rouge')[j])
            o.block(u,4.035,1.741,.541,.079,.117,'cs_amber')
            _small_star(o,u,3.996,2.021,.133,6,'cs_amber')
        o.block(3.5,3.18,1.75,.113,3.62,3.15,'cs_lacquer')
        o.block(5.39,1.42,3.37,3.91,.103,.106,'cs_amber')
        for k in range(7):o.rod((6.07+.186*k,1.45,.23),(5.97+.21*k,1.45,3.32),.154,'cs_rouge' if k%2 else 'cs_cinnabar',9)
        o.block(5.56,4.84,1.597,2.33,.19,2.801,'brass')
        o.block(5.56,4.727,1.597,2.16,.095,2.673,'glass')
        o.block(-4.09,1.86,.274,2.1,2.05,.166,'wood')
        o.rod((-4.09,1.86,.364),(-4.09,1.86,.401),.87,'cs_flax',24)
        o.block(-5.76,4.85,2.22,2.91,.28,3.68,'cs_glaze')
        for n in range(4):_small_star(o,-5.86+.37*cos(n*1.21),4.685,1.1+.701*n,.241,6,'cs_amber')
    for s in (-1,1):
        for j in range(3):_pulls(o,s*4.91,-4.04,.394+j*.244,.566,7)
    o.finish()
    o=Work(c,'ROOF_Southern_lane_'+slug,x,y)
    o.block(0,0,5.21,16.4,11.04,.337,'cs_lacquer')
    if case==0:
        for j in range(3):
            u=(j-1)*5.71
            o.extrude([(u-2.94,5.36),(u+2.94,5.36),(u+1.83,7.88),(u-.63,7.88)],-6.01,5.89,roof)
            o.block(u+.56,-.063,7.91,2.89,12.33,.21,'cs_amber')
            o.block(u+.56,-6.11,6.514,2.02,.226,1.197,'cs_paper')
            for k in (-1,0,1):o.block(u+.56+.641*k,-6.23,6.51,.082,.126,1.341,'cs_lacquer')
    else:
        _cornice(o,17.87,12.91,5.36,3.81 if case==1 else 2.97,roof,.41 if case==1 else .68,1.16)
    for j in range(17):
        u=(j-8)*.937
        o.block(u,-5.921,5.019,.936,1.05,.597,'cs_flax' if j%2 else co)
        o.orb(u,-6.362,4.72,.463,.169,.311,'cs_flax' if j%2 else co,8,4)
    o.finish()
    _sign(c,head,x,y-6.643,4.516,8.11,.964)
    path_strip('Aisle • '+head,[(x,y-5.75),(x,-180)],7.29,.159,'limestone',c)
    _door(c,x,y-5.4,.191,4.28,'N',(x+.291,y-7.48,1.88),(x,y+2.35,1.771))
    c['cutaway']='Hide ROOF_ for the stall plan';c['lens_mm']=21
    _light(c,'Shop • '+head,(x,y-1.96,4.19),(x,y+1.04,1.11),571,(1,.79,.57),5.99)
    def piece(name,title,typ,desc,index,model,span,cat='craft'):
        q=(-5.76,-4.09,4.09,5.76)[index]
        model(_micro(c,name,title,typ,desc,(x+q,y-3.51,1.13),cat,'counter',span))
    if case==0:
        piece('rocker','木趣 · 榉木摇马','木玩','34 cm 双曲底木马，独立鬃毛、扶手和四肢。',0,_toy_horse,.359,'toy')
        piece('six-lock','木趣 · 六方榫锁','木玩','交错的榫片、分色锁键和胡桃木托座。',1,_burr,.343,'toy')
        piece('whirligig','木趣 · 六叶纸风车','木玩','六叶折纸风车与铜轴、木座。',2,_pinwheel,.43,'toy')
        piece('marionette','木趣 · 提线戏偶','木偶','四十七厘米戏偶、铆钉、幕杆和头冠。',3,_articulated_toy,.497,'toy')
    if case==1:
        piece('fox-mask','霓羽 · 狐纹脸谱','戏装','立耳陶面、面纹与耳坠，陈列底座可一并移动。',0,_mask,.383,'costume')
        piece('plum-pin','霓羽 · 梅花垂珠簪','头饰','花瓣、铜芯、三串垂珠、锥形簪针和两个支点。',1,_hairpin,.251,'costume')
        piece('silk-fan','霓羽 · 十七股绢扇','折扇','折面、十七根扇骨、扇钉和小木托。',2,_handfan,.458,'costume')
        _robe(_micro(c,'cloud-robe','霓羽 · 金线云纹戏袍','戏装','落地式戏袍陈列，织锦袖口、裙褶、腰带、金边和人台。',(x-4.09,y+1.86,.401),'costume','pedestal',1.79))
    if case==2:
        piece('inkstone','纸砚 · 文房研墨盘','文房','笔筒、砚池、卧笔和双笔托。',0,_inkpot,.54)
        piece('river-scroll','纸砚 · 山水短卷','纸艺','65 cm 横卷，双木轴和三层山峦插画。',1,_scrollpaper,.644)
        piece('woodblock','纸砚 · 莲花木刻版','木版','木刻凸版，刻线、框棂和居中莲瓣。',2,_carved_block,.406)
        piece('jade-seal','纸砚 · 青玉小印','印章','小印、提环和朱砂印泥盒。',3,_seal,.213)

def _kiosk(food):
    x=558.8 if food else 798.25;y=-86.14
    slug='steam-kiosk' if food else 'bell-kiosk'
    c=_make(slug,'蒸笼铺 · 细点茶摊' if food else '铃音局 · 铜铃调音摊','service',x,y,
            '明档现陈，手作竹屉、茶席和外带柜台。' if food else '悬管并列陈列，设金工操作台和风铃样品台。')
    co='cs_cinnabar' if food else 'cs_glaze'
    o=Work(c,'Market booth • stepped counter',x,y)
    o.block(0,0,.22,11.79,5.66,.122,'wood')
    o.block(0,2.262,1.829,11.11,.258,3.16,'cs_flax')
    _workbench(o,0,-2.083,.281,11.18,.96,co,1.206)
    _workbench(o,0,1.383,.281,10.44,.711,co,1.11)
    for s in (-1,1):
        for v in (-2.361,2.317):
            o.rod((s*5.49,v,.281),(s*5.49,v,3.74),.104,'cs_lacquer',8)
        _lantern(o,s*4.664,-2.456,2.797,.914,'cs_orange' if food else 'cs_moon',3.61)
    for k in range(21):
        u=(k-10)*.578
        o.block(u,0,3.822,.577,5.96,.237,co if k%2 else 'cs_china')
        o.orb(u,-2.88,3.707,.291,.128,.212,co if k%2 else 'cs_china',8,5)
    if food:
        for i in range(8):
            u=(i-3.5)*1.158
            for j in range(2+i%3):
                height=1.11+j*.181
                o.rod((u,1.293,height),(u,1.293,height+.157),.301,'lightwood',16)
                o.band(u,1.293,height+.142,.311,.017,.041,'wood',16)
            o.orb(u,1.293,height+.184,.308,.308,.058,'cs_honey',10,5)
        for u in (-3.92,3.92):
            for k in (-1,0,1):
                _dish(o,u+.473*k,-2.078,1.206,.172)
                for a in seq(5):o.orb(u+.473*k+.093*cos(a),-2.078+.093*sin(a),1.297,.051,.051,.051,'cs_flax',7,4)
    else:
        for j in range(19):
            u=(j-9)*.517
            o.rod((u,1.554,3.7),(u,1.554,3.18),.023,'darkwood',6)
            h=1.81+.379*cos(j*1.47)
            o.rod((u,1.554,h),(u,1.554,3.18),.116,'cs_amber' if j%3 else 'cs_celadon',12,.084)
            o.orb(u,1.554,h-.091,.086,.086,.119,'cs_cinnabar',8,5)
        for s in (-1,1):
            for i in range(3):
                u=s*(3.01+i*.587)
                o.rod((u,-2.087,1.206),(u,-2.087,1.232),.18,'wood',12)
                o.rod((u,-2.087,1.237),(u,-2.087,1.524),.144,'cs_amber',12,.051)
                o.orb(u,-2.087,1.555,.048,.048,.084,co,8,4)
    o.finish();_sign(c,'TEA   &   BUNS' if food else 'TUNED   BELLS',x,y-3.014,3.37,5.96,.751)
    _light(c,'Kiosk',(x,y-1.09,3.39),(x,y-1.382,1.12),178,(1,.77,.52),3.56)
    if food:
        _steamer(_micro(c,'bamboo-steamer','蒸笼铺 · 七褶包屉','餐具','32 cm 编竹屉、一圈七只包子和居中一只茶糕。',(x-.779,y-2.083,1.206),'culinary','counter',.351))
        _teaset(_micro(c,'tea-tray','蒸笼铺 · 瓷壶三盏','茶具','铜边木盘、提梁小壶与三只白瓷茶盏。',(x+.791,y-2.083,1.206),'culinary','counter',.473))
    else:
        _chime(_micro(c,'seven-bells','铃音局 · 七管铜铃','乐器','七支错高铜管、内摆和立式挂架。',(x,y-2.083,1.206),'music','counter',.487))
    c['camera_xyz']=[x+.61,y-5.14,1.88];c['look_at']=[x,y-2.08,1.32];c['lens_mm']=34.

def _maker_tools():
    c=_group('makers-hall');x,y=556.,-216.82
    o=Work(c,'Woodcraft • joining table',x,y)
    _workbench(o,0,0,.273,4.289,1.342,'cs_glaze',1.17)
    _stool(o,.23,-1.22,.27,.476,'cs_lacquer')
    for k in (-1,1):
        o.block(k*1.817,.04,1.213,.351,.86,.086,'cs_tea')
        o.block(k*1.817,.04,1.271,.334,.813,.036,'lightwood')
    o.finish()
    _plane(_micro(c,'hand-plane','工坊 · 木工手刨','木工工具','榉木刨底、木楔、手柄和嵌件。',(x-.672,y-.04,1.17),'workshop','counter',.389))
    _mallet(_micro(c,'carving-tray','工坊 · 细工工具盘','木工工具','四支木柄刻具、敲击木槌和有边托盘。',(x+.65,y-.04,1.17),'workshop','counter',.482))

def fine_market():
    for k in range(3):_store(k)
    _kiosk(True);_kiosk(False);_maker_tools()


# Each venue and its tabletop props share a rotation but not a parent hierarchy.
# All world-space semantic metadata travels with the geometry.
def _setouts():
    from mathutils import Matrix
    bpy.context.view_layer.update()
    def lean(key,deg,dx=0,dy=0):
        h=_group(key)
        x=h['anchor_x'];y=h['anchor_y']
        a=math.radians(deg)
        A=Matrix.Translation(Vector((x+dx,y+dy,0)))@Matrix.Rotation(a,4,'Z')@Matrix.Translation(Vector((-x,-y,0)))
        for c in [h]+[c for c in bpy.data.collections if c.get('host_asset_id')==h['asset_id']]:
            for o in c.objects:o.matrix_world=A@o.matrix_world
            def rot(q):
                u,v=q[:2];k=u-x;r=v-y
                return (x+dx+k*cos(a)-r*sin(a),y+dy+k*sin(a)+r*cos(a),*q[2:])
            for attr in ('anchor','entry'):
                if attr+'_x' not in c:continue
                c[attr+'_x'],c[attr+'_y']=rot((c[attr+'_x'],c[attr+'_y']))
            for attr in ('camera_xyz','look_at'):
                if attr in c:c[attr]=list(rot(tuple(c[attr])))
            if 'solution_world_xy' in c:
                c['solution_world_xy']=json.dumps([[round(w,4) for w in rot(p)] for p in json.loads(c['solution_world_xy'])],separators=(',',':'))
            c['bearing_deg']=float(deg)
            if c.get('kind')=='prop':
                c['placement']='Contact face at local Z=0. Rotate by -bearing_deg to face local -Y.'
    lean('lantern-trails',7.8,.66,.2)
    lean('shadow-theatre',-6.21,-.33,.25)
    lean('makers-hall',-7.87,-.4,-.22)
    lean('poem-kitchen',5.94,.13,.5)
    lean('wood-toys',8.5,-.55,-1.36)
    lean('costume-studio',-2.11,.31,.31)
    lean('ink-station',-8.03,.52,-.94)
    lean('osmanthus-maze',-3.87,.45,.56)
    lean('silk-amphitheatre',5.47,-.46,-.24)
    lean('echo-court',8.96,.25,1.3)


def _crown(c,u,v,h,key,rng,wind=0.0):
    # Trunks are crooked, with forked twigs that carry small washes of blossom.
    o=Work(c,'Grove • flowering peach' if key==0 else 'Grove • camphor',u,v,0,wind)
    co=(('flower','cs_lotus','cs_silk'),('leaf','leaf_light','grass_dark'),('grass_dark','cs_moss','leaf'),('cs_honey','coral','lightwood'))[key]
    a=[(0,0,.0),(.027*h,0,.22*h),(-.009*h,0,.422*h),(.101*h,.019*h,.71*h)]
    for j in range(3):o.rod(a[j],a[j+1],(.041-.0061*j)*h,'wood',7,(.037-.0061*j)*h)
    for j,t in enumerate(seq(5)):
        f=rng.uniform(.127,.181) if j!=3 else .08
        x=(f*cos(t)+.059)*h;y=f*h*sin(t);z=h*(.702+.096*sin(j*2.65))
        if j==3:z+=.191*h
        limb=(.56*x,.59*y,h*(.351+j*.044))
        o.rod(a[1 if j<2 else 2],limb,.023*h,'wood',7,.014*h)
        o.rod(limb,(x,y,z),.014*h,'wood',6,.008*h)
        r=h*rng.uniform(.146,.188)
        o.orb(x,y,z,1.075*r,r,r*(1.16 if key in (0,3) else 1.48),co[j%3],10,6,1.15*t)
        for k in range(4):
            a0=t+k*.871;q=.79*r*sin(k+.29)
            p=(x+.877*r*cos(a0),y+.88*r*sin(a0),z+q)
            o.orb(*p,.434*r,.411*r,.44*r,co[(k+j+int(k/2))%3],6,4,t)
    if key==0:
        for _ in range(12):
            t0=rng.random()*TAU;k=rng.uniform(.04,.22)*h
            o.orb(k*cos(t0),k*sin(t0),.08,.227,.148,.105,'flower',7,4)
    o.finish()

def _leafbed(c,u,v,w,d,a,rng,tone=0):
    o=Work(c,'Embankment • mixed planting',u,v,.035,a)
    # A bean-shaped planter with real edging and graded groundcover.
    def p(t):
        r=1+.077*sin(3*t+.27)+.127*cos(2*t)
        return (r*w*cos(t)*.5,r*d*sin(t)*.5+.123*d*sin(t*2+.3))
    ring=[p(t) for t in seq(32)]
    o.extrude(ring,0,.197,'grass_dark','xy')
    o.extrude([(x*1.045,y*1.09) for x,y in ring],-.036,.161,'sandstone','xy')
    count=max(5,int(w*.68))
    for i in range(count):
        f=i/(count-1)-.5;h=.37+.269*sin(f*5.24+tone)**2
        x=f*w*.924;y=d*(.138*sin(1.2+f*4)+rng.uniform(-.105,.117))
        q=rng.uniform(.513,.973)
        o.orb(x,y,.227+h*.536,q*1.2,q,h,('leaf','leaf_light','cs_moss','grass_dark')[i%4],9,4,.956*i)
        for j in range(4):
            b=TAU*j/4+1.2*i
            m=('cs_lotus','cs_flax','lavender','cs_saffron')[(i//3+tone)%4]
            o.orb(x+q*.68*cos(b),y+q*.78*sin(b),.246+h*.96,.223,.224,.203,m,6,4)
    o.finish()

def _wash(c,x,y,rx,ry,a,rng,k):
    o=Work(c,'Heron pools • ripples and lotus',x,y,0,a)
    shore=[]
    for t in seq(64):
        r=1+.13*sin(t*3+k)+.071*sin(5*t+.71)+.035*sin(9*t+k*2)
        shore.append((rx*r*cos(t),ry*r*sin(t)))
    o.extrude([(1.032*u,1.118*v) for u,v in shore],-.012,.161,'sandstone','xy')
    o.extrude(shore,.152,.266,'water_deep','xy')
    o.extrude([(.951*u,.913*v) for u,v in shore],.251,.274,'water','xy')
    for i in range(25):
        u,v=shore[(i*7+k)%64]
        r=rng.uniform(.42,.96)
        o.orb(u,v,.29,.923*r,.73*r,.559*r,'stone' if i%3 else 'limestone',7,4,i*1.31)
        if i%2:
            for j in range(4):
                t=rng.uniform(-1,1)
                p=(u+t,v+.429*t,.21)
                o.rod(p,(p[0]+.27*t,p[1]+.12*j,.83+j*.36),.088,'cs_moss',5,.012)
    for j in range(8):
        t=(j+.361*k)*2.47;r=.52+.12*sin(j*1.93)
        u=rx*r*cos(t);v=ry*r*sin(t)
        for i in range(3):
            q=.483+i*.077
            o.rod((u+.613*cos(i*2.09+t),v+.59*sin(i*2.09+t),.272+i*.007),
                  (u+.613*cos(i*2.09+t),v+.59*sin(i*2.09+t),.318+i*.007),q,'cs_moss' if i else 'leaf',10)
        for b in seq(7):
            o.orb(u+.263*cos(b),v+.263*sin(b),.513,.275,.148,.218,'flower' if j%2 else 'cs_china',7,4,b)
        o.orb(u,v,.584,.192,.192,.148,'cs_saffron',8,5)
    for j in range(3):
        u=(j-1)*rx*.339;v=ry*.17*sin(k+j*1.54)
        o.orb(u,v,.327,.411,.197,.114,('coral','gold','cs_china')[j%3],9,4,.29)
        o.extrude([(u-.344,v-.038),(u-.675,v-.327),(u-.699,v+.084)],.286,.315,'cs_silk','xy')
        for r in (1.03,1.47,1.92):
            o.line([(u+2.01*r*cos(t),v+r*.74*sin(t),.277) for t in [-1.18+i*.112 for i in range(18)]],.022,'mint',5)
    o.finish()
def _landscape(c):
    rng=Random(23983)
    for k,(x,y,rx,ry,a) in enumerate([(639.46,-65.37,20.01,5.12,-.119),(705.87,-65.98,16.68,5.31,.093),
            (621.1,-166.64,10.21,5.03,-.161),(562.7,-265.87,8.67,4.219,.32),(689.52,-320.54,4.18,3.16,-.41)]):
        _wash(c,x,y,rx,ry,a,rng,k)
    beds=[(554.3,-170.92,10.51,3.38,-.24),(587.71,-168.51,9.52,3.82,.41),(628.1,-189.69,7.63,2.17,.34),
        (673.99,-167.22,9.31,3.06,1.16),(764.6,-165.82,8.41,3.61,.51),
        (800.31,-168.61,13.56,3.2,-.093),(551.39,-186.79,11.48,3.14,-.04),(571.58,-189.04,12.43,3.16,-.24),
        (617.59,-196.57,9.04,3.71,.71),(650.37,-193.83,9.93,3.36,-.612),(732.72,-187.2,9.06,2.76,-.1),
        (770.33,-189.03,7.33,2.6,.15),(791.35,-189.86,9.43,3.24,.23),
        (550.61,-238.11,7.29,2.12,-.25),(591.46,-240.46,6.76,2.56,-.401),(610.17,-239.51,6.56,3.7,.33),
        (620.67,-236.13,11.18,3.66,-.677),(656.8,-237.74,11.58,3.37,.496),(683.24,-243.63,5.41,2.46,.407),
        (765.36,-237.57,6.17,2.96,-.37),(802.09,-238.07,8.2,3.11,.13),(580.2,-263.26,9.31,3.67,.28),
        (647.37,-260.21,17.5,3.19,-.076),(662.81,-272.31,16.31,5.1,-1.2),
        (742.62,-319.23,10.97,5.17,.36),(764.41,-316.68,9.34,4.31,-.31),(805.17,-319.13,9.41,2.81,-.25)]
    for i,rec in enumerate(beds):
        _leafbed(c,*rec,rng,i)
    places=[(548.17,-111.8,6.19),(589.57,-108.3,6.79),(598.18,-110.7,7.14),(611.4,-86.54,7.18),
        (618.99,-84.85,8.46),(630.56,-86.29,8.81),(636.28,-87.1,5.24),(663.05,-64.21,8.34),
        (689.02,-61.37,5.91),(727.48,-63.57,8.38),(733.74,-61.71,5.49),(743.27,-85.3,6.91),
        (745.85,-122.74,7.39),(744.37,-141.65,8.93),(745.23,-148.61,5.31),(762.24,-107.31,6.14),
        (801.24,-110.22,5.81),(809.17,-108.22,6.32),(550.89,-167.11,7.89),(555.64,-168.92,6.08),
        (590.29,-166.36,7.38),(607.81,-164.6,5.53),(613.72,-159.69,5.41),(633.97,-167.23,6.53),
        (652.43,-163.83,7.31),(657.21,-164.35,5.68),(677.76,-167.03,5.76),(764.33,-163.27,6.78),
        (807.11,-167.31,8.96),(801.63,-166.59,7.93),(551.68,-185.87,7.43),(585.38,-190.81,6.11),
        (615.18,-195.95,6.64),(610.97,-208.79,7.2),(656.49,-197.27,6.53),(661.29,-194.52,7.44),
        (684.2,-193.4,5.31),(741.99,-191.11,5.12),(766.98,-187.53,7.66),(805.49,-189.68,4.76),
        (547.68,-238.79,5.41),(589.73,-238.07,7.86),(606.71,-234.34,6.66),(615.56,-237.09,6.93),
        (655.48,-235.68,7.23),(660.73,-234.07,6.58),(683.53,-237.82,5.88),(765.62,-236.63,6.89),
        (805.91,-239.36,6.54),(550.19,-262.05,7.27),(554.72,-259.38,6.73),(574.57,-263.16,6.4),
        (580.79,-261.46,6.45),(638.03,-260.22,5.13),(653.87,-261.71,6.62),(659.05,-264.33,8.04),
        (664.91,-285.36,7.03),(700.18,-310.88,5.46),(739.17,-319.11,7.31),(743.63,-313.68,8.25),
        (767.51,-318.0,6.11),(807.32,-316.97,6.28),(809.61,-264.24,6.24)]
    for i,(x,y,h) in enumerate(places):
        _crown(c,x,y,h,(0,1,1,0,2,0,1,3)[i%8],rng,i*.962)


def _wing_leaf(o,base,end,rib,w,tint,under='cs_glaze',axis=(0,1,0),thick=.26,edge=.069):
    """A folded enamel feather. Ruled facets meet at a raised, gilded midrib."""
    d=(Vector(end)-Vector(base)).normalized()
    up=Vector(axis);side=d.cross(up).normalized()
    A,B,C=Vector(base),Vector(end),Vector(rib)
    def p(q):return q*q*B+2*q*(1-q)*C+(1-q)**2*A
    rings=[]
    for q in (.0,.235,.56,.77,.943,1.):
        mid=p(q);r=.022+sin(q*pi)**.766
        rings.append([mid-up*(.23*thick),mid+side*(r*w),mid+up*(thick*r),mid-side*(r*w)])
    for i,(r,s) in enumerate(zip(rings,rings[1:])):
        for j in range(4):
            k=(j+1)%4
            co=(under,tint,'cs_china' if tint=='ivory' else tint,under)[j]
            o.form([tuple(r[j]),tuple(r[k]),tuple(s[k]),tuple(s[j])],[(0,1,2,3)],co)
        if i%2==0 or edge>.06:o.rod(tuple(r[2]),tuple(s[2]),edge,'cs_amber',6)
        o.rod(tuple(r[1]),tuple(s[1]),.72*edge,'gold',6)
    o.form([tuple(q) for q in rings[-1]],[(0,1,2,3)],'cs_amber')
    o.form([tuple(q) for q in reversed(rings[0])],[(0,1,2,3)],'cs_amber')

def heron_gate():
    x,y=675,-68.86
    c=_make('heron-gate','照水听云 · 纸鹤天门','scenery',x,y,'双月门跨越北入口，折面白鹤从两方莲塘之间展翼，朱漆桥足托住层叠羽片。')
    o=Work(c,'Heron • open moon gate and handrail plinths',x,y)
    for s in (-1,1):
        u=s*9.29
        o.lathe(u,0,[(0,.0),(2.13,.0),(2.13,.52),(1.83,.61),(1.66,1.5),
                (1.67,2.83),(1.29,3.26),(1.16,7.21),(1.72,7.59),(1.72,8.38),(1.44,9.11),(0,9.11)],'cs_glaze',14)
        for z,r,w in ((.5,2.23,.22),(1.3,1.85,.17),(2.77,1.74,.21),(3.32,1.42,.11),(6.61,1.42,.39),(7.68,1.81,.23),(8.33,1.71,.19)):
            o.band(u,0,z,r,.42,w,'cs_amber',14)
        for a in seq(12):
            o.rod((u+1.284*cos(a),1.284*sin(a),3.47),(u+1.202*cos(a),1.202*sin(a),6.69),.063,'cs_celadon',6)
            p=(u+1.37*cos(a),1.37*sin(a),7.7)
            q=(u+3.31*cos(a),3.31*sin(a),10.93+.74*cos(3*a))
            o.rod(p,q,.153,'cs_amber',6,.081)
            o.orb(*q,.167,.167,.263,'cs_dawn',7,4)
        # Enamel scroll brackets grow into the ring. They never obstruct the central road.
        for v in (-.82,.82):
            for j in range(3):
                t=j*.47
                o.line([(u,v,6.19),(s*(9.47+t),v,9.39),(s*(11.92+t),v,11.64),
                        (s*(13.17+t*1.71),v,15.31),(s*(14.62+t*2.19),v,17.65-j*.57)],.194,'cs_glaze',8)
        for j in range(3):_lantern(o,u+s*(2.59+j*1.61),-.16,8.52+1.56*j,1.51+j*.16,'cs_orange' if j==1 else 'cs_dawn',11.04+j*2.57)
    for v in (-.891,.891):
        for r,q,m in ((10.64,.207,'cs_amber'),(11.01,.31,'cs_glaze'),(11.47,.222,'cs_amber')):
            _hoop(o,0,v,17.02,r,q,m,80)
    for j,t in enumerate(seq(60)):
        u=11.059*cos(t);h=17.02+11.059*sin(t)
        o.rod((u,-.93,h),(u,.93,h),.069 if j%5 else .18,'cs_amber',7)
        if j%5==0:
            _orn(o,u,-1.31,h,.66,'cs_amber',5,t)
            o.orb(u,-1.39,h,.16,.16,.16,'cs_pearl',8,5)
        o.orb(10.24*cos(t),-.863,17.02+10.24*sin(t),.133,.14,.133,'cs_dawn',7,4)
    # A broad suspended pennant under the circular light.
    for v in (-1.46,1.46):
        o.line([(-8,v,9.13),(-4.9,v,7.86),(0,v,6.74),(4.9,v,7.86),(8,v,9.13)],.188,'cs_amber',8)
    o.finish()
    o=Work(c,'Heron • ivory flight feathers and teal undersides',x,y)
    # The upper pair supply the dramatic silhouette. Dark vanes read under ivory tips.
    for s in (-1,1):
        def p(u,v,z):return (u*s,v,z+.079*u*(s if u>0 else -1))
        for j in range(9):
            t=j/8
            e=p(33.24-14.08*t,1.88-5.22*t,34.37-19.31*t+1.61*sin(2*pi*t))
            r=p(1.03+3.94*t,-.21-1.17*t,18.29-1.77*t)
            f=p(21.16-4.71*t,2.4-3.65*t,16.072+4.63*cos(pi*t))
            _wing_leaf(o,r,e,f,2.47-.61*t,'cs_sky' if j%3!=1 else 'cs_glaze','cs_blue',(0,-1,0),.84,.099)
        for j in range(8):
            t=j/7
            e=p(31.17-18.24*t,-.63-3.21*t,36.42-19.12*t)
            r=p(.19+2.45*t,-2.37-.41*t,18.28-.67*t)
            f=p(16.12-2.81*t,-2.45-1.37*t,18.94+4.17*cos(pi*t))
            _wing_leaf(o,r,e,f,2.48-.95*t,'ivory','cs_flax',(0,-1,0),.77,.111)
            q=Vector(e)*.58+Vector(f)*.42
            if j%2==0:
                o.orb(q.x,q.y-1.61,q.z,.314,.215,.314,'cs_amber',10,6)
                o.rod((q.x,q.y-1.61,q.z),(q.x,q.y-.22,q.z),.091,'cs_amber',7)
        for j in range(4):
            f=j/3
            _wing_leaf(o,p(2.5,-3.36,18.37),p(17.17-7.73*f,-4.79,26.68-10.46*f),p(9.18,-4.09,18.07+3.76*cos(f*pi)),
                1.48,'cs_flax','cs_glaze',(0,-1,0),.71,.091)
        # Gold secondary spurs and pendant pearl cord beneath each wing.
        pts=[p(4.63+14.81*t,-3.41+1.02*t,17.98-4.76*sin(pi*t)-.56*t) for t in (i/24 for i in range(25))]
        o.line(pts,.089,'cs_amber',6)
        for i,a in enumerate(pts):
            o.orb(*a,.188,.188,.254,'cs_dawn' if i%4==0 else 'cs_amber',7,5)
    o.finish()
    o=Work(c,'Heron • garnet crest, gold bill and curling streamers',x,y)
    o.orb(.01,-2.85,18.68,4.33,3.71,3.24,'cs_china',16,8)
    # Long S-shaped neck swept towards the sunrise.
    chain=[(0,-3.26,18.62,2.35),(-1.07,-5.54,20.81,1.83),(-.71,-6.83,23.57,1.39),
           (1.23,-7.27,25.88,1.05),(3.12,-7.66,26.56,1.11),(4.62,-7.95,26.27,1.1)]
    for p,q in zip(chain,chain[1:]):
        o.rod(p[:3],q[:3],p[3],'ivory',12,q[3])
        o.orb(*q[:3],q[3]*1.04,q[3]*1.04,q[3],'cs_china',12,6)
    o.orb(4.92,-7.91,26.39,1.77,1.42,1.21,'cs_china',14,8)
    o.orb(4.73,-7.91,27.24,1.26,1.16,.54,'cs_cinnabar',16,6)
    o.rod((6.25,-8.12,26.26),(10.51,-9.47,25.08),.607,'cs_amber',8,.041)
    for s in (-1,1):
        o.orb(5.43,-7.97+s*1.281,26.44,.429,.196,.284,'cs_indigo',10,5)
        o.orb(5.51,-7.99+s*1.44,26.48,.106,.091,.102,'cs_pearl',7,4)
        for j in range(3):
            t=j/3
            pts=[(s*(1.52+11.7*q+2.17*sin(4.67*q+t*3.14)),-.16+6.51*q+j*.77,17.47-5.76*q+2.13*sin(8.31*q+t*2.84)) for q in (i/18 for i in range(19))]
            o.line(pts,.189 if j!=1 else .26,'cs_amber' if j!=1 else 'cs_cinnabar',7)
            _orn(o,*pts[-1],.781,'cs_amber',5,j*.17)
    o.finish()
    c['camera_xyz']=[674.73,-100.81,5.37];c['look_at']=[675,-68.86,18.88];c['lens_mm']=14.
    c['portal_width_m']=13.72


def _kiln_roof(o,w,d,h):
    # North-light monitors and two flues distinguish the workshop from the theatres.
    step=(w+3.51)/3;span=d+3.25
    for j in (-1,0,1):
        x=step*j;v=span*.5
        a=x-step*.5;b=x+step*.5;r=x+step*.193
        bot=h+.381;peak=h+(5.41,7.67,5.71)[j+1]
        o.extrude([(a,bot),(b,bot),(b,bot+1.78),(r,peak),(r-2.57,peak)],-v,v,'cs_glaze' if j else 'cs_blue')
        # Gable-end clerestory and stepped lattice.
        for sign in (-1,1):
            y=v*sign
            p=[(a+.95,bot+.32),(b-.72,bot+.32),(b-.72,bot+1.46),(r-.21,peak-.47),(r-2.31,peak-.47)]
            o.extrude(p,y-.055,y+.055,'cs_paper' if j else 'cs_celadon')
            for k in range(12):
                f=(k+.5)/12
                dx=a+(b-a-2)*f+1
                dz= (bot+.29+(dx-a-.91)/(r-2.31-a-.91)*(peak-bot-.76) if dx<r-2.31
                    else peak-.47 if dx<r-.21 else peak-.47-(dx-r+.21)/(b-.72-r+.21)*(peak-bot-1.93))
                o.block(dx,y+.11*sign,(bot+.28+dz)*.5,.116,.142,max(.16,dz-bot-.28),'cs_lacquer')
            for k in range(3):
                o.block(x,y+.14*sign,bot+.67+k*.49,step-.81-k*2.73,.15,.113,'cs_lacquer')
            o.line([(a,y,bot),(r-2.57,y,peak),(r,y,peak),(b,y,bot+1.78),(b,y,bot)],.173,'cs_amber',7)
            o.block(x,y+.06*sign,bot-.024,step+.14,.465,.417,'cs_amber')
        o.block(r-1.285,0,peak+.089,2.89,span+.75,.213,'cs_amber')
        o.block(r-1.285,0,peak+.229,1.97,span+.24,.164,'cs_celadon')
        for k in range(31):
            v0=v*(1-2*k/30)
            o.line([(a,v0,bot+.08),(r-2.57,v0,peak+.066),(r,v0,peak+.08),(b,v0,bot+1.84)],
                   .088,'cs_sky' if k%5 else 'cs_amber',6)
    for i,(u,v,H) in enumerate(((-13.3,11.07,24.46),(-6.9,14.38,20.91))):
        base=h+1.76;n=16
        o.lathe(u,v,[(2.37,base),(1.83,H-5.64),(1.69,H-1.03),(1.97,H-.67),(1.94,H-.38),
             (1.63,H-.38),(1.32,H-.63),(1.31,H-2.14),(0,H-2.14)],'cs_cinnabar' if i else 'cs_tea',n)
        for k in range(15):
            t=k/15;r=1.65+(1-t)*.717
            z=base+t*(H-.82-base)
            o.band(u,v,z,r+.082,.29,.087,'cs_honey' if k%4 else 'cs_amber',n)
            for j in range(12):
                a=TAU*(j+.5*(k%2))/12
                o.block(u+r*cos(a),v+r*sin(a),z+.26,.107,.062,.48,'cs_honey',a)
        for q,w0,col in ((H-.72,2.116,'cs_amber'),(H-.34,2.1,'cs_china'),(H-.05,2.28,'cs_amber')):
            o.band(u,v,q,w0,.61,.291,col,n)
        for a in seq(6):
            x=u+1.84*cos(a);y=v+1.84*sin(a)
            o.rod((x,y,H+.09),(x,y,H+1.11),.112,'cs_lacquer',6)
        o.rod((u,v,H+1.09),(u,v,H+1.86),2.35,'cs_glaze',16,.278)
        o.orb(u,v,H+1.93,.221,.221,.377,'cs_amber',10,4)

def _lotus_kitchen(o,w,d,h):
    # Square base melts into a round café lantern through a double-curved tile shell.
    n=80;N=11
    def f(t,q):
        b=abs(cos(t));a=abs(sin(t));g=max(b,a)
        r=lambda r0:r0/g*(1-q)+6.71*q
        z=h+.49+7.4*q**1.81+(1.74*(1-g)/.2929*(1-q)**3+.69*sin(8*t)*sin(q*pi))
        return (cos(t)*r(w/2+2.03),sin(t)*r(d/2+2.03),z)
    for j,t in enumerate(seq(n)):
        t2=t+TAU/n
        for i in range(N):
            u=f(t,i/N);v=f(t2,i/N);a=f(t2,(i+1)/N);b=f(t,(i+1)/N)
            o.form([u,v,a,b],[(0,1,2,3)],'terra' if j%10 not in (2,3,4) else 'cs_cinnabar')
        if not j%2:o.line([f(t,k/N) for k in range(N+1)],.112 if not j%5 else .164,'cs_honey' if j%5 else 'cs_amber',6)
        o.rod(f(t,0),f(t2,0),.193,'cs_amber',8)
        if not j%5:
            x,y,z=f(t,0)
            o.orb(x,y,z+.13,.283,.283,.338,'cs_pearl',9,5)
    z=h+7.9
    o.rod((0,0,z-.34),(0,0,z+3.29),6.35,'cs_paper',24)
    for i,t in enumerate(seq(24)):
        x=6.37*cos(t);y=6.37*sin(t)
        o.rod((x,y,z-.09),(x,y,z+3.45),.161,'cs_lacquer',7)
        if i%2==0:
            o.rod((x,y,z+.13),(x*1.45,y*1.45,z+4.12),.16,'cs_amber',7)
    for q,r,m in ((-.42,6.86,'cs_amber'),(.061,6.81,'cs_glaze'),(2.78,6.61,'cs_glaze'),(3.08,7.33,'cs_amber')):
        o.band(0,0,z+q,r,1.16,.40,m,32)
    def g(t,q):
        r=10.14*(1-q)**.811+.263
        return (r*cos(t),r*sin(t),z+3.36+6.27*q**1.46+.72*cos(t*8)*(1-q)**2)
    for j,t in enumerate(seq(48)):
        t1=t+TAU/48
        for i in range(8):
            a,b=i/8,(i+1)/8
            o.form([g(t,a),g(t1,a),g(t1,b),g(t,b)],[(0,1,2,3)],'cs_glaze' if j%6<4 else 'cs_sky')
        o.rod(g(t,0),g(t1,0),.174,'cs_amber',7)
        if j%3==0:o.line([g(t,k/8) for k in range(9)],.128,'cs_amber',7)
    o.rod((0,0,z+9.42),(0,0,z+11.31),.331,'cs_amber',10,.111)
    o.orb(0,0,z+10.41,.624,.624,.741,'cs_dawn',14,7)

def _flyhouse(c,x,y,h):
    # The stage tower rises above the rear of the auditorium, not over the lobby.
    o=Work(c,'ROOF_Cloud_birdhouse fly gallery',x,y+12.34)
    o.block(0,0,h+5.92,29.71,15.82,9.28,'cs_lacquer')
    for s in (-1,1):
        for j in range(9):
            u=(j-4)*3.191
            o.block(u,s*7.981,h+7.79,2.93,.284,4.05,'cs_paper' if j%2 else 'cs_celadon')
            for k in range(5):o.block(u+(k-2)*.57,s*8.191,h+7.78,.084,.156,4.22,'cs_lacquer')
            for k in range(3):o.block(u,8.221*s,h+6.72+1.49*k,3.06,.17,.108,'cs_lacquer')
        for j in range(5):
            u=(j-2)*3.021
            o.block(s*14.829,u,h+6.64,.4,2.83,6.6,'cs_rouge')
            for k in (-1,0,1):o.block(s*15.139,u+k*.682,h+6.69,.16,.081,6.94,'cs_amber')
        o.block(0,s*8.11,h+9.8,30.94,.47,.41,'cs_amber')
        o.block(0,s*8.11,h+5.66,30.71,.44,.196,'cs_amber')
    _cornice(o,35.77,21.94,h+10.26,5.94,'cs_blue',.66,1.73)
    for s in (-1,1):
        # Curled outriders at the gable ends.
        u=s*11.171;z=h+16.58
        o.line([(u,0,z),(u+s*2.14,0,z+.52),(u+s*4.87,0,z+3.77),(u+s*5.21,0,z+5.22)],.262,'cs_amber',8)
        for j in range(5):
            p=(u+s*.221*j,-.23,z)
            q=(u+s*(6.38-j*.78),-.12,z+5.39-j*1.16)
            r=(u+s*3.62,-.17,z+2.14-j*.75)
            _wing_leaf(o,p,q,r,.66,'cs_glaze' if j%2 else 'cs_flax','cs_sky',(0,-1,0),.38,.061)
    o.finish()

def _lantern_tower(c,x,y):
    o=Work(c,'ROOF_Cloud_radiant lantern tower',x,y)
    z=21.961
    o.rod((0,0,z-3.15),(0,0,z+.41),3.81,'cs_glaze',8)
    for k,(q,r,w,m) in enumerate([(-1,4.19,.23,'cs_amber'),(-.21,4.69,.53,'cs_lacquer'),(.19,5.02,.19,'cs_amber'),
          (.46,4.64,.41,'cs_glaze'),(.84,4.97,.17,'cs_amber'),(8.73,4.21,.44,'cs_amber'),
          (9.12,4.57,.36,'cs_glaze'),(9.38,4.73,.21,'cs_amber')]):
        o.band(0,0,z+q,r,.75,w,m,12)
    profile=[(3.17,z+.74),(4.341,z+1.66),(4.78,z+3.29),(4.97,z+5.08),(4.72,z+6.99),(4.11,z+8.27),(3.11,z+9.07)]
    o.lathe(0,0,profile,'cs_orange',24)
    for j,t in enumerate(seq(24)):
        p=[(r*cos(t),r*sin(t),v) for r,v in profile]
        o.line(p,.081 if j%2 else .137,'cs_lacquer' if j%2 else 'cs_amber',7)
        if j%3==0:
            q=(5.13*cos(t),5.13*sin(t),z+5.08)
            o.orb(*q,.413,.413,.52,'cs_dawn',8,5)
            o.line([(3.77*cos(t),3.77*sin(t),z+8.59),(6.07*cos(t),6.07*sin(t),z+10.34)],.167,'cs_amber',7)
            _lantern(o,5.92*cos(t),5.92*sin(t),z-1.09,1.53,'cs_dawn',z+.73)
            o.rod((4.63*cos(t),4.63*sin(t),z+.66),(5.92*cos(t),5.92*sin(t),z+.73),.157,'cs_lacquer',7)
    for r,q in ((4.3,1.66),(4.84,3.29),(4.81,6.98),(4.18,8.27)):
        o.band(0,0,z+q,r+.124,.25,.138,'cs_amber',24)
    o.lathe(0,0,[(6.69,z+10.23),(5.03,z+10.49),(2.76,z+11.55),(.53,z+13.71)],'cs_glaze',12)
    for j,t in enumerate(seq(12)):
        o.line([(6.69*cos(t),6.69*sin(t),z+10.24),(5.05*cos(t),5.05*sin(t),z+10.53),
            (2.77*cos(t),2.77*sin(t),z+11.58),(.53*cos(t),.53*sin(t),z+13.72)],.128,'cs_amber',6)
    o.band(0,0,z+10.13,6.77,.39,.227,'cs_amber',12)
    o.rod((0,0,z+12.24),(0,0,z+16.33),.313,'cs_amber',9,.083)
    o.orb(0,0,z+14.03,.683,.683,.861,'cs_pearl',14,7)
    o.finish()


def _spring(c,x,y):
    # A terraced cloud forest enclosed by the high timber loop. The low
    # crossing remains open on its west side, with no piers on the exit trail.
    rng=Random(3782)
    o=Work(c,'Pine basin • columnar stone steps',x,y)
    def tor(u,v,w,d,z,seed):
        n=8;rot=seed*.627;layer=[]
        for a,b,s in [(1.,0.,0),(.941,.337,1),(.78,.714,2),(.61,.998,3)]:
            row=[]
            for j,t in enumerate(seq(n)):
                g=1+.091*cos(3*t+rot)
                row.append((u+w*(g*a*cos(t+rot)+.032*s),v+d*(g*a*sin(t+rot)+.023*s),
                            z*b*(1+.034*sin(3*t+rot))))
            layer.append(row)
        for j in range(3):
            for i in range(n):
                k=(i+1)%n
                tint=('cs_blue','slate','cs_glaze','stone')[(seed+i//3+j//2)%4]
                o.form([layer[j][i],layer[j][k],layer[j+1][k],layer[j+1][i]],[(0,1,2,3)],tint)
        o.form(layer[-1],[tuple(range(n))],'leaf' if seed%3 else 'leaf_light')
        for j in range(3):
            r=.29*w;dx=.37*w*cos(j*2.094);dy=.377*d*sin(j*2.094)
            o.orb(u+dx,v+dy,z*.991,r,r,.411*r,'grass_dark' if j%2 else 'leaf',8,4)
    for i,s in enumerate([(-9,4.76,3.92,4.13,6.3),(-7.11,9.1,4.41,3.87,10.9),(-3.87,10.87,3.28,3.29,14.4),
            (.84,10.92,4.38,3.86,15.9),(3.69,9.31,3.14,3.89,12.71),(6.23,8.57,3.93,4.43,8.9),
            (8.77,5.3,4.3,4.42,9.85),(10.68,2.37,3.42,3.63,6.13),(-4.98,4.92,2.76,3.76,8.33),
            (5.31,3.08,3.54,3.66,7.38),(-7.21,-.16,2.13,2.24,4.43),(5.44,-1.93,2.6,2.7,4.29)]):
        tor(*s,i)
    pool=[(1.12+9.34*cos(t)*(1+.149*cos(3*t)), -7.34+6.74*sin(t)*(1+.13*sin(2*t+.74))) for t in seq(40)]
    o.extrude(pool,.0,.259,'water_deep','xy')
    o.extrude([(u*.946,-7.34+(v+7.34)*.91) for u,v in pool],.24,.305,'water','xy')
    for i,(u,v) in enumerate(pool):
        if v<-2.71:
            s=rng.uniform(.38,.77)
            o.orb(u,v,.344,1.38*s,.91*s,.72*s,('stone','cs_tea','slate','grass_dark')[i%4],7,4,.317*i)
    for i,t in enumerate(seq(13)):
        a=t*2.9
        u=1+4.76*cos(a);v=-7.56+3.68*sin(a)
        o.line([(u+1.38*cos(a+q*.25),v+.78*sin(a+q*.25),.313) for q in range(8)],.027,'mint',5)
    o.finish()
    o=Work(c,'Pine basin • stepped ribbon cascade',x,y)
    lip=[(.61,10.01,15.68,1.41),(.49,8.37,15.69,1.68),(.39,7.37,14.49,1.74),
        (.06,6.19,10.16,1.62),(-.18,4.92,9.51,2.13),(-.32,3.97,9.11,2.66),
        (-.41,2.57,5.21,2.89),(-.35,1.24,4.94,3.24),(-.26,.54,4.46,3.71),
        (-.66,-1.57,1.33,3.24),(-.81,-2.19,.57,3.66),(-.93,-4.19,.327,4.51)]
    for i,((u,v,z,w),(a,b,d,f)) in enumerate(zip(lip,lip[1:])):
        o.extrude([(u-w,v),(a-f,b),(a+f,b),(u+w,v)],.0,max(.021,d-.31),'slate','xy')
        for k in range(19):
            def p(j,Q):
                g,r,s,t=Q;v0=j/19
                return (g+t*(v0*2-1),r-.08*cos(11*v0+.21*i),s+.044*sin(31*v0+i*.41))
            o.form([p(k,lip[i]),p(k,lip[i+1]),p(k+1,lip[i+1]),p(k+1,lip[i])],[(0,1,2,3)],('water','water','cs_celadon','water','cs_sky')[(k+i//3)%5])
        if i in (3,6,9,10):
            for k in range(11):
                t=.29+rng.random()*.261
                o.orb(a+f*(k/5-1),b-.27*rng.random(),d,t*1.25,t,t*.66,'cs_china' if k%3 else 'cs_moon',7,4)
    for k in range(17):
        q=k/8-1
        pts=[(u+w*q,v-.109,z+.089+.04*sin(q*7+t)) for t,(u,v,z,w) in enumerate(lip)]
        o.line(pts,.035+.024*rng.random(),'cs_moon' if k%4==0 else 'mint',5)
    o.finish()
    o=Work(c,'Pine basin • fine needled firs',x,y)
    for i,(u,v,z,h) in enumerate([(-9.27,5.1,5.99,4.61),(-3.87,10.77,13.91,4.9),(4.16,9.5,12.36,3.86),
            (8.32,5.14,9.31,5.07),(9.53,5.21,9.28,2.81),(10.94,2.11,5.63,4.31),(-6.86,.07,4.03,4.65),
            (-11.51,9.02,0,7.76),(-15.81,3.99,0,7.44),(-11.69,-3.31,0,6.11),
            (-12.37,-7.14,0,5.42),(13.86,6.14,0,7.79),(13.04,-1.81,0,8.26),(11.7,-8.99,0,6.64),
            (-7.42,-12.41,0,5.29),(-4.81,-15.37,0,5.18),(8.75,-13.73,0,5.28)]):
        o.rod((u,v,z),(u,v,z+h*.71),.041*h,'wood',7,.021*h)
        for j in range(4):
            z0=z+h*(.19+.186*j);r=h*(.244-.036*j)
            o.rod((u,v,z0),(u,v,z0+.367*h),r,('cs_moss','leaf','grass_dark','leaf_light')[(j+2*i)%4],9,.013)
            for t in seq(3):
                a=t+.38*j
                o.rod((u+.65*r*cos(a),v+.65*r*sin(a),z0-.031*h),(u,v,z0+.233*h),.411*r,'cs_moss',7,.067)
    o.finish()


def _flanking_gardens(c):
    rng=Random(6804)
    def cedar(x,y,h,i,a):
        o=Work(c,'Cypress alcove • layered canopy',x,y,0,a)
        t1=rng.random();peak=.881+.085*t1
        stem=[(0,0,0),(-.015*h,.007*h,.24*h),(.026*h,.019*h,.477*h),(.07*h,0,peak*h)]
        o.line(stem,.032*h,'wood',7)
        for j in range(6):
            w=1-j/8.21;t=2.33*j+t1
            u=(.041+.106*w*cos(t))*h;v=.134*h*w*sin(t);z=h*(.376+j*.094)
            q=(u,v,z)
            o.rod(stem[1 if j<3 else 2],q,.021*h,'wood',7,.009*h)
            r=.103*h*(.84+w*.32)
            shade=(('leaf_light','leaf','cs_moss'),('flower','cs_silk','cs_lotus'),('grass_dark','cs_moss','leaf'))[i]
            o.orb(*q,1.173*r,.922*r,1.45*r,shade[j%3],8,5,t)
            o.orb(u*.96,v*.96,z+.107*h,.81*r,.87*r,1.29*r,shade[(j+1)%3],8,4,t)
        o.orb(.064*h,0,peak*h,.113*h,.103*h,.169*h,shade[1],9,5)
        for k in range(4):
            t=k*1.728+t1;s=rng.uniform(.477,.839)
            o.orb(1.08*cos(t),.74*sin(t),.437,s,s*.889,s*.77,'cs_moss' if k%2 else 'leaf_light',7,4,t)
        o.finish()
    # Height and spacing rise and fall in clumps between the facades.
    pockets=[(546.73,-125.37,7.8),(545.32,-130.31,6.3),(546.29,-143.61,8.4),(546.67,-148.96,7.57),(548.12,-155.12,6.7),
        (593.32,-121.43,8.91),(595.36,-125.01,6.8),(592.96,-130.63,9.15),(593.81,-143.74,6.94),(592.74,-151.41,6.43),
        (592.53,-155.36,7.72),(608.69,-147.88,9.11),(608.31,-157.71,7.86),(611.24,-136.86,6.78),
        (744.79,-117.48,6.66),(744.18,-103.13,7.91),(744.81,-93.37,6.06),(762.59,-123.7,8.21),(762.28,-133.07,6.81),
        (761.49,-139.82,7.44),(761.77,-145.11,9.71),(759.33,-153.81,6.48),(762.57,-159.13,6.21),
        (809.5,-128.18,8.81),(810.21,-134.46,6.39),(810.22,-142.14,7.31),(809.07,-150.42,6.66),
        (547.89,-195.23,6.12),(545.84,-205.12,8.39),(545.22,-214.65,7.1),(545.21,-228.17,6.86),
        (594.44,-194.23,7.17),(594.18,-198.92,8.48),(591.48,-211.81,6.64),(591.33,-217.43,7.14),(591.44,-223.76,6.5),
        (608.24,-225.74,6.73),(609.14,-222.61,5.56),(611.32,-216.2,5.28),(665.19,-209.21,7.96),(664.01,-214.69,6.87),
        (665.13,-224.76,7.27),(682.31,-211.11,7.08),(681.43,-221.49,7.41),(682.62,-231.26,6.92),
        (748.64,-201.66,6.03),(749.31,-207.78,5.34),(762.81,-204.21,8.71),(762.69,-212.23,8.04),
        (763.93,-222.91,5.83),(763.86,-228.29,6.7),(808.36,-196.74,5.43),(809.63,-206.07,5.67),
        (809.54,-213.15,6.32),(809.43,-224.63,5.15),(548.21,-277.47,8.41),(546.39,-287.53,7.01),(547.89,-302.47,7.19),
        (554.22,-310.57,8.46),(562.77,-311.39,6.81),(551.62,-314.81,7.12),(653.17,-314.91,7.61),(661.24,-310.84,7.53),
        (662.91,-303.41,9.94),(664.31,-298.18,6.89),(808.58,-312.53,5.64),(808.39,-271.35,6.02),(767.61,-262.8,6.87)]
    for i,(x,y,h) in enumerate(pockets):
        cedar(x,y,h,(0,2,2,1,0,0,2,0,1)[i%9],i*.78+.33)
    # Low fern islands sit in front of the gaps, without blocking the footpath.
    for i,(u,v,w,d,a) in enumerate([(593.69,-126.1,13.38,2.91,1.701),(546.01,-146.3,8.51,2.91,1.49),
            (761.46,-140.14,12.7,2.72,-1.51),(591.54,-217.27,12.86,3.,1.48),(665.1,-215.37,12.33,2.69,1.52),
            (682.14,-223.01,10.41,3.12,-1.64),(764.02,-226.76,8.05,2.14,1.46),(548.61,-303.41,14.64,4.6,1.18),
            (662.92,-300.81,11.91,3.51,-1.39)]):
        _leafbed(c,u,v,w,d,a,rng,i+2)


def _pine_trail(c,knots):
    # Fillet the two bends as quadratic splines, preserving the exit tangents.
    a,b,d,e=(Vector(v) for v in knots)
    def fillet(l,q,r,w):
        p=q+(l-q).normalized()*w;u=q+(r-q).normalized()*w
        return [(1-f)**2*p+2*f*(1-f)*q+f*f*u for f in (j/9 for j in range(10))]
    route=[a]+fillet(a,b,d,3.6)+fillet(b,d,e,4.23)+[e]
    path_strip('Exit trail',route,5.86,.133,'limestone',c)
    o=Work(c,'Pine trail • copper skirtings',644,-119)
    for s in (-1,1):
        lane=[]
        for i,p in enumerate(route):
            t=(route[min(len(route)-1,i+1)]-route[max(0,i-1)]).normalized()
            lane.append((p.x-s*2.69*t.y-644,p.y+s*2.69*t.x+119,.147))
        o.line(lane,.071,'cs_honey',6)
    o.finish()
    mid=(b+d)*.5;a1=atan2(d.y-b.y,d.x-b.x)
    o=Work(c,'Pine trail • moonstone portal',mid.x,mid.y,0,a1-pi/2)
    for side in (-1,1):
        u=3.61*side
        o.pier(u,0,.041,3.71,.37,'cs_glaze')
        o.rod((u,0,.36),(u,0,1.37),.54,'cs_cinnabar',10,.493)
        for z in (.39,1.22,3.09):o.band(u,0,z,.584,.26,.103,'cs_amber',10)
        for v in (-1.12,1.12):
            o.rod((u,v,.23),(u,0,2.76),.141,'cs_glaze',7)
        _lantern(o,side*2.38,0,4.63,1.45,'cs_orange',6.22)
        _pot(o,side*4.19,-1.14,.07,1.3)
    for r,f,col in ((3.24,.143,'cs_amber'),(3.67,.326,'cs_glaze'),(4.03,.156,'cs_amber')):
        _hoop(o,0,0,3.51,r,f,col,32,'Y',0,pi)
    for j in range(17):
        t=pi*j/16;u=3.686*cos(t);h=3.51+3.686*sin(t)
        for v in (-.328,.328):o.orb(u,v,h,.123,.091,.156,'cs_pearl',8,4)
    for a0 in seq(6):
        _wing_leaf(o,(0,0,7.34),(1.83*cos(a0),.86*sin(a0),8.6+.48*sin(a0*3+.4)),
            (.739*cos(a0),.319*sin(a0),7.67),.431,'cs_flax','cs_glaze',(0,-1,0),.173,.043)
    o.orb(0,0,8.34,.521,.521,.437,'cs_dawn',10,5)
    o.finish()
    # The millbank terraces nest inside the loop and remain physically separate
    # from the track, queue and support frames.
    rng=Random(29623)
    for n,(x,y,sz) in enumerate(((636.44,-108.66,1.11),(656.17,-130.91,.91))):
        o=Work(c,'Pine trail • layered granite and flowering pear',x,y)
        for i,(u,v,r,h) in enumerate([(0,2.11,3.06,8.81),(-3.18,1.37,2.41,6.68),(-4.56,-.19,2.137,3.6),
                (2.66,.35,2.11,5.43),(.36,-1.58,2.47,4.19),(3.49,-2.52,1.27,2.16),(-2.18,-2.47,1.68,3.17)]):
            u*=sz;v*=sz;h*=sz;r*=sz
            levels=[(0,1),(.31,.947),(.79,.731),(1.,.613)]
            rings=[]
            for f,k in levels:
                rings.append([(u+r*(k*cos(t+i*.483)+.063*f),v+.88*k*r*sin(t+i*.483),h*f*(1+.087*cos(3*t+i))) for t in seq(7)])
            for j in range(3):
                for k in range(7):
                    a=rings[j];b=rings[j+1];q=(k+1)%7
                    o.form([a[k],a[q],b[q],b[k]],[(0,1,2,3)],('stone','cs_tea','slate','cs_moss')[(i+j+k//3)%4])
            o.form(rings[-1],[tuple(range(7))],'leaf')
            for j in range(6):
                t=j*2.22;w=.153*r+rng.random()*.246
                o.orb(u+.54*r*cos(t),v+.41*r*sin(t),h*.985,w*1.28,w,.747*w,
                    ('leaf_light','leaf','cs_lotus','grass_dark')[(i+j)%4],7,4,t)
            if i in (0,1,3,6):
                z=h*.89;k0=(5.211 if i==0 else 3.27)*sz
                o.rod((u,v,z),(u+.471,v+.12,z+.71*k0),.041*k0,'wood',7,.019*k0)
                for j in range(5):
                    t=2.43*j+.44*n;rad=1-.13*j
                    p=(u+.362+k0*.266*rad*cos(t),v+.21*k0*rad*sin(t),z+(.433+.115*j)*k0)
                    o.rod((u+.242,v,z+.327*k0),p,.025*k0,'wood',7,.012*k0)
                    for k in range(3):
                        sx=.172*k0*(1-.125*k)
                        o.orb(p[0]+(k-1)*sx*.48,p[1],p[2]+.19*k,sx*1.64,sx*1.17,sx*.78,('flower','cs_lotus','cs_silk')[k] if (i+n)%3==0 else ('grass_dark','cs_moss','leaf')[k],9,5,t)
        for j in range(15):
            t=j*2.46
            r=5.1+.69*sin(t*2.21);u=r*cos(t)*sz;v=.73*r*sin(t)*sz
            o.orb(u,v,.52,.99,.77,.594,'grass_dark' if j%2 else 'leaf',7,4,t)
            o.orb(u+.13,v+.17,.937,.365,.341,.331,'cs_lotus' if j%3 else 'cs_flax',7,4)
        o.finish()
