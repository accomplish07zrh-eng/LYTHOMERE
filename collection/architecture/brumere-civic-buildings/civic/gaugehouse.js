import { Group } from 'three'
import { ground, bank, railZ, quay } from '#brumere/scene/valley.js'
import { Model, TAU, clamp, mix } from '../../../objects/brumere-everyday-objects/model.js'
import { chair, cup } from '../../../objects/brumere-everyday-objects/objects.js'
import { glazing, door, slab, rectangle, lotPoint } from './parts.js'
import { gaugeApproach, gaugeEntry } from '../gauge-steps.js'

const frame = '#597371', oak = '#a78662', pale = '#ded8c5', zinc = '#879898'
const deck = { left: -2.36, right: 2.38, back: -1.76, front: gaugeEntry.deckFront, top: .12 }
const { doorX } = gaugeEntry

// An engraved survey of the actual valley. Heights, banks, rail and road use the same metres as the town.
function surveySheet(m, width, height) {
  const x0 = -64, x1 = 69, z0 = -66, z1 = 41
  const onPaper = ([x,z]) => [(x-x0)/(x1-x0)*width-width/2, (.5-(z-z0)/(z1-z0))*height]
  m.box(0,0,-.007,width+.055,height+.055,.025,'#806c56','wood')
  m.box(0,0,.011,width,height,.012,'#e3dbc3','paper')
  function ink(a,b,w,col,layer=.019) {
    const [x,y]=onPaper(a), [ex,ey]=onPaper(b), dx=ex-x,dy=ey-y,length=Math.hypot(dx,dy)
    if(length<.0001) return
    const u=-dy*w/(2*length),v=dx*w/(2*length)
    m.quad([x-u,y-v,layer],[ex-u,ey-v,layer],[ex+u,ey+v,layer],[x+u,y+v,layer],col,'inner')
  }
  const cols=27,rows=17,grid=Array.from({length:rows+1},(_,j)=>Array.from({length:cols+1},(_,i)=>{
    const x=mix(x0+3,x1-3,i/cols),z=mix(z0+3,z1-3,j/rows)
    return {x,z,h:ground(x,z)}
  }))
  for(let j=0;j<rows;j++) for(let i=0;i<cols;i++) {
    const cell=[grid[j][i],grid[j][i+1],grid[j+1][i+1],grid[j+1][i]]
    for(const h of [2.5,4,6,8.5,11,14,17]) {
      const intersections=[]
      for(let k=0;k<4;k++) {
        const a=cell[k],b=cell[(k+1)%4]
        if ((a.h>=h)===(b.h>=h)) continue
        const t=(h-a.h)/(b.h-a.h);intersections.push([mix(a.x,b.x,t),mix(a.z,b.z,t)])
      }
      if(intersections.length>=2) ink(intersections[0],intersections[1],.0048,'#b2ab91')
      if(intersections.length===4) ink(intersections[2],intersections[3],.0048,'#b2ab91')
    }
  }
  for(let i=0;i<40;i++) {
    const a=mix(x0+3,x1-3,i/40),b=mix(x0+3,x1-3,(i+1)/40)
    const water=[[a,bank(a,1)],[b,bank(b,1)],[b,bank(b,-1)],[a,bank(a,-1)]]
    m.quad(...water.map(p=>[...onPaper(p),.021]),'#809fa3','inner')
    ink([a,quay(a)],[b,quay(b)],.007,'#b99779',.022)
    if(i%3!==2) ink([a,railZ(a)],[b,railZ(b)],.009,'#727e79',.023)
  }
  for(const x of [-1,1])for(const y of [-1,1])m.box(x*(width/2-.026),y*(height/2-.026),.028,.027,.027,.014,'#a59f83','brass')
}

