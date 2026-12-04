import { ground } from '#brumere/scene/valley.js'
import { mix, TAU } from '../../objects/brumere-everyday-objects/model.js'
import { bench, barrel, crate, lamp } from '../../objects/brumere-everyday-objects/objects.js'
import { glazing, door } from './civic/parts.js'

// The dye cooperative shares the mill quay. Its octagonal steam room has a vented
// glass crown. Cloth leaves the copper kettles through the service bay into the yard.
const iron = '#51676b', nickel = '#939e94', chalk = '#d0c8b4', brick = '#b88370'
export function dyeHouse(m, lot, ledger) {
  const {x,z,y,angle} = lot, base = .10, drum = 2.08, sides = 10
  const rim = (theta, radius, h) => [.28 + radius*Math.sin(theta),h,radius*Math.cos(theta)]
  m.at(x,y,z,angle,a=>{
    a.lathe(.28,0,0,[[-1.1,drum+.11],[-.04,drum+.11],[.02,drum+.18],[.10,drum+.18],[.10,0]],chalk,'stone',sides)
    const pitch = TAU/sides, span = 2*drum*Math.sin(pitch/2), wall = drum*Math.cos(pitch/2)
    for (let k=0;k<sides;k++) {
      const t=(k+.5)*pitch, middle=rim(t,wall,0), pier=rim(k*pitch,drum,0)
      a.at(...middle,t,b=>{
        if(k===0) {
          door(b,0,base,.02,span-.13,1.94,iron,{open:.50})
          glazing(b,-span*.47,span*.47,2.04,2.48,.012,3,iron)
        } else {
          b.box(0,.49,0,span,.78,.15,brick,'brick')
          b.box(0,.90,0,span+.03,.09,.21,chalk,'stone')
          glazing(b,-span/2+.07,span/2-.07,.95,2.45,.008,2,iron)
          b.box(0,1.90,.034,span-.11,.04,.085,nickel,'zinc')
        }
        b.box(0,2.52,0,span+.03,.15,.21,iron,'iron')
      })
      a.lathe(pier[0],0,pier[2],[[.10,.116],[.22,.116],[.26,.078],[2.36,.073],[2.44,.112],[2.58,.112]],iron,'iron',9)
    }
    const courses=[[2.55,2.25],[2.69,2.24],[2.82,2.14],[3.27,1.89],[3.70,1.44],[3.94,.93],[4.02,.61]]
    for(let k=0;k<sides;k++) {
      const b=k*pitch,e=(k+1)*pitch
      for(let j=1;j<courses.length;j++) {
        const [h0,r0]=courses[j-1],[h1,r1]=courses[j]
        const opaque=j<3||j===6||(k===7&&j<5),paint=opaque?'#798e88':(k%2?'#adbdb4':'#c1c8b9')
        a.quad(rim(b,r0,h0),rim(e,r0,h0),rim(e,r1,h1),rim(b,r1,h1),paint,opaque?'zinc':'greenGlass')
        a.beam(rim(b,r0,h0),rim(b,r1,h1),.063,.081,iron,'iron')
        a.beam(rim(b,r1,h1),rim(e,r1,h1),j===1?.094:.033,j===1?.105:.04,nickel,'zinc')
        if(j===3||j===4||j===5) {
          const mid=(r,h)=>{const p=rim(b,r,h),q=rim(e,r,h);return p.map((v,i)=>(v+q[i])/2)}
          a.rod(mid(r0,h0),mid(r1,h1),.014,nickel,'iron',6)
        }
      }
    }
    for(let j=0;j<4;j++)a.lathe(.28,4.015+j*.099,0,[[0,.56],[.04,.57],[.091,.49]],iron,'zinc',20)
    a.lathe(.28,4.39,0,[[0,.66],[.065,.66],[.22,.32],[.36,.09],[.48,.045],[.50,0]],'#84948b','zinc',24)
    for(const [u,v,colour] of [[-.42,-.52,'#404e68'],[.99,-.16,'#8b4544']]) {
      a.lathe(u,base,v,[[0,.49],[.19,.55],[.62,.55],[.68,.59],[.73,.58],[.73,.51]],'#aa7855','brass',24)
      a.disk(u,.795,v,.509,.014,colour,'glass',24)
      a.rod([u-.36,.67,v-.15],[u+.23,1.36,v+.10],.030,'#a49876','wood',8)
      for(const s of [-1,1])a.box(u+s*.47,.55,v,.22,.066,.07,iron,'iron')
    }
    a.at(-.25,0,-1.43,0,b=>{
      b.box(0,.79,0,1.4,.10,.41,'#a48c6c','wood')
      for(const u of [-.57,.57])b.box(u,.41,0,.075,.70,.25,iron,'iron')
      for(let j=0;j<6;j++)b.lathe(-.50+j*.193,.85,.02,[[0,.057],[.129,.063],[.159,.039],[.207,.039],[.211,0]],j%2?'#748b87':'#ba9479','ceramic',9)
    })
    a.rod([.26,3.85,.14],[.26,2.17,.14],.016,iron,'iron',6)
    a.lathe(.26,2.11,.14,[[-.052,.06],[-.01,.14],[.06,.12],[.12,.046]],'#f1e1c7','lit1',16)
    for(let k=0;k<2;k++)a.box(.87,base-.09-k*.106,2.02+.23*k,1.40+k*.11,.15,.47,chalk,'stone')
  })
  // Wet skeins drain into a stone runnel. The rack and passage occupy separate sides of the strip.
  const edge=(u,v)=>{const px=mix(-58.75,-49.75,u),pz=mix(-10.15,-11.49,u)-v;return [px,ground(px,pz)+.087,pz]}
  for(let j=0;j<18;j++){
    const b=j/18,e=(j+1)/18,p=[edge(b,-.30),edge(e,-.30),edge(e,1.15),edge(b,1.15)]
    m.quad(...p,'#aaa696','pave',p.map(q=>[q[0],q[2]]))
  }
  const peg=(u,h)=>{const p=edge(u,.93);p[1]+=h;return p}
  for(const u of [.19,.51,.83]) {
    const p=peg(u,0);m.box(p[0],p[1]+.88,p[2],.105,1.81,.105,'#837461','outsidewood')
    m.box(p[0],p[1]+.14,p[2],.20,.29,.20,nickel,'stone')
  }
  const swatches=['#626f8c','#95a8ad','#aa817c','#b9b7ad','#717e98']
  for(let bay=0;bay<2;bay++) {
    const u0=.19+bay*.32,u1=u0+.32
    m.rod(peg(u0,1.75),peg(u1,1.75),.044,'#85745d','wood',8)
    for(let n=0;n<4;n++) {
      const start=u0+.014+n*.076, len=.057, hang=[.67,1.02,.80,.94][(n+bay)%4]
      const p=(j,k)=>{const a=peg(start+len*j,1.74-k*hang-.027*Math.sin(j*Math.PI));a[2]+=.05+.067*Math.sin(j*9+bay)*k;return a}
      for(let j=0;j<5;j++)m.quad(p(j/5,1),p((j+1)/5,1),p((j+1)/5,0),p(j/5,0),swatches[(n+bay*2)%5],'linen',[[j/5,0],[(j+1)/5,0],[(j+1)/5,1],[j/5,1]])
    }
  }
  const curb=edge(.86,.83);barrel(m,curb[0]+.59,curb[1],curb[2],.75)
  const parcel=edge(.11,.51);crate(m,parcel[0],parcel[1],parcel[2],.67)
  const by=ground(-47.36,-5.47)+.10
  lamp(m,-47.36,by,-5.47,(...p)=>ledger.lamps.push(p),2.27)
  bench(m,-50.27,ground(-50.27,-6.16)+.10,-6.16,.25,1.18)
}
