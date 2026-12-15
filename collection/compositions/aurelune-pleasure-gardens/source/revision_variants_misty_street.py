"""New architectural identities for the four station-front traders.
Apply to a COPY of the validated master. Existing interiors and entrances remain."""
from park_common import *
import math
def build():
 specs=[('mist-paper',139.3,358.55,-4.5,7.25,'paper'),('mist-oven',155.66,357.81,2.4,6.84,'oven'),('mist-tea',176.46,359.21,6.6,7.51,'tea'),('mist-rail',193.62,357.97,-3.1,6.92,'rail')]
 for slug,x,y,deg,H,kind in specs:
  c=bpy.data.collections.get('asset__'+slug)
  if not c or c.get('revision_street_v2'):continue
  ang=math.radians(deg);ca,sa=cos(ang),sin(ang)
  def W(u,v,z):return(x+u*ca-v*sa,y+u*sa+v*ca,z)
  def B(n,u,v,z,d,m,bevel=0):return box(n,W(u,v,z),d,m,c,bevel=bevel,rot=ang)
  def line(n,a,b,r,m):return beam(n,W(*a),W(*b),r,m,c,12)
  for o in list(c.all_objects):
   if o.name.startswith('ROOF_Mist'):bpy.data.objects.remove(o,do_unlink=True)
  def curved_roof(name,width,depth,base,peak,ma,shape='normal',tiles=True):
   N=40;verts=[]
   for j in range(N+1):
    t=-1+2*j/N
    if shape=='round':z=base+peak*math.sqrt(max(0,1-t*t))
    elif shape=='wing':z=base+peak*(1-abs(t))+.54*abs(t)**7
    else:z=base+peak*(1-abs(t))
    for yy in (-depth/2,depth/2):verts.append(W(t*width/2,yy,z))
   n=len(verts);verts+= [(v[0],v[1],v[2]-.14) for v in verts]
   fs=[]
   for j in range(N):
    k=2*j;fs.extend([(k,k+2,k+3,k+1),(k+n,k+1+n,k+3+n,k+2+n),(k,k+n,k+2+n,k+2),(k+1,k+3,k+3+n,k+1+n)])
   fs.extend([(0,1,n+1,n),(n-2,2*n-2,2*n-1,n-1)])
   mesh('ROOF_'+name,verts,fs,c,ma)
   for i in range(N+1):
    t=-1+2*i/N
    if shape=='round':z=base+peak*math.sqrt(max(0,1-t*t))
    elif shape=='wing':z=base+peak*(1-abs(t))+.54*abs(t)**7
    else:z=base+peak*(1-abs(t))
    if tiles:line('ROOF_'+name+' standing seam',(t*width/2,-depth/2,z+.035),(t*width/2,depth/2,z+.035),.027,'ink')
   for sy in (-1,1):
    pts=[]
    for i in range(N+1):
     t=-1+2*i/N;z=base+peak*math.sqrt(max(0,1-t*t)) if shape=='round' else base+peak*(1-abs(t))+(.54*abs(t)**7 if shape=='wing' else 0)
     pts.append(W(t*width/2,sy*depth/2,z))
    tube('ROOF_'+name+' molded eave',pts,.10,'brass' if shape=='round' else 'darkwood',c,False,2)
   # End gable closure, appropriate for each structural roof type.
   half=min(6.82,width/2-.40);end=min(5.,depth/2-.40)
   for sy in (-1,1):
    vs=[W(-half,sy*end,base),W(half,sy*end,base)]
    for i in range(N,-1,-1):
     u=(-1+2*i/N)*half;t=u/(width/2)
     z=base+peak*math.sqrt(max(0,1-t*t)) if shape=='round' else base+peak*(1-abs(t))+(.54*abs(t)**7 if shape=='wing' else 0)
     vs.append(W(u,sy*end,z))
    mesh('ROOF_'+name+' solid end closure',vs,[tuple(range(len(vs)))],c,'ivory' if kind!='rail' else 'deep_jade')
  if kind=='paper':
   curved_roof('Machiya black tile reading house',14.5,11.6,H,1.86,'deep_jade','normal')
   B('ROOF_Machiya timber ridge',0,0,H+1.94,(.25,11.6,.25),'darkwood')
   for side in (-1,1):
    for u in (1.8,3.0,4.2,5.4,6.35):
     B('Machiya shopfront upright slat',side*u,-5.20,2.0,(.085,.08,2.1),'darkwood')
    for j in range(8):
     u=side*(1.7+j*.53)
     B('ROOF_Reading house timber eave bracket',u,-5.48,H-.15,(.14,.66,.24),'darkwood')
   for u in (-5.24,-2.62,0,2.62,5.24):
    for j in range(-2,3):
     B('Machiya wooden upper lattice',u+j*.26,-5.18,5.32,(.035,.065,1.83),'darkwood')
    for j in (-1,0,1):B('Machiya horizontal lattice',u,-5.18,5.32+j*.51,(1.53,.06,.035),'darkwood')
  elif kind=='oven':
   curved_roof('Flemish bakery steep slate',14.5,11.2,H,3.18,'slate','normal',False)
   for k in range(6):
    w=13.55-k*2.05
    B('ROOF_Dutch stepped bakery brick gable',0,-5.065,H+.28+k*.52,(w,.30,.56),'terra')
    B('ROOF_Stepped limestone coping',0,-5.09,H+.57+k*.52,(w+.13,.42,.12),'ivory')
   B('ROOF_Bakery twin flue',4.7,2.5,H+2.6,(.95,.95,2.5),'terra',.04)
   B('ROOF_Bakery chimney cap',4.7,2.5,H+3.88,(1.13,1.13,.18),'stone',.035)
   for u in (-5.24,-2.62,0,2.62,5.24):
    pts=[W(u+.9*cos(t),-5.25,5.66+.9*sin(t)) for t in [j*pi/20 for j in range(21)]]
    tube('Bakery brick voussoir arch',pts,.085,'terra',c,False,2)
    B('Bakery masonry sill',u,-5.28,4.27,(1.92,.28,.14),'limestone')
   for u in (-6.55,6.55):
    B('Flemish corner red brick pier',u,-5.18,5.22,(.36,.22,3.0),'terra')
  elif kind=='tea':
   curved_roof('Eastern tea pavilion curved lower eave',14.6,11.5,H,2.10,'navy','wing')
   curved_roof('Eastern tea pavilion upper fly roof',8.8,8.0,H+1.42,1.84,'jade','wing',False)
   B('ROOF_Pavilion carved ridge',0,0,H+3.29,(.22,8.0,.24),'brass')
   for u in (-3.77,3.77):
    for v in (-3.50,3.50):B('ROOF_Pavilion upper tier timber support',u,v,H+1.04,(.28,.28,.94),'darkwood',.03)
   for u in (-6.25,-3.1,3.1,6.25):
    B('Tea pavilion red-lacquer upper pier',u,-5.23,5.38,(.21,.26,3.05),'terra')
    for k in range(3):
     B('Tea carved bracket block',u,-5.25-.18*k,H-.28+.10*k,(.35-.07*k,.38,.13),'darkwood')
   for u in (-4.7,-2.3,2.3,4.7):
    line('Paper lantern hanger',(u,-5.72,3.62),(u,-5.72,3.11),.025,'brass')
    ico('Teahouse pale lantern',W(u,-5.72,2.91),(.17,.17,.24),'light',c,2)
   for u in (-5.24,-2.62,0,2.62,5.24):
    B('Temple wood balcony balustrade',u,-5.37,4.51,(1.84,.10,.10),'darkwood')
    for i in range(9):line('Tea balcony carved spindle',(u-.8+i*.2,-5.36,4.13),(u-.8+i*.2,-5.36,4.50),.025,'jade')
  else:
   curved_roof('Art Deco railway barrel vault',14.5,11.4,H+.05,2.48,'roof','round',False)
   for v in (-5.53,-3.34,-1.12,1.12,3.34,5.53):
    pts=[W(7.22*cos(t),v,H+.05+2.48*sin(t)) for t in [i*pi/48 for i in range(49)]]
    tube('ROOF_Streamlined station rib',pts,.065,'brass',c,False,2)
   B('ROOF_Streamliner ridge skylight',0,0,H+2.64,(1.75,9.9,.30),'glass',.04)
   for u in (-6.5,-3.93,-1.31,1.31,3.93,6.5):
    B('Art deco metallic vertical pilaster',u,-5.22,5.34,(.20,.28,3.05),'brass')
    B('Art deco pilaster bronze backing',u,-5.185,5.34,(.29,.12,3.05),'deep_jade')
   for z in (4.30,6.40):
    for j in range(3):B('Art deco horizontal strip',0,-5.24,z+j*.085,(13.39,.10,.045),'brass')
   B('ROOF_Clock tower metal sign plinth',0,-5.59,H+1.0,(1.5,.37,1.5),'deep_jade',.08)
   ring('ROOF_Clock brushed brass bezel',W(0,-5.83,H+1.0),.62,.035,'brass',c,'Y',40)
   for i in range(12):
    t=2*pi*i/12;line('ROOF_Clock numeral notch',(.51*cos(t),-5.84,H+1+.51*sin(t)),(.58*cos(t),-5.84,H+1+.58*sin(t)),.019,'cream')
   line('ROOF_Clock long hand',(0,-5.85,H+1),(.15,-5.85,H+1+.50),.023,'cream')
   line('ROOF_Clock short hand',(0,-5.85,H+1),(-.34,-5.85,H+1+.12),.028,'brass')
  c['revision_street_v2']=kind
 print('V2 MIST STREET: four structural style variants',flush=True)
