import { Model, mix } from '../../objects/brumere-everyday-objects/model.js'
import { coachRoofFittings, coachSidePlate } from './coach-metalwork.js'
import { carriageSeat, coachLampX, drivingCab, gatheredCurtain, parcelsOnBoard, saloonSash } from './coach-fittings.js'

export function trainCar(mats, index) {
  const m = new Model(mats),
    L = 6.46,
    W = 1.56,
    cream = '#e1cba7',
    red = '#995a4f',
    dark = '#657975'
  const nose = 0.3
  const cross = (x, w, base, top) => [
    [x, base, -w + 0.11],
    [x, base + 0.08, -w],
    [x, top - 0.11, -w],
    [x, top, -w + 0.12],
    [x, top, w - 0.12],
    [x, top - 0.11, w],
    [x, base + 0.08, w],
    [x, base, w - 0.11],
  ]
  const sections = [
    [-L / 2, 0.67],
    [-L / 2 + nose, W / 2],
    [L / 2 - nose, W / 2],
    [L / 2, 0.67],
  ]
  for (let j = 0; j < 3; j++) {
    const [xx, wa] = sections[j],
      [ee, wb] = sections[j + 1],
      a = cross(xx, wa, 0.4, 2.17),
      b = cross(ee, wb, 0.4, 2.17)
    for (let k = 0; k < 8; k++) {
      const i = (k + 1) % 8
      if (j === 1 && (k === 1 || k === 5)) continue
      m.quad(a[i], b[i], b[k], a[k], k === 3 ? dark : cream, 'paint')
    }
  }
  m.box(0, 0.46, 0, L - 0.17, 0.24, W - 0.08, red, 'paint')
  m.box(0, 0.29, 0, L - 0.68, 0.22, 1.15, '#4d534d', 'iron')
  for (const xx of [-2.03, 2.03]) {
    m.box(xx, 0.23, 0, 1.05, 0.24, 1.14, '#52544d', 'iron')
    for (const off of [-0.33, 0.33])
      for (const s of [-1, 1])
        m.at(xx + off, 0.235, s * 0.556, 0, (a) => a.ring(0, 0, 0, 0.21, 0.035, 0.095, '#464a45', 'iron', 14))
  }
  // Timber backs, an etched vestibule screen and adjustable linen blinds give each
  // aperture a different depth. Only the opal diffusers themselves emit light.
  m.box(0,.55,0,5.91,.082,1.47,'#958578','wood')
  m.box(0,2.16,0,5.88,.060,1.48,'#d7d5c5','paint')
  for (const side of [-1,1]) {
    m.at(0,0,side*W/2,side===1?0:Math.PI,a=>{
      const edge=L/2-nose
      a.box(0,.75,-.036,edge*2,.59,.073,cream,'paint')
      a.box(0,2.082,-.035,edge*2,.109,.072,cream,'paint')
      a.box(0,.706,.009,edge*2,.326,.028,red,'paint')
      a.box(0,.947,.013,edge*2,.037,.024,'#8c9587','paint')
      coachSidePlate(a,index)
      let last=-edge
      for(let i=0;i<7;i++) {
        const x=(i-3)*.76, half=.302, left=x-half
        a.box((last+left)/2,1.531,-.035,left-last,.985,.076,cream,'paint')
        saloonSash(a,x,half,cream,i===0||i===6)
        a.quad([left+.021,1.061,.004],[x+half-.021,1.061,.004],[x+half-.021,2.009,.004],[left+.021,2.009,.004],'#b9c6c5','coachPane'+index,[[0,0],[1,0],[1,1],[0,1]])
        const drop=[.084,.23,.12,.435,.063,.105,.055][(i+index*2+(side<0?2:0))%7]
        a.box(x,1.986-drop/2,-.073,.55,drop,.028,drop>.32?'#c2bdac':'#d0c4af','cloth')
        a.box(x,1.986-drop,-.066,.552,.023,.039,'#a89073','wood')
        if(i>0 && i<6 && (i+index+(side<0?1:0))%3===0){
          const hand=(i+index)%2===0?1:-1
          gatheredCurtain(a,x-hand*.254,hand,index===1?'#b4b2a3':'#c5b8a6')
        }
        if(i===0||i===6){
          const jamb=x-.33
          a.box(jamb,1.25,.029,.019,1.49,.017,'#796c60','iron')
          a.box(jamb+.060,1.06,.044,.024,.137,.022,'#af9976','brass')
        }
        last=x+half
      }
      a.box((edge+last)/2,1.531,-.035,edge-last,.985,.076,cream,'paint')
      a.rod([-2.68,1.94,-.27],[2.68,1.94,-.27],.018,'#a6987e','brass',7)
      for(let k=0;k<6;k++){
        const x=-2.13+k*.85,seat=(k+index)%3===0?'#96766c':'#849694'
        carriageSeat(a,x,seat)
        if(k%2===0){
          a.rod([x,1.945,-.27],[x,1.78,-.27],.010,'#a49981','linen',6)
          a.ring(x,1.744,-.27,.049,.032,.025,'#bbac8d','brass',9)
        }
      }
    })
  }
  for(const x of [-2.71,2.71]) {
    m.box(x,1.32,0,.064,1.52,.084,'#9b8b78','wood')
    m.box(x,1.29,-.52,.071,1.43,.11,'#a79b85','wood')
    m.box(x,1.62,-.27,.029,.78,.42,'#a2b0a8','greenGlass')
  }
  parcelsOnBoard(m,index)
  for(const x of coachLampX) {
    m.box(x,2.135,.02,.60,.05,.17,'#a89d86','brass')
    m.box(x,2.104,.02,.53,.036,.13,'#f4e8cf','coachLamp'+index)
    for(const end of [-1,1])m.box(x+end*.254,2.104,.02,.033,.042,.15,'#aeac9b','iron')
  }
  for(const s of [-1,1]) m.box(s*(L/2+.045),.34,0,.19,.10,.15,'#4b4942','iron')
  for (const s of [-1, 1]) {
    const xx = s * (L / 2 + 0.006)
    const cab = (s === 1 && index === 0) || (s === -1 && index === 2)
    if (cab) drivingCab(m,index,s,L,cream,red)
    else m.box(xx, 1.28, 0, 0.04, 1.74, 1.32, cream, 'paint')
    m.box(xx + s * 0.03, 0.68, 0, 0.035, 0.4, 1.31, red, 'paint')
    for (const zz of [-0.306, 0.306]) {
      if (!cab) {
        m.box(xx + s * 0.032, 1.56, zz, 0.043, 0.75, 0.57, '#586b67', 'iron')
        m.box(xx + s * 0.06, 1.57, zz, 0.026, 0.66, 0.483, '#9aaeaa', 'glass')
      }
      if (cab) {
        m.at(xx+s*.055,.72,zz*1.43,s*Math.PI/2,a=>{
          a.ring(0,0,0,.088,.058,.034,'#a69778','brass',14)
          a.disk(0,0,0,.056,.022,'#5e594b','iron',12)
          a.at(0,0,.022,0,b=>b.disk(0,0,0,.055,.018,s===1?'#eee1bf':'#a54034',s===1?'lamp':'redLens',14),Math.PI/2)
        })
      }
    }
    if (!cab) {
      for (const dz of [-.53,.53]) m.box(xx+s*.043,1.21,dz,.092,1.60,.13,'#555650','cloth')
      m.box(xx+s*.045,1.99,0,.093,.13,1.14,'#61635c','cloth')
    }
    m.box(xx + s * 0.04, 0.42, 0, 0.09, 0.1, 1.11, '#c8bfaa', 'iron')
  }
  const contour = [
    [-0.77, 2.12],
    [-0.72, 2.21],
    [-0.51, 2.28],
    [0, 2.31],
    [0.5, 2.28],
    [0.72, 2.21],
    [0.77, 2.12],
  ]
  const crownNormal = contour.map((_, i) => {
    const [za,ya]=contour[Math.max(0,i-1)], [zb,yb]=contour[Math.min(contour.length-1,i+1)]
    const len=Math.hypot(zb-za,yb-ya);return [0,(zb-za)/len,(ya-yb)/len]
  })
  const l=-L/2+.05,r=L/2-.05
  for (let j = 1; j < contour.length; j++) {
    const [za,ya]=contour[j-1], [zb,yb]=contour[j]
    m.quad([l,yb,zb],[r,yb,zb],[r,ya,za],[l,ya,za],dark,'zinc',
      [[l,zb],[r,zb],[r,za],[l,za]],null,[crownNormal[j],crownNormal[j],crownNormal[j-1],crownNormal[j-1]])
    for(const x of [-2.4,-.8,.8,2.4]){
      const lo=[x,ya+.006,za],hi=[x,yb+.006,zb]
      m.beam(lo,hi,.016,.014,'#73847e','zinc')
    }
  }
  for (const side of [-1,1]) {
    const x = side*(L/2-.049)
    for (let j=1;j<contour.length;j++) {
      const [z0,y0]=contour[j-1],[z1,y1]=contour[j]
      const p=[[x,2.116,0],[x,y0,z0],[x,y1,z1]]
      if(side<0)p.reverse()
      m.tri(...p,dark,'zinc')
    }
    // The seam follows the shoulder's slope and shares its light.
    const shoulder=side<0?0:contour.length-1
    const [outerZ,outerY]=contour[shoulder], [upperZ,upperY]=contour[shoulder-side]
    const innerZ=mix(outerZ,upperZ,.24), innerY=mix(outerY,upperY,.24)
    const seam=[[l,outerY+.002,outerZ],[r,outerY+.002,outerZ],[r,innerY+.002,innerZ],[l,innerY+.002,innerZ]]
    if(side<0)seam.reverse()
    const n=crownNormal[shoulder]
    m.quad(...seam,'#6d7c77','zinc',seam.map(([x,,z])=>[x,z]),null,[n,n,n,n])
  }
  coachRoofFittings(m,index)
  return m.finish('River line · carriage ' + index)
}
