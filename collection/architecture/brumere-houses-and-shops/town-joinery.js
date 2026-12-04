// Sections are written in the building's local axes, with the entrance facing +Z.
export function pitchedRoof(m, w, d, eave, rise, colour, finish = 'roof', overhang = .23) {
  const a = w/2+overhang, b = d/2+overhang, ridge = eave+rise
  const roof = [[[-a,eave,b],[a,eave,b],[a,ridge,0],[-a,ridge,0]],
    [[a,eave,-b],[-a,eave,-b],[-a,ridge,0],[a,ridge,0]]]
  for (const face of roof) {
    m.quad(...face,colour,finish,[[0,0],[w+.46,0],[w+.46,Math.hypot(b,rise)],[0,Math.hypot(b,rise)]])
    m.beam(face[0],face[1],.12,.12,'#695f4d','outsidewood')
  }
  m.rod([-a,ridge+.017,0],[a,ridge+.017,0],.062,finish==='clayTile'?'#8e6d52':'#6a706b',finish,8)
  for(const side of [-1,1]) {
    const xx=side*w/2, f=[xx,eave,b-overhang], back=[xx,eave,-b+overhang],peak=[xx,ridge,0]
    m.tri(...(side<0?[f,peak,back]:[back,peak,f]),'#b4a893','plaster')
    for(const v of [f,back])m.beam(v,peak,.095,.095,'#726959','outsidewood')
  }
}
export function door(m,x,z,width= .85,base=0,colour='#53655c') {
  const h=1.88
  m.box(x,base+h/2,z+.01,width+.18,h+.13,.13,'#786e5a','stone')
  m.box(x,base+h/2,z+.09,width,h,.09,colour,'outsidewood')
  // Privacy glass catches narrow vertical highlights. The transmitted light comes from the open part of the room.
  const span=width*.69, ribs=12, foot=base+1.085,head=foot+.57
  for(let i=0;i<ribs*2;i++) {
    const edge=j=>[x+span*(j/(2*ribs)-.5),z+.161+(j%2)*.0022]
    const [u,v]=edge(i),[uu,vv]=edge(i+1),left=.34+.44*i/(2*ribs),right=.34+.44*(i+1)/(2*ribs)
    m.quad([u,foot,v],[uu,foot,vv],[uu,head,vv],[u,head,v],'#a8b4aa','pane0',[[left,.34],[right,.34],[right,.61],[left,.61]])
  }
  for(const s of [-1,1])m.box(x+s*width*.24,base+.51,z+.15,width*.33,.66,.023,'#716e5a','outsidewood')
  m.box(x,base+1.37,z+.17,.034,.57,.025,'#6e705e','wood')
  m.box(x+width*.34,base+.91,z+.19,.12,.035,.042,'#b3a17b','brass')
  m.box(x,base+.015,z+.20,width+.23,.09,.37,'#b8af97','stone')
}
export function chimney(m,x,y,z,w=.51) {
  m.box(x,y+.49,z,w,.98,w*.88,'#896f5c','brick')
  m.box(x,y+.94,z,w+.15,.13,w,'#aa947e','stone')
  for(const s of [-1,1])m.lathe(x+s*w*.24,y+1,z,[[0,.094],[.18,.082],[.20,.105],[.24,.094],[.24,.06]],'#967157','ceramic',8)
}
export function shedRoof(m,x,z,w,d,backY,frontY,colour,finish='zinc') {
  const r=w/2,back=z-d/2,front=z+d/2
  const points=[[x-r,frontY,front],[x+r,frontY,front],[x+r,backY,back],[x-r,backY,back]]
  m.quad(...points,colour,finish)
  m.beam(points[0],points[1],.105,.105,'#635c50','outsidewood')
  for(const s of [-1,1])m.beam([x+r*s,frontY,front],[x+r*s,backY,back],.09,.09,'#736958','outsidewood')
}
