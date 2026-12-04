import { readFileSync } from 'node:fs'
import { makePose } from '../pose.js'
const [viewId='front',action='idle',number='1',rate='24'] = process.argv.slice(2)
const load = file => JSON.parse(readFileSync(new URL('../runtime/'+file,import.meta.url),'utf8'))
const rig=load('rig.json'), library=load(rig.motions), view=rig.views[viewId], player=makePose(rig,library)
const frames=[], dt=1/Number(rate), speed=action==='walk'?1.36:action==='run'?2.95:0
for(let i=0;i<Number(number);i++){
  const moment=(i+1)*dt, duration=library.clips[action]?.duration
  const fade=u=>{u=Math.max(0,Math.min(1,u));return u*u*(3-2*u)}
  const envelope=duration?{actionTime:Math.min(duration,moment),actionWeight:fade(moment/.18)*fade((duration-moment)/.18)}:{}
  player.advance(dt,{speed,distance:i*dt*speed,action,...envelope,facingX:Math.sin(view.angle*Math.PI/180),facingZ:Math.cos(view.angle*Math.PI/180)},.23)
  const p=player.solve(view)
  frames.push({x:Array.from(p.x),y:Array.from(p.y),r:Array.from(p.angle),expression:p.expression,mix:p.expressionMix,expression2:p.expression2,mix2:p.mix2})
}
console.log(JSON.stringify(frames))
