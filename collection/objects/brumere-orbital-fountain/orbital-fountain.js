import * as T from 'three'
import { ground } from '#brumere/scene/geography.js'
import { blend, mix, TAU, tint } from '../brumere-everyday-objects/model.js'

const x = -15.8, z = -7.7
// The stone dressings, water and moving droplets share one level datum on the hillside.
export const fountainSite = { x, z, floor: ground(x, z - 2.12) + 0.165 }
const sides = 16, waterY = 0.366
const bronze = '#a38359', gold = '#cfaa6c', patina = '#56877e'
const core = [0.14, 2.66, -0.10]
const coreYaw = 0.43
const bulb = new T.Vector3(-0.137, 0.066, 0.098)
function corePoint(px, py, pz) {
  const c = Math.cos(coreYaw), s = Math.sin(coreYaw)
  return [core[0] + c * px + s * pz, core[1] + py, core[2] - s * px + c * pz]
}

// Clockwise in plan, with a straight run of coping across the river approach.
export function basinEdge(i, scale = 1) {
  const a = (i - 0.5) * TAU / sides
  return [2.24 * Math.sin(a) * scale, 1.51 * Math.cos(a) * scale]
}

const jets = [
  { mouth: [-0.37, 0.82, 0.49], landing: [-1.37, 0.54], lift: 0.49, radius: 0.059 },
  { mouth: [0.08, 0.83, 0.55], landing: [0.90, 0.75], lift: 0.61, radius: 0.065 },
  { mouth: [0.62, 0.815, 0.015], landing: [1.30, -0.56], lift: 0.43, radius: 0.055 },
]

const tileY = 0.162
const poolLights = [
  { id: 'high-band', position: [-1.49, 0.302, 0.12], target: [-1.33, 3.62, -0.37] },
  { id: 'pool-bed', position: [1.54, 0.263, 0.48], target: [-0.12, tileY, 0.89] },
  { id: 'jet-graze', position: [-0.48, 0.283, 0.96], target: jetPoint(jets[1], 0.46, new T.Vector3()).toArray() },
]
const worldPoint = ([dx, dy, dz]) => [x + dx, fountainSite.floor + dy, z + dz]
// World metres. The warm bulb sits inside the left shoulder of the opal. Pool positions are lens centres.
export const fountainLightAnchors = {
  core: worldPoint(corePoint(bulb.x, bulb.y, bulb.z)),
  pool: poolLights.map(({ id, position, target }) => ({ id, position: worldPoint(position), target: worldPoint(target) })),
}

function basinLining(m, i, point) {
  const flag = (lo, hi, inner, outer, colour) => {
    const face = [point(lo, outer, tileY), point(hi, outer, tileY), point(hi, inner, tileY), point(lo, inner, tileY)]
    m.quad(...face, colour, 'stone', face.map(([px, , pz]) => [px, pz]))
  }
  // Narrow joints expose the mortar between staggered limestone flags beneath the clear sheet.
  m.tri([0, 0.153, 0], point(0, 0.866, 0.153), point(1, 0.866, 0.153), '#555c52', 'stone')
  const slate = ['#76796d', '#73786e', '#777c72', '#70766e', '#797c70']
  for (const [row, inner, outer] of [[0, 0.30, 0.52], [1, 0.52, 0.705], [2, 0.705, 0.865]]) {
    const joint = row === 1 ? 0.68 : 0.34
    flag(0.009, joint - 0.009, inner + 0.003, outer - 0.003, slate[(i + row) % slate.length])
    flag(joint + 0.009, 0.991, inner + 0.003, outer - 0.003, slate[(2 * i + 3 + row) % slate.length])
  }
  m.tri([0, waterY, 0], point(0, 0.863, waterY), point(1, 0.863, waterY), '#8c948b', 'greenGlass')
}

const upAxis = new T.Vector3(0, 1, 0), unitScale = new T.Vector3(1, 1, 1)
function alongAxis(m, centre, direction, build) {
  const rotation = new T.Quaternion().setFromUnitVectors(upAxis, direction)
  m.withMatrix(new T.Matrix4().compose(centre, rotation, unitScale), build)
}

