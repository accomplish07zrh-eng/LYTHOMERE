import { ground, railY, railZ, tangent } from '#brumere/scene/valley.js'
import { mix } from '../../objects/brumere-everyday-objects/model.js'

export const riverSpan = [68.7, 84.4]
export function railPoint(x, side, height) {
  const a=tangent(railZ,x)
  return [x+side*Math.sin(a),railY(x)+height,railZ(x)+side*Math.cos(a)]
}
// A through truss takes the railway across the flood channel in one navigable span.
// Its two bearings stand on land, and its lower chord follows the curve of the tracks.
export function buildEstuaryTruss(m) {
  const [lo,hi]=riverSpan, panels=8, steel='#5f746f', flange='#819089', points=[]
  for(let j=0;j<=panels;j++) {
    const t=j/panels,x=mix(lo,hi,t), top=.86+2.56*Math.sin(Math.PI*t)**.67
    const ends=[]
    for(const side of [-1,1]) {
      const foot=railPoint(x,side*1.26,-.38), cap=railPoint(x,side*1.26,top)
      m.beam(foot,cap,.12,.15,steel,'iron')
      m.at(foot[0],foot[1],foot[2],tangent(railZ,x),a=>{
        a.box(0,.095,0,.35,.36,.093,steel,'iron')
        for(const dx of [-.13,.13])for(const h of [0,.20])a.box(dx,h,side*.051,.034,.033,.022,flange,'iron')
      })
      if(j) {
        const previous=points[j-1][side<0?0:1]
        m.beam(previous.foot,foot,.135,.27,steel,'iron');m.beam(previous.cap,cap,.15,.21,steel,'iron')
        m.beam(j<=4?previous.cap:previous.foot,j<=4?foot:cap,.092,.12,flange,'iron')
      }
      ends.push({foot,cap})
    }
    m.beam(ends[0].foot,ends[1].foot,.15,.25,steel,'iron')
    if(j>=3&&j<=5)m.beam(ends[0].cap,ends[1].cap,.093,.10,flange,'iron')
    points.push(ends)
  }
  for(const x of [lo,hi]) {
    const y=railY(x), z=railZ(x), g=ground(x,z)
    m.at(x,y,z,tangent(railZ,x),a=>{
      a.box(0,(g-y-.64)/2,0,.76,y-g-.16,2.91,'#99998b','stone')
      a.box(0,-.74,0,1.07,.28,3.16,'#b7b29d','stone')
      for(const side of [-1,1])a.box(0,-.50,side*1.24,.35,.19,.31,steel,'iron')
    })
  }
}
