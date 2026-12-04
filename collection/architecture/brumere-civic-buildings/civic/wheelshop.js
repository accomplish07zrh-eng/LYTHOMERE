import { ground, railY } from '#brumere/scene/valley.js'
import { TAU, mix } from '../../../objects/brumere-everyday-objects/model.js'
import { bike } from '../../../objects/brumere-everyday-objects/objects.js'
import { lotPoint, worktable, slab, rectangle } from './parts.js'

const enamel = '#71897e', ash = '#a79172', dark = '#53605c'

function rim(m, x, y, z, radius, tyre = false) {
  const r = tyre ? radius - .027 : radius
  if (tyre) m.ring(x,y,z,radius,r,.047,'#565c59','iron',32)
  m.ring(x,y,z,r,r-.013,.029,'#b6b6a7','iron',32)
  m.rod([x,y,z-.046],[x,y,z+.046],.030,'#b2a88c','brass',9)
  for (let i=0;i<24;i++) {
    const a = TAU*i/24, b = a + (i%2 ? 1 : -1)*.80
    m.rod([x+.024*Math.cos(b),y+.024*Math.sin(b),z+(i%2 ? .031 : -.031)],
      [x+(r-.012)*Math.cos(a),y+(r-.012)*Math.sin(a),z],.0052,'#b1b3a7','iron',4)
  }
}

function benchTools(m) {
  worktable(m,.97,.045,-.14,2.03,.59,.92,ash)
  m.box(.97,.68,-.14,1.81,.31,.52,enamel,'outsidewood')
  for(const x of [.56,1.34]) m.box(x,.70,.145,.22,.031,.056,'#b2a78b','brass')
  // An unfinished wheel rests between the measuring arms of a truing stand.
  m.box(.91,1.0,-.15,.33,.058,.27,dark,'iron')
  for(const z of [-.237,-.065]) {
    m.beam([.90,1.015,z],[.83,1.378,z],.042,.044,enamel,'iron')
    m.rod([.82,1.35,z],[.86,1.38,-.151],.013,'#aaab98','iron',6)
  }
  rim(m,.837,1.386,-.152,.31)
  m.box(1.68,1.024,-.11,.24,.14,.158,'#829086','iron')
  m.box(1.68,1.116,-.088,.25,.054,.086,'#aaa99c','iron')
  m.rod([1.68,1.03,-.005],[1.68,1.03,.114],.023,dark,'iron',8)
  m.rod([1.635,.93,.105],[1.724,1.12,.105],.010,'#b5ab93','brass',7)
  m.box(.20,.979,-.02,.29,.013,.21,'#d1c7ac','paper')
  m.rod([.085,.99,-.051],[.30,.99,.046],.008,'#8f7357','wood',6)
  for(const x of [-1.44,-.91]) {
    const h=x< -1.2 ? 1.71 : 1.48
    m.beam([x,2.13,-1.36],[x,2.13,-1.21],.022,.022,dark,'iron')
    m.rod([x,2.13,-1.21],[x,h+.23,-1.19],.009,enamel,'iron',5)
    rim(m,x,h,-1.19,.275,x< -1.2)
  }
  m.box(.66,1.56,-1.375,1.92,.54,.045,'#a59472','wood')
  for(let i=0;i<7;i++) {
    const x=-.05+i*.20, y=1.69-.046*(i%3), end=y-.139-.022*(i%2)
    m.rod([x,y,-1.33],[x+.046,end,-1.33],.012,'#687771','iron',6)
    for(const sign of [-1,1])m.rod([x+.046,end,-1.33],[x+.04+sign*.029,end-.040,-1.33],.010,'#9f9f8f','iron',5)
  }
  m.box(-1.10,.262,-1.04,1.80,.36,.46,'#948069','outsidewood')
  for(const x of [-1.67,-1.08,-.5]) m.box(x,.304,-.793,.089,.051,.025,'#b4ab8e','brass')
}

function awning(m) {
  const left=-2.03,right=-.05,bays=10
  const at=(u,v)=>[mix(left,right,u),2.09-.278*v-.085*Math.sin(Math.PI*v)+.012*Math.cos(u*TAU*5)*v,.86+1.16*v]
  for(let i=0;i<bays;i++) {
    const l=i/bays,r=(i+1)/bays, tone=i===2 || i===7?'#bebdad':i%2?'#93a39b':'#8b9d92'
    for(let k=0;k<4;k++)m.quad(at(l,k/4),at(l,(k+1)/4),at(r,(k+1)/4),at(r,k/4),tone,'cloth',[[l,0],[l,1],[r,1],[r,0]])
    const a=at(l,1),b=at(r,1),mid=(l+r)*.5
    const hem=(u,drop)=>{ const p=at(u,1);return [p[0],p[1]-drop,p[2]+.008] }
    m.quad(b,a,hem(l,.066),hem(r,.066),tone,'linen')
    m.tri(hem(r,.065),hem(l,.065),hem(mid,.105),tone,'linen')
  }
  for(const x of [left+.08,right-.08])m.rod([x,1.37,.86],[x,1.83,1.99],.021,dark,'iron',7)
  m.rod(at(0,1),at(1,1),.024,'#a6a28b','iron',8)
}