function submergedLamp(m, { position, target }) {
  const face = new T.Vector3(...position), aim = new T.Vector3(...target).sub(face).normalize()
  const heel = face.clone().addScaledVector(aim, -0.081)
  m.disk(heel.x, tileY + 0.012, heel.z, 0.097, 0.028, '#636757', 'brass', 12)
  m.rod([heel.x, tileY + 0.020, heel.z], heel.toArray(), 0.039, '#75735a', 'brass', 10)
  alongAxis(m, face, aim, a => {
    a.lathe(0, 0, 0, [[-0.108, 0.039], [-0.087, 0.069], [-0.034, 0.083], [-0.021, 0.093],
      [0.004, 0.093], [0.009, 0.080], [0.006, 0.067], [-0.010, 0.060]], '#90805e', 'brass', 18)
    a.lathe(0, 0, 0, [[-0.010, 0.065], [-0.003, 0.052], [0, 0]], '#d2c6a3', 'lit2', 18)
    for (let k = 0; k < 3; k++) {
      const angle = TAU * k / 3
      a.disk(0.081 * Math.sin(angle), 0.010, 0.081 * Math.cos(angle), 0.008, 0.006, bronze, 'brass', 6)
    }
  })
}

function basin(m) {
  for (let i = 0; i < sides; i++) {
    const a = basinEdge(i), b = basinEdge(i + 1)
    const point = (u, scale, y) => [mix(a[0], b[0], u) * scale, y, mix(a[1], b[1], u) * scale]
    const course = (s0, y0, s1, y1, colour) =>
      m.quad(point(0, s0, y0), point(1, s0, y0), point(1, s1, y1), point(0, s1, y1), colour, 'stone')
    course(0.985, -0.025, 0.985, 0.085, '#998e78')
    course(0.985, 0.085, 0.955, 0.132, '#c0b297')
    course(0.955, 0.132, 0.956, 0.333, i % 3 ? '#aeaa94' : '#b6ac94')
    course(0.956, 0.333, 0.99, 0.389, '#b9ad93')
    course(0.99, 0.389, 0.861, 0.389, '#827e70')
    course(0.861, 0.389, 0.864, 0.154, '#777e70')
    basinLining(m, i, point)
    // Two individually jointed coping stones to each face of the basin.
    for (let k = 0; k < 2; k++) {
      const lo = k / 2 + 0.009, hi = (k + 1) / 2 - 0.009
      const section = (u) => [[0.993, 0.386], [1, 0.446], [0.988, 0.478], [0.865, 0.478], [0.854, 0.45], [0.861, 0.386]]
        .map(([s, y]) => point(u, s, y))
      const left = section(lo), right = section(hi)
      const stone = ['#cdbfa4', '#d4c7aa', '#c8bca3', '#d0c3a9'][(i * 3 + k) % 4]
      for (let j = 0; j < left.length - 1; j++)
        m.quad(left[j], right[j], right[j + 1], left[j + 1], j === 2 ? stone : tint(stone, 0.91), 'stone')
      for (let j = 1; j < left.length - 1; j++) {
        m.tri(left[0], left[j], left[j + 1], '#9e9580', 'stone')
        m.tri(right[0], right[j + 1], right[j], '#9e9580', 'stone')
      }
    }
  }
  m.lathe(0, 0, 0, [[0.15, 0.77], [0.226, 0.77], [0.266, 0.73], [0.305, 0.73], [0.335, 0.75],
    [0.405, 0.75], [0.46, 0.69], [0.55, 0.65], [0.59, 0.70], [0.64, 0.70],
    [0.67, 0.64], [0.67, 0]], '#929283', 'stone', 16)
  m.lathe(0, 0, 0, [[0.491, 0.679], [0.498, 0.683], [0.514, 0.677], [0.521, 0.666]], '#908364', 'brass', 16)
  poolLights.forEach(light => submergedLamp(m, light))
}

