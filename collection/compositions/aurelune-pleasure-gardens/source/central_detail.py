"""Detail pass for the original Meridian Walk architecture.

Additive only. All ornament, boatside fixtures and service props are permanently
owned by the corresponding venue. No bonus facility IDs or external parenting.
build() may be called before or after the motion pass. Metres, Z up.
"""
from math import pi,cos,sin,sqrt
from random import Random
import bpy
from zone_central import _Part,_xy,_angles,_sign

T=2*pi
REV='meridian-craft-1.0'

def _pendant(p,x,y,h,r):
    """Bronze six-facet cage with opaline diffuser. h is the chain attachment."""
    p.prof('brass',x,y,[(h-r*.43,r*.85),(h-r*.23,r*.69),(h,r*.17)],6,pi/6)
    p.prof('light',x,y,[(h-1.93*r,.39*r),(h-1.62*r,.68*r),(h-.39*r,.678*r)],6,pi/6)
    p.prof('ink',x,y,[(h-2.134*r,r*.16),(h-1.826*r,r*.457),(h-1.57*r,.736*r)],6,pi/6)
    for a in _angles(6,pi/6):
        p.P('copper',_xy(x,y,.693*r,a,h-r*1.69),_xy(x,y,.704*r,a,h-r*.326),.059*r,5)
    p.R('gold',x,y,h-r*.414,r*.823,.061*r,6)
    p.orb('gold',x,y,h-r*2.159,.15*r,n=8,rings=4)

def _folded_banner(p,x,y,h,main):
    # A curved plane with physical edge trims and a double-point swallow tail.
    def at(u,v,dy=0):
        return (x+(u-.5)*2.23,
                y-.193*sin(pi*v)-.073*cos(3*pi*u+.8*v)*sin(pi*v)+dy,
                h-v*(3.878+abs(2*u-1)*.758))
    p.P('brass',(x-1.357,y,h+.053),(x+1.357,y,h+.053),.082,9)
    for d in (-1,1):
        p.P('copper',(x+d*.668,y,h+.053),(x+d*.668,y+1.748,h+.053),.093,8)
        p.P('brass',(x+d*.668,y,h+.053),(x+d*.668,y+1.086,h-.835),.061,7)
        p.orb('gold',x+d*1.374,y,h+.053,.144,n=8,rings=5)
    for i in range(14):
        # The visible surface faces south; a copper binding closes each seam.
        p.strip('gold' if i in (1,12) else main,
                [[at(u,v/9) for u in (i/14,(i+1)/14)] for v in range(10)])
    for u in (0,1):
        p.pipe('brass',[at(u,v/10,-.01) for v in range(11)],.043,5)
        xx,yy,z=at(u,1)
        p.prof('gold',xx,yy,[(z-.351,.084),(z-.214,.059),(z-.135,.091),(z,.024)],7)
    p.pipe('gold',[at(u/14,1,-.021) for u in range(15)],.052,6)
    # Sewn star motif follows the waving banner instead of hovering above it.
    def motif(dx,dz):return at(.5+dx/2.23,(1.913-dz)/(3.878+abs(dx/1.115)*.758),-.035)
    p.pipe('ivory',[motif(.666*cos(a),.666*sin(a)) for a in _angles(24)],.038,5,True)
    p.pipe('gold',[motif(.451*cos(a),.451*sin(a)) for a in _angles(20)],.04,6,True)
    face=[motif(r*cos(i*pi/8),r*sin(i*pi/8)) for i,r in enumerate([.818,.209,.396,.209]*4)]
    p.raw('cream',face+[motif(0,0)],[(i,(i+1)%16,16) for i in range(16)])
    p.P('gold',motif(0,-.78),motif(0,-1.47),.031,5)
    p.P('gold',motif(0,.78),motif(0,1.47),.031,5)