function roof(m) {
  // A butterfly roof drains to a copper trough. Its high street edge floats above the sash.
  const section=[[-1.90,2.98],[-.45,2.61],[1.51,3.48]], left=-2.46,right=2.50
  for(let i=1;i<section.length;i++) {
    const [a,h]=section[i-1],[b,k]=section[i]
    const strip=[[left,h,a],[left,k,b],[right,k,b],[right,h,a]]
    m.quad(...strip,zinc,'zinc',[[0,0],[0,b-a],[right-left,b-a],[right-left,0]])
    m.quad(...strip.slice().reverse().map(([x,y,z])=>[x,y-.12,z]),'#ad9070','outsidewood')
    for(const x of [left,right]) m.beam([x,h-.052,a],[x,k-.052,b],.077,.12,frame,'zinc')
    for(let j=1;j<11;j++) {
      const x=mix(left,right,j/11)
      m.beam([x,h+.013,a],[x,k+.013,b],.018,.030,'#98a4a1','zinc')
    }
  }
  for (const [z,y] of [section[0],section[2]])m.box(.02,y-.04,z,4.98,.095,.057,frame,'zinc')
  m.rod([-2.40,2.59,-.44],[2.49,2.59,-.44],.045,'#926d56','brass',8)
  m.rod([2.40,2.57,-.44],[2.40,.09,-.44],.045,'#8c7662','brass',8)
}

function recorder(m) {
  // A lathed paper drum, a reduction wheel and the counterweighted arm on the instrument bench.
  m.box(.49,.77,-.72,1.43,.15,.66,oak,'outsidewood')
  for(const x of [-.15,1.12])for(const z of [-.96,-.47])m.box(x,.40,z,.067,.74,.067,frame,'wood')
  m.box(.45,.886,-.71,.87,.065,.47,'#67746d','iron')
  const x=.55,z=-.75
  m.lathe(x,.92,z,[[0,.165],[.028,.19],[.059,.182],[.071,.161],[.455,.161],[.46,.179],[.493,.181],[.511,.128],[.524,0]],'#b3a887','brass',26)
  m.lathe(x,1.00,z,[[0,.165],[.361,.165]],'#ece2c6','paper',32)
  for(let j=0;j<=32;j++) {
    const pos=(k,h,rad)=>[x+Math.sin(k*TAU/32)*rad,1.00+h,z+Math.cos(k*TAU/32)*rad]
    if(j===32) break
    for(const v of [.08,.17,.26])m.beam(pos(j,v,.166),pos(j+1,v,.166),.005,.005,'#baaea1','inner')
    const trace=k=>.164+.055*Math.sin(k*.36+.2)+.028*Math.sin(k*.99)
    m.beam(pos(j,trace(j),.168),pos(j+1,trace(j+1),.168),.009,.008,'#677c87','inner')
  }
  m.rod([.02,.91,-.68],[.02,1.27,-.68],.033,'#8b785b','brass',10)
  m.rod([.02,1.24,-.68],[.45,1.21,-.603],.012,'#7e7d6d','iron',7)
  m.rod([.03,1.245,-.68],[-.17,1.265,-.74],.018,'#90826b','brass',8)
}