// An eight-faced folded casting. Parallel sections have a raised spine, a patinated
// broad face and a narrow polished arris. Both faces and the cut ends are solid.
const fold = [[-1, 0], [-0.89, -0.52], [-0.12, -0.88], [0.82, -0.56], [1, -0.04], [0.85, 0.46], [0.03, 1], [-0.88, 0.50]]
function forgedBand(m, points, reference, halfWidth, twist, colours, steps = 52, collars = []) {
  const curve = new T.CatmullRomCurve3(points.map(p => new T.Vector3(...p)))
  const plane = new T.Vector3(...reference), sections = []
  const length = curve.getLength()
  const stations = Array.from({ length: steps + 1 }, (_, i) => [i / steps, 0])
    .filter(([u]) => collars.every(joint => Math.abs(u - joint) * length > 0.028))
  for (const joint of collars)
    for (const [offset, bead] of [[-0.028, 0], [-0.017, 0.009], [0.017, 0.009], [0.028, 0]])
      stations.push([joint + offset / length, bead])
  stations.sort((a, b) => a[0] - b[0])
  for (const [u, bead] of stations) {
    const centre = curve.getPointAt(u), tangent = curve.getTangentAt(u)
    const across = plane.clone().cross(tangent).normalize().applyAxisAngle(tangent, twist(u))
    const front = tangent.clone().cross(across), w = halfWidth(u) + bead, d = 0.022 + 0.23 * halfWidth(u) + bead
    const corners = fold.map(([a, b]) => centre.clone().addScaledVector(across, a * w).addScaledVector(front, b * d).toArray())
    const normals = fold.map(([a, b], k) => {
      const [c, e] = fold[(k + 1) % fold.length]
      return across.clone().multiplyScalar((e - b) * d).addScaledVector(front, (a - c) * w).normalize().toArray()
    })
    sections.push({ corners, normals, centre: centre.toArray(), bead })
  }
  for (let j = 0; j < fold.length; j++) {
    const k = (j + 1) % fold.length, first = sections[0], last = sections.at(-1)
    for (let i = 0; i < sections.length - 1; i++) {
      const a = sections[i], b = sections[i + 1]
      const finish = a.bead && b.bead ? '#b29970' : colours[j]
      m.quad(a.corners[j], a.corners[k], b.corners[k], b.corners[j], finish, 'brass', undefined, null,
        [a.normals[j], a.normals[j], b.normals[j], b.normals[j]])
    }
    m.tri(first.centre, first.corners[k], first.corners[j], bronze, 'brass')
    m.tri(last.centre, last.corners[j], last.corners[k], gold, 'brass')
  }
}

function brassStar(m, p, r, angle) {
  // Six chiselled points share a square heart. The pair of depth points reads in profile too.
  m.at(...p, angle, a => {
    for (let axis = 0; axis < 3; axis++) {
      const h = (axis + 1) % 3, v = (axis + 2) % 3
      for (const sign of [-1, 1]) {
        const tip = [0, 0, 0], corners = []
        tip[axis] = sign * r * [0.82, 1.24, 0.61][axis]
        for (const [u, w] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
          const q = [0, 0, 0]
          q[axis] = sign * r * 0.22
          q[h] = u * r * 0.22
          q[v] = w * r * 0.22
          corners.push(q)
        }
        if (sign < 0) corners.reverse()
        for (let j = 0; j < 4; j++) {
          const p = corners[j], q = corners[(j + 1) % 4]
          // One flush amber enamel face per lateral ray catches the evening light.
          const enamel = axis !== 2 && p[2] > 0 && q[2] > 0
          a.tri(p, q, tip, enamel ? '#d2bc91' : ['#caa368', '#e5c584', '#b5915a', '#d9b477'][j], enamel ? 'lit2' : 'brass')
        }
      }
    }
  }, 0.12, -0.19)
}

// The pear-shaped blank is blown off-centre. Normals follow the smooth surface right to its crown.
function opalSurface(angle, latitude) {
  const s = Math.sin(latitude), c = Math.cos(latitude), sa = Math.sin(angle), ca = Math.cos(angle)
  const rx = 0.354 + 0.052 * s, rz = 0.309 + 0.039 * s
  const p = new T.Vector3(0.058 * s + 0.022 * s * s + rx * c * sa, 0.415 * s, -0.018 * s + rz * c * ca)
  const meridian = new T.Vector3((0.058 + 0.044 * s) * c + (0.052 * c * c - rx * s) * sa,
    0.415 * c, -0.018 * c + (0.039 * c * c - rz * s) * ca)
  const n = new T.Vector3(rx * ca, 0, -rz * sa).cross(meridian).normalize()
  return { p, n }
}