def _trough(p,x,y,w,d,z=.153):
    """Low faience welcome planter. Small flowers are modeled rosettes."""
    p.B('sandstone',x,y,z+.15,w,d,.30)
    p.B('jade',x,y,z+.471,w-.12,d-.105,.404)
    p.B('brass',x,y,z+.671,w+.062,d+.083,.08)
    p.B('ivory',x,y,z+.741,w+.101,d+.125,.093)
    p.B('grass_dark',x,y,z+.813,w-.134,d-.12,.147)
    rng=Random(round(x*38))
    for i in range(13):
        xx=x+(i/12-.5)*(w-.68);yy=y+rng.uniform(-.224,.224)
        p.orb('leaf' if i%3 else 'leaf_light',xx,yy,z+.961,.44,.53,.391,7,4)
        for b in (-1,1):
            tx=xx+rng.uniform(-.19,.19);ty=yy+.261*b
            tz=z+rng.uniform(1.259,1.668)
            p.P('grass_dark',(xx,yy,z+1.07),(tx,ty,tz),.024,5)
            color=('rose','cream','peach','coral','flower')[(i+b)%5]
            for a in _angles(5,pi*i/5):
                p.orb(color,tx+.116*cos(a),ty+.116*sin(a),tz+.069*sin(a),.105,.085,.126,5,3)
            p.orb('gold',tx,ty-.033,tz,.077,n=6,rings=3)

def _entry(c):
    p=_Part()
    for side in (-1,1):
        x=side*13.02
        _trough(p,x,-5.421,5.348,1.772)
        # Stepped upper stone galleries and thin clock flutes.
        for z,w,d,h,mat in [(15.421,6.36,7.566,.153,'sandstone'),
                              (15.772,5.978,7.327,.16,'cream'),(20.319,6.261,7.414,.181,'gold'),
                              (20.533,6.46,7.537,.24,'limestone')]:
            p.B(mat,x,0,z,w,d,h)
        for s in (-1,1):
            u=x+2.64*s
            p.prof('cream',u,-3.575,[(15.55,.249),(15.972,.261),(16.027,.153),(19.965,.153),
                                        (20.227,.248),(20.361,.255)],8,pi/8)
            for z in (16.01,19.933):p.C('brass',u,-3.575,z,.211,.144,8)
            p.B('brass',x+1.456*s,-3.829,8.008,.149,.138,12.894)
            p.B('cream',x+1.639*s,-3.841,8.041,.136,.132,12.809)
            for j in range(11):
                # Dressed stone courses beside the tall blue-green cartouche.
                p.B('sandstone',x+s*2.054,-3.773,2.134+j*1.114,.69,.057,.061)
        for a in _angles(12,pi/12):
            p.orb('gold',x+2.482*cos(a),-3.703,18.08+2.482*sin(a),.066,n=7,rings=4)
        # Weather-vane shafts over each cupola stay modest in the long view.
        p.C('copper',x,0,31.897,.067,1.632,8)
        p.P('gold',(x-1.063,0,32.196),(x+1.063,0,32.196),.061)
        p.orb('brass',x,0,32.724,.173,n=10,rings=5)
        p.star('gold',x+side*1.04,-.005,32.197,.394,4,0,'Y',.39,.068)
        for j in (-1,1):p.P('gold',(x-side*.601,0,32.196),(x-side*1.177,0,32.196+j*.285),.062)
        # Double brackets and opaline lanterns are mounted on the true jambs.
        for wing in (-1,1):
            xx=x+wing*2.631
            p.pipe('deep_jade',[(xx,-3.707,6.608),(xx,-4.708,6.608),(xx,-4.916,6.42),(xx,-4.916,6.116)],.077,7)
            p.pipe('brass',[(xx,-3.756,5.733),(xx,-4.052,5.811),(xx,-4.383,6.106),(xx,-4.426,6.581)],.061,6)
            _pendant(p,xx,-4.916,6.153,.553)
        # Flat-sided baffles articulate the inside faces of the open main portal.
        for y in (-2.664,0,2.664):
            p.B('sandstone',side*10.142,y,4.041,.121,.395,5.358)
            p.B('jade',side*10.061,y,4.056,.098,.183,4.838)
            for z in (1.554,6.684):p.B('gold',side*10.08,y,z,.167,.515,.158)
        for xx,mat in ((26.75,'terra'),(37.55,'deep_jade')):
            _folded_banner(p,side*xx,-3.574,8.71,mat)
        for i,ax in enumerate((21.35,32.15)):
            xx=side*ax
            p.B('brass',xx,-2.188,8.586,10.91,.295,.122)
            p.B('cream',xx,-2.248,9.081,10.84,.375,.14)
            for j in range(8):
                xx0=xx+(j-3.5)*1.342
                p.P('brass',(xx0,-2.918,9.302),(xx0,-1.131,10.666),.046,5)
            # Star studs in the secondary archivolts.
            for j in range(15):
                a=pi*(j+.5)/15
                p.orb('brass',xx+5.476*cos(a),-2.083,4.65+3.938*sin(a),.112,n=7,rings=4)
            for t in (-1,1):
                p.B('cream',xx+t*2.12,-1.014,.659,.427,.121,.386)
                p.star('gold',xx+t*2.12,-1.091,.63,.175,4,0,'Y',.281,.036)
        for xx in (18.5,24.2,29.3,34.9):
            p.C('brass',side*xx,-2.19,7.807,.041,1.519,7)
            _pendant(p,side*xx,-2.202,6.127,.465)
    # Insets on the soffit keep the through-view legible from the plaza.
    for i in range(21):
        a=pi*(i+.5)/21
        x=10.146*cos(a);z=7.601+7.843*sin(a)
        p.P('sandstone',(x,-1.943,z),(x,1.943,z),.064,6)
        if i%2==0:
            p.P('brass',(x,-.403,z),(x,.403,z),.107,7)
            p.orb('light',x-.039*cos(a),0,z-.039*sin(a),.124,.191,.124,8,4)
    p.put(c,'G04 | Copper clock galleries and twin-gate standards',(0,-360,0))