const dial = [1.14,1.94,-1.455], radius=.204
function observationWall(m) {
  const [x,y,z]=dial
  m.at(x,y,z,0,face=>{
    face.ring(0,0,0,radius+.025,radius-.012,.051,'#a19170','brass',36)
    face.at(0,0,.012,0,back=>back.disk(0,0,0,radius,.012,'#e0dac8','paper',36),Math.PI/2)
    for(let k=0;k<31;k++) {
      const a=(k/30-.5)*4.68, r=k%5===0?.132:.156
      face.beam([r*Math.sin(a),r*Math.cos(a),.033],[.183*Math.sin(a),.183*Math.cos(a),.033],k%5===0?.013:.006,.006,'#697571','inner')
    }
    face.box(0,-.098,.034,.045,.007,.009,'#a19071','brass')
  })
  // A spare staff stows vertically on two clips. The colour divisions match the river gauge.
  for(const x of [1.64,1.74])m.box(x,1.15,-1.43,.031,1.97,.062,'#957c55','wood')
  m.box(1.69,1.15,-1.408,.083,1.89,.029,'#e1d9bc','paint')
  for(let j=0;j<17;j++){
    const wide=j%5===0?.079:.043
    m.box(1.652+wide/2,.27+j*.102,-1.387,wide,.034,.009,j%5===0?'#a65e53':'#526e78','paint')
  }
  for(const y of [.53,1.71])m.box(1.69,y,-1.371,.167,.031,.05,frame,'iron')
  // Labelled silt samples and a folded survey on a narrow wall shelf.
  m.box(-1.52,.98,-1.32,1.04,.065,.30,oak,'wood')
  for(const x of [-1.88,-1.27])m.beam([x,.79,-1.49],[x,.95,-1.21],.041,.039,frame,'iron')
  for(let j=0;j<4;j++) {
    const x=-1.87+j*.186,h=.20+.026*(j%2)
    m.lathe(x,1.015,-1.29,[[0,.051],[.012,.073],[h-.046,.073],[h-.024,.052],[h,.052],[h,.044]],'#9fb6a9','greenGlass',14)
    m.lathe(x,1.022,-1.29,[[0,.061],[h*.44,.061],[h*.45,0]],j%2?'#a68868':'#a59874','ceramic',12)
    m.disk(x,1.015+h,-1.29,.054,.022,'#927558','wood',12)
    m.box(x,1.015+h*.51,-1.221,.082,.038,.006,'#d7cdb1','paper')
  }
}

export function fitBarometer(scene, materials, lot) {
  const m=new Model(materials)
  m.extrusion([[-.011,-.049],[.016,-.044],[.011,.053],[.002,.157],[-.006,.111]],-.003,.004,'#484d4b','iron')
  m.at(0,0,.007,0,a=>a.disk(0,0,0,.020,.010,'#a18861','brass',14),Math.PI/2)
  const hand=m.finish('Aneroid hand'), support=new Group()
  support.name='Survey room barometer'
  support.position.set(lot.x,lot.y,lot.z);support.rotation.y=lot.angle
  hand.position.set(dial[0],dial[1],dial[2]+.045);support.add(hand);scene.add(support)
  return pressure => {hand.rotation.z=-mix(-2.34,2.34,clamp((pressure-983)/54,0,1))}
}

function chartDesk(m) {
  // Low plan drawers double as the map-reading counter. Paper ends stay inside the room.
  m.box(.49,.53,.67,1.66,.90,.62,'#b19572','outsidewood')
  for(let i=0;i<5;i++) {
    const y=.227+i*.164
    m.box(.49,y,1.001,1.57,.139,.045,i%2?'#a88a67':'#b4966e','wood')
    for(const x of [-.01,.99])m.box(x,y+.014,1.035,.102,.024,.037,'#a49b81','brass')
  }
  m.box(.46,1.018,.68,1.81,.085,.74,'#bba17c','wood')
  m.at(.27,1.077,.69,.075,a=>{
    a.box(0,.008,0,.68,.019,.42,'#dcd3b7','paper')
    for(let j=0;j<5;j++)a.box(-.16+.018*(j%2),.019,-.135+.051*j,.22-.015*(j%3),.002,.006,'#97988c','inner')
    a.box(.027,.022,0,.009,.005,.39,'#b0a184','linen')
  })
  for(let j=0;j<3;j++)m.rod([.84+j*.07,1.110,.48],[.88+j*.07,1.111,.95],.036,'#d1c6ac','paper',12)
  cup(m,1.19,1.066,.76,.68)
}

