import { tint } from '../../objects/brumere-everyday-objects/model.js'

// Bent plywood supports a stitched pad. Three curved courses carry the highlight round its edge.
function cushion(m,w,h,d,cloth) {
  const radius=Math.min(.060,d*.18,w*.18),points=[]
  for(let i=0;i<4;i++) {
    const sx=i===0||i===3?1:-1,sz=i<2?1:-1
    for(let j=0;j<=3;j++){
      const a=(i+j/3)*Math.PI/2
      points.push([sx*(w/2-radius)+Math.cos(a)*radius,sz*(d/2-radius)+Math.sin(a)*radius])
    }
  }
  const courses=[[-.5,.91],[-.34,.992],[-.18,1],[.19,1],[.40,.952],[.50,.84]]
  const at=([x,z],[v,k])=>[x*k,v*h,z*k]
  for(let j=0;j<points.length;j++){
    const a=points[j],b=points[(j+1)%points.length]
    for(let k=1;k<courses.length;k++){
      const lo=courses[k-1],hi=courses[k]
      m.quad(at(a,lo),at(a,hi),at(b,hi),at(b,lo),tint(cloth,k===2?.83:k===3?1.04:1),'cloth')
    }
    m.tri([0,h*.54,0],at(b,courses[5]),at(a,courses[5]),cloth,'cloth')
  }
}
export function carriageSeat(m,x,tone) {
  m.box(x,.76,-.27,.26,.31,.19,'#7e7364','iron')
  m.at(x,.988,-.27,0,b=>cushion(b,.47,.127,.40,tone))
  m.at(x-.17,1.249,-.27,0,b=>cushion(b,.535,.103,.40,tone),0,Math.PI/2+.106)
  // A washable head cloth folds across the top of the back. Fine steam-bent timber edges the aisle arm.
  m.at(x-.184,1.445,-.27,0,b=>cushion(b,.127,.100,.25,'#cabfa9'),0,Math.PI/2+.106)
  const path=[[x-.19,1.36,-.47],[x-.15,1.235,-.47],[x-.10,1.202,-.47],[x+.073,1.202,-.47],[x+.11,1.177,-.47]]
  for(let i=1;i<path.length;i++)m.rod(path[i-1],path[i],.021,'#95826a','wood',7)
  m.rod([x+.073,.98,-.47],[x+.073,1.19,-.47],.012,'#a39881','brass',6)
}

// The curtain is gathered at a tie and opens again below it. Lamplight catches the ridges
// of the weave, with clear glass left between them and the opposite bank of seats.
export function gatheredCurtain(m, x, hand, tone) {
  const rows = [[1.965, .128, .015], [1.82, .108, .019], [1.53, .039, .008],
    [1.37, .076, .014], [1.20, .090, .018]]
  const point = ([height, width, depth], u) => [x + hand * (u * width - .012),
    height + .009 * Math.sin(3.14 * u), -.088 - depth * (1 + Math.cos(u * 20.5))]
  for (let i = 1; i < rows.length; i++) {
    for (let j = 0; j < 12; j++) {
      const u = j / 12, v = (j + 1) / 12
      m.quad(point(rows[i-1],u), point(rows[i-1],v), point(rows[i],v), point(rows[i],u), tone, 'cloth')
    }
  }
  m.rod([x - hand*.014,1.519,-.100], [x + hand*.034,1.536,-.111], .006, '#a88a64', 'brass', 6)
}

export function parcelsOnBoard(m, car) {
  // Fix the rack to the far wall. Its rail, two cantilevers and slatted base are visible through the saloon.
  const x = -1.52 + car*.76, z = -.60, y = 1.66
  for (const along of [-.55,.54]) {
    m.rod([x+along,y-.18,z-.142], [x+along,y,z+.152], .016, '#8d8776', 'brass', 7)
    m.rod([x+along,y,z-.142], [x+along,y,z+.152], .014, '#abb0a6', 'zinc', 7)
  }
  for (const across of [-.12,-.025,.071,.15])
    m.rod([x-.57,y,z+across], [x+.57,y,z+across], .012, '#a6a89a', 'zinc', 7)
  if (car === 1) {
    m.at(x-.02, y+.074, z, -.05, bag => {
      cushion(bag,.48,.135,.258,'#879387')
      for (const strap of [-.145,.154]) bag.box(strap,.067,0,.024,.016,.233,'#80654f','wood')
      bag.rod([-.055,.076,-.018],[-.047,.118,-.011],.011,'#796250','wood',7)
      bag.rod([-.047,.118,-.011],[.069,.119,-.011],.011,'#796250','wood',7)
      bag.rod([.069,.119,-.011],[.078,.076,-.018],.011,'#796250','wood',7)
    })
  } else if (car === 0) {
    // A folded timetable on a single window seat.
    m.at(.50,1.061,.51,-.2,paper=>{
      paper.quad([-.089,0,-.075],[-.003,.008,-.081],[.01,.009,.077],[-.082,.002,.083],'#c8c6ad','paper')
      paper.quad([-.003,.008,-.081],[.082,.003,-.080],[.090,0,.072],[.01,.009,.077],'#ded6bc','paper')
      paper.box(-.043,.009,.018,.061,.003,.012,'#7b8a83','paint')
    })
  }
}