def _plaza(c):
    p=_Part()
    # A circular entrance anemometer, set flush above the joined stone courses.
    # At z=.205 this clears the .19 m perimeter path without catching a foot.
    z=.204
    for r,w,m in ((8.46,.39,'cream'),(8.163,.127,'jade'),(7.451,.144,'brass'),
                  (7.307,.113,'deep_jade'),(5.15,.097,'jade'),(2.57,.168,'copper')):
        p.arc(m,0,0,z,r,w,0,T,96)
    for j,a in enumerate(_angles(72)):
        p.B('teal' if j%6 else 'copper',7.841*cos(a),7.841*sin(a),z+.004,
            .36 if j%6 else .562,.067 if j%6 else .158,.009,a)
    for j,a in enumerate(_angles(16)):
        # Tapered two-colour wind vanes, with negative space between each.
        def A(r,d,zz=z+.012):return (r*cos(a+d),r*sin(a+d),zz)
        r=7.121 if j%2==0 else 5.204
        p.raw('jade' if j%2==0 else 'sandstone',[A(1.513,0),A(3.312,-.163),A(r,0)],[(0,1,2)])
        p.raw('brass' if j%2==0 else 'ivory',[A(1.513,0),A(r,0),A(3.312,.163)],[(0,1,2)])
        if j%2:
            p.star('teal',*A(6.511,0,z+.013),.466,4,a,depth=.006)
    p.C('deep_jade',0,0,z+.018,1.644,.013,32)
    p.star('gold',0,0,z+.034,1.333,8,0,'Z',.399,.008)
    for s in (-1,1):
        for i in range(6):
            p.B('jade' if i%2 else 'sandstone',s*(11.433+4.688*i),0,z+.002,3.992,.193,.008)
            p.star('copper',s*(13.796+4.688*i),0,z+.009,.532,4,0,'Z',.316,.005)
        for d in (-1,1):
            # Curved edge bands lead ticket queues toward the open centre.
            pts=[(s*(8.847+19.548*j/48),d*(.37+3.848*sin(pi*j/96)),z+.006) for j in range(49)]
            p.pipe('cream',pts,.061,6,False,(0,0,1))
        p.B('gold',s*7.143,10.576,.185,.161,2.419,.023)
    p.put(c,'G05 | Wind-rose pavement and guide inlays',(0,-373,0))