// The town supplies the glass finish, sky reflections and evening circuit. Only this casting
// attenuates the bulb by thickness and by viewing angle along the curved milk-glass rim.
function opalMaterial(materials) {
  const base = materials.glass, circuit = materials.lit3, skin = base.clone()
  skin.name = 'Brumère · blown opal'
  skin.roughness = 0.42
  skin.emissive.copy(circuit.emissive)
  skin.onBeforeRender = () => { skin.emissiveIntensity = circuit.emissiveIntensity }
  skin.onBeforeCompile = (shader, renderer) => {
    base.onBeforeCompile(shader, renderer)
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying float opalLight;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nopalLight = uv.x;')
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying float opalLight;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float facing = max(0.0, dot(normal, isOrthographic ? vec3(0., 0., 1.) : normalize(vViewPosition)));
        totalEmissiveRadiance *= opalLight * mix(.36, 1., smoothstep(.04, .86, facing));`)
  }
  skin.customProgramCacheKey = () => base.customProgramCacheKey() + '/blown-opal'
  return skin
}

function transmissionUV(p, gain = 1) {
  const path = Math.max(0, p.distanceTo(bulb) - 0.145)
  return [(0.024 + 0.96 * Math.exp(-6.6 * path)) * gain, 0]
}

function blownOpal(m) {
  const parallels = 13, meridians = 26, rings = []
  for (let j = 0; j <= parallels; j++) {
    const latitude = mix(-1.13, Math.PI / 2, j / parallels), ring = []
    for (let k = 0; k < meridians; k++) {
      const angle = TAU * k / meridians, { p, n } = opalSurface(angle, latitude)
      const milk = 0.60 + 0.32 * Math.sin(latitude) + 0.065 * Math.cos(angle + 0.64) * Math.cos(latitude)
      ring.push({ p: p.toArray(), n: n.toArray(), uv: transmissionUV(p), colour: blend('#a68b6b', '#ecddc3', milk) })
    }
    rings.push(ring)
  }
  for (let j = 0; j < parallels; j++) for (let k = 0; k < meridians; k++) {
    const next = (k + 1) % meridians
    const pts = [rings[j][k], rings[j][next], rings[j + 1][next], rings[j + 1][k]]
    if (j === parallels - 1)
      m.tri(pts[0].p, pts[1].p, pts[2].p, null, 'litFountainOpal', pts.slice(0, 3).map(v => v.uv), pts.slice(0, 3).map(v => v.colour))
    else m.quad(...pts.map(v => v.p), null, 'litFountainOpal', pts.map(v => v.uv), pts.map(v => v.colour), pts.map(v => v.n))
  }
}

// Raised seeds are bedded into the blank. Their heels carry short bronze clips and their
// domes have independent surface normals, including the smaller bud turning around the shoulder.
function budInlay(m, bearing, latitude, width, height, lean, relief) {
  const count = 16, rings = []
  for (const [scale, lift] of [[1, -0.010], [0.91, 0.010], [0.74, 0.044], [0.45, 0.076], [0.16, 0.089]]) {
    const ring = []
    for (let k = 0; k < count; k++) {
      const a = TAU * k / count, top = Math.sin(a)
      const { p, n } = opalSurface(bearing + scale * (width * (1 - 0.11 * top) * Math.cos(a) + lean * top), latitude + scale * height * top)
      p.addScaledVector(n, lift * relief)
      ring.push({ p, uv: transmissionUV(p, 0.75), n })
    }
    rings.push(ring)
  }
  const tip = opalSurface(bearing, latitude)
  tip.p.addScaledVector(tip.n, 0.091 * relief)
  for (let j = 0; j < rings.length; j++) for (let k = 0; k < count; k++) {
    const here = rings[j][k], next = (k + 1) % count
    const around = rings[j][next].p.clone().sub(rings[j][(k + count - 1) % count].p)
    const inward = (rings[j + 1]?.[k].p ?? tip.p).clone().sub(rings[Math.max(0, j - 1)][k].p)
    here.n = around.cross(inward).normalize().toArray()
  }
  for (let k = 0; k < count; k++) {
    const next = (k + 1) % count
    for (let j = 0; j < rings.length - 1; j++) {
      const pts = [rings[j][k], rings[j][next], rings[j + 1][next], rings[j + 1][k]]
      const clip = j === 0 && k >= 10 && k <= 13
      m.quad(...pts.map(v => v.p.toArray()), clip ? bronze : '#b4bfad', clip ? 'brass' : 'litFountainOpal',
        pts.map(v => v.uv), null, pts.map(v => v.n))
    }
    const ring = rings.at(-1)
    m.tri(tip.p.toArray(), ring[k].p.toArray(), ring[next].p.toArray(), '#c0c7b4', 'litFountainOpal',
      [transmissionUV(tip.p, 0.75), ring[k].uv, ring[next].uv])
  }
}

const cradleMetal = ['#625f4d', '#78775f', '#928168', bronze, gold, '#ac9471', '#85846a', '#676b57']
function lanternCore(m, root) {
  // The return of the lower ribbon carries a cast fork. Its upper tine goes directly into
  // the right trunnion above the near ribbon; its lower tine takes the load under the socket.
  const elbow = [1.23, 2.60, -0.17]
  forgedBand(m, [root, [1.52, 2.64, -0.035], elbow, [0.91, 2.62, -0.275], [0.69, 2.70, -0.32], corePoint(0.404, 0.034, -0.019)],
    [0.12, 0.26, 1], u => 0.047 + 0.034 * (1 - u), u => 0.27 * u, cradleMetal, 22)
  forgedBand(m, [elbow, [1.00, 2.45, -0.20], [0.71, 2.25, -0.23], [0.40, 2.16, -0.21], corePoint(0, -0.515, 0)],
    [0, 0.25, 1], u => 0.041 + 0.018 * (1 - u), u => 0.18 * u, cradleMetal, 18)
  m.rod([elbow[0], elbow[1], elbow[2] - 0.038], [elbow[0], elbow[1], elbow[2] + 0.043], 0.051, bronze, 'brass', 10)
  m.at(...core, coreYaw, a => {
    a.lathe(0, 0, 0, [[-0.558, 0.072], [-0.53, 0.110], [-0.492, 0.111], [-0.474, 0.133],
      [-0.453, 0.126], [-0.432, 0.109], [-0.390, 0.146], [-0.335, 0.193], [-0.311, 0.204], [-0.307, 0.182]],
    '#937e5e', 'brass', 22)
    a.lathe(0, 0, 0, [[-0.345, 0.188], [-0.337, 0.201], [-0.324, 0.203], [-0.320, 0.199]], gold, 'brass', 22)
    for (const side of [-1, 1]) {
      const jaw = [[0.097, -0.453, 0.009], [0.220, -0.342, 0.016], [0.334, -0.191, 0.010], [0.379, -0.048, -0.015], [0.38, 0.037, -0.022]]
      forgedBand(a, jaw.map(([px, py, pz]) => [px * side, py, pz]), [0, 0, 1], u => 0.027 + 0.016 * (1 - u), () => 0, cradleMetal, 12)
      const pin = (start, end, radius, colour) => a.rod([start * side, 0.034, -0.019], [end * side, 0.034, -0.019], radius, colour, 'brass', 12)
      pin(0.322, 0.387, 0.056, '#756f57')
      pin(0.383, 0.407, 0.068, gold)
      pin(0.406, 0.415, 0.040, bronze)
    }
    blownOpal(a)
    budInlay(a, -0.59, 0.46, 0.225, 0.376, -0.105, 1)
    budInlay(a, 0.88, 0.19, 0.204, 0.275, 0.088, 0.77)
  })
}

function sculpture(m) {
  const high = [[-0.55, 0.63, 0.23], [-0.77, 1.17, 0.53], [-1.42, 1.88, 0.54], [-1.64, 2.74, 0.17],
    [-1.33, 3.62, -0.37], [-0.68, 4.34, -0.69], [0.06, 4.63, -0.62], [0.67, 4.43, -0.34],
    [1.06, 3.99, 0.05], [1.20, 3.57, 0.37]]
  const low = [[0.31, 0.64, -0.31], [0.83, 1.14, -0.80], [1.43, 1.80, -0.95], [1.76, 2.34, -0.57],
    [1.72, 2.68, 0.05], [1.14, 2.74, 0.71], [0.23, 2.37, 1.08], [-0.66, 2.00, 1.13],
    [-1.48, 1.92, 0.93], [-1.94, 2.12, 0.39], [-1.98, 2.21, 0.11], [-1.88, 2.30, -0.23],
    [-1.69, 2.39, -0.48], [-1.56, 2.43, -0.59]]
  forgedBand(m, high, [0.14, 0.06, 1], u => 0.05 + 0.13 * (1 - u) + 0.165 * Math.sin(Math.PI * u) ** 0.82,
    u => -0.57 + 1.22 * u + 0.21 * Math.sin(TAU * u),
    ['#405e56', '#506c5f', '#647e6a', '#917c58', '#c8a575', '#65968a', patina, '#39675f'], 52, [0.31, 0.71])
  forgedBand(m, low, [0.05, 0.93, 0.45], u => 0.035 + 0.08 * (1 - u) + 0.112 * Math.sin(Math.PI * u),
    u => 0.69 - 1.32 * u, ['#6c6856', '#837357', '#9c805b', '#bca070', '#ddbf83', '#b79866', '#a68b66', '#66877a'], 52, [0.27, 0.70])
  for (const [px, py, pz] of [high[0], low[0]]) {
    m.disk(px, py + 0.031, pz, 0.184, 0.12, '#78795e', 'brass', 10)
    for (const dx of [-0.132, 0.132]) m.disk(px + dx, py + 0.096, pz, 0.029, 0.025, gold, 'brass', 6)
  }
  lanternCore(m, low[4])
  const tallStar = [1.46, 3.72, 0.45], smallStar = [-1.40, 2.52, -0.69]
  m.rod(high.at(-1), tallStar, 0.035, gold, 'brass', 8)
  m.rod(low.at(-1), smallStar, 0.025, gold, 'brass', 7)
  brassStar(m, tallStar, 0.205, 0.21)
  brassStar(m, smallStar, 0.126, -0.31)
}

function jetPoint(jet, u, out) {
  const [px, py, pz] = jet.mouth, [lx, lz] = jet.landing
  return out.set(mix(px, lx, u), mix(py, waterY, u) + 4 * jet.lift * u * (1 - u), mix(pz, lz, u))
}
function jetTangent(jet, u, out) {
  const [px, py, pz] = jet.mouth, [lx, lz] = jet.landing
  return out.set(lx - px, waterY - py + 4 * jet.lift * (1 - 2 * u), lz - pz).normalize()
}
// The pipe carries clear water up to the crest. Corrugations travel toward the basin;
// air and spray gather on the descending side. The paving remains visible through the stream.
function jetMaterial(base) {
  const material = base.clone()
  material.name = 'Running fountain water'
  material.side = T.FrontSide
  material.roughness = 0.14
  material.onBeforeCompile = (shader, renderer) => {
    base.onBeforeCompile(shader, renderer)
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 flowUV;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        flowUV = uv;
        float run = sin(3.14159 * uv.x);
        float corrugation = sin(39. * uv.x - 8. * townTime + 6.28318 * uv.y);
        transformed += normal * run * (.0014 + .0034 * uv.x) * corrugation;`)
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec2 flowUV; uniform float townTime;')
      .replace('#include <opaque_fragment>', `
        float bearing = 6.28318 * flowUV.y;
        float packet = 36. * flowUV.x - 8. * townTime;
        float fold = sin(packet + 1.8 * sin(bearing) + .65 * sin(1.53 * packet - bearing));
        float seam = sin(3. * bearing + 4.5 * flowUV.x + .47 * sin(packet));
        float resolving = 1. - smoothstep(.75, 2.8, fwidth(packet));
        float sparkle = pow(max(0., fold), 4.) * (.35 + .65 * max(0., seam)) * resolving;
        float bubbles = smoothstep(.52, .95, flowUV.x) * sparkle;
        float rim = pow(1. - clamp(abs(normal.z), 0., 1.), 2.2);
        vec3 reflected = reflect(vec3(0.,0.,-1.), normal);
        float sky = smoothstep(-.38,.75, inverseTransformDirection(reflected, viewMatrix).y);
        vec3 skyMirror = mix(horizonRadiance*.27, skyRadiance*.86, sky);
        outgoingLight = mix(outgoingLight, skyMirror, .18 + .37*rim)
          + (skyRadiance*.30 + outgoingLight*.43) * (sparkle*.40 + bubbles*.85);
        diffuseColor.a = clamp(.16 + .48*rim + .09*seam*seam + .23*sparkle + .20*bubbles, .15, .89);
        #include <opaque_fragment>`)
  }
  material.customProgramCacheKey = () => base.customProgramCacheKey() + '/fountain-flow'
  return material
}

