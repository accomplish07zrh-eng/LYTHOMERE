import { ground } from '#brumere/scene/valley.js'
import { mix, random, TAU } from '../../objects/brumere-everyday-objects/model.js'
import { bench, lamp, leaves } from '../../objects/brumere-everyday-objects/objects.js'

const limestone='#b8bcaa', ashlar='#959e91', oak='#88806b', copper='#828e7b'

// A raceme is a hanging stem with folded, paired petals. Length and opening vary
// down the same stem. The terminal buds make the outline taper.
function raceme(m,x,y,z,length,r) {
  const n=7+Math.floor(r()*3),dx=(r()-.5)*.18,dz=(r()-.5)*.17
  m.rod([x,y,z],[x+dx,y-length,z+dz],.010,'#7e9077','leaf',5,.005)
  for(let j=0;j<n;j++) {
    const u=(j+.6)/n, a=j*2.4+r()*.52,spread=(1-u*.74)*length*.16
    const cx=x+dx*u+Math.cos(a)*spread, cz=z+dz*u+Math.sin(a)*spread, cy=y-length*u
    const size=(1-.72*u)*length*(.126+.035*r()), side=[Math.sin(a)*size,0,-Math.cos(a)*size]
    const tip=[cx+Math.cos(a)*size*.53,cy-size*1.49,cz+Math.sin(a)*size*.53]
    const tone=['#ac95b1','#bfa8bc','#d3c1cd','#b6aabd'][Math.floor(r()*4)]
    const root=[cx,cy,cz],fold=[cx+Math.cos(a)*size*.60,cy-size*.48,cz+Math.sin(a)*size*.60]
    for(const s of [-1,1])m.quad(root,[cx+s*side[0],cy-size*.26,cz+s*side[2]],tip,fold,tone,'petal')
  }
}

function climbingVine(m,x,y,z,span,depth,height,seed) {
  const r=random(seed), trunk='#847667', crown=y+height
  for(const side of [-1,1]) {
    const root=[x+side*(span/2-.17),y-.10,z-depth*.40]
    let last=root
    for(let k=1;k<=8;k++) {
      const f=k/8,p=[root[0]+.09*Math.sin(7*f+side),y+height*f,root[2]+.09*Math.cos(8*f+side)]
      m.rod(last,p,.046-.016*f,trunk,'outsidewood',7,.043-.014*f);last=p
    }
    for(let arm=0;arm<4;arm++) {
      let at=last
      for(let j=1;j<=5;j++) {
        const t=(j+.2*r())/5, b=[root[0]-side*(.24+span*.47*t)+.10*Math.sin(arm+t*3),
          crown+.10+.14*Math.sin(t*Math.PI+arm), z+depth*(arm/3-.51)+.12*Math.sin(j*2+arm)]
        m.rod(at,b,.037*(1.16-.72*t),trunk,'wood',6);at=b
        const w=.25+r()*.19,h=.19+r()*.11
        m.at(b[0],b[1]-.045,b[2],r()*TAU,a=>a.quad([-w,0,-.07],[w,-.03,.03],[w*.66,h,.31],[-w*.64,h+.051,.33],j%3?'#829d7d':'#9aaa86','leafCard',[[0,0],[1,0],[1,1],[0,1]]))
        if((arm+j)%3!==0) raceme(m,b[0]+.05*r(),b[1],b[2]+.095,.26+r()*.36,r)
      }
    }
  }
}

// Compound fronds grow out of the damp soil along the outer shoulder of the stair.
function stairFerns(m) {
  const crowns = [[-3.65,-47.58,.76],[-3.09,-47.89,.98],[-2.66,-48.20,.71],[-2.18,-48.36,1.03],
    [-1.84,-48.90,.85],[-1.53,-49.40,.98],[-1.45,-50.02,.68],[-.99,-50.55,.56]]
  const r = random(49127), tones = ['#829b7d','#92a485','#768f75','#99a982']
  for (const [x,z,scale] of crowns) {
    const y = ground(x,z) + .056, turn = r() * TAU
    for (let f=0;f<7;f++) {
      const a = turn + 2.40*f + .20*r(), dx=Math.cos(a), dz=Math.sin(a)
      const length=(.35+.19*r())*scale, height=(.32+.27*r())*scale
      const onFrond=(u,side=0,rise=0)=>[x+dx*length*u-dz*side,
        y+height*(1.86*u-1.41*u*u)+rise,z+dz*length*u+dx*side]
      const hue = tones[Math.floor(r()*tones.length)]
      for (let j=0;j<4;j++) m.rod(onFrond(j/4),onFrond((j+1)/4),.006*scale,'#8d9b76','grass',5)
      for (let j=1;j<9;j++) for (const sign of [-1,1]) {
        const u=.09+j*.093+(sign<0?.023:0), spread=length*(.04+.24*Math.sin(Math.PI*u)**.75)
        const base=onFrond(u), outer=onFrond(Math.min(1,u+.115),sign*spread,.014*scale)
        m.quad(base,onFrond(u+.025,sign*spread*.48,.028*scale),outer,
          onFrond(u+.095,sign*spread*.42,.017*scale),hue,'leaf')
      }
    }
  }
}

