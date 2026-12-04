import * as T from 'three'
import { TAU, mix, random, rgb } from '../../objects/brumere-everyday-objects/model.js'

// A fruiting spur and a leaf shoot, in metres. Both grow along local +X.
// Normals follow the folded blade. The split at each petal tip survives a close look from the square.
export function quayShoot(flowers) {
  const p=[], n=[], c=[], indices=[], r=random(flowers ? 30301 : 61591)
  function vertex(point, normal, colour) {
    const j=p.length/3
    p.push(...point); n.push(...normal); c.push(...rgb(colour))
    return j
  }
  const bladeGreens=['#799970','#a6ad74','#78947e','#93a974','#879f76','#a7ae81']
  const plums=['#d9aab5','#e4b9c2','#e2bec5','#e4c8c8','#ead5ca']
  function blade(at, angle, length, width, rise, roll) {
    const dx=Math.cos(angle), dz=Math.sin(angle), colour=bladeGreens[Math.floor(r()*bladeGreens.length)]
    const point=(t,w,h)=>[at[0]+dx*length*t-dz*w,at[1]+rise*t+h+w*roll,at[2]+dz*length*t+dx*w]
    const vert=(t,w,h,across)=>vertex(point(t,w,h),[-dz*across-dx*rise, .92,dx*across-dz*rise],colour)
    const a=vert(0,0,0,0), l=vert(.41,width,.015,-.28), ll=vert(.71,width*.73,.003,-.31),
      b=vert(1,0,-.017,0), rr=vert(.70,-width*.67,.001,.30), rt=vert(.37,-width,.011,.25), mid=vert(.47,0,.022,0)
    indices.push(a,l,mid, l,ll,mid, ll,b,mid, b,rr,mid, rr,rt,mid, rt,a,mid)
  }
  function blossom(at, radius, yaw) {
    const tilt=(r()-.5)*.8, pitch=(r()-.5)*.8, colour=plums[Math.floor(r()*plums.length)]
    const cup=(a,len,wide,h)=>{
      const dx=Math.cos(a)*len-Math.sin(a)*wide, dz=Math.sin(a)*len+Math.cos(a)*wide
      return [at[0]+dx,at[1]+h+tilt*dx+pitch*dz,at[2]+dz]
    }
    const hub=vertex(at,[-tilt,.92,-pitch],'#cfaa83')
    for(let j=0;j<5;j++) {
      const a=yaw+j*TAU/5, size=radius*(.89+.18*r())
      const add=(len,w,h,tone)=>vertex(cup(a,len*size,w*size,h*size),[-.26*Math.cos(a)-tilt,.92,-.26*Math.sin(a)-pitch],tone)
      const l=add(.60,.40,.12,colour), lip=add(.99,.19,.45,colour), notch=add(.89,0,.37,colour),
        tip=add(.99,-.19,.45,colour), rt=add(.60,-.40,.15,colour), root=add(.21,0,.095,'#dfb6aa')
      indices.push(hub,l,root, root,l,lip, root,lip,notch, root,notch,tip, root,tip,rt, root,rt,hub)
    }
  }
  function stem(a,b,w) {
    const start=vertex([a[0],a[1]-w,a[2]],[0,.6,.8],'#81775d'), end=vertex([b[0],b[1]-w*.52,b[2]],[0,.6,.8],'#928469'),
      tip=vertex([b[0],b[1]+w*.52,b[2]],[0,.6,.8],'#958963'), top=vertex([a[0],a[1]+w,a[2]],[0,.6,.8],'#887d62')
    indices.push(start,end,tip,start,tip,top)
  }
  const axis=t=>[.52*t,.104*t+.083*Math.sin(t*2.5),.058*Math.sin(3*t)]
  for(let j=0;j<3;j++) stem(axis(j/3),axis((j+1)/3),.006*(1-j*.18))
  for(let j=0;j<7;j++) {
    const side=j%2 ? -1 : 1, t=.09+j*.135, a=side*(.76+.45*r()), pos=axis(t), run=.096+.065*r(),
      twig=[pos[0]+run*Math.cos(a),pos[1]+.017+.047*r(),pos[2]+run*Math.sin(a)]
    stem(pos,twig,.0038)
    blade(pos,a+side*.16,.148+.086*r(),.054+.027*r(),.01+.064*r(),(r()-.5)*.72)
    blade(twig,a-side*.27,.146+.085*r(),.052+.026*r(),-.033+.089*r(),(r()-.5)*.9)
    if(flowers && j%3!==2) {
      const flowerPos=[twig[0]+.022,twig[1]+.050+.036*r(),twig[2]+side*.019]
      stem(twig,flowerPos,.0028);blossom(flowerPos,.047+.021*r(),r()*TAU)
      if(j%2===0) {
        const second=[twig[0]-.038,twig[1]+.027,twig[2]+side*.038]
        stem(twig,second,.0023);blossom(second,.042+.013*r(),r()*TAU)
      }
    }
  }
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('normal',new T.Float32BufferAttribute(n,3))
  g.setAttribute('color',new T.Float32BufferAttribute(c,3));g.setAttribute('uv',new T.Float32BufferAttribute(new Float32Array(p.length/3*2),2))
  g.setIndex(indices);g.computeBoundingSphere()
  return g
}

