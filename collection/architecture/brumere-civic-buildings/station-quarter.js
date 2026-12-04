import { ground, railY, railZ, ridge, tangent } from '#brumere/scene/valley.js'
import { mix } from '../../objects/brumere-everyday-objects/model.js'
import { bench, bike, crate, lamp } from '../../objects/brumere-everyday-objects/objects.js'
import { sash } from '../brumere-houses-and-shops/buildings.js'
import { door, shedRoof } from '../brumere-houses-and-shops/town-joinery.js'
import { signFace } from '../../atmosphere/brumere-surface-finishes/surfaces.js'

const iron = '#58665e', dressedStone = '#baac94', brick = '#a38b75'

// A glazed, segmental barrel vault lights the stair between the street floor and the platform gallery.
function bookingHall(m, l, gallery) {
  const half = 2.10, front = l.d / 2, spring = 4.92, rise = 1.38
  const arc = (u, z, r = 0) => [(half + r) * Math.cos(u), spring + (rise + r) * Math.sin(u), z]
  m.box(0, -.13, 0, l.w, .26, l.d, dressedStone, 'pave')
  for (const side of [-1, 1]) {
    m.box(side * (half + .02), 2.45, 0, .27, 4.9, l.d, brick, 'brick')
    for (const z of [-front, front]) {
      m.box(side * (half + .01), 2.48, z, .44, 4.98, .43, brick, 'brick')
      m.box(side * half, .32, z, .53, .65, .5, '#958b75', 'stone')
      m.box(side * half, spring - .12, z, .56, .20, .5, dressedStone, 'stone')
    }
  }
  const bows = 18
  for (let i=0; i<bows; i++) {
    const a = Math.PI*i/bows, b=Math.PI*(i+1)/bows
    const cover = i<4 || i>=bows-4
    m.quad(arc(a,front+.13),arc(a,-front-.13),arc(b,-front-.13),arc(b,front+.13),cover?'#727a71':'#a3aaa0',cover?'zinc':'greenGlass')
    if(i%3===1) m.beam(arc(a,-front-.16,.015),arc(a,front+.16,.015),.046,.046,iron,'iron')
    for (const z of [-front-.15, -front*.47, 0, front*.50, front+.15])
      m.beam(arc(a,z,.04),arc(b,z,.04),.068,z===0?.10:.083,iron,'iron')
    for(const s of [-1,1]) {
      const z=s*(front+.11), v=[arc(a,z,.02),arc(b,z,.02),arc(b,z,.23),arc(a,z,.23)]
      m.extrusion(v.map(p=>p.slice(0,2)),z-.10,z+.10,i%5===1?'#c0af94':dressedStone,'stone')
      m.tri(...(s>0?[[0,spring,z],arc(a,z),arc(b,z)]:[[0,spring,z],arc(b,z),arc(a,z)]),'#aaa999','greenGlass')
      if(i%3===0) m.rod([0,spring-.06,z+.025*s],arc(a,z+.025*s),.027,iron,'iron',7)
    }
  }
  for (const s of [-1,1]) {
    const z=s*front, base=s>0?gallery:0
    m.at(0,0,z,s<0?Math.PI:0,a=>{
      for(const j of [-1,1]) {
        a.box(j*1.51,(base+spring)/2,0,.93,spring-base,.20,'#a49e88','pane1')
        a.box(j*1.07,(base+spring)/2,.09,.11,spring-base,.15,'#776e56','wood')
        a.box(j*1.55,base+.38,.11,.94,.75,.12,'#807d67','outsidewood')
        door(a,j*.48,.02,.89,base,'#67756a')
      }
      a.box(0,spring+.015,.05,4.13,.13,.17,iron,'iron')
      if (spring-base>2.15) {
        const top=base+2.00
        a.box(0,(spring+top)/2,-.03,2.05,spring-top,.09,'#aeaa94','greenGlass')
        for(const xx of [-.52,0,.52]) a.box(xx,(spring+top)/2,.055,.043,spring-top,.065,iron,'iron')
        a.box(0,top,.08,2.12,.09,.12,iron,'iron')
      }
      if(s>0) a.box(0,gallery/2-.07,-.035,half*2,gallery-.08,.21,brick,'brick')
    })
  }
  const steps=17,run=3.5
  for(let i=0;i<steps;i++) {
    const y=gallery*(i+1)/steps, z=-run/2+(i+.5)*run/steps
    m.box(.62,y/2,z,1.46,y,run/steps+.008,'#b5a88d','stone')
  }
  m.rod([-.13,.85,-run/2],[-.13,gallery+.85,run/2],.033,'#998363','brass',8)
  for(const s of [-1,1]) bench(m,-1.12,.02,s*1.05,Math.PI/2,1.17)
  for(const z of [-1,1]) {
    m.rod([0,6.27,z],[0,4.99,z],.019,iron,'iron',6)
    m.lathe(0,4.72,z,[[0,.08],[.05,.18],[.17,.19],[.26,.06],[.29,0]],'#c9bea2','lit1',12)
  }
}