function spout(m, jet) {
  const tangent = jetTangent(jet, 0, new T.Vector3()), mouth = new T.Vector3(...jet.mouth)
  const r = jet.radius
  alongAxis(m, mouth, tangent, a => {
    a.lathe(0, 0, 0, [[-0.235, 0.111], [-0.199, 0.119], [-0.182, 0.119], [-0.160, 0.088],
      [-0.077, 0.079], [-0.038, r + 0.019]], '#81765e', 'brass', 12)
    a.lathe(0, 0, 0, [[-0.122, 0.087], [-0.113, 0.101], [-0.080, 0.101], [-0.072, 0.084]], bronze, 'brass', 6)
    a.lathe(0, 0, 0, [[-0.041, r + 0.019], [-0.028, r + 0.029], [-0.006, r + 0.030],
      [0.002, r + 0.021], [0.002, r - 0.002], [-0.015, r - 0.005]], gold, 'brass', 14)
  })
  const across = new T.Vector3(-tangent.z, 0, tangent.x).normalize(), centre = new T.Vector3()
  const heading = Math.atan2(jet.landing[0] - mouth.x, jet.landing[1] - mouth.z)
  const rings = 32, segments = 12
  let previous
  for (let i = 0; i <= rings; i++) {
    const u = i / rings, ring = []
    jetPoint(jet, u, centre)
    jetTangent(jet, u, tangent)
    const other = new T.Vector3().crossVectors(tangent, across)
    // The jet widens as it slows at its apex and narrows again during the fall.
    const radius = r * (.73 + .23 * Math.sin(Math.PI * u) - .13 * u)
    for (let k = 0; k <= segments; k++) {
      const v = k / segments, angle = TAU * v
      const n = across.clone().multiplyScalar(Math.cos(angle)).addScaledVector(other, Math.sin(angle))
      const thickness = radius * (1 + .08 * u * Math.cos(3 * angle + 4.3 * u + heading))
      ring.push({ point: centre.clone().addScaledVector(n, thickness).toArray(), normal: n.toArray(), uv: [u, v + heading / TAU] })
    }
    if (previous) for (let k = 0; k < segments; k++) {
      const face = [previous[k], previous[k + 1], ring[k + 1], ring[k]]
      m.quad(...face.map(v => v.point), '#bdcdc7', 'fountainJet', face.map(v => v.uv), null, face.map(v => v.normal))
    }
    previous = ring
  }
  const [lx, lz] = jet.landing
  const lip = (a, radius, h) => [lx + radius * Math.sin(a), waterY + h, lz + radius * Math.cos(a)]
  for (let j = 0; j < 14; j++) {
    const part = k => {
      const a = heading - 1.91 + 3.69 * k / 14, edge = Math.sin(Math.PI * k / 14)
      const crest = (0.112 + 0.013 * Math.sin(3 * a)) * (r / 0.059)
      return [lip(a, crest * 0.62, 0.001), lip(a, crest, 0.003 + edge * (0.039 + 0.011 * Math.cos(4 * a))), lip(a, crest * 1.43, 0.001)]
    }
    const p = part(j), q = part(j + 1)
    m.quad(p[1], q[1], q[0], p[0], '#d1d7ca', 'greenGlass')
    m.quad(p[2], q[2], q[1], p[1], '#a6b5a7', 'greenGlass')
  }
}

