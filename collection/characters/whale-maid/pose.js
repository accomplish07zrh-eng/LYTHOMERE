// Coordinates are source pixels, with Y down. The same solver drives the Three.js skin
// and the offline pose guide. The asset supplies all optional chains and semantic clips.
const TAU = 2 * Math.PI, rad = Math.PI / 180
const clip = (x, low, high) => Math.max(low, Math.min(high, x))
const ease = t => t * t * (3 - 2 * t)
function sample(keys, u) {
  if (u <= keys[0][0]) return keys[0][1]
  for (let i=1; i<keys.length; i++) if (u <= keys[i][0]) {
    const a=keys[i-1], b=keys[i]; return a[1]+(b[1]-a[1])*ease((u-a[0])/(b[0]-a[0]))
  }
  return keys.at(-1)[1]
}
export function makePose(rig, motion) {
  const names=rig.boneNames, ids=new Map(names.map((n,i)=>[n,i])), parents=rig.parents, count=names.length
  const angles=new Float64Array(count), dx=new Float64Array(count), dy=new Float64Array(count)
  const spring=motion.secondary.map((s,i)=>({...s,index:ids.get(s.bone),phase:(i*2.40+.8)%TAU,value:0,velocity:0}))
  const clips=new Map(Object.entries(motion.clips).filter(([,c])=>c.tracks).map(([key,c])=>[key,{
    ...c,channels:Object.entries(c.tracks).map(([property,keys])=>{
      const shift=/\.(x|y)$/.exec(property);return [ids.get(shift?property.slice(0,-2):property),shift?.[1]??'angle',keys]
    }),weight:0,time:0,
  }]))
  const eyelids=motion.frames?.blink??[]
  const result={expression2:null,mix2:0,x:new Float64Array(count),y:new Float64Array(count),angle:new Float64Array(count),expression:null,expressionMix:0}
  let time=0,travel=null,phase=0,weight=0,fast=0,lastSpeed=0,lastAngle=null,lastAction='idle',wind=0
  let blinkIn=2.75,blinkAge=1,blinkNumber=0
  function advance(dt, state, windInput=0) {
    dt=clip(dt,0,.12);time+=dt; const speed=state.speed??0, dist=state.distance??0
    const ramp=1-Math.exp(-dt*9.0), walk=motion.locomotion.walk, run=motion.locomotion.run
    fast+=(ease(clip((speed-1.32)/1.22,0,1))-fast)*ramp
    weight+=(ease(clip(speed/.46,0,1))-weight)*ramp
    if (travel!==null) phase=(phase+clip(dist-travel,0,.5)/(walk.stride+(run.stride-walk.stride)*fast))%1
    travel=dist
    const yaw=Math.atan2(state.facingX??0,state.facingZ??1)
    const angular=lastAngle===null||!dt?0:clip(Math.atan2(Math.sin(yaw-lastAngle),Math.cos(yaw-lastAngle))/dt,-5,5)
    const accel=dt?clip((speed-lastSpeed)/dt,-7,7):0
    wind+=(windInput-wind)*(1-Math.exp(-dt*2.1))
    lastAngle=yaw;lastSpeed=speed
    const substeps=Math.max(1,Math.ceil(dt*120)), h=dt/substeps
    for(const s of spring){
      const target=clip(s.rest*(Math.sin(time*(.64+s.hz*.09)+s.phase)+.32*Math.sin(.43*time+s.phase*.8))+
        s.wind*wind*(1+.24*Math.sin(time*1.6+s.phase)) -s.inertia*(.35*accel+.53*angular)+
        s.inertia*weight*(1+fast)*Math.sin(phase*TAU+s.phase*.43),-s.limit,s.limit)
      const w=TAU*s.hz
      for(let i=0;i<substeps;i++){s.velocity+=(w*w*(target-s.value)-1.56*w*s.velocity)*h;s.value+=s.velocity*h}
    }
    const action=state.action??'idle'
    for(const [name,c] of clips){
      if(name===action && name!==lastAction)c.time=0
      if(name===action && Number.isFinite(state.actionTime)){
        c.time=clip(state.actionTime,0,c.duration)
        c.weight=clip(state.actionWeight??1,0,1)
      }else{
        c.time=Math.min(c.duration,c.time+dt)
        const aim=name===action&&c.time<c.duration?1:0;c.weight+=(aim-c.weight)*(1-Math.exp(-dt*14))
      }
    }
    lastAction=action; blinkIn-=dt;blinkAge+=dt
    if(blinkIn<=0){blinkAge=0;blinkNumber++;blinkIn=3.3+1.08*Math.sin(blinkNumber*2.39)+(blinkNumber%7===3?-2.8:0)}
  }
  function solve(view) {
    const rest=view.rest, horizontal=Math.sin(view.angle*rad), forward=Math.cos(view.angle*rad), up=Math.sin(rig.projectionDegrees*rad)
    angles.fill(0);dx.fill(0);dy.fill(0)
    const put=(arr,key,v)=>{const i=ids.get(key);if(i!==undefined)arr[i]+=v}
    const breath=Math.sin(time*TAU*motion.idle.breathsPerMinute/60), wave=Math.sin(phase*TAU)
    const walk=motion.locomotion.walk, run=motion.locomotion.run
    put(dy,motion.idle.breathBone,-1.45*breath);put(angles,motion.idle.gazeBone,.43*breath+.34*Math.sin(.83*time))
    put(dx,motion.idle.weightBone,1.2*Math.sin(time*.62)+(1-Math.abs(horizontal)) * 5.3*weight*wave)
    put(dy,motion.idle.weightBone,weight*(9+4*fast-(walk.bob+(run.bob-walk.bob)*fast)*(1-Math.cos(phase*TAU*2))))
    for(const [i,leg] of motion.legs.entries()){
      const side=leg.hip.split('.').at(-1),s=i?1:-1
      put(angles,'upper.'+side,s*wave*weight*(walk.arm+(run.arm-walk.arm)*fast)*(.35+.65*Math.abs(horizontal)))
      put(angles,'fore.'+side,s*weight*(2.7+Math.max(0,wave*s)*(5+7*fast)))
    }
    for(const s of spring)angles[s.index]+=s.value
    let expression=null,exp=0
    for(const c of clips.values())if(c.weight>.001){
      const t=c.time/c.duration
      for(const [i,channel,keys] of c.channels)if(i!==undefined){
        const track=channel==='angle'?angles:channel==='x'?dx:dy
        let direction=1
        if(channel==='angle' && /^(upper|fore|hand)\./.test(names[i])){
          const side=names[i].at(-1), hand=ids.get('hand.'+side), shoulder=ids.get('upper.'+side)
          const lateral=rest[hand][0]-rest[shoulder][0]
          const outward=Math.abs(lateral)>18?Math.sign(lateral):Math.sign(horizontal)||1
          direction=outward*(side==='L'?1:-1)
        }
        track[i]+=sample(keys,t)*c.weight*direction
      }
      if(c.expression){const [a,b]=c.expressionRange;const e=c.weight*ease(clip((t-a)*16,0,1))*ease(clip((b-t)*16,0,1));if(e>exp){expression=c.expression;exp=e}}
    }
    result.expression2=null;result.mix2=0
    if(exp<.01 && eyelids.length && blinkAge<eyelids.at(-1)[0]){
      let i=1;while(i<eyelids.length-1 && eyelids[i][0]<blinkAge)i++
      const a=eyelids[i-1],b=eyelids[i],t=ease(clip((blinkAge-a[0])/(b[0]-a[0]),0,1))
      expression=a[1];exp=a[2]*(1-t);result.expression2=b[1];result.mix2=b[2]*t
    }
    const {x,y,angle}=result
    function propagate(i){const p=parents[i]; if(p<0){angle[i]=angles[i]*rad;x[i]=rest[i][0]+dx[i];y[i]=rest[i][1]+dy[i];return}
      const ax=rest[i][0]-rest[p][0]+dx[i], ay=rest[i][1]-rest[p][1]+dy[i], c=Math.cos(angle[p]),s=Math.sin(angle[p]); x[i]=x[p]+c*ax-s*ay;y[i]=y[p]+s*ax+c*ay;angle[i]=angle[p]+angles[i]*rad}
    for(let i=0;i<count;i++)propagate(i)
    for(const leg of motion.legs){
      const hip=ids.get(leg.hip),knee=ids.get(leg.knee),ankle=ids.get(leg.ankle);if(hip===undefined||knee===undefined||ankle===undefined)continue
      const t=(phase+leg.phase)%1, stance=.53-.09*fast, swing=clip((t-stance)/(1-stance),0,1)
      const stride=walk.stride+(run.stride-walk.stride)*fast, travelPx=stride*rig.pixelsPerMetre
      const reach=(t<=stance?stance*.5-t:stance*(ease(swing)-.5))*travelPx*weight
      const lift=Math.pow(Math.sin(swing*Math.PI),1.32)*(walk.lift+(run.lift-walk.lift)*fast)*weight
      const tx=rest[ankle][0]+horizontal*reach, ty=rest[ankle][1]+forward*reach*up-lift
      const ux=rest[knee][0]-rest[hip][0], uy=rest[knee][1]-rest[hip][1], vx=rest[ankle][0]-rest[knee][0],vy=rest[ankle][1]-rest[knee][1]
      const a=Math.hypot(ux,uy),b=Math.hypot(vx,vy), ax=tx-x[hip],ay=ty-y[hip],d=clip(Math.hypot(ax,ay),Math.abs(a-b)+.01,a+b-.01)
      const side=Math.abs(horizontal)>.26?(horizontal>0?1:-1):(leg.phase?1:-1)
      const kneeDirection=Math.atan2(ay,ax)-side*Math.acos(clip((a*a+d*d-b*b)/(2*a*d),-1,1))
      const solveWeight=Math.max(weight,Math.min(1,Math.abs(dy[ids.get(motion.idle.weightBone)])/5))
      angle[hip]+=(kneeDirection-Math.atan2(uy,ux)-angle[hip])*solveWeight
      const c=Math.cos(angle[hip]),s=Math.sin(angle[hip]);x[knee]=x[hip]+c*ux-s*uy;y[knee]=y[hip]+s*ux+c*uy
      const lower=Math.atan2(ty-y[knee],tx-x[knee])-Math.atan2(vy,vx)
      angle[knee]+=Math.atan2(Math.sin(lower-angle[knee]),Math.cos(lower-angle[knee]))*solveWeight
      x[ankle]=x[knee]+Math.cos(angle[knee])*vx-Math.sin(angle[knee])*vy;y[ankle]=y[knee]+Math.sin(angle[knee])*vx+Math.cos(angle[knee])*vy
      angle[ankle]=horizontal*weight*rad*(Math.sin(swing*TAU)*10+3*Math.sin(t*TAU))
    }
    result.expression=expression;result.expressionMix=exp;return result
  }
  return {advance,solve, get time(){return time}, get clips(){return [...clips.keys()]}}
}