function chartRoom(m) {
  // Clear the original survey stop between the chair and the drawers. Keep the
  // cup, charts and handles on the same local frame as the desk.
  m.at(.56,0,0,0,chartDesk)
  chair(m,-.86,.125,.05,.77,.79)
  m.at(-.70,1.60,-1.495,0,a=>surveySheet(a,1.88,1.06))
  recorder(m)
  observationWall(m)
  // The swing-arm fitting, porcelain shade and illuminated underside share the light anchor.
  m.rod([1.65,1.12,.43],[1.65,1.84,.43],.024,frame,'iron',9)
  m.rod([1.65,1.82,.43],[1.12,1.99,.55],.019,frame,'iron',9)
  m.lathe(1.12,1.81,.55,[[0,.154],[.024,.161],[.065,.149],[.16,.051],[.18,.033]],'#91a497','ceramic',18)
  m.lathe(1.12,1.80,.55,[[0,0],[.006,.142],[.017,.145]],'#f1e5c5','lit1',18)
}

function envelope(m) {
  const front=1.25
  // The doorway is recessed on the approach. The corner sash wraps around the file cabinets.
  door(m,doorX,deck.top+.003,.98,.94,2.0,frame,{open:1.42})
  for(const x of [-2.2,-.99,2.17])m.box(x,1.30,front,.139,2.50,.19,frame,'outsidewood')
  m.box(-1.57,2.35,1.06,1.25,.40,.18,pale,'plaster')
  m.box(.58,.42,front,3.13,.59,.14,'#c6b697','outsidewood')
  glazing(m,-.93,2.11,.73,2.57,front,4,frame)
  m.box(.58,.71,front+.038,3.17,.081,.20,'#c0b19b','stone')
  m.box(0,2.61,front,4.48,.145,.16,frame,'outsidewood')
  glazing(m,-2.13,2.13,2.68,3.32,front-.08,7,frame)
  m.at(2.18,0,-.12,Math.PI/2,a=>{
    a.box(0,.42,0,2.71,.59,.14,'#c2af95','outsidewood')
    glazing(a,-1.36,1.36,.73,2.46,0,3,frame)
    a.box(0,2.51,0,2.82,.105,.17,frame,'outsidewood')
  })
  // The end gable reveals the fold and the clerestory when seen from the river bend.
  for(const x of [-2.18,2.18]) {
    const corners=[[x,2.52,-1.61],[x,2.52,1.29],[x,3.34,1.29],[x,2.57,-.45],[x,2.87,-1.61]]
    if(x>0)corners.reverse()
    for(const i of [1,2,3])m.tri(corners[0],corners[i],corners[i+1],'#b4c7bf','greenGlass')
  }
  roof(m)
}

function shoreDeck(m, grade) {
  const { left, right, back, front, top } = deck
  slab(m, rectangle(left, right, back, front), .005, top, '#b4a58a', 'outsidewood')
  const inset = .04, rimWidth = .18, rim = '#948168'
  const width = right - left - 2 * inset, length = front - back - 2 * inset
  for (const z of [back + inset + rimWidth / 2, front - inset - rimWidth / 2])
    m.box((left + right) / 2, -.075, z, width, .17, rimWidth, rim, 'outsidewood')
  for (const x of [left + inset + rimWidth / 2, right - inset - rimWidth / 2])
    m.box(x, -.075, (back + front) / 2, rimWidth, .17, length - 2 * rimWidth, rim, 'outsidewood')

  // A stone sill returns at the ends on dry soil. The river side bears on piles and a crossbeam.
  const sillLeft = left + .075, sillRight = right - .075, toe = front - .065
  const sill = [
    [sillLeft, toe], [sillRight, toe], [sillRight, .62], [sillRight - .27, .62],
    [sillRight - .27, toe - .27], [sillLeft + .27, toe - .27], [sillLeft + .27, .62], [sillLeft, .62],
  ]
  const sillBase = Math.min(...sill.map(([x, z]) => grade(x, z))) - .10
  slab(m, sill, sillBase, -.135, '#a69a82')
  const pileZ = -1.54, beamBase = -.25
  m.box((left + right) / 2, -.12, pileZ, width, .26, .24, '#81735d', 'outsidewood')
  for (const x of [-2.06, .12, 2.06]) {
    const base = grade(x, pileZ) - .12
    m.box(x, (base + beamBase) / 2, pileZ, .20, beamBase - base, .25, '#837c6c', 'outsidewood')
    m.box(x, beamBase, pileZ, .28, .12, .30, '#737d73', 'iron')
  }
}