// A cambered piece of water, tapering to nothing at both tips. Each instance travels
// out from one impact, shortening as it settles into the uninterrupted clear surface.
function rippleGeometry() {
  const geometry = new T.PlaneGeometry(1, 1, 12, 2), pos = geometry.attributes.position, colours = []
  const edge = new T.Color('#93a096'), crest = new T.Color('#c1cabe')
  for (let i = 0; i < pos.count; i++) {
    const u = pos.getX(i) + 0.5, v = pos.getY(i) + 0.5, angle = mix(-1.09, 1.09, u)
    const envelope = Math.sin(Math.PI * u), crown = v === 0.5
    const radius = 1 + (0.5 - v) * 0.23 * envelope
    pos.setXYZ(i, radius * Math.sin(angle), crown ? 0.090 * envelope : 0, radius * Math.cos(angle) - 1)
    const c = crown ? crest : edge
    colours.push(c.r, c.g, c.b)
  }
  geometry.setAttribute('color', new T.Float32BufferAttribute(colours, 3))
  geometry.computeVertexNormals()
  return geometry
}

export function buildOrbitalFountain(m, ledger) {
  const { x, z, floor } = fountainSite
  if (m.materials?.glass && !m.materials.litFountainOpal)
    m.materials = Object.assign(Object.create(m.materials), {
      litFountainOpal: opalMaterial(m.materials), fountainJet: jetMaterial(m.materials.greenGlass),
    })
  m.at(x, floor, z, 0, a => {
    basin(a)
    sculpture(a)
    jets.forEach(jet => spout(a, jet))
  })
  ledger.lamps.push([fountainLightAnchors.core[0], floor, fountainLightAnchors.core[2], fountainLightAnchors.core[1] - floor + 0.25])
}

