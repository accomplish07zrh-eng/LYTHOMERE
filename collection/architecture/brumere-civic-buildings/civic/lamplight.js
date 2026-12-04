import { AdditiveBlending, DataTexture, LinearFilter, MeshBasicMaterial } from 'three'
import { air } from '../../../atmosphere/brumere-surface-finishes/surfaces.js'

// A little reflected colour on an actual counter, flagstone or window reveal. The
// feathered mask has zero alpha at the edge and follows the town's existing clock.
let wash
function washKey(m) {
  if (!wash) {
    const size = 48, data = new Uint8Array(size * size * 4)
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const u = (x + 0.5) * 2 / size - 1, v = (y + 0.5) * 2 / size - 1
      const edge = Math.max(0, 1 - u * u - v * v), at = (y * size + x) * 4
      data[at + 1] = Math.round(255 * edge * edge * edge)
      data[at + 3] = 255
    }
    const mask = new DataTexture(data, size, size)
    mask.minFilter = mask.magFilter = LinearFilter
    mask.needsUpdate = true
    wash = new MeshBasicMaterial({ vertexColors: true, alphaMap: mask, blending: AdditiveBlending,
      transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 })
    wash.name = 'Reflected civic lamplight'
    wash.onBeforeRender = () => { wash.opacity = 0.34 * Math.max(0, air.lamplight.value - 0.12) }
  }
  if (!m.materials.litCivicWash) Object.defineProperty(m.materials, 'litCivicWash', { value: wash })
  return 'litCivicWash'
}
const uv = [[0, 0], [1, 0], [1, 1], [0, 1]]
export function counterGlow(m, x, y, z, width, depth, colour = '#bc955d') {
  const a = x - width / 2, b = x + width / 2, f = z + depth / 2, r = z - depth / 2
  m.quad([a, y + 0.003, f], [b, y + 0.003, f], [b, y + 0.003, r], [a, y + 0.003, r], colour, washKey(m), uv)
}
export function wallGlow(m, x, y, z, width, height, colour = '#cfa46c') {
  const a = x - width / 2, b = x + width / 2, low = y - height / 2, top = y + height / 2
  m.quad([a, low, z + 0.003], [b, low, z + 0.003], [b, top, z + 0.003], [a, top, z + 0.003], colour, washKey(m), uv)
}

// The roof slopes between two purlins. This face sits just under its timber lining.
export function soffitGlow(m, x, width, front, frontY, back, backY, colour) {
  const a = x - width / 2, b = x + width / 2
  m.quad([a, backY - 0.006, back], [b, backY - 0.006, back], [b, frontY - 0.006, front], [a, frontY - 0.006, front], colour, washKey(m), uv)
}

// The bright mantle, milk-glass globe, cage, and opaque shade read separately at night.
export function lantern(m, fixture, ceiling, metal = '#5a695c', size = 1) {
  const [x, y, z] = fixture.position, h = 0.19 * size, r = 0.14 * size
  m.rod([x, ceiling, z], [x, y + h + 0.08, z], 0.018, '#645d50', 'iron', 6)
  m.lathe(x, y, z, [[-h, r * 0.52], [-h * 0.60, r * 0.94], [h * 0.60, r], [h, r * 0.80]], '#edcf96', 'lit3', 8)
  m.lathe(x, y, z, [[-h * 1.13, r * 0.48], [-h * 0.89, r * 0.78], [-h * 0.77, r * 0.81]], metal, 'brass', 8)
  m.lathe(x, y, z, [[h * 0.86, r * 1.22], [h, r * 1.24], [h * 1.36, r * 0.45], [h * 1.46, r * 0.28]], metal, 'iron', 8)
  for (let i = 0; i < 4; i++) {
    const a = Math.PI * (i / 2 + 0.25)
    m.rod([x + r * 0.63 * Math.sin(a), y - h, z + r * 0.63 * Math.cos(a)],
      [x + r * Math.sin(a), y + h, z + r * Math.cos(a)], 0.013 * size, metal, 'brass', 5)
  }
  m.lathe(x, y, z, [[-h * 0.63, r * 0.38], [-h * 0.48, r * 0.59], [-h * 0.32, r * 0.46]], '#fff2d4', 'lamp', 8)
  m.disk(x, y - h * 0.96, z, r * 0.42, 0.023, '#fff0c7', 'lamp', 8)
}

export function shadeLamp(m, fixture, base, enamel = '#4e7265') {
  const [x, y, z] = fixture.position
  m.disk(x + 0.12, base + 0.027, z, 0.116, 0.054, enamel, 'iron', 10)
  m.rod([x + 0.12, base + 0.05, z], [x + 0.12, y + 0.19, z], 0.024, '#ac9468', 'brass', 7)
  m.beam([x + 0.12, y + 0.17, z], [x, y + 0.14, z], 0.035, 0.036, '#ac9468', 'brass')
  m.lathe(x, y, z, [[0, 0.162], [0.033, 0.17], [0.11, 0.105], [0.15, 0.046]], enamel, 'ceramic', 12)
  m.lathe(x, y, z, [[-0.069, 0.021], [-0.049, 0.072], [0.013, 0.091]], '#f4dfa5', 'lamp', 10)
}
