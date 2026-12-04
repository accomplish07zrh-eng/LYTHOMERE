import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { makePose } from '../pose.js'
const read = name => JSON.parse(readFileSync(new URL('../runtime/'+name,import.meta.url)))
const rig=read('rig.json'), library=read(rig.motions)
let samples=0, sawClosed=false, sawHalf=false, worstPause=0, maxAngle=0
for (const view of Object.values(rig.views)) {
  const actor=makePose(rig,library), idle=makePose(rig,library)
  let distance=0
  for(let i=0;i<720;i++) {
    const dt=i===460?4.3:i%11===0?.084:1/60, speed=i>220 && i<360?1.36:i>=360 && i<465?2.95:0
    distance+=speed*Math.min(dt,.12)
    const action=i>=490 && i<600?'wave':speed?'walk':'idle'
    const state={action,distance,speed,facingX:Math.sin(view.angle*Math.PI/180),facingZ:Math.cos(view.angle*Math.PI/180)}
    actor.advance(dt,state,Math.sin(i*.035));const p=actor.solve(view)
    idle.advance(dt,{action:'idle',speed:0,distance:0});const q=idle.solve(view)
    for(const values of [p.x,p.y,p.angle]) for(const value of values)assert.ok(Number.isFinite(value))
    assert.ok(p.expressionMix>=0 && p.mix2>=0 && p.expressionMix+p.mix2<=1.000001)
    if([p.expression,p.expression2].includes('closed'))sawClosed=true
    if([p.expression,p.expression2].includes('sleepy'))sawHalf=true
    const root=rig.parents.indexOf(-1);assert.ok(Math.hypot(p.x[root]-view.rest[root][0],p.y[root]-view.rest[root][1])<.001)
    maxAngle=Math.max(maxAngle,...p.angle.map(Math.abs))
    if(i===460)worstPause=Math.max(worstPause,Math.abs(p.y[root]-q.y[root]))
    samples++
  }
}
assert.ok(sawClosed && sawHalf && maxAngle<Math.PI && worstPause<.01)
console.log(JSON.stringify({samples,views:Object.keys(rig.views).length,fullLid:sawClosed,halfLid:sawHalf,stationaryRootDriftPx:worstPause}))
