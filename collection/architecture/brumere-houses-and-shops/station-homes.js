// The instrument repairer's bow window and the fruit dryer's open larder both use the wall
// as their back. +Z faces the street. The repair lamp is shared with the local lighting survey.
const iron = '#596c69', oak = '#9b856c', lead = '#788782'
export const instrumentLamp = lot => [lot.w*.265-.52,1.77,lot.d/2+.40]

const bow = [[-.84,.025],[-.84,.35],[-.58,.65],[.58,.65],[.84,.35],[.84,.025]]
function bowCap(m,height,thickness,overhang,colour,kind) {
  const ring=bow.map(([x,z])=>[x*overhang,z*overhang])
  for(let j=0;j<ring.length;j++) {
    const [x,z]=ring[j],[u,v]=ring[(j+1)%ring.length], top=height+thickness
    m.quad([x,height,z],[u,height,v],[u,top,v],[x,top,z],colour,kind)
    m.tri([0,top,.29],[x,top,z],[u,top,v],colour,kind)
    m.tri([0,height,.29],[u,height,v],[x,height,z],colour,kind)
  }
}
function dismantledDial(m,x,y,z,r) {
  m.at(x,y,z-.012,0,a=>a.disk(0,0,0,r,.024,'#e6e0cb','ceramic',32),Math.PI/2)
  m.ring(x,y,z+.007,r*1.06,r*.92,.027,'#9c8960','brass',32)
  for(let i=0;i<24;i++) {
    const a=i*Math.PI/12, end=.84*r, start=(i%2?.76:.67)*r
    m.rod([x+Math.sin(a)*start,y+Math.cos(a)*start,z+.009],[x+Math.sin(a)*end,y+Math.cos(a)*end,z+.009],i%2?.0025:.0045,iron,'iron',5)
  }
  m.ring(x,y,z+.012,.018,.008,.009,'#69736c','iron',12)
}
export function instrumentWindow(m,lot) {
  const x=lot.w*.265, z=lot.d/2, sill=.87, head=2.055
  m.at(x,0,z,0,a=>{
    for(const u of [-.56,.56])a.beam([u,.46,.06],[u,sill-.045,.52],.067,.071,iron,'iron')
    bowCap(a,sill-.064,.080,1.075,'#b7b9a9','stone')
    bowCap(a,sill+.017,.082,1.02,oak,'outsidewood')
    bowCap(a,head,.055,1.035,iron,'paint');bowCap(a,head+.057,.042,1.095,lead,'zinc')
    a.box(0,1.48,.041,1.62,1.11,.075,'#8a917e','plaster')
    a.box(0,1.13,.115,1.59,.30,.045,'#a29575','wood')
    a.box(0,1.025,.335,1.32,.056,.47,oak,'wood')
    for(const u of [-.42,.44])a.box(u,.98,.27,.045,.14,.044,iron,'iron')
    // One brass movement rests in its cradle. The unmounted enamel face has an empty spindle hole.
    a.box(-.12,1.27,.117,.53,.46,.053,'#646c60','outsidewood')
    dismantledDial(a,-.12,1.34,.156,.208)
    a.box(.39,1.086,.35,.38,.065,.27,'#877b5f','wood')
    for(const [u,h,r] of [[.34,1.205,.092],[.46,1.238,.062],[.437,1.15,.041]]) {
      a.ring(u,h,.354,r,r*.74,.019,'#b09b68','brass',18)
      for(let i=0;i<3;i++) {const angle=i*Math.PI/3,dx=r*Math.cos(angle),dy=r*Math.sin(angle);a.rod([u-dx,h-dy,.354],[u+dx,h+dy,.354],.0054,'#9a8758','brass',5)}
    }
    a.at(-.29,1.06,.392,-.18,b=>{
      b.box(0,0,0,.34,.012,.174,'#d4cbb1','paper')
      for(const u of [-.073,.067]) b.rod([u,.014,-.035],[u+.025,.014,.057],.005,iron,'iron',6)
    })
    a.rod([-.63,1.08,.23],[-.66,1.60,.21],.019,iron,'iron',7)
    a.rod([-.66,1.60,.21],[-.52,1.85,.40],.017,iron,'iron',7)
    a.lathe(-.52,1.77,.40,[[0,.112],[.021,.117],[.088,.067],[.101,.034]],'#678079','paint',18)
    a.lathe(-.52,1.763,.40,[[0,0],[.006,.085],[.021,.093]],'#ddd9b7','lit1',16)
    for(let j=0;j<bow.length;j++){
      const [u,v]=bow[j];a.box(u,(head+sill)/2,v,.046,head-sill,.05,iron,'paint')
      if(j===bow.length-1)break
      const [nx,nz]=bow[j+1]
      a.quad([u,sill+.096,v],[nx,sill+.096,nz],[nx,head-.021,nz],[u,head-.021,v],'#cedad1','greenGlass')
      a.beam([u,head-.215,v],[nx,head-.215,nz],.024,.035,iron,'paint')
    }
    a.box(.19,1.95,.648,.022,.19,.031,iron,'paint')
  })
}

export function fruitDryer(m,lot) {
  const roof='#83908a', frame='#87846d', base=.76, top=2.08, w=.95, depth=.73
  m.at(lot.w*.255,0,lot.d/2,0,a=>{
    for(const u of [-w+.07,w-.07]) {
      a.beam([u,.31,.055],[u,base,.58],.077,.078,iron,'iron')
      a.box(u,(top+base)/2,depth-.04,.075,top-base,.07,frame,'outsidewood')
    }
    a.box(0,base,depth/2,w*2+.09,.092,depth+.06,oak,'outsidewood')
    a.box(0,1.405,.053,w*2,1.20,.077,'#848574','plaster')
    // Open slatted trays dry the fruit in moving air. One tray is drawn out on its runners.
    for(const [j,h] of [.88,1.28,1.68].entries()) {
      const fore=depth-(j===1?.005:.135), back=.105
      for(let k=0;k<14;k++)a.box(-w+.12+k*.125,h,(back+fore)/2,.063,.035,fore-back,'#a28c68','wood')
      for(const z of [fore,back])a.box(0,h+.034,z,w*2-.09,.063,.034,'#a3916f','wood')
      for(const u of [-w+.085,w-.085])a.box(u,h+.034,(fore+back)/2,.038,.066,fore-back,'#938264','wood')
      for(let k=0;k<(j===2?6:11);k++){
        const u=-.68+(k%6)*.25+.034*Math.sin(k*4.2+j), v=fore-.115-Math.floor(k/6)*.18
        if(j===1 && k>6)continue
        a.lathe(u,h+.02,v,[[0,.044],[.032,.073],[.074,.065],[.097,.033],[.090,.009]],['#aa845f','#a5935d','#af7961'][(k+j)%3],'paint',9)
        a.rod([u,h+.105,v],[u+.012,h+.134,v],.005,'#716b51','wood',5)
      }
    }
    a.at(-w+.052,0,.37,Math.PI/2,b=>{
      for(let j=0;j<7;j++)b.at(0,base+.16+j*.156,0,0,q=>q.box(0,0,0,.67,.037,.136,frame,'outsidewood'),-.28)
    })
    for(let i=0;i<6;i++)a.at(-.80+i*.32,top+.074,depth/2,0,b=>{
      b.box(0,0,0,.325,.052,depth+.26,roof,'zinc');b.box(-.15,.026,0,.019,.029,depth+.252,'#74837b','zinc')
    },.14)
    a.rod([-w-.075,top+.004,depth+.108],[w+.075,top+.004,depth+.108],.025,'#738078','zinc',9)
  })
}
