import { furnishStudio } from './drawing-room.js'
import { books, pot, planter, barrel } from '../../objects/brumere-everyday-objects/objects.js'
import { sash } from './buildings.js'
import { shedRoof, door } from './town-joinery.js'

const zinc='#798c88', ash='#9a866b', iron='#657471'
export function rainLeader(m,x,z,eave,base=0) {
  m.rod([x,eave,z],[x,eave-.29,z-.13],.039,zinc,'zinc',8)
  m.rod([x,eave-.29,z-.13],[x,base+.18,z-.13],.041,zinc,'zinc',8)
  for(const h of [.28,.74])m.disk(x,base+(eave-base)*h,z-.13,.056,.052,'#757a6f','iron',8)
  m.rod([x,base+.18,z-.13],[x,base+.055,z+.13],.044,zinc,'zinc',8)
}
function gutter(m,w,z,h) {
  m.rod([-w/2,h,z],[w/2,h,z],.062,zinc,'zinc',8)
  rainLeader(m,w/2-.17,z,h)
}
function woodStore(m,x,z) {
  m.at(x,0,z,0,a=>{
    for(const s of [-1,1])a.box(s*.52,.47,.26,.075,.93,.08,ash,'outsidewood')
    a.box(0,.095,.12,1.14,.13,.58,'#87735e','wood');shedRoof(a,0,.12,1.28,.78,1.22,.95,'#7d8983')
    for(let j=0;j<4;j++)for(let k=0;k<6-(j%2);k++) {
      const xx=(k-(5-j%2)*.5)*.172,yy=.21+j*.139,tip=.35+.023*Math.sin(k*2+j)
      a.rod([xx,yy,-.07],[xx+.018,yy,tip],.09,'#8e795f','outsidewood',8,.081)
      a.rod([xx+.018,yy,tip],[xx+.018,yy,tip+.01],.067,'#b99e73','wood',8)
    }
  })
}
function casement(m,x,y,z,w,h,id,trim) {
  sash(m,x,y,z,w,h,id,trim)
  m.box(x,y+h/2+.115,z+.047,w+.24,.12,.17,'#b0ada0','stone')
}
export function backHouse(m,l) {
  const {w,d,id}=l,trim=id%2?'#647b75':'#747b6e'
  if(l.style==='courtHouse'){
    const cx=-w*.185,cz=-d*.18,ww=w*.57,dd=d*.66,h=id%3===0?3.98:3.70
    m.at(cx,0,cz-dd/2,Math.PI,a=>{
      gutter(a,ww+.38,.23,h+.08)
      casement(a,-ww*.20,2.65,.01,.86,.93,id+2,trim)
      sash(a,ww*.21,1.25,.008,.94,.81,id+4,trim)
      if(id%2)woodStore(a,-ww*.19,.29);else planter(a,ww*.19,.77,.23,1.11,id+12)
    })
    for(const side of [-1,1])m.at(cx+side*ww/2,0,cz,side*Math.PI/2,a=>{
      casement(a,-.22,2.47,.006,.71,.82,id+3,trim);sash(a,.33,1.05,.008,.64,.62,id+9,trim)
      a.box(0,h+.32,.023,.37,.32,.06,'#697a74','wood')
      for(let j=0;j<4;j++)a.box(0,h+.22+j*.066,.069,.33,.025,.038,'#97a299','wood')
    })
    const sx=w*.273,sw=w*.34,sz=.04,sd=d*.91
    m.at(sx,0,sz-sd/2,Math.PI,a=>{door(a,-sw*.11,.01,.73,-.035,trim);gutter(a,sw+.17,.22,2.11)})
    m.at(sx+sw/2,0,sz,Math.PI/2,a=>{sash(a,.47,1.18,.012,.80,.73,id+7,trim);barrel(a,-.85,-.02,.34,.74)})
  }else if(l.style==='weaversRow'){
    for(const left of [true,false]){
      const ww=w*(left?.53:.425),cx=left?-w*.225:w*.267,cz=left?-.18:.19, dd=d*(left?.86:.85),h=left?3.5:3.0
      m.at(cx,0,cz-dd/2,Math.PI,a=>{
        gutter(a,ww+.36,.226,h+.065)
        if(left){
          const jx=-ww*.12
          a.box(jx,1.28,.14,ww*.64,1.09,.34,trim,'outsidewood')
          for(let j=0;j<3;j++)sash(a,jx+(j-1)*ww*.192,1.32,.313,ww*.167,.76,id+j+4,trim)
          shedRoof(a,jx,.09,ww*.69,.77,1.99,1.80,zinc)
          casement(a,ww*.16,2.67,0,.64,.62,id+7,trim)
        }else{door(a,-ww*.16,.015,.73,0,trim);sash(a,ww*.26,1.36,.01,.52,.67,id+1,trim);woodStore(a,ww*.19,.25)}
      })
      const sign=left?-1:1
      m.at(cx+sign*ww/2,0,cz,sign*Math.PI/2,a=>{sash(a,-.46,1.21,.008,.91,.83,id+11,trim);casement(a,.52,2.47,0,.65,.67,id+9,trim)})
    }
  }else if(l.style==='gableLodge'){
    const cx=-w*.105,cz=-d*.1,ww=w*.65,dd=d*.73,f=cz+dd/2
    m.at(cx,0,cz-dd/2,Math.PI,a=>{
      casement(a,0,3.6,.014,.73,.78,id+3,trim)
      door(a,-.59,.01,.75,0,trim);sash(a,.54,1.34,.008,.83,.78,id+11,trim)
      shedRoof(a,-.53,.36,1.6,.94,2.25,1.98,'#899690');pot(a,.76,.04,.31,.65,id,true)
      for(const s of [-1,1])a.beam([-.53+s*.62,1.66,.08],[-.53+s*.62,2.02,.7],.08,.07,ash,'wood')
    })
    m.at(cx-ww/2,0,cz,-Math.PI/2,a=>{gutter(a,dd+.35,.24,3.5);sash(a,-.61,2.39,.008,.83,.85,id+1,trim);sash(a,.65,1.36,.008,.76,.81,id+12,trim)})
    const stairX=cx+ww*.5+.39
    for(const s of [-1,1])m.beam([stairX+s*.327,1.48,f+.45],[stairX+s*.327,-.18,f-2.05],.12,.23,'#928975','stone')
  }
}
function parapet(m,x,z,w,d,y,solid) {
  for(const s of [-1,1]) {
    m.box(x,y+.13,z+s*d/2,w+.1,.26,.115,solid,'plaster');m.box(x,y+.29,z+s*d/2,w+.17,.065,.17,zinc,'zinc')
    m.box(x+s*w/2,y+.13,z,.115,.26,d,solid,'plaster');m.box(x+s*w/2,y+.29,z,.17,.065,d+.09,zinc,'zinc')
  }
}
export function terraceFlat(m,l,wing) {
  const {w,d,id}=l, finish=id%2?'#cec9b6':'#b6bcb3',xx=-w*.16,zz=-d*.17
  wing(m,l,0,0,w,d,0,2.33,finish)
  m.box(0,2.43,0,w+.19,.16,d+.19,'#a9a797','stone');parapet(m,0,0,w,d,2.51,finish)
  wing(m,l,xx,zz,w*.56,d*.49,2.47,1.93,'#a08e75','outsidewood')
  shedRoof(m,xx,zz,w*.56+.24,d*.49+.28,4.69,4.52,'#758680')
  for(const dir of [-1,1])m.at(0,0,dir*d/2,dir<0?Math.PI:0,a=>{
    door(a,-w*.24,0,.84,.05,iron)
    casement(a,w*.16,1.31,.01,w*.38,.99,id+3,iron)
    a.box(0,2.28,.18,w+.25,.115,.51,'#aab4a7','zinc')
    if(dir>0)for(const x of [-w*.32,w*.31])a.beam([x,1.96,.075],[x,2.25,.36],.065,.065,iron,'iron')
  })
  for(const dir of [-1,1])m.at(dir*w/2,0,0,dir*Math.PI/2,a=>casement(a,.11,1.24,.01,1.19,.89,id+8,iron))
  m.at(xx,0,zz+d*.245,0,a=>{door(a,0,0,.70,2.5,iron);sash(a,-w*.17,3.57,0,.53,.72,id+2,iron)})
  m.at(xx,0,zz-d*.245,Math.PI,a=>sash(a,.15,3.5,0,w*.30,.70,id+6,iron))
  const terraceZ=d*.35
  for(let j=0;j<3;j++){
    const x=w*(.03+.17*j);m.box(x,2.65,terraceZ,.71,.29,.43,'#928272','ceramic');planter(m,x,2.78,terraceZ,.64,id+j)
  }
  for(const s of [-1,1])m.box(s*w*.43,2.87,d*.41,.048,.69,.048,iron,'iron')
  m.rod([-w*.43,3.20,d*.41],[w*.43,3.20,d*.41],.024,iron,'iron',7)
  rainLeader(m,w*.44,d/2+.20,2.49)
}
export function atelierLoft(m,l,wing) {
  const {w,d,id}=l, f=d/2, metal='#617873', back=-f, frontH=3.18,rearH=2.52
  wing(m,l,0,0,w,d,0,1.95,'#ad9681','brick')
  m.box(0,2.03,0,w+.12,.12,d+.11,'#bec0af','stone')
  const cut=-d*.11
  for(const side of [-1,1])m.at(w/2*side,0,0,side*Math.PI/2,a=>{
    const v=z=>-side*z
    a.extrusion([[v(back),2.04],[v(f),2.04],[v(f),frontH],[v(cut+.02),4.52],[v(cut-.03),3.06],[v(back),rearH]],-.075,.075,'#b4bbb0','plaster')
    sash(a,.02,1.08,.08,.71,.79,id+3,metal)
  })
  // The tall north light faces the working bench, and stops at the eaves of a separate rear roof.
  shedRoof(m,0,(f+cut)/2,w+.31,f-cut+.23,4.54,frontH,'#798c88')
  shedRoof(m,0,(back+cut)/2,w+.31,cut-back+.23,rearH,3.06,'#889793')
  for(const [z,h,sign] of [[f,frontH,1],[back,rearH,-1],[cut,4.49,-1]])m.at(0,0,z,sign<0?Math.PI:0,a=>{
    const lo=z===cut?3.08:2.05
    a.box(0,lo+.033,0,w,.066,.09,metal,'iron')
    const left=-w/2+.06, right=w/2-.06
    a.quad([left,lo+.033,-.012],[right,lo+.033,-.012],[right,h-.017,-.012],[left,h-.017,-.012],'#bdcac3','greenGlass')
    const n=Math.ceil(w/.68)
    for(let j=0;j<=n;j++)a.box((j/n-.5)*(w-.1),(lo+h)/2,.035,.042,h-lo,.082,metal,'iron')
  })
  furnishStudio(m,l)
  m.at(0,0,f,0,a=>{door(a,-w*.27,0,.83,.04,metal);sash(a,w*.14,1.24,0,1.31,.73,id+9,metal)})
  m.at(0,0,back,Math.PI,a=>{sash(a,0,1.18,0,1.46,.75,id+3,metal);woodStore(a,-w*.28,.26)})
  rainLeader(m,w*.42,f+.15,frontH)
}