def _bridge(c):
    p=_Part()
    def h(y):return .21+4.795*cos(pi*y/130)**2
    for s in (-1,1):
        # The spine is clear to ±7.2 m: all high details remain on the returns.
        x=s*8.259
        for i in range(52):
            mid=-63.75+i*2.5
            endA=h(mid-1.25);endB=h(mid+1.25)
            def hoop(q,z):
                return (x,mid+q,endA+(endB-endA)*(.5+q/2.5)+z)
            p.pipe('jade',[hoop(-1.218,.791),hoop(-.521,1.183),hoop(0,.834),
                           hoop(.521,.477),hoop(1.218,.791)],.049,5)
            p.pipe('brass',[hoop(-1.218,.791),hoop(-.521,.477),hoop(0,.834),
                            hoop(.521,1.183),hoop(1.218,.791)],.049,5)
            p.orb('gold',*hoop(0,.833),.143,n=7,rings=4)
            if i%3==1:
                q=mid
                p.C('deep_jade',x,q,h(q)+.996,.089,.696,7)
                p.C('gold',x,q,h(q)+1.356,.173,.155,8)
        for i in range(9):
            yy=-60+15*i;z=h(yy)
            p.C('brass',x,yy,z+1.482,.173,.172,9)
            p.C('gold',x,yy,z+4.243,.199,.128,9)
            # Curved crook facing away from pedestrians.
            p.pipe('jade',[(x,yy,z+3.634),(x+s*.274,yy,z+4.011),
                        (x+s*.588,yy,z+4.098),(x+s*.864,yy,z+3.982),
                        (x+s*.944,yy,z+3.809)],.054,6)
            _pendant(p,x+s*.944,yy,z+3.811,.303)
        for j in range(26):
            y=-62.5+5*j
            for d in (-1,1):
                dx=s*(6.679+d*.143)
                p.strip('copper' if d<0 else 'cream',
                        [[(dx+.045,v,h(v)+.037),(dx-.045,v,h(v)+.037)] for v in
                         [y-2.411,y-.89,y+.89,y+2.411]])
            # The escutcheon is in the walkway border, never a raised obstacle.
            p.star('deep_jade',s*7.203,y,h(y)+.073,.358,4,pi/4,depth=.013)
        # Paired cantilever brackets under the parapet on each masonry pier.
        for yy in (-42,-21,0,21,42):
            p.B('cream',s*8.442,yy,h(yy)-.278,1.283,2.142,.532)
            p.B('sandstone',s*8.442,yy,h(yy)-.61,1.104,1.941,.184)
            p.P('copper',(s*8.936,yy,h(yy)-1.106),(s*9.013,yy,h(yy)-1.106),.377,14)
            p.R('gold',s*9.022,yy,h(yy)-1.106,.344,.049,16,'X')
    # Conform small ceramic stars to the bridge profile at the crest.
    for offset in (-30,0,30):
        r=2.227
        for j,a in enumerate(_angles(12)):
            def point(rad,t):
                x=rad*cos(t);y=offset+rad*sin(t)
                return x,y,h(y)+.048
            p.raw('jade' if j%2 else 'sandstone',
                  [point(.311,a),point(.865,a-.171),point(r if j%2 else r*.744,a),point(.865,a+.171)],[(0,1,2,3)])
        p.strip('ivory',[[point(rr,a) for rr in (2.453,2.346)] for a in _angles(48)],True)
        p.C('gold',0,offset,h(offset)+.061,.293,.05,12)
    p.put(c,'L03 | Copper braid, lighthouse crooks and ceramic compass',(0,109,0))

