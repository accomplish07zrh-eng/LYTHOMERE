import { bankPlants } from './riparian-plants.js'
import { bank, ground } from '#brumere/scene/valley.js'
import { blend, mix, random, smooth, TAU, tint } from '../../objects/brumere-everyday-objects/model.js'

// The old masonry stops between the gauge house and the south quay. Here the inside bend
// deposits a small bar. The same section sets the bed depth in the river's optical model.
const start = -2.12, end = 4.82
// Two tongues of gravel form in the lee of projecting seams of rock.
const barWidth = x => smooth(start,-.55,x) * (1-smooth(2.72,end,x)) *
  (1.71+.69*Math.cos(x*1.56+.43)+.20*Math.sin(x*.83))
export const gravelShelfGLSL = `
float gaugeShoal(float x) {
  return smoothstep(${start},-.55,x)*(1.-smoothstep(2.72,${end},x))*(1.71+.69*cos(x*1.56+.43)+.20*sin(x*.83));
}`
const fractions = [-.20,0,.28,.53,.74,.88,1,1.17]
function section(x,i) {
  const bankZ=bank(x,1), top=ground(x,bankZ), width=barWidth(x)+.14
  const height=[top-.065,top+.031,top*.72,top*.32,.152,.082,-.004,-.24][i]
  return [x,height,bankZ-fractions[i]*width]
}
function shoreAt(x,f) {
  const index=fractions.findIndex(t=>t>=f), a=section(x,index-1), b=section(x,index)
  const u=(f-fractions[index-1])/(fractions[index]-fractions[index-1])
  return [x,mix(a[1],b[1],u),mix(a[2],b[2],u)]
}

function shingle(m, p, length, depth, height, yaw, r) {
  const sides=8, turns=Array.from({length:sides},(_,i)=>(i+(r()-.5)*.31)*TAU/sides)
  const rim=turns.map(a=>[length*.5*Math.cos(a)*(.86+.19*r()),depth*.5*Math.sin(a)*(.84+.20*r())])
  const shiftX=(r()-.5)*.18*length, shiftZ=(r()-.5)*.14*depth
  const strata=[[0,.83,0],[.34,1,.13],[.70,.90,.51],[.92,.58,1]]
  const tone=blend('#7c8581','#b7ad94',r()), cap=tint(tone,1.065), corner=(i,[y,k,lean])=>
    [rim[i][0]*k+shiftX*lean,height*(y+(.08*rim[i][0]/length-.11*rim[i][1]/depth)*lean),rim[i][1]*k+shiftZ*lean]
  const facetUV=[[.11,.08],[.28,.09],[.27,.20],[.12,.19]]
  m.at(...p,yaw,a=>{
    for (let i=0;i<sides;i++) {
      const j=(i+1)%sides
      for(let k=1;k<strata.length;k++) {
        const lo=strata[k-1], hi=strata[k]
        a.quad(corner(i,lo),corner(i,hi),corner(j,hi),corner(j,lo),tone,'stone',facetUV)
      }
      a.tri([shiftX,height,shiftZ],corner(j,strata[3]),corner(i,strata[3]),cap,'stone',facetUV.slice(0,3))
    }
  })
}