export function paperGarden(m,ledger) {
  // The spring descends with the contour. Each basin is level; the connecting spouts
  // feed the next one down. A short flight joins the same hillside lane at both ends.
  const trail=(u,offset=0)=>{const x=mix(-12.8,-1.65,u), z=-51.39-.99*u+.54*Math.sin(Math.PI*u)+offset;return [x,z]}
  const top=(t,off)=>ground(...trail(t,off))+.14
  for(let j=0;j<20;j++) {
    const a=j/20,b=(j+1)/20,high=top((a+b)/2,0),q=(u,w,h)=>{const [x,z]=trail(u,w);return [x,h,z]}
    const p=[q(a,.47,high),q(b,.47,high),q(b,-.47,high),q(a,-.47,high)]
    m.quad(...p,limestone,'pave',p.map(v=>[v[0],v[2]]))
    for(const [v,w] of [[0,1],[1,2],[3,0]]) {
      const p0=p[v],p1=p[w];m.quad([p0[0],p0[1]-.35,p0[2]],[p1[0],p1[1]-.35,p1[2]],p1,p0,ashlar,'stone')
    }
  }
  for(const [u,endZ] of [[0,-52.02],[1,-54.14]]) {
    const [x,z]=trail(u), n=4
    for(let j=0;j<n;j++) {
      const at=k=>mix(z,endZ,k/n),l=at(j),b=at(j+1),p=(z,side)=>[x+side*.45,ground(x+side*.45,z)+.15,z]
      m.quad(p(l,-1),p(l,1),p(b,1),p(b,-1),limestone,'pave')
    }
  }
  let downstream
  for(let j=0;j<5;j++) {
    const u=.11+j*.174, [x,z]=trail(u,.99), y=ground(x,z)+.39, length=1.57
    m.box(x,y-.30,z,length,.60,.77,ashlar,'stone')
    for(const side of [-1,1])m.box(x,y+.031,z+side*.355,length+.06,.13,.10,limestone,'stone')
    m.box(x,y+.027,z,length-.13,.022,.61,'#74988f','springWater')
    for(const s of [-1,1])m.box(x+s*(length/2-.035),y+.035,z,.085,.11,.74,limestone,'stone')
    const lip=[x-length*.56,y+.036,z]
    m.rod([x-length*.40,y+.050,z],lip,.047,copper,'brass',9)
    if(downstream) {
      const destination=[downstream.x+length*.41,downstream.y+.044,downstream.z]
      const bead=(t)=>[mix(lip[0],destination[0],t),mix(lip[1],destination[1],t*t),mix(lip[2],destination[2],t)]
      for(let k=0;k<5;k++)m.rod(bead(k/5),bead((k+1)/5),.019+.006*k/5,'#c5d1c3','springWater',7)
    }
    downstream={x,y,z}
    const rz=z+.74
    for(let i=0;i<4;i++){const tx=x+(i-1.5)*.34,ty=ground(tx,rz)+.04;leaves(m,tx,ty,rz,.64+(i%2)*.18,j*8+i,i%3===1)}
  }
  const x=-6.85,z=-48.45, y=ground(x+.35,z-.64)+.14,w=3.3,d=1.26
  m.box(x,y-.30,z,w+.26,.62,d+.4,ashlar,'stone');m.box(x,y+.011,z,w+.3,.061,d+.45,limestone,'pave')
  for(const u of [-1,1])for(const v of [-1,1]){
    m.box(x+u*w*.45,y+1.06,z+v*d*.43,.10,2.12,.11,oak,'outsidewood')
    m.box(x+u*w*.45,y+.13,z+v*d*.43,.18,.26,.18,ashlar,'stone')
  }
  for(const v of [-1,1])m.box(x,y+2.10,z+v*d*.43,w+.10,.13,.10,oak,'outsidewood')
  for(let j=0;j<7;j++)m.box(x+(j/6-.5)*w,y+2.20,z,.075,.095,d+.29,oak,'outsidewood')
  climbingVine(m,x,y,z,w,d,2.21,761)
  bench(m,x,y+.07,z-.09,0,2.10)
  // A turning stair climbs around the upstream end of the troughs. Both ends share
  // their finished floor with the pergola and the long spring walk respectively.
  const end=trail(.966), padY=y+.0415
  const walk=[[x+w*.55,z,padY],[-4.31,-48.40],[-3.30,-48.76],[-2.54,-49.68],[-2.36,-50.88],[...end,top(.966,0)]]
    .map(([px,pz,h])=>[px,h??ground(px,pz)+.14,pz])
  const edges = walk.map((p,i)=>{
    const last=walk[Math.max(0,i-1)],next=walk[Math.min(walk.length-1,i+1)]
    const dx=next[0]-last[0],dz=next[2]-last[2],mag=Math.hypot(dx,dz)
    return [-dz*.38/mag,dx*.38/mag]
  })
  for(let k=1;k<walk.length;k++){
    const from=walk[k-1],to=walk[k],height=to[1]-from[1],run=Math.hypot(to[0]-from[0],to[2]-from[2])
    const count=Math.max(1,Math.ceil(Math.abs(height)/.15),Math.round(run/.37))
    const edge=(t,side,level)=>[mix(from[0],to[0],t)+side*mix(edges[k-1][0],edges[k][0],t),level,
      mix(from[2],to[2],t)+side*mix(edges[k-1][1],edges[k][1],t)]
    for(let j=0;j<count;j++){
      const lo=j/count,hi=(j+1)/count,level=mix(from[1],to[1],hi),low=mix(from[1],to[1],lo)
      const p=[edge(lo,1,level),edge(hi,1,level),edge(hi,-1,level),edge(lo,-1,level)]
      m.quad(...p,limestone,'pave',p.map(v=>[v[0],v[2]]))
      m.quad(edge(lo,-1,low),edge(lo,1,low),p[0],p[3],ashlar,'stone')
      m.quad(edge(lo,1,level-.23),edge(hi,1,level-.23),p[1],p[0],ashlar,'stone')
      m.quad(edge(hi,-1,level-.23),edge(lo,-1,level-.23),p[3],p[2],ashlar,'stone')
    }
  }
  stairFerns(m)
  const lx=-1.51, lz=-50.74, plinth=ground(lx,lz)+.10
  m.disk(lx,plinth-.055,lz,.234,.13,ashlar,'stone',10)
  lamp(m,lx,plinth+.010,lz,(...p)=>ledger.lamps.push(p),2.12)
}