def _shorebird(p,x,y,z,a,scale,head):
    """An original crested egret figurine. Seat the feet on the island terrace."""
    ca=cos(a);sa=sin(a)
    def P(xx,yy,zz):return (x+(xx*ca-yy*sa)*scale,y+(xx*sa+yy*ca)*scale,z+zz*scale)
    def taper(m,sections,n=10):
        # Feet-to-head and beak profiles run in local +X.
        vs=[P(xx,ry*cos(u),zz+rz*sin(u)) for xx,zz,ry,rz in sections for u in _angles(n)]
        fs=[]
        for j in range(len(sections)-1):
            fs.extend((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n))
        fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
        p.raw(m,vs,fs,True)
    for s in (-1,1):
        p.pipe('ink',[P(.16*s,.128*s,0),P(.045*s,.131*s,.334),P(-.119,.117*s,.783)],.029*scale,6)
        for d in (-1,1):
            p.P('brass',P(.16*s,.128*s,.022),P(.16*s+.184,.128*s+d*.078,.019),.019*scale,5)
    taper('ivory',[(-.72,.986,.039,.031),(-.431,.878,.178,.173),
                   (-.165,.829,.27,.263),(.148,.856,.246,.211),(.316,.908,.11,.128)])
    for s in (-1,1):
        for j in range(3):
            p.P('white',P(.156,.181*s,.938-j*.039),P(-.622-.054*j,.104*s,.969-j*.055),(.091-j*.009)*scale,6)
    h=1.506 if head else 1.174
    neck=[P(.222,0,.866),P(.244,0,1.081),P(.079,0,1.285),
          P(.111,0,1.424),P(.25,0,1.508)] if head else [P(.214,0,.851),P(.348,0,1.022),P(.543,0,1.169),P(.612,0,1.166)]
    p.pipe('cream',neck,.087*scale,8)
    dx=.286 if head else .651
    p.orb('white',*P(dx,0,h),.141*scale,.142*scale,.131*scale,10,5)
    beak_end=P(dx+.388,0,h-.044 if head else h-.271)
    p.P('copper',P(dx+.097,0,h),beak_end,.039*scale,6)
    for s in (-1,1):
        p.orb('ink',*P(dx+.067,.116*s,h+.041),.025*scale,n=6,rings=3)
        p.P('cream',P(dx-.057,.068*s,h+.069),P(dx-.319,.06*s,h+.178),.031*scale)

def _islets(c):
    p=_Part();rng=Random(1736)
    for i,t in enumerate((.587,2.392,3.501,5.51)):
        q=1+.054*cos(t*4+.7)+.061*sin(3*t-.3)
        cx=(60*q-17)*cos(t);cy=(51*q-17)*sin(t)
        # Elliptical planting positions stay inside the existing stone silhouette.
        for k in range(15):
            a=T*k/15+.14
            x=cx+5.027*cos(a);y=cy+3.37*sin(a)
            if abs(sin(a))<.383:continue
            p.orb('stone',x,y,1.211,.553,.342,.234,8,4)
            for j in range(4):
                tx=x+rng.uniform(-.214,.214);ty=y+rng.uniform(-.139,.139)
                h=rng.uniform(.66,1.533)
                dx=rng.uniform(-.27,.31);dy=rng.uniform(-.192,.217)
                p.pipe('leaf',[(tx,ty,1.172),(tx+dx*.33,ty+dy*.33,1.178+h*.71),
                               (tx+dx,ty+dy,1.178+h)],.025,5)
                if j%2==0:p.orb('peach' if k%2 else 'cream',tx+dx,ty+dy,1.158+h,.077,.077,.192,6,4)
        s=1 if cx<0 else -1
        _shorebird(p,cx+5.146*s,cy-.792,1.193,pi if s<0 else 0,1.312,True)
        _shorebird(p,cx-5.158*s,cy+.57,1.193,pi if s>0 else 0,1.026,False)
    p.put(c,'L04 | Shore rushes, flower heads and eight sculpted egrets',(0,109,0))