export function createFountainMotion(scene, materials) {
  const geometry = new T.SphereGeometry(1, 7, 4), colours = [], dropColour = new T.Color('#cad3c7')
  for (let i = 0; i < geometry.attributes.position.count; i++) colours.push(dropColour.r, dropColour.g, dropColour.b)
  geometry.setAttribute('color', new T.Float32BufferAttribute(colours, 3))
  const drops = new T.InstancedMesh(geometry, materials.glass, jets.length * 5)
  const ripples = new T.InstancedMesh(rippleGeometry(), materials.greenGlass, jets.length * 2)
  drops.name = 'Civic fountain · running water'
  ripples.name = 'Civic fountain · impact ripples'
  ripples.renderOrder = 1
  for (const mesh of [drops, ripples]) {
    mesh.position.set(fountainSite.x, fountainSite.floor, fountainSite.z)
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
    mesh.boundingSphere = new T.Sphere(new T.Vector3(0, 0.74, 0), 2.12)
    mesh.receiveShadow = true
    scene.add(mesh)
  }
  const pose = new T.Object3D(), direction = new T.Vector3()
  function update(t, env = {}) {
    for (let i = 0; i < jets.length; i++) {
      const jet = jets[i], flight = Math.sqrt(8 * jet.lift / 9.81)
      const [lx, lz] = jet.landing, heading = Math.atan2(lx - jet.mouth[0], lz - jet.mouth[2])
      for (let j = 0; j < 5; j++) {
        const spray = j >= 2
        const u = T.MathUtils.euclideanModulo(t / (spray ? 0.39 + 0.031 * j : flight) + i * 0.31 + j * 0.47, 1)
        const size = 0.13 + 0.87 * Math.sin(Math.PI * u) ** 0.65
        if (spray) {
          const a = heading + (j - 3) * 1.22, spread = (0.135 + 0.015 * j) * u
          pose.position.set(lx + Math.sin(a) * spread + (env.windX ?? 0) * 0.037 * u * u,
            waterY + 0.008 + 0.51 * u * (1 - u), lz + Math.cos(a) * spread + (env.windZ ?? 0) * 0.037 * u * u)
          pose.quaternion.identity()
          pose.scale.set(0.021 * size, 0.036 * size, 0.021 * size)
        } else {
          jetPoint(jet, u, pose.position)
          pose.position.z += 0.47 * jet.radius * Math.sin(Math.PI * u)
          pose.quaternion.setFromUnitVectors(upAxis, jetTangent(jet, u, direction))
          pose.scale.set(0.014 * size, 0.044 * size, 0.014 * size)
        }
        pose.updateMatrix()
        drops.setMatrixAt(i * 5 + j, pose.matrix)
      }
      for (let j = 0; j < 2; j++) {
        const u = T.MathUtils.euclideanModulo(t / (0.78 + i * 0.045) + i * 0.33 + j * 0.5, 1)
        const a = heading + (j ? 2.38 : -0.34), radius = mix(0.094, 0.31, u)
        const length = radius * Math.sin(Math.PI * u) ** 0.66
        pose.position.set(lx + radius * Math.sin(a), waterY + 0.002, lz + radius * Math.cos(a))
        pose.rotation.set(0, a, 0)
        pose.scale.setScalar(Math.max(0.0001, length))
        pose.updateMatrix()
        ripples.setMatrixAt(i * 2 + j, pose.matrix)
      }
    }
    drops.instanceMatrix.needsUpdate = ripples.instanceMatrix.needsUpdate = true
  }
  update(0)
  return update
}