function lamp(m, x, y, z, circuit) {
  m.rod([x,y+.28,z],[x,y+.077,z],.013,dark,'iron',7)
  m.lathe(x,y+.03,z,[[0,.138],[.019,.144],[.065,.090],[.091,.050],[.093,0]],enamel,'iron',16)
  m.lathe(x,y-.029,z,[[0,.024],[.014,.044],[.055,.053],[.065,.042]],'#f3e2bc',circuit,14)
}

function yard(m, lot) {
  // A level repair terrace is cut into the slope. A wheel channel follows the side steps.
  const outline=[[-2.49,2.26],[-2.33,2.45],[.57,2.45],[2.44,2.15],[2.44,.74],[-2.49,.74]]
  slab(m,outline,-.93,.005,'#a8aa98','stone')
  slab(m,outline,.005,.043,'#bdb8a3','setts')
  const run=1.54, first=2.44, landing=first+run, edgeZ=1.66, [wx,,wz]=lotPoint(lot,landing,0,edgeZ)
  const end=ground(wx,wz)-lot.y+.125, count=Math.ceil((.043-end)/.17)
  for(let j=0;j<count;j++) {
    const left=first+run*j/count, right=first+run*(j+1)/count, y=mix(.043,end,(j+1)/count)
    slab(m,rectangle(left,right,1.13,2.16),end-.30,y,'#b9b7a3','stone')
  }
  for(const z of [1.25,1.34])m.beam([first-.09,.053,z],[landing+.025,end+.018,z],.025,.028,'#8d978b','iron')
  const floor=.045
  bike(m,-1.12,floor,1.77,-.16)
  m.rod([-1.22,floor+.30,1.77],[-1.24,floor,1.97],.014,dark,'iron',6)
  const y=.19, x=1.85, z=1.40
  m.box(x,.096,z,.27,.10,.162,'#707e74','iron');m.rod([x,.13,z],[x,.72,z],.043,enamel,'iron',12)
  m.rod([x,.67,z],[x,.89,z],.018,'#a4a696','iron',8);m.rod([x-.115,.90,z],[x+.115,.90,z],.025,ash,'wood',8)
  let hose = [x, .15, z + .047]
  for (let i = 1; i <= 9; i++) {
    const t = i / 9
    const next = [x + .21 * Math.sin(t * Math.PI), y - .104 + .34 * t * t, z + .06 + .13 * Math.sin(TAU * t * .6)]
    m.rod(hose, next, .013, dark, 'iron', 5)
    hose = next
  }
}

// A wheel builder has taken one bay of the stone viaduct. Its masonry opening is the roof of the shop.
export function wheelShop(m, l) {
  const g=ground(l.x,l.z), spring=g-l.y+.55, rise=railY(l.x)-g-1.49, radius=6.24/Math.cos(l.angle)*.445
  const bound=x=>spring+rise*Math.sqrt(Math.max(0,1-(x/radius)**2))-.035
  slab(m,rectangle(-2.48,2.47,-1.42,.86),-.39,.043,'#aea995','setts')
  const back=[[-2.49,.042],[2.49,.042]]
  for(let k=0;k<=18;k++){const x=mix(2.49,-2.49,k/18);back.push([x,bound(x)])}
  m.extrusion(back,-1.55,-1.415,'#c2c3b0','plaster')
  for(const x of [-2.47,2.47])m.box(x,(bound(x)+.03)/2,-.27,.14,bound(x)-.04,2.38,'#b2a68d','brick')
  // The fanlight ribbons meet the actual intrados. Their panes share one thickness and leave the doorway open.
  const lintel=1.92, half=radius*Math.sqrt(1-((lintel+.022-spring)/rise)**2)-.036
  for(let i=0;i<16;i++){
    const a=mix(-half,half,i/16), b=mix(-half,half,(i+1)/16), pa=[a,bound(a),.76],pb=[b,bound(b),.76]
    m.quad([a,lintel,.736],[b,lintel,.736],pb,pa,'#b6c6bc','greenGlass')
    m.beam(pa,pb,.070,.092,enamel,'outsidewood')
    if(i%2===0) m.beam([a*.42,lintel,.77],pa,.033,.049,'#869689','iron')
  }
  m.box(0,lintel,.77,half*2,.106,.13,enamel,'outsidewood')
  for(const x of [-2.03,.016,2.03])m.box(x,.984,.76,.071,1.87,.107,enamel,'outsidewood')
  m.box(1.02,.279,.76,1.93,.465,.106,'#7f9184','outsidewood')
  for(const x of [.36,.98,1.59])m.box(x,.287,.827,.52,.295,.039,'#8c9b8b','wood')
  m.box(1.03,.529,.78,2.07,.076,.21,'#bbac92','stone')
  // Folded sash at the jamb leaves the mechanic's display and the bench visible through the opening.
  for(const x of [1.87,1.98])m.box(x,1.19,.82,.047,1.26,.16,enamel,'wood')
  for(const x of [-2.06,-1.98])m.box(x,.97,.85,.035,1.78,.18,enamel,'wood')
  benchTools(m); awning(m); yard(m,l)
  lamp(m,.94,1.88,.53,'lit1');lamp(m,-1.12,1.96,.27,'lit3')
  m.rod([2.25,1.79,.83],[2.25,2.29,1.54],.026,dark,'iron',8)
  m.rod([2.25,2.32,.80],[2.25,2.32,1.65],.029,enamel,'iron',8)
  m.at(2.25,1.98,1.48,-.52,a=>rim(a,0,0,0,.235))
  m.rod([2.25,2.20,1.48],[2.25,2.31,1.48],.012,'#b6a482','brass',6)
}