export function drivingCab(m,index,side,length,cream,red) {
  m.at(side*(length/2+.006),0,0,side*Math.PI/2,a=>{
    const nickel='#87928c', steel='#586866',pane='coachPane'+index
    a.box(0,.785,0,1.32,.76,.052,cream,'paint')
    a.box(0,.692,.029,1.31,.377,.025,red,'paint')
    a.box(0,2.021,0,1.32,.236,.055,cream,'paint')
    for(const [xx,w] of [[-.625,.075],[0,.076],[.625,.075]])a.box(xx,1.544,0,w,.76,.058,cream,'paint')
    for(const xx of [-.314,.314]) {
      const hw=.266,sill=1.177,head=1.909
      for(const yy of [sill,head])a.box(xx,yy,.026,hw*2+.045,.035,.059,steel,'iron')
      for(const sign of [-1,1])a.box(xx+sign*hw,1.543,.026,.034,.757,.059,steel,'iron')
      a.quad([xx-hw+.012,sill+.012,.024],[xx+hw-.012,sill+.012,.024],[xx+hw-.012,head-.012,.024],[xx-hw+.012,head-.012,.024],
        '#d1d6cc',pane,[[0,0],[1,0],[1,1],[0,1]])
      a.rod([xx-.13,sill+.035,.071],[xx+.08,1.49,.078],.010,steel,'iron',6)
      a.rod([xx-.023,1.378,.083],[xx+.17,1.608,.085],.012,'#484d4a','iron',6)
      a.box(xx+.02,1.11,-.29,.56,.09,.46,'#8e8776','paint')
      for(const v of [-.095,.069])a.at(xx+v,1.165,-.25,0,b=>b.disk(0,0,0,.043,.014,nickel,'iron',12))
    }
    a.box(0,1.13,-.345,1.19,.17,.09,'#726d5d','wood')
    a.rod([-.31,1.16,-.30],[-.33,1.32,-.36],.017,'#aea084','brass',7)
    a.box(.18,.77,-.60,.20,.35,.20,steel,'iron')
    a.at(.18,.997,-.62,0,b=>cushion(b,.40,.10,.32,'#778683'))
    a.box(.18,1.185,-.73,.36,.34,.049,'#778683','cloth')
    a.box(0,2.012,.045,.49,.14,.055,steel,'iron')
    a.box(0,2.012,.077,.35,.09,.018,'#dfc89f','lit3')
  })
}

// Pressed aluminium around a rubber seal. The corner radius also trims the square panel opening.
export function saloonSash(m,x,half,cream,isDoor) {
  const y=1.535, height=.496, corner=.062
  for(let side=0;side<4;side++) {
    const sx=side===0||side===3?1:-1,sy=side<2?1:-1
    const point=(angle,thickness,z)=>[x+sx*(half-corner)+Math.cos(angle)*(corner-thickness),
      y+sy*(height-corner)+Math.sin(angle)*(corner-thickness),z]
    const elbow=[x+sx*half,y+sy*height,.022]
    for(let j=0;j<5;j++) {
      const a=(side+j/5)*Math.PI/2,b=(side+(j+1)/5)*Math.PI/2
      m.tri(elbow,point(b,0,.022),point(a,0,.022),cream,'paint')
    }
    const next=side+1,ex=next===0||next===3||next===4?1:-1,ey=next<2||next===4?1:-1
    for(const [offset,inner,z,colour,finish] of [[0,.012,.035,'#909d98','zinc'],[.012,.029,.028,'#515a57','iron']]) {
      for(let j=0;j<5;j++){
        const a=(side+j/5)*Math.PI/2,b=(side+(j+1)/5)*Math.PI/2
        m.quad(point(a,offset,z),point(b,offset,z),point(b,inner,z),point(a,inner,z),colour,finish)
      }
      const a=next*Math.PI/2, end=(t)=>[x+ex*(half-corner)+Math.cos(a)*(corner-t),y+ey*(height-corner)+Math.sin(a)*(corner-t),z]
      m.quad(point(a,offset,z),end(offset),end(inner),point(a,inner,z),colour,finish)
    }
  }
  m.box(x,1.811,.028,half*2-.056,.019,.044,'#8c9791','zinc')
  const bottom=isDoor?.508:.922
  if(isDoor){
    for(const s of [-1,1])m.box(x+s*(half+.047),1.31,.021,.012,1.596,.016,'#807b6e','iron')
    m.box(x,2.10,.028,half*2+.09,.023,.024,'#a8a995','zinc')
    m.box(x,bottom,.039,half*2+.09,.049,.092,'#a8aa9e','zinc')
    for(let j=0;j<4;j++)m.box(x+.011,.674+j*.038,.030,.283,.011,.016,'#9a6e5f','paint')
  } else {
    for(const s of [-1,1])m.disk(x+s*.23,bottom,-.012,.014,.018,'#b2ab98','zinc',7)
  }
}

export const coachLampX = [-1.84, .02, 1.88]
