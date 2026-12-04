import { backHouse, terraceFlat, atelierLoft } from './hill-homes.js'
import { ground } from '#brumere/scene/valley.js'
import { sash } from './buildings.js'
import { TAU } from '../../objects/brumere-everyday-objects/model.js'
import { door, pitchedRoof, chimney, shedRoof } from './town-joinery.js'
import { bench, barrel, crate, pot, leaves, planter } from '../../objects/brumere-everyday-objects/objects.js'

// A plinth follows the actual low corner of each footprint, even where two wings step down the hill.
function wing(m,l,x,z,w,d,level,h,wall,finish='plaster') {
  let low=0
  for(const dx of [-w/2,w/2])for(const dz of [-d/2,d/2]) {
    const xx=l.x+(x+dx)*Math.cos(l.angle)+(z+dz)*Math.sin(l.angle)
    const zz=l.z-(x+dx)*Math.sin(l.angle)+(z+dz)*Math.cos(l.angle)
    low=Math.min(low,ground(xx,zz)-l.y-.12)
  }
  m.box(x,(level+low)/2,z,w+.07,level-low+.07,d+.07,'#8c8975','stone')
  m.box(x,level+.035,z,w+.17,.105,d+.15,'#b2a58c','stone')
  m.box(x,level+h/2+.065,z,w,h,d,wall,finish)
}
function railing(m,a,b,height=.76) {
  const len=Math.hypot(b[0]-a[0], b[2]-a[2]), steps=Math.ceil(len/.27)
  m.beam([a[0],a[1]+height,a[2]],[b[0],b[1]+height,b[2]],.057,.076,'#665f4c','outsidewood')
  m.beam([a[0],a[1]+.14,a[2]],[b[0],b[1]+.14,b[2]],.039,.046,'#757361','outsidewood')
  for(let j=0;j<=steps;j++) {
    const t=j/steps,x=a[0]+(b[0]-a[0])*t,z=a[2]+(b[2]-a[2])*t,major=!j||j===steps
    m.box(x,a[1]+height/2,z,major?.076:.033,height,major?.076:.033,major?'#6a6756':'#838270','outsidewood')
  }
}
function courtHouse(m,l) {
  const w=l.w,d=l.d,bx=-w*.185,bz=-d*.18,bw=w*.57,bd=d*.66,fh=bz+bd/2,h=l.id%3===0?3.98:3.70
  const colour=l.id%2?'#ccbea1':'#c6b8a0'
  wing(m,l,bx,bz,bw,bd,0,h,colour)
  m.at(bx,0,bz,0,a=>pitchedRoof(a,bw,bd,h+.10,1.06,'#625f58'))
  const sx=w*.273,sz=.04,sw=w*.34,sd=d*.91
  wing(m,l,sx,sz,sw,sd,-.08,2.14,l.id%2?'#a38a72':'#a79579','outsidewood')
  m.at(sx,0,sz,Math.PI/2,a=>pitchedRoof(a,sd,sw,2.16,.72,'#856c54','clayTile'))
  m.box(bx,-.055,d*.315,bw,.13,d*.34,'#ada187','pave')
  for(const s of [-1,1])sash(m,bx+s*bw*.25,2.76,fh,.8,.93,l.id+(s<0?3:6),'#697769',s<0)
  door(m,bx+bw*.19,fh,.76); sash(m,bx-bw*.25,1.19,fh,.72,.85,l.id+7,'#857861')
  sash(m,sx,1.16,sz+sd/2,sw*.60,.76,l.id+2,'#6e7669');chimney(m,bx-.48,h+.60,bz-.29)
  const ax=bx-.07,az=d*.345
  shedRoof(m,ax,az,bw*.9,d*.32,2.04,1.86,'#7a7866')
  for(const side of [-1,1])m.box(ax+side*bw*.42,.92,az+d*.145,.082,1.89,.09,'#746c52','wood')
  bench(m,ax-.35,.025,az-.12,Math.PI,1.13)
  const a=[-w*.405,1.85,d*.37],b=[sx-sw*.53,1.65,d*.37]
  m.rod(a,b,.012,'#8b8068','iron',5)
  for(let j=0;j<3;j++){
    const xx=a[0]+(b[0]-a[0])*(.18+j*.26), yy=1.82-j*.055,z=d*.37
    m.quad([xx-.18,yy-.38,z+.08],[xx+.18,yy-.39,z+.055],[xx+.17,yy,z],[xx-.17,yy,z],['#b4b9aa','#cbc1ab','#b0ada1'][j],'linen')
  }
  pot(m,-w*.42,.03,d*.44,.61,l.id,true)
}
function weaversRow(m,l) {
  const w=l.w,d=l.d, wood=l.id%2?'#797568':'#746b5c'
  for(const side of [-1,1]) {
    const left=side<0,ww=w*(left?.53:.425),x=left?-w*.225:w*.267,z=left?-.18:.19
    const dd=d*(left?.86:.85),h=left?3.5:3.0, f=z+dd/2, wall=left?'#b09b84':'#c7b89c'
    wing(m,l,x,z,ww,dd,0,h,wall,left?'brick':'plaster')
    m.at(x,0,z,0,a=>pitchedRoof(a,ww,dd,h+.08,left?.9:1.23,left?'#675e55':'#886b56',left?'roof':'clayTile'))
    door(m,x+ww*(left?-.30:.23),f,.69,0,wood)
    sash(m,x+ww*(left?.15:-.19),1.24,f,ww*.41,.94,l.id+(left?1:3),wood)
    if(left){
      m.box(x,2.62,f+.055,ww*.82,.94,.13,wood,'outsidewood')
      for(let j=0;j<4;j++)sash(m,x+(j-1.5)*ww*.196,2.64,f+.12,ww*.184,.77,l.id+j,wood)
      planter(m,x,2.02,f+.23,ww*.68,l.id+3)
    }else sash(m,x,2.47,f,.93,.7,l.id+5,wood,true)
    if(left){
      const ry=h+.63
      m.box(x,ry,z-.13,ww*.64,.5,.65,'#8b8c7c','zinc')
      for(let j=0;j<3;j++) sash(m,x+(j-1)*ww*.194,ry+.03,z+.20,ww*.172,.37,l.id+j+1,'#626e64')
      shedRoof(m,x,z-.08,ww*.73,.91,ry+.47,ry+.29,'#737a72')
    }
    if(!left)chimney(m,x-.41,h+.91,z-.26,.43)
  }
  crate(m,w*.27,.02,d*.49,.53); barrel(m,w*.40,.02,d*.45,.45)
}
function gableLodge(m,l) {
  const w=l.w,d=l.d, wb=w*.65,db=d*.73,x=-w*.105,z=-d*.10,h=3.41,f=z+db/2
  // Ridge runs toward the street; a lower side bay opens under the gallery.
  wing(m,l,x,z,wb,db,0,h,'#b7b09a')
  m.at(x,0,z,Math.PI/2,a=>pitchedRoof(a,db,wb,h+.10,1.52,l.id%2?'#6a665c':'#6f6559'))
  const sx=w*.34,sz=-d*.34,sw=w*.245,sd=d*.28
  wing(m,l,sx,sz,sw,sd,-.06,1.85,'#928573','stone')
  shedRoof(m,sx,sz,sw+.2,sd+.27,2.38,1.95,'#81745d','clayTile')
  sash(m,x,3.86,f,.61,.62,l.id+4,'#727b6b')
  door(m,x-.25,f,.79,1.61,'#726a56')
  sash(m,x,1.01,f,.91,.64,l.id+7,'#79735c')
  m.box(x,1.60,f+.45,wb+.09,.16,1.02,'#8c795f','outsidewood')
  for (const side of [-1,1]) {
    m.box(x+side*wb*.45,.80,f+.84,.095,1.65,.10,'#776851','wood')
    m.beam([x+side*wb*.41,1.26,f+.10],[x+side*wb*.41,1.55,f+.82],.11,.12,'#81705a','outsidewood')
  }
  railing(m,[x-wb*.48,1.70,f+.88],[x+wb*.46,1.70,f+.88])
  railing(m,[x-wb*.48,1.70,f+.07],[x-wb*.48,1.70,f+.88])
  const stairX=x+wb*.50+.39, head=f+.45, floor=1.67
  for(let j=0;j<11;j++) {
    const zz=head-j*.25, y=floor-j*.168
    m.box(stairX,y-.115,zz,.79,.23,.267,'#a99d85','stone')
    if(j%2===0)m.box(stairX+.39,y+.31,zz,.045,.69,.045,'#706c59','iron')
  }
  m.beam([stairX+.39,floor+.65,head],[stairX+.39,floor-.99,head-2.5],.06,.06,'#786e59','wood')
  chimney(m,x-wb*.25,h+.78,z-.45,.48);pot(m,x-.67,1.69,f+.32,.56,l.id+29,true)
}
const types={courtHouse,weaversRow,gableLodge,terraceFlat,atelierLoft}
export function buildOrchardHome(m,l) {
  if (!types[l.style]) return false
  m.at(l.x,l.y,l.z,l.angle,a=>{ types[l.style](a,l,wing); backHouse(a,l) })
  return true
}