// The downhill end of the terrace houses has a real service level wherever the
// street falls far enough to expose it. Shallower bases receive a planted trellis.
export function cellarGarden(m,l) {
  if(l.style!=='atelierLoft' && l.style!=='terraceFlat')return
  const c=Math.cos(l.angle),s=Math.sin(l.angle)
  const sides=[0,1,2,3].map(i=>{
    const a=i*Math.PI/2, dx=Math.sin(a),dz=Math.cos(a),dist=i%2?l.w/2:l.d/2
    const u=dx*(dist+.13),v=dz*(dist+.13),x=l.x+c*u+s*v,z=l.z-s*u+c*v
    return {i,a,dist,dx,dz,depth:l.y-ground(x,z),width:i%2?l.d:l.w}
  }).sort((a,b)=>b.depth-a.depth)
  const {i,a,dist,dx,dz,depth,width}=sides[0]
  if(depth<.67)return
  m.at(l.x,l.y,l.z,l.angle,b=>b.at(dx*(dist+.088),0,dz*(dist+.088),a,f=>{
    const base=-depth+.085,u=i===0?width*.20:-.08*width
    const h=Math.min(1.53,depth-.24),d=.075
    if(h>1.12){
      f.box(u,base+h*.5,0,.79,h,.10,'#617976','outsidewood')
      for(const v of [-1,1])f.box(u+v*.42,base+h*.5,d,.090,h+.09,.12,'#a7a899','stone')
      f.box(u,base+h+.04,.052,.99,.13,.18,'#bfbfaf','stone')
      for(let j=0;j<5;j++)f.box(u+(j-2)*.138,base+h*.52,.059,.125,h*.93,.025,j%2?'#788983':'#71837c','outsidewood')
      f.box(u+.25,base+.71,.09,.10,.042,.06,'#b0a38a','brass')
      f.box(u,base+.008,.17,.93,.097,.42,limestone,'pave')
    } else {
      f.box(u,base+h*.59,.008,.49,.22,.073,'#56645b','iron')
      for(let j=0;j<5;j++)f.box(u+(j-2)*.082,base+h*.59,.055,.027,.24,.04,nickelTone,'iron')
    }
    const xx=-width*.31
    for(const v of [-.25,.25])f.box(xx+v,base+depth*.51,.14,.038,depth*.87,.043,oak,'wood')
    for(let j=0;j<4;j++)f.box(xx,base+.23+j*depth*.181,.157,.72+j*.065,.035,.041,oak,'wood')
    const r=random(l.id*749), trunk=[xx,base+.019,.17]
    for(let j=0;j<7;j++){
      const h=depth*(.19+j*.103), side=j%2===0?1:-1, end=[xx+side*(.13+r()*.28),base+h,.21+r()*.044]
      f.rod(trunk,end,.017,'#8d795b','outsidewood',6,.009)
      f.at(...end,side*.47,b=>b.quad([-.21,-.12,0],[.19,-.14,0],[.24,.21,.044],[-.16,.27,.064],j%3===0?'#a4aa89':'#7e957a','leafCard',[[0,0],[1,0],[1,1],[0,1]]))
    }
  }))
}
const nickelTone='#858e82'
