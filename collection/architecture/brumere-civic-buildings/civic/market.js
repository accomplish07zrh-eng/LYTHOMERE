import { marketGoods } from './market-goods.js'
import { barrel, crate } from '../../../objects/brumere-everyday-objects/objects.js'
import { foundation, glazing, roofPanel, steps, worktable } from './parts.js'

const timber = '#70533f', green = '#49675c', flashing = '#69857b'

function arcade(m, left, right, z) {
  const centre = (left + right) / 2, radius = (right - left) / 2
  const arc = band => Array.from({ length: 11 }, (_, i) => {
    const t = Math.PI * i / 10
    return [centre - radius * Math.cos(t), 2.32 + 0.80 * Math.sin(t) + band]
  })
  m.extrusion([...arc(0), ...arc(0.15).reverse()], z - 0.075, z + 0.075, timber, 'outsidewood')
  for (const side of [-1, 1]) {
    const x = centre + side * radius * 0.70
    m.box(x, 3.05, z, 0.088, 0.47, 0.13, green, 'outsidewood')
  }
}

function stall(m, x, z, width, seed, pottery) {
  const top = 0.98
  worktable(m, x, 0.12, z, width, 0.85, top - 0.12)
  crate(m, x - width * 0.23, 0.12, z, 0.73)
  // The short drape leaves the crates and trestle legs exposed.
  const cloth = pottery ? '#759695' : '#b66c51'
  m.quad([x - width / 2, 0.62, z + 0.44], [x - 0.04, 0.70, z + 0.46],
    [x - 0.04, top, z + 0.43], [x - width / 2, top, z + 0.43], cloth, 'linen')
  for (let i = 0; i < 3; i++) {
    const pitch = width / 3, bx = x + (i - 1) * pitch
    if (pottery) {
      const r = Math.min(0.18, pitch * 0.31), y = top + 0.014
      for (let k = 0; k < 2 + i; k++)
        m.lathe(bx, y + k * 0.075, z, [[0, r * 0.51], [0.13, r], [0.15, r], [0.14, r * 0.85], [0.04, r * 0.51]],
          ['#bc8764', '#8baca4', '#d7bd88'][i], 'ceramic', 10)
    } else {
      m.box(bx, top + 0.055, z, pitch - 0.052, 0.11, 0.51, '#997043', 'wood')
      m.box(bx, top + 0.11, z + 0.25, pitch - 0.035, 0.12, 0.041, '#c09867', 'wood')
      for (let row = 0; row < 2; row++) for (let j = 0; j < 3; j++) {
        const px = bx + (j - 1) * pitch * 0.26 + row * 0.017
        m.lathe(px, top + 0.10, z + (row - 0.5) * 0.20,
          [[0, 0.048], [0.063, 0.091], [0.13, 0.069], [0.15, 0.018]],
          ['#ad5943', '#a6a666', '#dca75e'][(i + seed) % 3], 'paint', 7)
      }
    }
  }
}

function hangingScale(m, x, eaveZ) {
  const z = eaveZ - 0.46, iron = '#57594c', copper = '#ae8a62'
  m.box(x, 3.20, (z + eaveZ) / 2, 0.09, 0.11, 0.57, green, 'wood')
  m.rod([x, 3.16, z], [x, 2.40, z], 0.014, iron, 'iron', 5)
  m.at(x, 2.24, z, 0, a => a.disk(0, 0, 0, 0.155, 0.044, '#e4d5ac', 'ceramic', 14), Math.PI / 2)
  m.ring(x, 2.24, z, 0.18, 0.15, 0.061, iron, 'iron', 14)
  m.beam([x, 2.24, z + 0.032], [x + 0.083, 2.33, z + 0.032], 0.021, 0.022, iron, 'iron')
  for (let i = 0; i < 3; i++) {
    const a = i * Math.PI * 2 / 3
    m.rod([x, 2.08, z], [x + 0.20 * Math.sin(a), 1.62, z + 0.20 * Math.cos(a)], 0.009, iron, 'iron', 5)
  }
  m.lathe(x, 1.54, z, [[0, 0.038], [0.039, 0.15], [0.08, 0.21], [0.094, 0.21], [0.071, 0.17], [0.022, 0.031]], copper, 'brass', 12)
}

