"""Optional scale-defining guests, independent from attractions and architecture."""
from park_common import *
from park_details import figure
import random,math
R=random.Random(20261215)
def build():
 # Only the explicitly modeled wide public walking surfaces are used.
 # Place near the edge rather than obstructing through-route centerlines.
 groups=[('park-infrastructure','aurelune-meridian-guests','浮光中轴·游客生活',[(R.choice((-1,1))*R.uniform(3.8,6.1),R.uniform(-304,-52)) for _ in range(36)],(0,-178,0)),
 ('east-island-infrastructure','cloud-island-guests','云镜岛·游客生活',[(R.uniform(548,813),R.choice((-1,1))*R.uniform(3.2,7.4)) for _ in range(31)],(675,0,0)),
 ('west-island-infrastructure','mist-island-guests','雾栖岛·游客生活',[(R.uniform(-813,-548),R.choice((-1,1))*R.uniform(3.2,7.4)) for _ in range(31)],(-675,0,0))]
 for zone,slug,title,pts,anchor in groups:
  c=asset(zone,slug,title,'scenery',anchor,'Optional stylized life-size guests on broad public walking surfaces; not operational crowd simulation')
  used=[]
  for i,(x,y) in enumerate(pts):
   if any(math.hypot(x-u,y-v)<1.5 for u,v in used):continue
   # Keep the center of every actual district-link lane unoccupied.
   if abs(x)>500 and min(abs(abs(x)-q) for q in (600,675,755))<2.8:continue
   used.append((x,y))
   h=R.uniform(1.43,1.84) if i%8 else R.uniform(.98,1.25)
   figure(c,'Visitor strolling '+str(i),x,y,.178,h,R.choice([-.55,0,2.8,3.45,1.57,-1.57]),R.choice(['jade','navy','rose','cream','ink','terra','lavender']),pose=i%3)
  c['visitor_count']=len(used)
