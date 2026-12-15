"""Guest circulation retrofit for the Lucent venues, in real world metres.

Run build() once after zone_interiors, before the surface pass. Each element
belongs to its host. No external objects, animation edits or camera changes.
"""
from math import ceil, hypot
import bpy
from zone_interiors import _Kit

REV='lucent-circulation-1'

def _floor(b,u,v,w,d,top,m='wood',z=.164):
    b.cube(u,v,(top+z)*.5,w,d,top-z,m)

def _rail(b,pts,coat='darkwood',height=.94,spacing=1.27):
    """Posts, continuous brass grip and intermediate painted rail."""
    for p,q in zip(pts,pts[1:]):
        n=max(1,ceil(hypot(q[0]-p[0],q[1]-p[1])/spacing))
        for j in range(n):
            x,y,z=[p[i]+j*(q[i]-p[i])/n for i in range(3)]
            b.post(x,y,z-.064,.037,height+.064,coat,7)
            b.post(x,y,z-.024,.065,.076,'brass',8)
        for lift,r,m in ((height,.042,'brass'),(.45*height,.028,coat)):
            b.rod((p[0],p[1],p[2]+lift),(q[0],q[1],q[2]+lift),r,m,7)
    x,y,z=pts[-1]
    b.post(x,y,z-.064,.037,height+.064,coat,7)
    b.post(x,y,z-.024,.065,.076,'brass',8)

def _aisles(c,cinema):
    # The original seats are on 0.029 m carpeted decks, NOT at the podium
    # substrate top. The stair plane meets each of these exactly.
    n,rows,pitch,rise,Y=((13,14,1.48,.170,4.) if cinema else
                          (18,17,1.37,.156,7.1))
    x,y=c['anchor_x'],c['anchor_y']
    carpet=('teal' if cinema else bpy.data.materials.get('LYT_lucent_dark_velvet') or 'red')
    start=Y+pitch/2
    rear=start-rows*pitch
    high=.232+rows*rise
    edge=n*.93+2.16
    outside=edge+2.18
    back=rear-1.54
    for s in (0,-1,1):
        u=s*(edge+1.09); w=2.88 if not s else 2.18
        b=_Kit(c,'ACCESS | Stalls | aisle '+str(s),x,y)
        for j in range(rows):
            v=Y-j*pitch;z=.232+(j+1)*rise
            _floor(b,u,v,w,pitch,z-.018,'darkwood')
            b.cube(u,v,z-.009,w,pitch-.004,.018,carpet)
            b.cube(u,v+pitch/2-.035,z+.003,w-.026,.056,.006,'brass')
            for d in (-1,1):
                a=u+d*(w/2-.122)
                b.cube(a,v,z+.004,.035,pitch-.035,.008,'gold')
                b.cube(a,v+.236,z+.011,.078,.158,.012,'light')
        # Transition from ground to the first carpeted tread.
        _floor(b,u,start+.158,w,.316,(.17+.232+rise)/2,'wood')
        b.cube(u,start+.285,(.17+.232+rise)/2+.003,w-.032,.041,.006,'brass')
        if s:
            _rail(b,[(s*(outside-.075),start-(.1+j)*pitch,.232+(j+1)*rise)
                     for j in range(rows)]+[(s*(outside-.075),back,high)])
        # Direct lobby flight to the rear cross-passage; doors stay at grade.
        depth=.328
        for j in range(rows-1):
            v=back-(j+.5)*depth
            z=.17+(high-.17)*(rows-1-j)/rows
            _floor(b,u,v,w,depth,z-.014,'darkwood')
            b.cube(u,v,z-.007,w,depth-.003,.014,carpet)
            b.cube(u,v-depth/2+.035,z+.003,w-.018,.045,.006,'brass')
            for t in (-1,1):
                b.cube(u+t*(w*.5-.12),v,z+.006,.055,.148,.012,'light' if not j%3 else 'gold')
        for d in (-1,1):
            a=u+d*(w*.5-.073)
            _rail(b,[(a,back+.051,high),(a,back-(rows-1)*depth+.072,.17+(high-.17)/rows)])
        o=b.done();o['finished_rise_m']=rise;o['row_accesses']=rows
    b=_Kit(c,'ACCESS | Stalls | rear crossover',x,y)
    _floor(b,0,rear-.77,2*outside,1.54,high-.02,'darkwood')
    b.cube(0,rear-.77,high-.01,2*outside,1.54,.02,carpet)
    for s in (-1,1):
        _rail(b,[(s*1.38,back+.045,high),(s*(edge+.062),back+.045,high)],height=1.066)
        b.cube(s*(edge+1.38)/2,back+.065,high+.192,edge-1.38,.079,.376,'wood')
    b.done()
    c['stall_rows']=rows;c['stall_seats']=rows*n*2
    c['stall_top_m']=round(high,4);c['aisle_count']=3
    c['rear_crosswalk_m']=1.54

