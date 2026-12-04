import {coachFrames, coachLevels, coachHeight, coachPitch, coachLightGLSL} from '#brumere/scene/coach-light.js'
import { valleyRim } from '#brumere/scene/world-domain.js'
import { roomGrid, roomEmitters, roomLightingGLSL } from '#brumere/scene/room-lighting.js'
import * as T from 'three'
import { leafTexture } from '../../nature/brumere-river-gardens/leaf-sprays.js'
import { valleyShadow } from '#brumere/scene/penumbra.js'
import {
  siteUniforms,
  locationLight,
  settling,
  diffuseBounce,
  reflectedSky,
  wetGround,
} from './surface-optics.js'
import { surfaceFinishes } from './surface-textures.js'
import { random, TAU } from '../../objects/brumere-everyday-objects/model.js'

function painted(size, paint, repeat = 1, srgb = false) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const ctx = canvas.getContext('2d')
  paint(ctx, size, random(9231 + size))
  const map = new T.CanvasTexture(canvas)
  map.wrapS = map.wrapT = T.RepeatWrapping
  map.repeat.setScalar(1 / repeat)
  map.anisotropy = 4
  if (srgb) map.colorSpace = T.SRGBColorSpace
  return map
}
function speck(ctx, S, r, count, alpha = 0.15) {
  for (let i = 0; i < count; i++) {
    ctx.fillStyle = `rgba(${r() > 0.5 ? '255,253,245' : '35,32,31'},${r() * alpha})`
    ctx.fillRect(r() * S, r() * S, r() * 2 + 0.4, r() * 1.4 + 0.5)
  }
}
// A view catches part of a shelf. The same shapes interrupt the evening light seen through that pane.
function sillStillLife(c,variant,transmission=false) {
  c.save()
  const ink=colour=>transmission ? 'rgba(40,42,38,.57)' : colour
  c.fillStyle=ink('#a49d8c'); c.fillRect(9,211,variant===0 ? 141 : 119,3)
  if(variant===0) {
    for(const [x,y,w,h,angle,col] of [[23,206,36,4,.016,'#969a8c'],[24,201,30,4,-.035,'#a59783'],
      [70,186,5,24,.09,'#959887'],[78,190,7,20,.05,'#a18b7e'],[88,183,4,27,-.13,'#8d978d']]) {
      c.save();c.translate(x,y);c.rotate(angle);c.fillStyle=ink(col);c.fillRect(0,0,w,h);c.restore()
    }
    c.fillStyle=ink('#a19983');c.beginPath();c.moveTo(111,209);c.quadraticCurveTo(107,206,109,199)
    c.lineTo(123,199);c.quadraticCurveTo(125,208,121,211);c.lineTo(111,211);c.fill()
    c.strokeStyle=ink('#899785');c.lineWidth=1.5
    for(const [x,y] of [[106,187],[119,180],[128,187]]){
      c.beginPath();c.moveTo(116,200);c.quadraticCurveTo(116,192,x,y);c.stroke()
      c.fillStyle=ink('#919d88');c.beginPath();c.ellipse(x,y,2.2,5,(x-116)*.095,0,TAU);c.fill()
    }
  } else {
    c.fillStyle=ink('#a8a695');c.beginPath();c.moveTo(39,193);c.bezierCurveTo(34,199,34,210,42,211)
    c.lineTo(52,211);c.bezierCurveTo(60,208,54,196,51,193);c.lineTo(51,184);c.lineTo(39,184);c.fill()
    c.strokeStyle=ink('#969482');c.lineWidth=2.5;c.beginPath();c.ellipse(55,198,6,7,0,-1.6,1.9);c.stroke()
    c.fillStyle=ink('#a59b89');c.beginPath();c.ellipse(79,206,8,5,0,0,Math.PI);c.fill();c.fillRect(68,210,22,1.5)
  }
  c.restore()
}
function glazing(variant) {
  return painted(
    256,
    (c, S, r) => {
      const sky = c.createLinearGradient(0, 0, S * 0.3, S)
      sky.addColorStop(0, '#bec6bd')
      sky.addColorStop(.44, '#d0cfc0')
      sky.addColorStop(1, '#aaa491')
      c.fillStyle = sky
      c.fillRect(0, 0, S, S)
      const gx = 93 + variant * 20
      c.fillStyle = 'rgba(86,78,70,.35)'
      c.fillRect(0, 199, S, 5)
      if (variant % 2 === 0) {
        sillStillLife(c,variant)
      } else {
        c.fillStyle = '#918f7d'
        c.fillRect(174, 185, 23, 21)
        for (let j = 0; j < 10; j++) {
          const a = j * 0.7
          c.beginPath()
          c.ellipse(187 + Math.cos(a) * 10, 177 + Math.sin(a) * 11, 3, 10, a, 0, TAU)
          c.fill()
        }
      }
      c.fillStyle = 'rgba(75,74,64,.40)'
      c.fillRect(gx, 0, 1.5, 74)
      c.fillStyle = '#c6b69b'
      c.beginPath()
      c.moveTo(gx - 15, 88)
      c.lineTo(gx - 6, 73)
      c.lineTo(gx + 6, 73)
      c.lineTo(gx + 15, 88)
      c.closePath()
      c.fill()
      c.fillStyle = '#dfdbcd'
      c.fillRect(gx - 13, 88, 26, 3)
      for (let side = 0; side < 2; side++) {
        const flipped = (variant + side) % 3 === 0
        if (flipped) continue
        c.save()
        if (side) {
          c.translate(S, 0)
          c.scale(-1, 1)
        }
        c.fillStyle = 'rgba(237,228,206,.85)'
        c.beginPath()
        c.moveTo(0, 0)
        c.lineTo(53 + variant * 3, 0)
        c.bezierCurveTo(42, 67, 30, 149, 18, 168)
        c.lineTo(32, 240)
        c.lineTo(0, 245)
        c.closePath()
        c.fill()
        c.strokeStyle = 'rgba(131,122,109,.40)'
        for (let i = 1; i < 6; i++) {
          c.beginPath()
          c.moveTo(i * 8, 0)
          c.bezierCurveTo(i * 6, 70, i * 4, 142, i * 2.8, 169)
          c.lineTo(i * 5, 239)
          c.stroke()
        }
        c.restore()
      }
      const reflection = c.createLinearGradient(0, 0, S * 0.7, S)
      reflection.addColorStop(0, 'rgba(200,205,197,.16)')
      reflection.addColorStop(0.5, 'rgba(198,202,193,.05)')
      reflection.addColorStop(1, 'rgba(172,180,168,.03)')
      c.fillStyle = reflection
      c.fillRect(0, 0, S, S)
      speck(c, S, r, 2300, 0.06)
    },
    1,
    true,
  )
}
// The lamp lights a part of the room. A half-drawn curtain still catches exterior sky
// on its colour map while transmitting a different fraction of the lamplight behind it.
function glazingLight(variant) {
  return painted(
    256,
    (c, S) => {
      const x = [84, 175, 112, 146][variant],
        y = [148, 130, 167, 102][variant]
      c.fillStyle = ['#6c6b68', '#525657', '#777773', '#62676a'][variant]
      c.fillRect(0, 0, S, S)
      const glow = c.createRadialGradient(x, y, 4, x, y, 137)
      glow.addColorStop(0, 'rgba(255,246,222,.90)')
      glow.addColorStop(0.36, 'rgba(226,222,206,.70)')
      glow.addColorStop(1, 'rgba(180,185,185,0)')
      c.fillStyle = glow
      c.fillRect(0, 0, S, S)
      for (const side of [0, 1]) {
        if ((variant + side) % 3 === 0) continue
        c.save()
        if (side) {
          c.translate(S, 0)
          c.scale(-1, 1)
        }
        c.beginPath()
        c.moveTo(0, 0)
        c.lineTo(53 + variant * 3, 0)
        c.bezierCurveTo(42, 67, 30, 149, 18, 168)
        c.lineTo(32, 240)
        c.lineTo(0, 245)
        c.closePath()
        c.fillStyle = 'rgba(36,42,40,.50)'
        c.fill()
        c.restore()
      }
      if (variant === 1 || variant === 3) {
        const blind = variant === 1 ? 62 : 33
        c.fillStyle = 'rgba(45,47,45,.48)'
        c.fillRect(0, 0, S, blind)
        c.fillStyle = 'rgba(34,36,34,.65)'
        c.fillRect(0, blind - 2, S, 3)
      }
      const sill = c.createLinearGradient(0, 191, 0, 253)
      sill.addColorStop(0, 'rgba(46,46,44,0)')
      sill.addColorStop(1, 'rgba(46,46,44,.56)')
      c.fillStyle = sill
      c.fillRect(0, 191, S, 65)
      if (variant % 2 === 0) {
        sillStillLife(c,variant,true)
        c.fillRect(8, 215, 148, 7)
      }
    },
    1,
    true,
  )
}
export const signWords = [
  ['RELIURE', 'MAISON  ·  AUBIER'],
  ['FOURNIL', 'PAIN AU LEVAIN'],
  ['HERBIER', 'SERRES  &  SEMENCES'],
  ['LES SAULES', 'CHAMBRES  •  CAFÉ'],
  ['MOULIN', 'FARINES DE LA RIVE'],
  ['LA POSTE', 'BUREAU DES QUAIS'],
  ['TEINTURERIE', 'COULEURS  &  LIN'],
  ['ATELIER', 'VERRE ET CUIVRE'],
  ['BRUMÈRE', 'HALTE DES SAULES'],
  ['FLEURS', 'HORTICULTURE'],
  ['ÉPICERIE', 'DENRÉES DE SAISON'],
  ['LA CIVETTE', 'THÉS DES COLLINES'],
  ['MARÉE BASSE', 'ATELIER NAVAL'],
  ['LES HEURES', 'LECTURE PUBLIQUE'],
  ['PHARMACIE', 'EAUX ET PLANTES'],
  ['CÉRAMIQUE', 'TERRES VERNISSÉES'],
]
function signage() {
  return painted(
    1024,
    (c, S) => {
      const colors = ['#264642', '#773f39', '#4b6050', '#3c4a5c', '#554a3e', '#536674', '#624553', '#665344']
      for (let i = 0; i < signWords.length; i++) {
        const x = (i % 2) * 512,
          y = Math.floor(i / 2) * 128
        c.fillStyle = colors[i % 8]
        c.fillRect(x, y, 512, 128)
        c.strokeStyle = '#cbb487'
        c.lineWidth = 2
        c.strokeRect(x + 7, y + 7, 498, 114)
        c.lineWidth = 0.7
        c.strokeRect(x + 11, y + 11, 490, 106)
        c.textAlign = 'center'
        c.fillStyle = '#f8e5b9'
        c.font = `${signWords[i][0].length > 9 ? 40 : 48}px Georgia`
        c.fillText(signWords[i][0], x + 256, y + 69)
        c.fillStyle = '#d7c6a3'
        c.font = '15px Georgia'
        c.fillText(signWords[i][1], x + 256, y + 97)
        for (const k of [25, 487]) {
          c.fillStyle = '#beab80'
          c.beginPath()
          c.arc(x + k, y + 64, 3, 0, TAU)
          c.fill()
        }
      }
    },
    1,
    true,
  )
}
export function signFace(m, x, y, z, w, h, i) {
  m.box(x, y, z, w + 0.11, h + 0.1, 0.1, '#654f3f', 'wood')
  let u = (i % 2) * 0.5,
    v = 1 - Math.floor(i / 2) / 8
  const a = 0.001,
    b = 0.001
  m.quad(
    [x - w / 2, y - h / 2, z + 0.056],
    [x + w / 2, y - h / 2, z + 0.056],
    [x + w / 2, y + h / 2, z + 0.056],
    [x - w / 2, y + h / 2, z + 0.056],
    '#fff',
    'sign',
    [
      [u + a, v - 0.125 + b],
      [u + 0.5 - a, v - 0.125 + b],
      [u + 0.5 - a, v - b],
      [u + a, v - b],
    ],
  )
}
export const air = {
  streetMap: { value: null },
  streetShifts: { value: null },
  shiftGains: { value: new T.Vector4(1, 1, 1, 1) },
  lamplight: { value: 0 },
  time: { value: 0 },
  wet: { value: 0 },
  rainfall: { value: 0 },
  puddles: { value: 0 },
  humidity: { value: 0.3 },
  cloud: { value: 0 },
  cloudA: { value: new T.Vector2() },
  cloudB: { value: new T.Vector2() },
  cloudMix: { value: 0 },
  lowMist: { value: 0 },
  windDirection: { value: new T.Vector2(1, 0.2) },
  skyLight: { value: new T.Color() },
  horizonLight: { value: new T.Color() },
  directLight: { value: new T.Color() },
  skyGlow: { value: new T.Color() },
  glowBearing: { value: new T.Vector2() },
  sunVector: { value: new T.Vector3() },
  skyAccess: { value: null },
  landSurvey: { value: null },
  trainHead: { value: new T.Vector3() },
  trainHeading: { value: new T.Vector2(1, 0) },
  snow: { value: 0 },
  haze: { value: 0.1 },
  fog: { value: new T.Color('#b7c8c9') },
  wind: { value: 0.5 },
}
export const perimeterGLSL = `float outskirts(vec3 p){float r=${valleyRim('p.xz')}+.044*sin(p.x*.11+p.z*.055)+.026*sin(p.z*.17);return smoothstep(.79,1.57,r);}`
function dress(mat, kind) {
  const sways = ['leaf', 'petal', 'leafCard', 'flowerCard', 'grass'].includes(kind)
  const catchesSnow =
    sways ||
    [
      'roof',
      'clayTile',
      'zinc',
      'ground',
      'pave',
      'setts',
      'macadam',
      'stone',
      'brick',
      'outsidewood',
      'bark',
    ].includes(kind)
  const wetSpecular = [
    'pave',
    'setts',
    'macadam',
    'stone',
    'zinc',
    'ground',
    'roof',
    'clayTile',
    'outsidewood',
  ].includes(kind)
  const thinLeaves = kind.endsWith('Card'),
    puddles = ['pave', 'setts', 'macadam'].includes(kind),
    hangingLinen = kind === 'linen',
    spring = kind === 'springWater',
    glossy =
      ['glass', 'greenGlass', 'zinc', 'iron', 'brass', 'ceramic', 'springWater'].includes(kind) ||
      kind.startsWith('pane')
  mat.onBeforeCompile = (s) => {
    // TownSurface ranges are already in world coordinates. A draw needs no per-vertex matrix lookup.
    s.vertexShader = s.vertexShader.replace('#include <batching_vertex>', '#ifdef USE_BATCHING\nmat4 batchingMatrix=mat4(1.);\n#endif')
    s.fragmentShader = s.fragmentShader.replace('#include <shadowmap_pars_fragment>', valleyShadow)
    Object.assign(s.uniforms, {
      roomGrid, roomEmitters, coachFrames, coachLevels, coachHeight, coachPitch,
      streetMap: air.streetMap,
      streetShifts: air.streetShifts,
      shiftGains: air.shiftGains,
      trainHead: air.trainHead,
      trainHeading: air.trainHeading,
      townCloud: air.cloud,
      cloudA: air.cloudA,
      cloudB: air.cloudB,
      cloudMix: air.cloudMix,
      skyAccess: air.skyAccess,
      landSurvey: air.landSurvey,
      skyRadiance: air.skyLight,
      horizonRadiance: air.horizonLight,
      directRadiance: air.directLight,
      glowRadiance: air.skyGlow,
      glowBearing: air.glowBearing,
      keyVector: air.sunVector,
      retainedWater: air.puddles,
      townWindVector: air.windDirection,
      moistureUptake: { value: ['roof', 'clayTile', 'zinc'].includes(kind) ? 0.11 : 0.96 },
      snowRetention: {
        value:
          { macadam: 0.67, setts: 0.74, pave: 0.83, zinc: 0.83, grass: 1.16, leafCard: 0.67 }[kind] ?? 1.08,
      },
      lamplight: air.lamplight,
      townTime: air.time,
      townWet: air.wet,
      townSnow: air.snow,
      townHaze: air.haze,
      townFog: air.fog,
      townWind: air.wind,
    })
    s.vertexShader = s.vertexShader.replace(
      '#include <common>',
      `#include <common>\nvarying vec3 townPos; varying vec3 townNormal; uniform float townTime,townWind; uniform vec2 townWindVector;${spring ? 'varying vec2 basinOffset;' : ''}`,
    )
    s.vertexShader = s.vertexShader.replace(
      '#include <project_vertex>',
      `vec4 townWorld=vec4(transformed,1.0);\n#ifdef USE_INSTANCING\n townWorld=instanceMatrix*townWorld;\n#endif\n townPos=(modelMatrix*townWorld).xyz; townNormal=inverseTransformDirection(transformedNormal,viewMatrix);\n${spring ? 'basinOffset=uv;' : ''}${hangingLinen ? `float hem=1.-uv.y;float breeze=.033*sin(townTime*1.12+townPos.x*2.3)+.016*sin(townTime*2.07+townPos.x*3.6+hem*2.);transformed.z+=hem*hem*breeze*townWind;transformed.x+=.013*hem*sin(townTime*.73+townPos.z);` : ''}${sways ? `float sway=sin(townTime*.85+townPos.x*.57+townPos.z*.4)*.026+sin(townTime*1.6+townPos.x*1.4)*.012;transformed.xz+=sway*townWindVector;` : ''}\n#include <project_vertex>`,
    )
    s.fragmentShader = s.fragmentShader.replace(
      '#include <common>',
      `#include <common>\nvarying vec3 townPos; varying vec3 townNormal; uniform sampler2D streetMap,streetShifts; uniform vec4 shiftGains; uniform float lamplight; uniform vec3 trainHead; uniform vec2 trainHeading; uniform float townWet,townSnow,townHaze; uniform vec3 townFog;${spring ? 'uniform float townTime; varying vec2 basinOffset;' : ''} ${siteUniforms} ${perimeterGLSL} ${roomLightingGLSL} ${coachLightGLSL}`,
    )
    s.fragmentShader = s.fragmentShader.replace(
      '#include <color_fragment>',
      `#include <color_fragment>\n${locationLight}\n${catchesSnow ? settling : ''}`,
    )
    let incident = T.ShaderChunk.lights_fragment_begin.replace(
      'getDirectionalLightInfo( directionalLight, directLight );',
      'getDirectionalLightInfo( directionalLight, directLight ); directLight.color*=cloudShadow(inverseTransformDirection(directLight.direction,viewMatrix));',
    )
    if (sways) {
      // The back of a leaf transmits part of the incident beam. It shares the same shadow
      // as the upper surface, so a leaf under a bridge or another branch stays in shade.
      incident = incident.replace(/(directionalLightShadow = directionalLightShadows[\s\S]*?#endif)/, `$1
        reflectedLight.directDiffuse += material.diffuseColor * directLight.color * vec3(1.,1.,.88)
          * saturate(.32-dot(geometryNormal,directLight.direction)) * (.054+.065*pow(saturate(dot(-directLight.direction,geometryViewDir)),2.))
          * skyView * (1.-coverFraction);`)
    }
    s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_begin>', incident)
    if (thinLeaves)
      s.fragmentShader = s.fragmentShader.replace(
        '#include <normal_fragment_begin>',
        '#include <normal_fragment_begin>\n normal *= faceDirection;',
      )
    s.fragmentShader = s.fragmentShader.replace(
      '#include <lights_fragment_end>',
      `#include <lights_fragment_end>\n${diffuseBounce}
 reflectedLight.indirectDiffuse+=diffuseColor.rgb*(workingLight(townPos,inverseTransformDirection(normal,viewMatrix))+saloonLight(townPos,inverseTransformDirection(normal,viewMatrix)));
${glossy ? reflectedSky : ''}${thinLeaves ? 'reflectedLight.indirectDiffuse+=diffuseColor.rgb*skyRadiance*.09*skyView;' : ''}`,
    )
    if (wetSpecular)
      s.fragmentShader = s.fragmentShader.replace(
        '#include <roughnessmap_fragment>',
        '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.30,weatherFilm*.75*(1.-coverFraction));',
      )
    s.fragmentShader = s.fragmentShader.replace(
      '#include <opaque_fragment>',
      `float lampEnergy=dot(texture2D(streetShifts,landUV),shiftGains);float bounce=lampEnergy*exp(-.52*max(0.,floorLift-.38));vec3 lampTint=mix(vec3(.97,.79,.52),vec3(1.,.49,.18),pavementLight.a);${spring ? `float reach=length(basinOffset);float wave=sin(34.*reach-townTime*5.)*.5+.5;float glint=pow(wave,3.7)*exp(-reach*2.3);outgoingLight*=vec3(.91,.966,.95);outgoingLight+=(outgoingLight*.095+skyRadiance*skyView*.021)*glint;` : ''}outgoingLight+=lampTint*lamplight*bounce*(vec3(.021)+diffuseColor.rgb*.74);${puddles ? wetGround : ''}vec3 fromCab=townPos-trainHead; if(abs(fromCab.x)<12. && abs(fromCab.y)<3. && abs(fromCab.z)<7.){float along=dot(fromCab.xz,trainHeading);float across=dot(fromCab.xz,vec2(-trainHeading.y,trainHeading.x));vec2 lens=vec2(abs(across)-.43,fromCab.y+.09*along)/vec2(.23+.14*max(0.,along),.21+.10*max(0.,along));float beam=smoothstep(0.,.35,along)*(1.-smoothstep(4.,11.,along))*exp(-dot(lens,lens)*.75);outgoingLight+=vec3(1.,.80,.53)*beam*(.12+.90*lamplight)*(diffuseColor.rgb+.018);}float edgeMist=outskirts(townPos);float depthMist=smoothstep(18.,126.,-townPos.z)*(.055+townHaze*.31);outgoingLight=mix(outgoingLight,townFog,clamp(max(edgeMist*.998,depthMist)+townHaze*.037,0.,1.));\n#include <opaque_fragment>`,
    )
  }
  mat.customProgramCacheKey = () =>
    'town/' +
    [sways, catchesSnow, wetSpecular, thinLeaves, puddles, hangingLinen, spring, glossy]
      .map(Number)
      .join('')
  return mat
}
export function makeMaterials(site, geometryOnly = false) {
  const finishes = geometryOnly ? {} : surfaceFinishes(site)
  finishes.outsidewood = finishes.wood
  finishes.linen = finishes.cloth
  const maps = {}
  if (!geometryOnly) {
    maps.sign = signage()
    for (let k = 0; k < 4; k++) {
      maps['pane' + k] = glazing(k)
      maps['paneGlow' + k] = glazingLight(k)
    }
    maps.leafCard = leafTexture()
    maps.flowerCard = leafTexture(true)
  }
  const result = {}
  for (const kind of [
    'paint',
    'plaster',
    'stone',
    'brick',
    'roof',
    'zinc',
    'wood',
    'outsidewood',
    'bark',
    'iron',
    'brass',
    'glass',
    'greenGlass',
    'pane0',
    'pane1',
    'pane2',
    'pane3',
    'ground',
    'pave',
    'macadam',
    'setts',
    'clayTile',
    'ceramic',
    'redLens',
    'grass',
    'leaf',
    'petal',
    'leafCard',
    'flowerCard',
    'sign',
    'cloth',
    'linen',
    'springWater',
    'paper',
    'lit0',
    'lit1',
    'lit2',
    'lit3',
    'lamp',
    'inner',
  ]) {
    const m = new T.MeshStandardMaterial({
      vertexColors: true,
      roughness:
        { glass: 0.17, brass: 0.38, iron: 0.56, ceramic: 0.35, paper: 0.89, paint: 0.71 }[kind] ?? 0.83,
      metalness: { brass: 0.63, iron: 0.43, zinc: 0.39 }[kind] ?? 0,
      map: maps[kind] || null,
      ...finishes[kind],
    })
    if (kind.endsWith('Card')) {
      m.alphaTest = 0.39
      m.alphaToCoverage = true
    }
    if (['leaf', 'grass', 'petal', 'leafCard', 'flowerCard', 'cloth', 'linen', 'paper'].includes(kind))
      m.side = T.DoubleSide
    if (kind === 'redLens') {
      m.emissive.set('#a5311e')
      m.emissiveIntensity = 0.8
      m.roughness = 0.27
    }
    if (kind === 'springWater') {
      m.roughness = 0.33
      m.metalness = 0.13
    }
    if (kind === 'greenGlass') {
      m.transparent = true
      m.opacity = 0.3
      m.depthWrite = false
      m.side = T.DoubleSide
      m.roughness = 0.24
      m.metalness = 0.04
    }
    if (kind === 'glass') {
      m.roughness = 0.21
    }
    if (kind.startsWith('pane')) {
      m.emissive.set(['#ffbd77', '#ffcf90', '#e9bf93', '#ffd89b'][Number(kind.at(-1))])
      m.emissiveMap = maps['paneGlow' + kind.at(-1)]
      m.emissiveIntensity = 0.24
      m.roughness = 0.4
    }
    if (kind === 'lamp' || kind.startsWith('lit')) {
      m.emissive.set(kind === 'lit2' ? '#e2ac73' : kind === 'lit3' ? '#ffd899' : '#ffc078')
      m.emissiveIntensity = 0.2
    }
    if (geometryOnly) m.userData.geometryOnly = true
    result[kind] = dress(m, kind)
  }
  return result
}
export function cutMaterials(original) {
  const clone = {}
  for (const [k, m] of Object.entries(original)) {
    const copy = m.clone()
    clone[k] = dress(copy, k)
  }
  return clone
}
export function mistDisc() {
  return painted(128, (c, S) => {
    const g = c.createRadialGradient(64, 64, 2, 64, 64, 64)
    g.addColorStop(0, 'rgba(255,255,255,1)')
    g.addColorStop(0.35, 'rgba(255,255,255,.64)')
    g.addColorStop(0.72, 'rgba(255,255,255,.19)')
    g.addColorStop(1, 'rgba(255,255,255,0)')
    c.fillStyle = g
    c.fillRect(0, 0, S, S)
  })
}