export function marketHall(m, { w = 9.2, d = 5, id = 0 }, ledger, { lights }) {
  const end = w / 2 - 0.33, post = d / 2 - 0.40, eave = d / 2 + 0.07
  const curb = d / 2 - 0.15, pitch = 2 * end / 3, monitor = d * 0.115
  const frames = [-end, -end + pitch, end - pitch, end]
  const stairs = Math.min(pitch * 0.75, pitch - 0.48), throat = stairs / 2 + 0.06, landing = curb - 0.59
  foundation(m, [[-w / 2, curb], [-throat, curb], [-throat, landing], [throat, landing],
    [throat, curb], [w / 2, curb], [w / 2, -curb], [-w / 2, -curb]])
  steps(m, 0, landing, stairs, 0.12, 6)
  for (const x of frames) {
    for (const s of [-1, 1]) {
      const z = s * post
      m.box(x, 0.38, z, 0.37, 0.52, 0.37, '#a99b80', 'stone')
      m.box(x, 0.65, z, 0.41, 0.10, 0.41, '#c9b899', 'stone')
      m.box(x, 1.95, z, 0.21, 2.56, 0.21, green, 'outsidewood')
      m.box(x, 2.33, z, 0.27, 0.12, 0.27, '#9c8666', 'iron')
      m.beam([x, 3.19, z], [x, 4.10, s * monitor], 0.15, 0.15, timber, 'wood')
      m.beam([x, 3.18, s * post * 0.43], [x, 4.09, s * monitor], 0.10, 0.10, timber, 'wood')
      m.beam([x, 2.58, z], [x, 3.18, s * (post - 0.55)], 0.12, 0.12, green, 'wood')
    }
    m.box(x, 3.22, 0, 0.17, 0.16, 2 * post + 0.18, timber, 'wood')
    m.beam([x, 4.10, -monitor], [x, 4.10, monitor], 0.12, 0.12, timber, 'wood')
    m.rod([x, 3.24, 0], [x, 4.10, 0], 0.028, '#504e41', 'iron')
  }
  const left = -w / 2 - 0.07, right = -left
  for (const s of [-1, 1]) {
    for (let i = 0; i < 3; i++) arcade(m, frames[i], frames[i + 1], s * post)
    m.box(0, 3.25, s * post, w + 0.06, 0.18, 0.22, green, 'outsidewood')
    const [near, far] = s > 0 ? [[eave, 3.25], [monitor, 4.25]] : [[-monitor, 4.25], [-eave, 3.25]]
    roofPanel(m, [left, near[1], near[0]], [right, near[1], near[0]], [right, far[1], far[0]], [left, far[1], far[0]], '#817469', 'roof')
    m.at(0, 0, s * monitor, s < 0 ? Math.PI : 0, a =>
      glazing(a, left + 0.07, right - 0.07, 4.24, 4.78, 0, 12, green))
    const edge = s * (monitor + 0.13)
    const [z0, y0, z1, y1] = s > 0 ? [edge, 4.78, 0, 5.12] : [0, 5.12, edge, 4.78]
    roofPanel(m, [left, y0, z0], [right, y0, z0], [right, y1, z1], [left, y1, z1], flashing, 'zinc', 0.065)
    m.at(s * (right - 0.07), 0, 0, s * Math.PI / 2, a => {
      glazing(a, -monitor, monitor, 4.24, 4.78, 0, 2, green)
      a.tri([-monitor, 4.78, 0], [monitor, 4.78, 0], [0, 5.10, 0], '#afc5b8', 'greenGlass')
    })
  }
  m.box(0, 5.12, 0, right - left, 0.07, 0.11, flashing, 'zinc')
  stall(m, -pitch, d * 0.13, pitch * 0.76, id, false)
  stall(m, pitch, d * 0.03, pitch * 0.73, id, true)
  hangingScale(m, -pitch * 0.77, post)
  barrel(m, -pitch - 0.17, 0.12, -post * 0.65, 1.03)
  crate(m, pitch + 0.21, 0.12, -post * 0.63)
  marketGoods(m, { d, pitch, post, curb }, lights)
}