// Folding each blade along its midrib lets one face catch the sky while its neighbour turns away.
function irisFan(m,base,heading,scale,bloom,r) {
  const sage=blend('#728863','#92956d',r())
  m.at(...base,heading,a=>{
    for(let i=0;i<7;i++){
      const side=i%2?1:-1, age=(i+.4)/7, len=scale*(.47+.32*age+.18*r()), w=scale*(.021+.012*r())
      const angle=side*(.15+.92*(1-age)), drift=(r()-.5)*.14
      const vertex=(t,b)=>{
        const tip=Math.sin(Math.PI*Math.min(.999,.10+t*.88))**.62
        return [Math.sin(angle)*len*(.22*t+t*t*.87)+b*w*tip,
          Math.cos(angle)*len*(1.47*t-.47*t*t),drift*t+.10*t*t+Math.abs(b)*.014*tip]
      }
      for(let j=0;j<3;j++)for(const b of [-1,1]){
        const f=j/3,g=(j+1)/3
        a.quad(vertex(f,0),vertex(f,b),vertex(g,b),vertex(g,0),sage,'leaf')
      }
    }
    if(!bloom)return
    const h=scale*.82, bx=.048,bz=.028
    a.rod([0,0,0],[bx,h,bz],.012,'#89966d','grass',6,.009)
    for(let i=0;i<3;i++){
      const angle=i*TAU/3+.21
      const petal=(t,side,up)=>{
        const d=(up?.052:.111)*t, w=Math.sin(Math.PI*t)*side*(up?.018:.033)
        return [bx+Math.cos(angle)*d-Math.sin(angle)*w, h+.046*Math.sin(Math.PI*t)+(up?.060:-.048)*t,
          bz+Math.sin(angle)*d+Math.cos(angle)*w]
      }
      for(const up of [false,true])for(let j=0;j<3;j++) {
        const f=j/3,g=(j+1)/3, colour=up?'#e1d6a8':j===0?'#b8a972':'#ddd2a1'
        if(j===0) a.tri(petal(f,0,up),petal(g,1,up),petal(g,-1,up),colour,'petal')
        else if(j===2) a.tri(petal(f,-1,up),petal(f,1,up),petal(g,0,up),colour,'petal')
        else a.quad(petal(f,-1,up),petal(f,1,up),petal(g,1,up),petal(g,-1,up),colour,'petal')
      }
    }
  })
}
export function willowBank(m) {
  const r=random(81173), tones=['#829378','#87947c','#9a9981','#aea694','#a9a591','#a79d89','#999b8c','#93998c']
  let previous
  for(let col=0;col<=26;col++){
    const x=mix(start,end,col/26), row=fractions.map((_,j)=>section(x,j))
    if(previous) for(let j=1;j<row.length;j++){
      const p=[previous[j-1],row[j-1],row[j],previous[j]]
      const low=tones[j-1], high=tones[j], grain=.97+.06*r()
      m.quad(...p,low,'ground',p.map(([x,,z])=>[x,z]),[low,low,tint(high,grain),high])
    }
    previous=row
  }
  // Silt rests behind the larger, flat pieces of bedrock. Smaller gravel follows the same current.
  for(const [x,f,w,d,h] of [[-.77,.56,1.12,.59,.32],[-.45,.88,.73,.51,.19],[.92,.80,.79,.33,.17],
    [1.24,.69,.64,.39,.18],[2.91,.54,.88,.49,.23],[3.37,.67,.60,.32,.15],[-.30,.96,.42,.28,.12],[2.72,.99,.82,.38,.19]]) {
    const p=shoreAt(x,f);p[1]-=.065
    shingle(m,p,w,d,h,-.42+(r()-.5)*.54,r)
  }
  for(let i=0;i<43;i++) {
    const x=mix(-.99,3.77,r()), f=mix(.58,1.12,r()), p=shoreAt(x,f), w=.055+.20*r()**1.5
    p[1]-=.018;shingle(m,p,w,w*(.42+.37*r()),w*.36,-.54+r()*1.05,r)
  }
  for(const [x,f,height,flower] of [[-1.28,.24,.69,0],[-1.14,.30,.81,1],[-.96,.37,.84,0],[-1.07,.49,.66,1],
    [.11,.18,.54,0],[.28,.26,.61,0],[.73,.32,.56,0],[2.09,.34,.73,0],[2.32,.40,.83,1],
    [2.24,.51,.54,0],[2.53,.33,.69,1],[2.74,.23,.73,0],[3.92,.36,.55,0]]) {
    const p=shoreAt(x,f);p[1]-=.034;irisFan(m,p,r()*TAU,height,flower,r)
  }
  bankPlants(m)
}
