// Pressed and folded sheet metal. These fittings share the carriage's existing train finishes.
const pewter = '#89958d', enamel = '#5d706b', gold = '#c4b397'
const plan = [[-.35,-.21],[-.30,-.275],[.28,-.275],[.34,-.21],[.34,.21],[.28,.275],[-.30,.275],[-.35,.21]]

function intake(m, along, orientation) {
  m.at(along,2.293,0,orientation,a=>{
    const courses=[[.00,1.02],[.028,1.06],[.043,.99],[.132,.90],[.147,.82]]
    const p=(n,[y,k])=>[plan[n][0]*k, y, plan[n][1]*k]
    for(let i=0;i<plan.length;i++) {
      const j=(i+1)%plan.length
      for(let k=1;k<courses.length;k++){
        const bottom=courses[k-1],top=courses[k]
        a.quad(p(i,bottom),p(i,top),p(j,top),p(j,bottom),k===2?pewter:enamel,'zinc')
      }
      a.tri([0,.147,0],p(j,courses.at(-1)),p(i,courses.at(-1)),'#535e5b','iron')
    }
    for(let i=0;i<6;i++){
      const x=-.237+i*.085
      for(const side of [-1,1]) {
        const half=side*.170
        const blade=[[x-.031,.150,0],[x+.029,.177,0],[x+.029,.158,half],[x-.031,.150,half]]
        if(side>0)blade.reverse()
        a.quad(...blade,pewter,'zinc')
      }
    }
    for(const z of [-.19,.19]) a.beam([-.267,.151,z],[.26,.151,z],.027,.020,enamel,'iron')
  })
}

export function coachRoofFittings(m,index) {
  intake(m,-1.60,0)
  intake(m,1.45,Math.PI)
  if(index!==1) return
  for(const z of [-.19,.19]){
    for(const x of [-.63,.11]) {
      m.lathe(x,2.303,z,[[0,.045],[.022,.055],[.031,.032],[.044,.050],[.059,.031],[.077,.037]],'#a8a795','ceramic',10)
    }
    m.beam([-.68,2.387,z],[.17,2.387,z],.040,.042,enamel,'iron')
    m.rod([-.61,2.395,z],[.03,2.455,z],.021,enamel,'iron',8)
    m.rod([.03,2.455,z],[-.48,2.55,z],.018,pewter,'iron',8)
    m.rod([-.36,2.396,z],[.03,2.453,z],.011,gold,'brass',7)
  }
  m.beam([-.61,2.395,-.19],[-.61,2.395,.19],.031,.035,enamel,'iron')
  m.beam([-.48,2.55,-.30],[-.48,2.55,.30],.025,.034,'#6b6759','brass')
  for(const s of [-1,1]) m.rod([-.48,2.55,s*.30],[-.47,2.526,s*.39],.012,'#9d937c','brass',7)
}

// A small cast maker's plate belongs to each car. The willow emblem is picked out in the enamel.
export function coachSidePlate(m,index) {
  const cx=.035, cy=.708, front=.037, rx=.217, ry=.079, n=20
  const ring=(t,k,z)=>[cx+rx*k*Math.cos(t),cy+ry*k*Math.sin(t),z]
  for(let i=0;i<n;i++) {
    const a=2*Math.PI*i/n,b=2*Math.PI*(i+1)/n
    m.quad(ring(a,1,front-.008),ring(b,1,front-.008),ring(b,.91,front+.002),ring(a,.91,front+.002),gold,'brass')
    m.tri([cx,cy,front+.002],ring(a,.91,front+.002),ring(b,.91,front+.002),'#536660','paint')
  }
  const z=front+.005
  for(const s of [-1,1]) {
    const root=[cx-.012,cy-.030,z], tip=[cx+s*.104,cy+.032,z]
    const stem=[root,[cx+s*.046,cy+.006,z],tip,[cx+s*.065,cy-.009,z]]
    const leaf=[[cx+s*.054,cy-.009,z],[cx+s*.091,cy-.010,z],[cx+s*.134,cy+.007,z],[cx+s*.106,cy-.018,z]]
    if(s>0) stem.reverse()
    if(s<0) leaf.reverse()
    m.quad(...stem,gold,'brass')
    m.quad(...leaf,gold,'brass')
  }
  for(let i=0;i<=index;i++) m.box(cx+(i-index/2)*.024,cy-.042,z,.012,.017,.004,gold,'brass')
}
