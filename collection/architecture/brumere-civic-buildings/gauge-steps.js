import { bank, ground, tangent } from '#brumere/scene/valley.js'
import { tint } from '../../objects/brumere-everyday-objects/model.js'
import { rectangle, slab } from './civic/parts.js'

const metal='#6c817b', limestone='#bbbdad', pathStone='#b5b19f'

// The stairs fit the break in the existing railing below the market square. Their
// high landing meets the coping; the bottom rests on the same footings as the quay.
export function gaugeSteps(m) {
  const start=-11.83, end=-6.36, top=ground(start,bank(start,-1))+.20
  const point=(x,y,offset)=>[x,y,bank(x,-1)+offset]
  const stoneBlock=(a,b,back,front,h,col,base=-.85)=>{
    const clip=Math.min(.075,(b-a)*.15)
    const loop=[[a,front-clip],[a+clip,front],[b-clip,front],[b,front-clip],[b,back],[a,back]]
    const polygon=loop.map(([x,v])=>[x,bank(x,-1)+v])
    slab(m,polygon,base,h-.025,col)
    const topRing=loop.map(([x,v])=>[x,bank(x,-1)+v*.989])
    slab(m,topRing,h-.025,h,tint(col,1.055),'pave')
  }
  stoneBlock(start,start+1.17,-.23,1.47,top,limestone)
  const run=2.56, count=8, rise=(top-.235)/count, first=start+1.17
  for(let k=0;k<count;k++) {
    const a=first+k*run/count, b=a+run/count, y=top-(k+1)*rise
    stoneBlock(a+.002,b-.002,.09,1.43+.09*k/count,y,k<5?limestone:'#9da89b')
    const p=point(b-.052,y+.004,.24),q=point(b-.052,y+.004,1.31)
    m.beam(p,q,.014,.012,'#b1ac92','stone')
  }
  const landing=first+run
  stoneBlock(landing,end,.10,1.63,.235,'#929f90')
  function newel(x,y,v){
    const p=point(x,y,v); m.disk(p[0],p[1]+.020,p[2],.086,.039,'#9b9a86','iron',10)
    m.rod(p,point(x,y+.83,v),.025,metal,'iron',8)
    return point(x,y+.83,v)
  }
  const rail=[[start+.10,top],[first-.12,top],[first+run*.50,top-4.5*rise],[landing+.03,.235],[end-.23,.235]]
    .map(([x,y])=>newel(x,y,1.34))
  for(let i=1;i<rail.length;i++) m.rod(rail[i-1],rail[i],.035,'#899c90','iron',10)
  const inner=point(end-.42,.24,.54)
  m.lathe(inner[0],inner[1],inner[2],[[0,.093],[.034,.10],[.056,.071],[.177,.055],[.195,.099],[.233,.094],[.247,0]],'#6e7970','iron',12)
  // A glazed enamel gauge is readable from the lowest landing and remains above the bridge shadow.
  const gx=landing+.66,gz=bank(gx,-1)+.20
  m.at(gx,0,gz,tangent(x=>bank(x,-1),gx),a=>{
    a.box(0,.62,0,.231,1.19,.061,metal,'iron');a.box(0,.62,.036,.198,1.14,.020,'#d7d7c5','ceramic')
    for(let j=0;j<20;j++){
      const w=j%5===0?.148:j%2===0?.092:.055
      a.box(-.088+w/2,.099+j*.052,.050,w,.014,.005,j%5===0?'#9e6156':'#506d71','paint')
    }
  })
}

export const gaugeEntry = { doorX: -1.56, deckFront: 1.45 }
const { doorX, deckFront } = gaugeEntry
const treadFront = deckFront + .38, treadHalf = .54, pathHalf = .43
// Lot coordinates run from the fountain path to the doorstep.
const guide = [
  [7.158, 2.175], [6.65, 2.51], [6.08, 2.79], [5.45, 2.98], [4.78, 3.06],
  [4.12, 2.97], [3.48, 2.71], [2.89, 2.46], [2.27, 2.33], [1.60, 2.26],
  [.96, 2.24], [.33, 2.27], [-.33, 2.30], [-.86, 2.33],
  [doorX + .24, treadFront + .50], [doorX, treadFront],
]

export function touchesGaugeWalk(x, z, radius) {
  const gap = pathHalf + radius
  if (x < doorX - gap || x > guide[0][0] + gap || z < deckFront - gap || z > 3.06 + gap) return false
  return guide.slice(1).some(([bx, bz], i) => {
    const [ax, az] = guide[i], dx = bx - ax, dz = bz - az
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
    return (x - ax - t * dx) ** 2 + (z - az - t * dz) ** 2 < gap * gap
  })
}

export function gaugeApproach(m, grade, deckTop) {
  const edges = guide.map(([x, z], i) => {
    if (i === 0) return [[7.222, 2.60], [7.094, 1.75]]
    if (i === guide.length - 1) return [[x - treadHalf, z], [x + treadHalf, z]]
    const [px, pz] = guide[i - 1], [nx, nz] = guide[i + 1]
    const dx = nx - px, dz = nz - pz, half = pathHalf / Math.hypot(dx, dz)
    return [[x + half * dz, z - half * dx], [x - half * dz, z + half * dx]]
  })
  const rows = edges.map((edge, i) => edge.map(([x, z]) => {
    const y = grade(x, z)
    return { top: [x, y + (i === 0 ? .07 : .045), z], base: [x, y - .07, z] }
  }))
  const tones = [1, .986, 1.021, .997, 1.012]
  for (let i = 1; i < rows.length; i++) {
    const [a, b] = rows[i - 1], [d, c] = rows[i]
    const top = [a.top, b.top, c.top, d.top]
    // Adjacent flags share the full cross-section, including its height on the crossfall.
    m.quad(...top, tint(pathStone, tones[(i - 1) % tones.length]), 'pave', top.map(([x, , z]) => [x, z]))
    m.quad(b.base, c.base, c.top, b.top, '#a39a87', 'stone')
    m.quad(d.base, a.base, a.top, d.top, '#a39a87', 'stone')
  }
  const [left, right] = rows.at(-1)
  const treadTop = (deckTop + (left.top[1] + right.top[1]) / 2) / 2
  const tread = rectangle(doorX - treadHalf, doorX + treadHalf, deckFront - .08, treadFront)
  const treadBase = Math.min(...tread.map(([x, z]) => grade(x, z))) - .09
  slab(m, tread, treadBase, treadTop, '#b9af98')
}
