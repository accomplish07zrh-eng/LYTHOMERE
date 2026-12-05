// Bake periodic poses from the same solver used for the painted resident.
import { readFileSync } from 'node:fs'
import { makePose } from '../pose.js'

const [viewId, action, countArg] = process.argv.slice(2)
const count = Number(countArg)
const load = file => JSON.parse(readFileSync(new URL('../runtime/' + file, import.meta.url), 'utf8'))
const rig = load('rig.json'), library = load(rig.motions), view = rig.views[viewId]
if (!view || !['idle', 'walk', 'run'].includes(action) || !Number.isInteger(count) || count < 4) {
  throw Error('Invalid view/action/frame count')
}
const gait = action === 'idle' ? null : library.locomotion[action]
const { speed = 0, stride = 0, stance = null } = gait ?? {}
const period = gait ? stride / speed : 60 / library.idle.breathsPerMinute
const player = makePose(rig, library)
const angle = view.angle * Math.PI / 180
const state = { speed, distance: 0, action, facingX: Math.sin(angle), facingZ: Math.cos(angle) }

// Let the velocity weights and secondary springs settle. Start on a whole
// distance cycle so phase zero is the same in all eight views and both gaits.
const substeps = Math.ceil(period * 120), warmCycles = Math.ceil(10 / period)
player.advance(0, state)
for (let i = 0; i < 240; i++) player.advance(1/120, state)
for (let i = 1; i <= substeps * warmCycles; i++) {
  state.distance = i / substeps * stride
  player.advance(period / substeps, state)
}
const distance = state.distance
let elapsed = 0

function snapshot(phase) {
  const p = player.solve(view, view.angle, phase)
  return { x: [...p.x], y: [...p.y], r: [...p.angle], expression: p.expression, mix: p.expressionMix,
           expression2: p.expression2, mix2: p.mix2 }
}

const frames = [], phases = []
// A sample on the half frame catches the run's flight between contacts with 12 samples per cycle.
const firstSample = action === 'run' ? .5 : 0
for (let i = 0; i <= 2*count; i++) {
  const moment = (i + firstSample) / count * period
  const steps = Math.max(1, Math.ceil((moment - elapsed) * 120))
  const dt = (moment - elapsed) / steps
  for (let j = 1; j <= steps; j++) {
    state.distance = distance + (elapsed + j*dt) * speed
    player.advance(dt, state)
  }
  elapsed = moment
  const phase = gait ? (i % count + firstSample) / count : 0
  frames.push(snapshot(phase))
  phases.push(phase)
}

const stableBones = new Set(['root', 'pelvis', ...library.legs.flatMap(leg => [leg.hip, leg.knee, leg.ankle])])
function blendCycle(i) {
  const a = frames[i], b = frames[i + count]
  const u = i / count, w = 1 - u*u*(3 - 2*u)
  const pose = {}
  for (const key of ['x', 'y', 'r']) {
    pose[key] = a[key].map((v, j) => {
      // Distance-driven contacts use one cycle. Only the remaining body and
      // its secondary motion need blending across the two time samples.
      if (gait && stableBones.has(rig.boneNames[j])) return v
      const d = b[key][j] - v
      return v + w * (key === 'r' ? Math.atan2(Math.sin(d), Math.cos(d)) : d)
    })
  }
  const e = !gait && u > .15 && u < .85 ? a : null
  const gain = e ? Math.min(1, (u-.15)*20, (.85-u)*20) : 0
  return { ...pose, expression: e?.expression ?? null, mix: (e?.mix ?? 0)*gain,
           expression2: e?.expression2 ?? null, mix2: (e?.mix2 ?? 0)*gain }
}

console.log(JSON.stringify({ period, speed, stride, stance, phases: phases.slice(0, count),
  frames: Array.from({length: count}, (_, i) => blendCycle(i)), closure: blendCycle(count) }))
