// The desk and lamp occupy one continuous room behind the long studio sash.
export function studioLamp(lot) {
  return [(lot.id%2 ? -.25 : .18)*lot.w, 2.91, lot.d/2-.25]
}

function workSheet(m, x, z, width, tilt, swatches) {
  m.at(x,2.554,z,swatches ? -.085 : .055,a=>{
    const h=width*.78, ink='#637a71'
    a.box(0,h/2,0,width+.052,h+.045,.032,'#9d8668','wood')
    a.quad([-width/2,0,.019],[width/2,0,.019],[width/2,h,.019],[-width/2,h,.019],'#dcd3b7','paper')
    if (swatches) {
      for (const [i,tone] of ['#839489','#a77969','#99956f','#738894'].entries()) {
        const left=width*(-.38+(i%2)*.42),y=h*(.17+Math.floor(i/2)*.35)
        a.quad([left,y,.024],[left+width*.28,y+.006,.024],[left+width*.275,y+h*.19,.024],[left+.004,y+h*.20,.024],tone,'paper')
        a.box(left+width*.082,y-.014,.026,width*.16,.005,.002,'#b1a793','paper')
      }
    } else {
      const point=t=>[(t-.47)*width*.65,h*(.13+t*.72),.023]
      a.rod(point(0),point(1),.0065,ink,'paint',6)
      for(let i=0;i<7;i++) {
        const t=.09+i*.105,side=i%2 ? 1 : -1, root=point(t)
        const X=root[0],Y=root[1],len=width*(.17+.031*Math.sin(i*2.4)),end=[X+side*len,Y+len*.51,.025]
        a.quad(root,[X+side*len*.52,Y+len*.56,.025],end,[X+side*len*.45,Y+len*.075,.025],i%3 ? ink:'#929777','paper')
      }
    }
    for(const side of [-1,1]) a.box(side*width*.41,h-.009,.032,.067,.023,.015,'#a59678','brass')
  },tilt)
}

export function furnishStudio(m,lot) {
  const { w,d,id }=lot, f=d/2, oak='#9b856d', drawer='#ac967b', trim='#657972'
  const left=-w/2+.19, right=w/2-.19, long=w-.55
  m.box(0,2.101,0,w-.16,.038,d-.14,'#ac9b7e','wood')
  m.box(0,2.54,-d*.087,w-.17,.87,.09,'#c2c0ab','plaster')
  const benchLine=f+.25
  m.box(0,2.50,benchLine-.63,long,.092,.68,oak,'wood')
  for(const x of [left+.20,.04,right-.23]) m.box(x,2.30,benchLine-.66,.09,.40,.44,oak,'outsidewood')
  // Shallow flat files, with brass card pulls. The bench top stays clear in front of them.
  m.box(right-.56,2.31,benchLine-.63,.93,.41,.53,oak,'wood')
  for(let i=0;i<4;i++) {
    const h=2.17+i*.089
    m.box(right-.56,h,benchLine-.354,.87,.076,.032,drawer,'wood')
    m.box(right-.56,h+.008,benchLine-.33,.093,.018,.019,'#b4a185','brass')
  }
  workSheet(m,-.116*w,f-.12,.62,-1.22,false)
  if(id%2) workSheet(m,.095*w,f-.13,.48,-1.09,true)
  for(let i=0;i<4;i++) m.at(right-.43+i*.014,2.56+.032*i,benchLine-.50-i*.01,.04*i-.06,a=>{
    a.box(0,0,0,.53,.026,.34,'#ddd4ba','paper')
    if(i===3) a.box(0,.016,0,.55,.009,.355,'#91a094','cloth')
  })
  const potX=left+.30
  m.lathe(potX,2.548,benchLine-.52,[[0,.074],[.024,.102],[.151,.091],[.174,.102],[.175,.074],[.145,.070]],'#8b9b91','ceramic',14)
  for(let k=0;k<5;k++) {
    const a=k*2.4,base=[potX+Math.cos(a)*.043,2.66,benchLine-.52+Math.sin(a)*.043]
    const tip=[potX+Math.cos(a)*.101,2.94+.047*Math.cos(2*k),benchLine-.52+Math.sin(a)*.115]
    m.rod(base,tip,.010,oak,'wood',6,.007)
    m.rod(tip,[tip[0]+.009,tip[1]+.042,tip[2]],.013,'#6e695a','cloth',6,.004)
  }
  const [lx,ly,lz]=studioLamp(lot), base=[lx+.21,2.568,lz-.19]
  m.disk(base[0],base[1],base[2],.116,.038,trim,'iron',14)
  const joint=[lx+.34,ly+.13,lz-.19], shade=[lx,ly+.104,lz]
  m.rod(base,joint,.020,'#9b957d','brass',8);m.rod(joint,shade,.017,'#9b957d','brass',8)
  m.lathe(lx,ly+.012,lz,[[0,.142],[.031,.137],[.082,.081],[.101,.032]],trim,'paint',16)
  m.lathe(lx,ly,lz,[[-.034,0],[-.026,.089],[.010,.134]],'#e4dbbf','lit1',16)
  // A roll shade covers just the last light. Its hem and cord show through the glass at an angle.
  const end=right-.37, blindWidth=.59, drop=.21+(id%3)*.084
  m.rod([end-blindWidth/2,3.11,f-.091],[end+blindWidth/2,3.11,f-.091],.038,'#b9b39a','linen',9)
  m.quad([end-blindWidth/2,3.11-drop,f-.084],[end+blindWidth/2,3.11-drop,f-.084],
    [end+blindWidth/2,3.104,f-.086],[end-blindWidth/2,3.104,f-.086],'#c1baa1','linen')
  m.rod([end+.34,3.09,f-.089],[end+.34,2.79,f-.094],.006,'#b5a485','linen',5)
}
