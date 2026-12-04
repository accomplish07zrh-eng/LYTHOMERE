import { ground } from '#brumere/scene/valley.js'
import { TAU, tint } from '../../objects/brumere-everyday-objects/model.js'

const waterLine=.518, bed=.389, radius=.921, joint=.003
const basalt='#737e78', bronze='#95876d', limestone='#b4ac98'
const ringPoint=(theta,r,y)=>[Math.sin(theta)*r,y,Math.cos(theta)*r]

function lining(m) {
  // The two streams land on opposite sides. Ripple coordinates stay in metres on each flag.
  for (let half=0;half<2;half++) {
    const side=half===0?1:-1
    const bedUV=points=>points.map(([x,,z])=>[x,z-side*.61])
    for(let j=0;j<12;j++) {
      const a=(half-.5)*Math.PI+j*Math.PI/12, b=a+Math.PI/12
      const face=[ringPoint(a,radius,bed),ringPoint(b,radius,bed),[0,bed,0]]
      m.tri(...face,'#66736e','springWater',bedUV(face))
      for (const [row,inner,outer] of [[0,.27,.61],[1,.62,radius]]) {
        const tone=tint(basalt,.90+.15*(.5+.5*Math.sin(9.1*j+row+half)))
        const flags=[ringPoint(a+joint,outer,bed+.008),ringPoint(b-joint,outer,bed+.008),
          ringPoint(b-joint,inner,bed+.008),ringPoint(a+joint,inner,bed+.008)]
        m.quad(...flags,tone,'springWater',bedUV(flags))
      }
      m.tri(ringPoint(a,radius,waterLine),ringPoint(b,radius,waterLine),[0,waterLine,0], '#9aaea5','greenGlass')
    }
  }
  m.disk(.49,bed+.015,-.065,.088,.019,'#586960','iron',14)
  for(let k=-2;k<=2;k++) m.box(.49+k*.026,bed+.028,-.065,.008,.010,.144-.013*Math.abs(k),bronze,'brass')
}

function fountainTap(m,side) {
  const neck=[[0,1.072,.138],[0,1.085,.231],[0,1.126,.289],[0,1.143,.34],[0,1.126,.398],[0,1.088,.426]]
  const pipe = neck.map(([x,y,z])=>[x,y,side*z])
  for(let i=1;i<pipe.length;i++) m.rod(pipe[i-1],pipe[i],.031,bronze,'brass',12,i===1?.036:.029)
  m.at(0,1.07,side*.144,0,a=>a.lathe(0,0,0,[[0,.097],[.018,.105],[.032,.086],[.055,.063],[.070,.046]],bronze,'brass',16),side*Math.PI/2)
  const valve=[0,1.203,side*.232]
  m.rod([0,1.087,side*.232],valve,.019,bronze,'brass',8)
  m.rod([-.068,valve[1],valve[2]],[.068,valve[1],valve[2]],.018,'#89816b','brass',10)
  const flow=t=>[.008*Math.sin(t*4.1)*t,1.085-.12*t-(1.085-waterLine-.12)*t*t,side*(.425+.185*t)]
  for(let k=0;k<9;k++) m.rod(flow(k/9),flow((k+1)/9),.012+.008*k/9,'#bac7bd','greenGlass',7,.013+.008*(k+1)/9)
}

export function orchardSpring(m,x,z) {
  m.at(x,ground(x,z)+.13,z,0,a=>{
    a.lathe(0,0,0,[[0,1.37],[.025,1.41],[.122,1.41],[.152,1.385],[.158,1.21],[.179,1.202],
      [.224,1.202],[.247,1.177],[.250,0]],limestone,'stone',16)
    a.lathe(0,0,0,[[.239,.984],[.260,1.013],[.313,1.018],[.33,.994],[.539,.994],[.552,1.020],
      [.579,1.046],[.603,1.046],[.62,1.030],[.624,.944],[.606,.921],[.562,.912],[.37,.912]],'#a3a697','stone',24)
    for(let k=0;k<12;k++) {
      const theta=TAU*k/12
      a.beam(ringPoint(theta,.946,.625),ringPoint(theta,1.029,.622),.008,.006,'#918d7b','stone')
    }
    lining(a)
    a.lathe(0,0,0,[[.382,.247],[.432,.276],[.480,.276],[.511,.242],[.542,.245],[.565,.212],
      [.614,.200],[.645,.161],[.704,.145],[1.147,.139],[1.188,.162],[1.220,.182],[1.244,.182],
      [1.255,.161],[1.289,.15],[1.345,.104],[1.367,.065],[1.37,0]],'#90998c','stone',20)
    for(const y of [.650,1.216]) a.lathe(0,y,0,[[0,.160],[.008,.171],[.019,.171],[.026,.158]],bronze,'brass',20)
    for(const side of [-1,1]) fountainTap(a,side)
  })
}