function serviceWing(m,l,side,desk) {
  const inner=2.22, outer=l.w/2, w=outer-inner, x=(inner+outer)*.5*side, f=l.d/2
  const h=desk ? 3.25:2.90
  m.box(x,h/2,0,w,h,l.d,desk?'#b6aa92':brick,desk?'plaster':'brick')
  m.box(x,.24,0,w+.07,.49,l.d+.07,'#978a73','stone')
  m.box(x,h-.18,0,w+.13,.12,l.d+.14,dressedStone,'stone')
  m.at(x,0,0,side*Math.PI/2,a=>shedRoof(a,0,0,l.d+.45,w+.42,h+.73,h+.06,'#6e756c'))
  for(const dir of [-1,1]) m.at(x,0,dir*f,dir<0?Math.PI:0,a=>{
    if(desk) sash(a,0,1.67,0,w*.72,1.16,2,'#677368')
    else {
      a.box(0,1.17,.03,w*.72,2.25,.15,'#6c7769','outsidewood')
      for(const s of [-1,1]) {
        a.box(s*w*.18,1.60,.13,w*.26,.54,.038,'#a6a899','pane3')
        a.beam([s*.12,.24,.15],[s*w*.30,1.10,.15],.072,.041,'#89846c','wood')
      }
      a.box(0,2.27,.17,w*.90,.075,.08,iron,'iron')
    }
  })
  m.at(side*outer,0,0,side*Math.PI/2,a=>{
    for (const xx of [-1.14,.90]) sash(a,xx,1.67,0,desk?.84:.69,.99,desk?8:5,'#757b68')
    if(desk) signFace(a,-.16,2.78,.10,2.0,.39,8)
  })
}

function handcart(m,x,y,z,angle) {
  m.at(x,y,z,angle,a=>{
    a.box(0,.34,0,1.10,.09,.65,'#957b59','outsidewood')
    for(const side of [-1,1]) {
      a.ring(0,.245,side*.35,.24,.185,.058,iron,'iron',16)
      for(let j=0;j<4;j++) {const t=j*Math.PI/4;a.rod([-.2*Math.cos(t),.245-.2*Math.sin(t),side*.35],[.2*Math.cos(t),.245+.2*Math.sin(t),side*.35],.011,iron,'iron',5)}
      a.beam([.22,.31,side*.24],[.91,.65,side*.24],.044,.047,'#8b785a','wood')
    }
    crate(a,-.19,.39,.035,.78); a.box(.21,.54,.01,.32,.27,.42,'#a39376','cloth')
    a.box(.18,.68,.01,.04,.015,.425,'#726853','linen')
  })
}

