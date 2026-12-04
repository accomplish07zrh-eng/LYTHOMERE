import { bank, ground } from '#brumere/scene/valley.js'
import { blend, random, TAU, tint } from '../../objects/brumere-everyday-objects/model.js'

// The strip between the flags and the high-water mark. The two coppice stools lean
// out over the current; the broad leaves occupy the damp soil at their feet.
function osier(m, x, z, size, r) {
  const y = ground(x,z), bark = '#827c63'
  const point = (a,t,reach,height) => [x + (Math.cos(a)*reach*(.38*t+.62*t*t)) * size,
    y + (-.033 + height*(1.35*t-.35*t*t)) * size,
    z + (Math.sin(a)*reach*(.43*t+.57*t*t)-.17*t*t) * size]
  const start = r()*TAU
  for (let branch=0; branch<7; branch++) {
    const a = start + 2.40*branch + r()*.38, reach=.34+.47*r(), height=.58+.62*r()
    const stem = t => point(a,t,reach,height)
    for (let j=0; j<3; j++) m.rod(stem(j/3),stem((j+1)/3),(.024-.005*j)*size,bark,'outsidewood',6,(.020-.005*j)*size)
    for (let j=0; j<4; j++) {
      const t=.31+j*.16, base=stem(t), side=a+(j%2?1:-1)*(.64+.29*r())
      const dx=Math.cos(side), dz=Math.sin(side), run=(.23+.14*r())*size, h=(.18+.13*r())*size
      const twig = u => [base[0]+dx*u*run,base[1]+h*(1.47*u-.47*u*u),base[2]+dz*u*run]
      m.rod(base,twig(1),.011*size,'#9b8c67','wood',5,.004*size)
      for (let k=0; k<7; k++) {
        const root=twig(.12+k*.129), bearing=side+(k%2?1:-1)*(.62+.43*r()), lx=Math.cos(bearing), lz=Math.sin(bearing)
        const length=(.12+.11*r())*size, width=length*(.103+.04*r()), lift=(r()*.095-.012)*size
        const edge=(u,v)=>[root[0]+length*u*lx-lz*v*width,root[1]+lift*u-.051*size*u*u+Math.abs(v)*width*.44,
          root[2]+length*u*lz+lx*v*width]
        const pigment=blend('#718969','#a6ae86',r()), mid=edge(.48,0)
        for (const v of [-1,1]) {
          const rootTip=edge(0,0), widest=edge(.45,v), tip=edge(1,0), tone=v===1?pigment:tint(pigment,.94)
          m.tri(rootTip,widest,mid,tone,'leaf');m.tri(mid,widest,tip,tone,'leaf')
        }
      }
    }
  }
}

function marshRosette(m, x, z, size, r) {
  const y=ground(x,z), spin=r()*TAU
  for (let i=0; i<6; i++) {
    const a=spin+i*2.4, dx=Math.cos(a), dz=Math.sin(a), reach=size*(.12+.17*r()), height=size*(.18+.19*r())
    const base=[x+dx*reach,y+height,z+dz*reach]
    m.rod([x,y-.025,z],base,.008*size,'#778765','grass',5,.005*size)
    const len=size*(.13+.095*r()), w=len*(.78+.14*r()), tone=blend('#647e64','#8d9f71',r())
    for (const s of [-1,1]) {
      // The lobes turn backwards at the petiole; the three raised ribs catch different light.
      const points=[[-.25,.22,.08],[-.20,.65,.16],[.12,.88,.27],[.43,.94,.36],[.74,.68,.26],[1,0,.07]]
      const outline=points.map(([f,b,h])=>[base[0]+dx*len*f-dz*s*w*b,base[1]+(h+f*.31)*len,base[2]+dz*len*f+dx*s*w*b])
      for (let k=1;k<outline.length;k++) m.tri(base,outline[k-1],outline[k],k%2?tone:tint(tone,1.026),'leaf')
    }
  }
}

export function bankPlants(m) {
  const r=random(1375)
  for (const [x,inland,size] of [[-.56,.37,.94],[3.40,.35,1.19]]) osier(m,x,bank(x,1)+inland,size,r)
  for (const [x,inland,extent,amount] of [[-1.12,.27,.41,7],[.23,.46,.58,10],[2.97,.30,.47,7],[3.80,.50,.38,6]]) {
    for(let i=0;i<amount;i++) {
      const dx=x+(r()-.5)*extent*1.7, z=bank(dx,1)+inland+r()*.39
      marshRosette(m,dx,z,.55+.55*r(),r)
    }
  }
}
