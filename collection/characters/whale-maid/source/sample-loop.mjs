// Bake one seamless cycle of the existing painted rig. No new character art.
import { readFileSync } from 'node:fs'
import { makePose } from '../pose.js'
const [viewId, action, countArg] = process.argv.slice(2)
const count = Number(countArg)
const load = file => JSON.parse(readFileSync(new URL('../runtime/'+file,import.meta.url),'utf8'))
const rig=load('rig.json'), lib=load(rig.motions), view=rig.views[viewId]
if (!view || !['idle','walk','run'].includes(action) || !Number.isInteger(count) || count<4) throw Error('Invalid view/action/frame count')
const speed=action==='walk'?1.30:action==='run'?2.95:0
const period=speed?lib.locomotion[action].stride/speed:60/lib.idle.breathsPerMinute
const player=makePose(rig,lib)
const dt=period/count, sub=Math.ceil(dt/.025), step=dt/sub
let t=0
const state=()=>({speed,distance:t*speed,action,facingX:Math.sin(view.angle*Math.PI/180),facingZ:Math.cos(view.angle*Math.PI/180)})
function tick() { for(let k=0;k<sub;k++){t+=step;player.advance(step,state(),0)} }
function snapshot(){const p=player.solve(view);return {x:[...p.x],y:[...p.y],r:[...p.angle],expression:p.expression,mix:p.expressionMix,expression2:p.expression2,mix2:p.mix2}}
player.advance(0,state(),0)
for(let i=0;i<4*count;i++)tick()
const frames=[]
for(let i=0;i<2*count;i++){frames.push(snapshot());tick()}
// A and B have the same locomotion phase. Crossfade their secondary motion
// in pose space, not image space, so the seam has the same pose at t=0 and t=T.
const output=[]
for(let i=0;i<count;i++){
  const a=frames[i], b=frames[i+count], u=i/count, w=u*u*(3-2*u)
  const p={};for(const key of ['x','y','r'])p[key]=a[key].map((v,j)=>{const d=b[key][j]-v;return v+(1-w)*(key==='r'?Math.atan2(Math.sin(d),Math.cos(d)):d)})
  // Keep locomotion expression neutral; idle can blink away from the seam.
  const e=action==='idle'&&u>.15&&u<.85?a:null
  const env=e?Math.min(1,(u-.15)*20,(.85-u)*20):0
  Object.assign(p,{expression:e?.expression??null,mix:(e?.mix??0)*env,expression2:e?.expression2??null,mix2:(e?.mix2??0)*env})
  output.push(p)
}
console.log(JSON.stringify({period,speed,stride:speed?lib.locomotion[action].stride:0,frames:output}))