function treeGrate(m,x,z,ground,alongBank) {
  const c=Math.cos(alongBank), s=Math.sin(alongBank)
  const surface=(u,v,h)=>{
    const px=x+c*u+s*v, pz=z-s*u+c*v
    return [px,ground(px,pz)+h,pz]
  }
  // The split iron grid in the paving leaves a circle of uncompacted earth at the trunk.
  const corners=[[-.51,.39],[.51,.39],[.51,-.39],[-.51,-.39]]
  m.quad(...corners.map(([u,v])=>surface(u,v,.112)),'#726f60','ground')
  for(let i=0;i<4;i++)m.beam(surface(...corners[i],.126),surface(...corners[(i+1)%4],.126),.028,.039,'#8b8c7b','iron')
  for(let i=-6;i<=6;i++) {
    const u=i*.074, opening=Math.sqrt(Math.max(0,.18*.18-u*u))
    for(const side of [-1,1])m.beam(surface(u,side*.37,.127),surface(u,side*(opening+.012),.126),.018,.018,'#737e73','iron')
  }
}

// A pruned riverside tree. The branches clear the footway, with the longer, lower scaffold over the water.
export function quayTree({ m,x,y,z,h,riverward,kind,r,barkTube,instance,ground,alongBank,lamps }) {
  const plum=kind==='blossom', bark=plum?'#826b64':'#7a7c6c', turn=r()*TAU, crown=h*(plum?.43:.39)
  const trunk=h*(plum?.032:.036), heading=riverward*Math.PI/2
  const root=[x,y-.105,z], flare=[x,y+.11,z], knot=[x+.10*Math.cos(turn),y+h*.31,z+.09*riverward],
    fork=[x+.17*Math.cos(turn+.32),y+h*.48,z+.10*riverward], forkTop=[fork[0]-.09,y+h*.62,fork[2]+.06]
  barkTube([root,flare,knot,fork,forkTop],[trunk*1.38,trunk,trunk*.81,trunk*.59,trunk*.10],bark,8)
  treeGrate(m,x,z,ground,alongBank)
  const nearbyLamp=lamps.find(p=>Math.hypot(p[0]-x,p[2]-z)<2.65)
  const pigment=['#ebeee1','#f0eddf','#dce0cb','#e4e5d6','#faf1e6'], pick=arr=>arr[Math.floor(r()*arr.length)]
  function shoot(origin,a,size,flowering) {
    instance(flowering?'plumSpur':'quayLeaf',...origin,size*(.92+.17*r()),size*(.66+.78*r()),size*(.73+.34*r()),-a,pick(pigment))
  }
  const leaders=plum ? 7 : 8
  for(let j=0;j<leaders;j++) {
    const a=heading+.48+turn+j*2.399963+(r()-.5)*.42, dz=Math.sin(a),
      lean=(1+.12*dz*riverward), outer=j<leaders-2,
      run=crown*(outer? .63+.27*r():.25+.29*r())*lean, up=(outer?.69+.15*r():.91+.055*r()),
      bend=(r()-.47)*.79, anchor=j%3===0?knot:j%3===1?fork:forkTop
    function leader(t) {
      const reach=run*t, angle=a+bend*(1-t), eased=Math.sin(t*1.4)/Math.sin(1.4)
      return [anchor[0]+Math.cos(angle)*reach,mix(anchor[1],y+h*up,eased)+.11*Math.sin(t*4.1),anchor[2]+Math.sin(angle)*reach]
    }
    barkTube([anchor,leader(.31),leader(.66),leader(1)],[trunk*(outer?.59:.45),trunk*.39,trunk*.21,.014],bark,6)
    const cloud=plum && (j===0||j===2||j===5||j===leaders-1)
    for(let k=0;k<5;k++) {
      const t=.29+k*.145, from=leader(t), side=k%2 ? -1 : 1, az=a+side*(.63+r()*.78),
        reach=(k===4?.25:.37+.16*r())*h/3.8, lift=h*(.038+.088*r()),
        joint=[from[0]+Math.cos(az)*reach*.58,from[1]+lift*.64,from[2]+Math.sin(az)*reach*.58],
        tip=[from[0]+Math.cos(az+.12*side)*reach,from[1]+lift,from[2]+Math.sin(az+.12*side)*reach]
      // Keep the lantern head in a small pocket of sky. Older branches have been cut back here.
      if(nearbyLamp && Math.hypot(tip[0]-nearbyLamp[0],tip[2]-nearbyLamp[2])<.63 && Math.abs(tip[1]-(nearbyLamp[1]+nearbyLamp[3]-.24))<.62)continue
      barkTube([from,joint,tip],[.024,.014,.0075],bark,5)
      const s=h*(.16+.065*r())
      shoot(tip,az+(r()-.5)*.49,s*1.20,cloud||plum&&r()<.36)
      shoot(joint,az-side*(.82+.39*r()),s,cloud&&r()>.2)
      shoot(joint,az+side*(.68+.35*r()),s*(.87+r()*.23),cloud||plum&&r()<.25)
    }
    shoot(leader(.96),a+.20,h*.23,cloud)
  }
}