def _boathouse(c):
    for s in (-1,1):
        p=_Part()
        for u in (-1,1):
            for v in (-1,1):
                p.prof('jade',2.617*u,2.028*v,[(.647,.214),(.87,.199),(1.039,.116),
                                             (3.667,.095),(4.046,.231)],8,pi/8)
                p.C('brass',2.617*u,2.028*v,3.576,.167,.137,8)
                p.P('brass',(2.617*u,2.028*v,3.247),(1.711*u,2.028*v,4.001),.066)
                p.P('brass',(2.617*u,2.028*v,3.247),(2.617*u,1.197*v,4.001),.066)
            p.B('darkwood',2.617*u,0,4.108,.217,4.864,.242)
            p.B('darkwood',0,2.028*u,4.108,6.543,.217,.242)
        p.roof('terra' if s>0 else 'deep_jade',0,0,[(4.195,6.91,5.39),(4.388,6.894,5.374),
                                                  (5.195,4.331,3.12),(6.021,1.441,1.024)])
        p.R('gold',0,0,5.998,.887,.106,8,ys=.744)
        for u in (-1,1):
            for v in (-1,1):
                p.pipe('brass',[(u*3.444,v*2.678,4.395),(u*2.173,v*1.568,5.217),
                                (u*.714,v*.51,6.073)],.059,6)
        p.C('brass',0,0,6.604,.06,1.304,9)
        p.orb('gold',0,0,7.299,.125,n=8,rings=4)
        # Destination pennant. Triangles face outward in both directions.
        flag=[(0,0,7.105),(.7*s,-.144,7.23),(1.393*s,.083,7.052),(.708*s,-.144,6.789),(0,0,6.557)]
        p.raw('cream',flag,[(0,4,3,1),(1,3,2)])
        p.B('deep_jade',0,-2.185,3.594,4.138,.211,.874)
        p.B('gold',0,-2.174,3.153,4.211,.226,.084)
        for u in (-1,1):
            _pendant(p,2.271*u,-2.102,4.045,.244)
        # Orange rescue rings and a braided securing line sit outside the deck.
        for dx in (-3.995,4.06):
            p.P('ink',(dx,-2.623,.52),(dx,-2.623,1.891),.065)
            p.P('brass',(dx,-2.623,1.875),(dx,-3.05,1.875),.057)
            p.R('terra',dx,-3.031,1.333,.497,.117,28,'Y')
            for a in _angles(4,pi/4):
                p.pipe('ivory',[(dx+.497*cos(a+b),-3.031,1.333+.497*sin(a+b)) for b in (-.211,0,.211)],.124,7)
        for i in range(3):
            p.R('linen',-4.92,2.069,.705+i*.059,.401-i*.045,.037,18,ys=.698)
        p.put(c,'L05 | Paired skiff check-in shelter and dock fittings',(s*56,105,0))
        _sign(c,'EGRET',s*56,102.679,3.621,.594)

def _case(p,x,y,z,w,d,h,m):
    p.B(m,x,y,z+h/2,w,d,h)
    for s in (-1,1):
        p.B('darkwood',x+s*w*.321,y,z+h/2,.053,d+.047,h+.029)
        p.B('brass',x+s*w*.321,y-d*.5-.034,z+h*.58,.078,.035,.113)
        p.P('ink',(x+s*.156,y,z+h),(x+s*.156,y,z+h+.106),.023,5)
    p.B('copper',x,y-d*.5-.012,z+h*.59,w,.019,.023)
    p.P('darkwood',(x-.165,y,z+h+.126),(x+.165,y,z+h+.126),.026,6)
    p.B('linen',x+.077,y-d*.5-.032,z+h*.39,.112,.031,.161)

def _trolley(c,x,y,rot):
    p=_Part()
    for s in (-1,1):
        for u in (-1,1):
            p.P('ink',(s*.674,u*.265,.611),(s*.674,u*.377,.611),.194,12)
            p.P('gold',(s*.674,u*.332,.611),(s*.674,u*.409,.611),.076,8)
            p.B('brass',s*.661,u*.313,.764,.121,.119,.29)
        p.B('jade',0,s*.383,.932,1.814,.085,.183)
        p.pipe('brass',[(.786,s*.347,.952),(.823,s*.347,1.746),
                       (1.052,s*.347,1.967),(1.22,s*.347,1.969)],.047,6)
    p.P('wood',(1.221,-.389,1.969),(1.221,.389,1.969),.068,7)
    p.B('lightwood',0,0,.929,1.72,.748,.092)
    _case(p,-.261,0,.983,1.054,.577,.466,'terra')
    _case(p,-.314,.011,1.467,.859,.537,.379,'jade')
    _case(p,.494,0,.983,.453,.62,.808,'navy')
    p.put(c,'N05 | Parcel trolley and hand-strapped luggage',(x,y,0),rot)

