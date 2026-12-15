"""Post-assembly fit-out for the north / east railway stops and Meridian Walk.
This is a visual access study: doors are modelled closed; no passenger simulation.
Run after park_transit_detail and central_detail, before the optional motion pass.
"""
import bpy,bmesh
from math import pi
from zone_central import _Part

REV='fit.1'
def _station(c):
    east='east-rail' in c.name
    p=_Part()
    # The car step projects to 1.809 m off centre and is 7.7325 m above grade.
    # The landing stays 61 mm clear of its sweep, including the support frame.
    low,high=6.275,7.7325
    start=2.97
    tread=.27
    rise=(high-low)/8
    for s in (-1,1):
        for u in (-10.8,0.,10.8):
            p.B('deep_jade',u,s*2.648,6.866,2.157,.695,1.20)
            p.B('slate',u,s*2.42,7.5525,2.29,1.10,.206)
            p.B('lightwood',u,s*2.42,7.689,2.29,1.10,.087)
            for i in range(7):
                d=start+(i+.5)*tread
                z=high-(1+i)*rise
                p.B('jade',u,s*d,(low+z-.045)/2,2.29,tread,z-.045-low)
                p.B('lightwood',u,s*d,z-.0225,2.29,tread,.045)
                p.B('brass',u,s*(d+.104),z+.002,2.26,.036,.004)
            p.B('gold',u,s*1.922,high+.002,2.237,.057,.004)
            for j in (-1,1):
                x=u+j*1.093
                for d,z in [(1.971,high),(2.936,high),(3.753,high-3*rise),(4.795,low+rise)]:
                    p.C('ink',x,s*d,z+.436,.038,.92,8)
                    p.C('gold',x,s*d,z+.033,.069,.068,8)
                for z in (.474,.891):
                    p.pipe('brass' if z>.5 else 'teal',[
                        (x,s*1.971,high+z),(x,s*3.008,high+z),
                        (x,s*4.813,low+rise+z)],.046 if z>.5 else .028,8)
    p.put(c,'A | Coach bays',(461,0,0) if east else (0,387,0),pi/2 if east else 0)
    c['coach_step_deck_z_m']=high;c['coach_step_clearance_m']=.061
    c['boarding_bays']=6;c['boarding_risers']=8

def _docks(c):
    p=_Part()
    # Last original decking board ends at 69.7375 m, finish at z=.660.
    for s in (-1,1):
        for i in range(3):
            top=.137+(.66-.137)*(3-i)/4
            x=69.7375+.37*(.5+i)
            p.B('darkwood',s*x,105,(.12+top-.057)*.5,.37,4.62,top-.057-.12)
            p.B('lightwood',s*x,105,top-.0285,.37,4.62,.057)
            p.B('brass',s*(x+.139),105,top+.002,.044,4.59,.004)
        for v in (-1,1):
            y=105+v*2.247
            for x,z in ((69.52,.66),(70.766,.26775)):
                p.C('copper',s*x,y,z+.446,.054,.926,8)
                p.C('brass',s*x,y,z+.061,.084,.12,8)
            p.P('brass',(s*69.52,y,1.554),(s*70.766,y,1.16175),.049,8)
    p.put(c,'A | Shore stairs')
    c['shore_step_rise_m']=.13075

def _curb(c):
    # Ease the 414-mm rounded coping into the revetment apron at the two piers.
    # Otherwise it projects through the timber decking on both approaches.
    for ob in c.objects:
        if ob.name.startswith('Double bay and ornamental islands | cream'):
            for v in ob.data.vertices:
                if abs(v.co.x)<52:continue
                d=abs(v.co.y+4)
                t=min(1.,max(0.,(7.25-d)/1.66))
                v.co.z=.12+(v.co.z-.12)*(1-.765*t)
            ob.data.update()

def _remove_old(c):
    # All fixtures were merged per material. Replace whole closed mesh islands
    # only, keyed by exact authored centres; never scale the room or partitions.
    targets=[]
    for x in (-15.034,-10.207):
        targets.extend([(x,6.11,.856),(x,6.11,1.381),(x,8.052,1.691),(x,4.809,1.653)])
    for x in (9.33,12.36,15.39):
        targets.extend([(x,9.45,.918),(x,9.04,1.331),(x,9.04,1.417),(x,10.276,1.57)])
    targets.append((16.551,2.849,1.38))
    for y in (1.117,3.078,4.938):
        targets.extend([(16.459,y,1.601),(16.459,y,1.74),(17.121,y,1.814)])
    n=0
    for ob in list(c.objects):
        if not ob.name.startswith('Arrival furnishings and open colonnade') or ob.type!='MESH':continue
        bm=bmesh.new();bm.from_mesh(ob.data);todo=set(bm.verts);drop=[]
        while todo:
            q=[todo.pop()]
            for v in q:
                for e in v.link_edges:
                    w=e.other_vert(v)
                    if w in todo:todo.remove(w);q.append(w)
            if len(q)>30:continue
            cen=tuple(sum(v.co[k] for v in q)/len(q) for k in range(3))
            if any(abs(x-cen[0])<.002 and abs(y-cen[1])<.002 and abs(z-cen[2])<.002 for x,y,z in targets):
                drop.extend(q);n+=1
        if drop:
            if len(drop)==len(bm.verts):
                bpy.data.objects.remove(ob,do_unlink=True)
            else:
                bmesh.ops.delete(bm,geom=drop,context='VERTS')
                bm.to_mesh(ob.data);ob.data.update()
        bm.free()
    if n!=len(targets):raise ValueError('Unexpected welcome-house fixture count: %d/%d'%(n,len(targets)))