export function buildStationQuarter(m,l,ledger) {
  const railX=14, platform=railY(railX)+.35, gallery=platform-l.y, f=l.d/2
  const platformZ=x=>railZ(railX)-2.17-(x-railX)*Math.tan(tangent(railZ,railX))
  // The forecourt widens towards the stair at the east end and opens directly onto the ridge street.
  const court=(t,s)=>{
    const x=mix(7.2+1.2*t,24.1+1.5*t,s), north=ridge(x)+1.45
    const z=mix(north,l.z-f+.27+3.75*s**4,t)
    return [x,ground(x,z)+.125,z]
  }
  for(let i=0;i<12;i++) for(let j=0;j<24;j++) {
    const p=[court(i/12,j/24),court((i+1)/12,j/24),court((i+1)/12,(j+1)/24),court(i/12,(j+1)/24)]
    m.quad(...p,(i===1||j===0||j===23)?'#b6a88d':'#a99b87',(i===1||j===0||j===23)?'pave':'setts',p.map(v=>[v[0],v[2]]))
  }
  m.at(l.x,l.y,l.z,0,a=>{
    const low=ground(l.x,l.z+f)-l.y-.28
    a.box(0,low/2,0,l.w+.12,-low,l.d+.15,'#958773','stone')
    bookingHall(a,l,gallery); serviceWing(a,l,-1,false); serviceWing(a,l,1,true)
    for(const s of [-1,1]) {
      const xx=s*1.45,span=platformZ(l.x+xx)-.84-l.z-f+.015
      a.box(xx,gallery-.16,f+span/2,.17,.26,span,iron,'iron')
      a.box(xx,gallery+.38,f+span/2,.065,.065,span,'#7b8272','iron')
      a.box(xx,gallery+.81,f+span/2,.065,.062,span,'#7b8272','iron')
      for(const d of [.24,span*.55,span-.25]) a.box(xx,gallery+.4,f+d,.062,.86,.062,iron,'iron')
    }
    for(let j=0;j<3;j++)a.box(0,-.05-j*.10,-f-.23-j*.21,2.38+j*.13,.14,.41,dressedStone,'stone')
  })
  // Girders carry the platform outside the original railway pier line.
  for(const x of [8.2,13.9,19.7]) for(const dz of [-.73,.70]) {
    const z=platformZ(x)+dz, g=ground(x,z)
    m.box(x,(g+platform-.27)/2,z,.32,platform-.27-g,.36,'#928b75','stone')
    m.box(x,platform-.39,z,.54,.24,.54,dressedStone,'stone')
    m.beam([x,g+.08,z],[x+1.03,platform-.5,z],.10,.11,iron,'iron')
  }
  const join=platformZ(l.x)-.84, start=l.z+f
  m.box(l.x,platform-.085,(start+join)/2,2.95,.17,join-start,dressedStone,'pave')
  for(const u of [-4.10,.2,4.35]){
    const x=railX+u,z=platformZ(x),y=railY(railX)+2.10
    m.rod([x,y+.57,z],[x,y+.13,z],.016,iron,'iron',6)
    m.lathe(x,y,z,[[.04,.19],[.09,.205],[.16,.095],[.17,0]],'#788777','iron',12)
    m.lathe(x,y,z,[[-.058,.065],[-.031,.103],[.038,.127],[.057,.093]],'#e1dcc5','lamp',10)
  }
  // Paving under the outside stair leads to the carriage court and the bridge street.
  for(let i=0;i<13;i++) {
    const s=i/13,t=(i+1)/13,q=(u,v)=>{const x=24.9+1.6*u+v,z=-27.35+7.00*u;return [x,ground(x,z)+.14,z]}
    const p=[q(s,-.84),q(t,-.84),q(t,.84),q(s,.84)]
    m.quad(...p,'#ae9f89','setts',p.map(v=>[v[0],v[2]]))
  }
  const light=(...p)=>ledger.lamps.push(p)
  for(const [x,z,h] of [[20.2,-28.7,2.88],[8.7,-30,2.55],[25.35,-23,2.42]]) lamp(m,x,ground(x,z)+.14,z,light,h)
  for(const [x,z] of [[18.9,-29.32],[10.2,-30.94]]) bench(m,x,ground(x,z)+.16,z,-.20,1.56)
  handcart(m,8.4,ground(8.4,-28.36)+.14,-28.36,-.42)
  bike(m,19.55,ground(19.55,-28.12)+.13,-28.12,-.24)
}