def _station(c):
    p=_Part();q=_Part()
    for s in (-1,1):
        # Dressed metal drums and seams on the station wings.
        for j in range(12):
            u=-1+2*j/11
            q.P('copper',(s*22+u*11.388,-15.937,6.997),
                (s*22+u*3.548,-14.811,9.145),.061,6)
            q.P('copper',(s*22+u*11.388,15.937,6.997),
                (s*22+u*3.548,14.811,9.145),.061,6)
        for j in range(13):
            u=-1+2*j/12
            for sign in (-1,1):
                q.P('brass',(s*22+sign*11.435,u*15.932,6.981),
                    (s*22+sign*3.571,u*14.789,9.155),.046,6)
        q.B('brass',s*22,-15.994,6.912,22.956,.119,.193)
        q.B('cream',s*22,-15.903,6.612,23,.279,.155)
        for yy in (-13.79,13.79):
            for xx in (s*11.99,s*32.04):
                p.P('copper',(xx,yy,5.264),(xx-s*1.483,yy,6.861),.096,6)
                p.P('jade',(xx,yy,5.442),(xx+s*1.649,yy,6.846),.128,6)
            for k in (-1,1):_pendant(q,s*22+2.411*k,yy,6.713,.419)
        for j in range(7):
            q.orb('light',s*(2.105+j*1.335),-14.752,8.673,.134,n=8,rings=4)
        q.P('copper',(s*8.864,-14.852,8.589),(s*8.864,-14.852,8.222),.076,6)
        # Relief fan beside the clock, with daylight visible between vanes.
        for j in range(3):
            q.pipe('brass',[(s*(3.09+(.069*j)+u*.51),-14.731,11.43-j*.623-.047*u*u)
                             for u in range(7-j)],.086,6)
        q.P('teal',(s*3.109,-14.718,11.459),(s*3.109,-14.718,8.706),.155,7)
        # Enamel route chart with an actual miniature perimeter rail plan.
        xx=s*17.842;yy=-8.063
        for u in (-1,1):
            p.B('jade',xx+u*1.207,yy,1.623,.142,.137,2.551)
            p.B('brass',xx+u*1.207,yy,.477,.434,.464,.179)
        p.B('deep_jade',xx,yy,2.374,2.897,.163,1.886)
        p.B('linen',xx,yy-.088,2.374,2.692,.039,1.684)
        route=[(-1.022,-.375),(-.861,-.551),(.864,-.551),(1.015,-.375),(1.015,.348),
               (.864,.518),(-.861,.518),(-1.022,.348)]
        p.pipe('teal',[(xx+u,yy-.139,2.35+v) for u,v in route],.046,7,True,(0,1,0))
        for dx,dz in ((0,.52),(1.015,0)):
            p.P('terra',(xx+dx,yy-.127,2.35+dz),(xx+dx,yy-.202,2.35+dz),.108,10)
        p.star('gold',xx,yy-.154,2.289,.347,8,0,'Y',.315,.031)
    _trolley(c,26.887,336.059,-.293)
    _trolley(c,-17.416,350.155,.417)
    p.put(c,'N04 | Platform maps, open corner braces and waiting signs',(0,343,0))
    q.put(c,'ROOF_North pavilion standing seams and clock relief',(0,343,0))