def _clinic(c):
    _remove_old(c)
    p=_Part();z=.497
    for x in (-15.034,-10.207):
        # 920 x 2050 mm treatment couch with opening side rails, caster hubs,
        # two adjustable uprights, pillow and neatly folded cotton blanket.
        y=6.11
        p.B('teal',x,y,z+.427,.92,2.05,.108)
        p.B('linen',x,y,z+.569,.90,2.01,.176)
        p.B('mint',x,y-.387,z+.675,.916,1.227,.036)
        p.B('cream',x,y+.718,z+.716,.662,.389,.118)
        p.B('ivory',x,y+.143,z+.702,.907,.095,.018)
        for i in (-1,1):
            for j in (-1,1):
                u=x+i*.342;v=y+j*.838
                p.C('slate',u,v,z+.241,.029,.31,8)
                p.P('rubber',(u-.022,v,z+.061),(u+.022,v,z+.061),.061,12)
                p.P('brass',(u-.028,v,z+.061),(u+.028,v,z+.061),.026,9)
            xx=x+i*.471
            p.pipe('slate',[(xx,y-.58,z+.446),(xx,y-.58,z+.783),
                (xx,y+.35,z+.783),(xx,y+.35,z+.446)],.02,8)
        for j in (-1,1):
            yy=y+j*1.011
            p.B('jade',x,yy,z+.643,.934,.043,.392)
            p.B('brass',x,yy,z+.849,.944,.045,.021)
    for x in (9.33,12.36,15.39):
        y=10.98
        p.prof('white',x,y,[(z,.143),(z+.061,.146),(z+.185,.099),
            (z+.316,.174),(z+.39,.185)],20,ys=1.34)
        p.C('glass',x,y,z+.392,.129,.004,20,ys=1.36)
        p.R('cream',x,y,z+.415,.164,.023,24,ys=1.29)
        p.B('white',x,y+.276,z+.415,.377,.182,.83)
        p.B('cream',x,y+.276,z+.835,.393,.194,.025)
        p.C('brass',x,y+.276,z+.851,.024,.009,10)
        p.B('ivory',x,y+.522,z+.227,.132,.332,.165)
        p.C('slate',x-.508,y+.383,z+.404,.069,.803,10)
        p.C('brass',x-.508,y+.383,z+.806,.072,.018,10)
    p.B('lightwood',17.223,2.99,z+.798,.936,5.843,.088)
    p.B('teal',17.287,2.99,z+.383,.804,5.74,.757)
    for y in (1.117,3.078,4.938):
        p.C('cream',17.126,y,z+.865,.241,.063,20,ys=1.269)
        p.C('glass',17.126,y,z+.898,.202,.007,20,ys=1.224)
        p.pipe('brass',[(17.448,y,z+.837),(17.448,y,z+1.106),
            (17.233,y,z+1.106),(17.233,y,z+1.047)],.02,8)
        p.B('brass',17.738,y,z+1.599,.072,1.103,1.025)
        p.B('glass',17.695,y,z+1.599,.022,1.053,.977)
    p.put(c,'A | First aid and washroom',(-50,-288,0))
    c['treatment_couch_m']=[.92,2.05,.657]
    c['washroom_seat_height_m']=.438

def _clear(c):
    obs=[o for o in c.objects if o.name.startswith('South forecourt ornamental cherry') and o.location.x<0]
    for o in obs:bpy.data.objects.remove(o,do_unlink=True)
    c['south_clearance_trees_removed']=len(obs)//4

def build():
    for slug,fn in (('aurelune-north-rail-station',_station),('aurelune-east-rail-station',_station),
        ('willow-glass-lagoon',_curb),('swan-skiff-landings',_docks),('west-welcome-house',_clinic),('aurelune-connective-promenades',_clear)):
        c=bpy.data.collections.get('asset__'+slug)
        if c and c.get('access_fit')!=REV:
            fn(c);c['access_fit']=REV