def _upper(c):
    # The old straight stair was partly enclosed in each solid corner tower.
    # Reuse its 22 isolated timber cubes (last in each original gallery mesh)
    # for the first part of a transverse split flight, well clear of the towers.
    old=[o for o in c.objects if o.name.startswith('Gilded boxes | raised side galleries')]
    if len(old)!=2:raise RuntimeError('Expected the two original Lucent galleries')
    used=set();x,y=c['anchor_x'],c['anchor_y']
    top=5.1;run=.34;dz=(top-.17)/30;cy=-24.45;width=2.16
    for o in old:
        vv=o.data.vertices
        s=1 if vv[-1].co.x>0 else -1
        if s in used:raise RuntimeError('Duplicate opera side')
        used.add(s)
        b=_Kit(c,'ACCESS | Opera | divided stairs and continuous gallery '+str(s),x,y)
        for j in range(30):
            u=18.15+run*(j+.5)+(1.4 if j>=15 else 0);zz=.17+(j+1)*dz
            if j<22:
                base=len(vv)-22*8+j*8
                for k in range(8):
                    p=vv[base+k];a,v,z=p.co
                    if abs(abs(a-33*s)-2.5)>.01 or abs(abs(v+31-.47*j)-.235)>.01:
                        raise RuntimeError('Unexpected original gallery tread layout')
                    p.co=(s*u+(.5*run if a>33*s else -.5*run),
                          cy+(.5*width if v>-31+.47*j else -.5*width),
                          zz if k>=4 else .164)
            else:_floor(b,s*u,cy,run,width,zz)
            b.cube(s*(u-.138),cy,zz+.004,.045,width-.047,.008,'brass')
            for d in (-1,1):
                b.cube(s*u,cy+d*.951,zz+.005,.204,.046,.01,'light' if not j%3 else 'gold')
        o.data.update()
        _floor(b,s*23.95,cy,1.4,width,.17+15*dz,'darkwood')
        for d in (-1,1):
            v=cy+d*1.019
            _rail(b,[(s*18.209,v,.17+dz),(s*23.18,v,.17+15*dz),
                     (s*24.669,v,.17+15*dz),(s*29.705,v,top)],spacing=.68)
        # Landing to first box; old boxes used to be separated by four 83 cm slots.
        _floor(b,s*30.55,-23.21,1.6,4.64,top,'darkwood',4.52)
        for v in (-25.312,-21.07):
            b.post(s*31.083,v,.17,.152,4.37,'wood',10)
            b.post(s*31.083,v,4.198,.214,.349,'brass',10)
        _rail(b,[(s*29.71,-25.469,top),(s*31.28,-25.469,top),(s*31.28,-20.944,top)])
        _rail(b,[(s*29.71,-23.431,top),(s*29.814,-20.944,top)])
        for i in range(4):
            v=-18+6.61*(i+.5)
            _floor(b,s*33,v,13.73,.83,top,'darkwood',4.36)
            b.cube(s*26.2,v,5.84,.65,.844,1.53,'wood')
            b.cube(s*26.2,v,6.64,.73,.832,.15,'gold')
        for a,bx in ((26.407,29.802),(31.303,39.752)):
            _rail(b,[(s*a,-20.83,top),(s*bx,-20.83,top)],height=1.14)
        _rail(b,[(s*39.79,-20.827,top),(s*39.79,11.24,top),(s*26.387,11.24,top)],height=1.14)
        b.cube(s*32,-4.78,5.109,2.78,31.945,.018,'red')
        for d in (-1,1):
            b.cube(s*(32+d*1.288),-4.78,5.122,.044,31.924,.009,'gold')
        b.done()
    c['linked_box_count']=10;c['upper_box_seats']=40;c['box_level_m']=top
    c['gallery_risers_each_side']=30

def _arcade(c):
    x,y=c['anchor_x'],c['anchor_y'];level=2.675
    for s in (-1,1):
        for i in range(3):
            b=_Kit(c,'ACCESS | VR | paired boarding run '+str((s,i)),x+s*31,y-10+i*10)
            # East/west seats use separate runs flanking the stationary central
            # hoop: its 120 mm radius never intrudes into the two clear ways.
            for d in (-1,1):
                u=d*.91;run=.298
                for j in range(14):
                    v=1.135+(j+.5)*run
                    z=level-j*(level-.17)/14
                    _floor(b,u,v,1.35,run,z,'navy')
                    b.cube(u,v+.123,z+.003,1.294,.037,.006,'brass')
                    b.cube(u+d*.539,v,z+.003,.048,.172,.006,'light' if not j%3 else 'teal')
                _rail(b,[(d*1.528,1.177,level),(d*1.528,1.135+13.23*run,.17+(level-.17)/14)],
                      'teal',.868,.52)
                # Recessed hinge shoes make the fixed boarding deck visually
                # meet both side rings without crossing a seat or the stairs.
                b.rod((d*1.85,0,2.528),(d*2.947,0,2.528),.115,'brass',9)
                b.post(d*.9,0,.677,.177,1.719,'slate',10)
            b.done()
    c['vr_pods_with_stairs']=6;c['vr_seat_deck_m']=level

def build():
    """Works on the full park and on separately loaded host collections."""
    done=[]
    for key in ('lucent-opera','lucent-orrery','lucent-arcade'):
        c=bpy.data.collections.get('asset__'+key)
        if not c or c.get('guest_circulation')==REV:continue
        if key=='lucent-arcade':_arcade(c)
        else:
            _aisles(c,key=='lucent-orrery')
            if key=='lucent-opera':_upper(c)
        c['guest_circulation']=REV
        done.append(key)
    return done