# Original vector lettering. No system-font dependency or raster overlay.
_GLYPHS={
    '浮':[
        [(2.1,2.4),(5.25,4.8)],[(1.11,8.932),(4.568,11.11)],[(2.185,21.143),(5.596,15.155)],
        [(21.068,1.422),(15.363,2.592),(8.12,3.36)],
        [(8.83,5.7),(10.31,8.683)],[(13.536,5.176),(14.483,8.116)],[(20.898,4.437),(18.587,8.467)],
        [(8.531,10.68),(20.12,10.68),(14.672,14.362),(14.672,20.529),(14.173,21.768),(11.443,21.552)],
        [(6.964,15.673),(22.186,15.673)]],
    '光':[
        [(11.978,1.2),(11.978,10.269)],[(3.891,3.357),(7.011,7.89)],[(20.14,3.154),(16.721,7.874)],
        [(1.261,10.582),(22.722,10.582)],[(9.278,10.691),(8.915,14.688),(7.56,18.348),(5.424,20.544),(1.813,22.035)],
        [(14.53,10.617),(14.53,19.695),(14.91,21.045),(16.336,21.523),(20.823,21.523),(22.156,20.477),(22.789,17.181)]],
    '天':[
        [(3.797,3.584),(20.463,3.584)],[(1.16,10.091),(22.717,10.091)],
        [(12.059,3.619),(11.971,9.792),(11.169,13.772),(8.93,17.582),(5.327,20.349),(1.664,22.009)],
        [(12.084,10.143),(13.461,13.827),(15.851,17.665),(19.365,20.316),(22.607,21.976)]],
    '轮':[
        [(1.475,5.77),(9.998,5.77)],[(6.334,1.116),(2.053,12.044),(9.98,12.044)],
        [(7.137,8.991),(7.137,22.486)],[(1.055,17.618),(10.558,15.127)],
        [(16.816,1.489),(14.598,5.794),(10.573,10.583)],[(16.816,1.489),(19.252,5.782),(23.111,9.503)],
        [(13.711,10.276),(13.711,20.316),(14.141,21.428),(15.555,21.683),(20.754,21.683),(22.051,20.728),(22.643,17.968)],
        [(21.734,10.995),(16.732,14.589),(13.781,15.71)]]}

def _wheel_sign(c):
    p=_Part()
    # This plate is bolted to the fixed W03 front truss, never to W01.
    y=-11.981;z=13.652
    p.B('deep_jade',0,y,z,13.88,.492,3.248)
    p.B('jade',0,y-.253,z,13.333,.051,2.891)
    for s in (-1,1):
        p.B('gold',0,y-.143,z+s*1.609,14.083,.481,.122)
        p.B('gold',6.976*s,y-.174,z,.125,.436,3.279)
        p.P('brass',(s*5.92,y+.11,z+1.196),(s*5.92,-11.21,14.842),.18)
        p.P('brass',(s*5.92,y+.11,z-1.229),(s*5.92,-11.535,12.357),.18)
        p.star('gold',5.829*s,y-.293,z,.684,4,0,'Y',.365,.091)
        for j in range(3):
            p.P('brass',(7.042*s,y,z+.732-.623*j),((9.82-j*.619)*s,y,z+.887-.492*j),.115)
            p.orb('light',(9.82-j*.619)*s,y,z+.887-.492*j,.157,n=8,rings=4)
    for n,ch in enumerate('浮光天轮'):
        xx=(n-1.5)*2.623
        for line in _GLYPHS[ch]:
            pts=[(xx+(u-12)*.094,y-.335,z+(12-v)*.094) for u,v in line]
            p.pipe('light',pts,.077,7,False,(0,1,0))
            for point in (pts[0],pts[-1]):p.orb('light',*point,.077,n=6,rings=4)
    # Hairline bronze seams and fascia bulbs on twin boarding canopies.
    for s in (-1,1):
        for i in range(18):
            dx=(i-8.5)*1.478
            for v in (-1,1):
                p.P('copper',(dx,s*6.47+v*2.962,6.657),(dx*.917,s*6.47+v*1.042,7.886),.053,6)
            p.orb('light',dx,s*9.431,6.476,.117,n=7,rings=4)
        p.B('brass',0,s*9.411,6.51,27.143,.141,.171)
        for dx in (-11.874,-8.091,8.091,11.874):
            _pendant(p,dx,s*8.297,6.36,.291)
    p.put(c,'W03 | Fixed enamel Chinese marquee and brass eaves',(0,213,0))
    c['entry_legend']='浮光天轮'

def build():
    """Enrich existing collections only; safe to re-run in a review session."""
    result={}
    for slug,fn in (('meridian-gate',_entry),('meridian-public-walk',_plaza),
                    ('starling-pedestrian-bridge',_bridge),('willow-glass-lagoon',_islets),
                    ('swan-skiff-landings',_boathouse),('north-vault-concourse',_station),
                    ('aurelune-celestial-wheel',_wheel_sign)):
        c=bpy.data.collections.get('asset__'+slug)
        if c is None:continue
        if c.get('detail_pass')==REV:continue
        n=len(c.objects);fn(c)
        result[slug]=len(c.objects)-n;c['detail_pass']=REV
    return result