function soundingReel(m) {
  const cable = '#c4ab7b', iron = '#70807a'
  // The riverside bracket holds the reel and its clipped sounding weight clear of the deck.
  m.at(deck.right + .07, .36, -.31, Math.PI / 2, a => {
    a.box(0, -.438, -.117, .206, .124, .045, frame, 'iron')
    a.box(0, -.407, -.061, .09, .09, .15, frame, 'iron')
    a.box(0, -.21, -.037, .09, .45, .044, frame, 'iron')
    a.rod([0, 0, -.062], [0, 0, .142], .034, iron, 'iron', 10)
    const wraps = [[.014, .109]]
    for (let i = 0; i < 5; i++) {
      const z = .014 + i * .019
      wraps.push([z + .0095, .123], [z + .019, .109])
    }
    a.at(0, 0, 0, 0, drum => {
      drum.disk(0, 0, 0, .162, .028, iron, 'iron', 16)
      drum.lathe(0, 0, 0, wraps, cable, 'wood', 18)
      drum.disk(0, .101, 0, .111, .018, oak, 'wood', 16)
      drum.disk(0, .125, 0, .052, .034, iron, 'iron', 12)
    }, Math.PI / 2)
    a.ring(0, 0, .118, .166, .129, .025, iron, 'iron', 18)
    for (let i = 0; i < 3; i++) {
      const angle = .34 + i * TAU / 3
      a.beam([0, 0, .118], [.146 * Math.cos(angle), .146 * Math.sin(angle), .118], .024, .024, iron, 'iron')
    }
    a.beam([0, 0, .146], [.106, .089, .146], .025, .026, iron, 'iron')
    a.at(.106, .089, .179, 0, handle => handle.disk(0, 0, 0, .023, .074, oak, 'wood', 10), Math.PI / 2)
    a.rod([-.10, -.058, .067], [-.22, -.146, .067], .009, cable, 'wood', 7)
    a.box(-.105, -.216, -.026, .25, .026, .045, frame, 'iron')
    a.box(-.22, -.216, .025, .056, .036, .11, frame, 'iron')
    a.lathe(-.22, -.292, .067, [[0, 0], [.032, .034], [.119, .023], [.146, .012], [.146, 0]], '#7b7a68', 'iron', 10)
  })
}

export function gaugeHouse(m, lot, ledger, { near }) {
  const grade = (x, z) => {
    const [wx, base, wz] = lotPoint(lot, x, 0, z)
    return ground(wx, wz) - base
  }
  shoreDeck(m, grade)
  gaugeApproach(m, grade, deck.top)
  soundingReel(m)
  m.box(0,1.35,-1.58,4.42,2.47,.15,pale,'plaster')
  for(const x of [-1.94,1.91])m.box(x,1.38,-1.47,.088,2.55,.10,frame,'outsidewood')
  m.at(-2.18,0,-.14,-Math.PI/2,a=>{
    a.box(0,.46,0,2.83,.66,.16,'#a39985','stone')
    glazing(a,-1.36,1.36,.79,2.44,0,3,frame)
    a.box(0,2.48,0,2.83,.09,.17,frame,'wood')
  })
  // The zinc-topped stilling well lets the float ride in sheltered water beyond the quay wall.
  const x=-1.54,z=-1.95
  m.lathe(x,0,z,[[-2,.41],[-.28,.41],[-.23,.48],[-.10,.48],[.05,.38],[2.92,.38],[2.96,.45],[3.13,.45],[3.27,.26],[3.34,.075],[3.36,0]],'#88998f','zinc',22)
  for(const h of [.32,1.45,2.79])m.lathe(x,h,z,[[0,.384],[.038,.39],[.056,.384]],'#697e77','iron',22)
  chartRoom(m)
  if (near) near.withMatrix(m.matrix,envelope)
  else envelope(m)
}
