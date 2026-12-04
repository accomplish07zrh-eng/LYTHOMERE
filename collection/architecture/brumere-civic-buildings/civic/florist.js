import { pot } from '../../../objects/brumere-everyday-objects/objects.js'
import { counterGlow, lantern } from './lamplight.js'
import { signFace } from '../../../atmosphere/brumere-surface-finishes/surfaces.js'
import { door, foundation, gableRoof, glazing, pendant, rectangle, steps, wall, windowWall, worktable } from './parts.js'

const frame = '#668776', zinc = '#8a9788', lime = '#dbc9ad', bloom = ['#c2797b', '#e7bf76', '#c998b6']

function cutFlowers(m, x, y, z, tone, reach) {
  m.lathe(x, y, z, [[0, 0.092], [0.035, 0.10], [0.30, 0.135], [0.32, 0.144], [0.33, 0.12], [0.28, 0.12]], '#83938a', 'zinc', 9)
  for (let i = 0; i < 7; i++) {
    const t = i * 2.40, r = reach * (i === 0 ? 0.12 : 0.60 + 0.18 * (i % 3))
    const px = x + r * Math.cos(t), pz = z + r * Math.sin(t), head = y + 0.68 + 0.07 * (i % 3)
    m.rod([x, y + 0.22, z], [px, head, pz], 0.011, '#668259', 'grass', 5)
    m.tri([px - 0.015, head - 0.16, pz], [px + 0.13 * Math.cos(t), head - 0.055, pz + 0.13 * Math.sin(t)], [px + 0.024, head - 0.085, pz], '#799067', 'leaf')
    for (let k = 0; k < 5; k++) {
      const a = k * Math.PI * 2 / 5 + t
      const petal = (q, len, lift) => [px + len * Math.cos(q), head + lift, pz + len * Math.sin(q)]
      m.quad([px, head, pz], petal(a - 0.55, 0.068, 0.043), petal(a, 0.088, 0.064), petal(a + 0.55, 0.068, 0.043), tone, 'petal')
    }
  }
}

function glasshouse(m, left, right, back, front, floor, benchLamp) {
  const width = right - left, depth = front - back, outer = 1.82, high = 2.83, knee = 0.64
  const glass = '#bacfbd', sill = '#b39478'
  for (const [z, angle] of [[front, 0], [back, Math.PI]]) {
    m.at((left + right) / 2, 0, z, angle, a => {
      wall(a, -width / 2, width / 2, floor, knee, 0, sill, 'brick')
      glazing(a, -width / 2 + 0.027, width / 2 - 0.027, knee, outer, -0.023, 4, frame)
    })
    const triangle = [[left, outer, z], [right, outer, z], [left, high, z]]
    m.tri(...(angle ? triangle.reverse() : triangle), glass, 'greenGlass')
    for (let i = 0; i < 4; i++) {
      const t = i / 4, x = left + t * width
      m.beam([x, outer, z], [x, high - (high - outer) * t, z], 0.047, 0.064, frame, 'zinc')
    }
  }
  m.at(right, 0, (front + back) / 2, Math.PI / 2, a => {
    wall(a, -depth / 2, depth / 2, floor, knee, 0, sill, 'brick')
    glazing(a, -depth / 2, depth / 2, knee, outer, -0.033, 5, frame)
  })
  m.quad([left, high, front], [right, outer, front], [right, outer, back], [left, high, back], glass, 'greenGlass')
  const ribs = 5
  for (let i = 0; i <= ribs; i++) {
    const z = back + depth * i / ribs
    m.beam([left, high, z], [right, outer, z], 0.061, 0.068, frame, 'zinc')
  }
  for (const t of [0, 0.53, 1])
    m.box(left + width * t, high + (outer - high) * t, (front + back) / 2, 0.075, 0.059, depth + 0.085, zinc, 'zinc')
  const rackZ = back + depth * 0.33, rack = width * 0.79
  worktable(m, left + width / 2, floor, rackZ, rack, 0.58, 0.66, frame)
  for (let i = 0; i < 3; i++) pot(m, left + width * (0.23 + i * 0.25), floor + 0.66, rackZ, 0.49 + i * 0.07, 6 + i, i === 1)
  const trayX = left + width * 0.61, top = floor + 0.66, trayZ = rackZ + 0.19
  m.box(trayX, top + 0.029, trayZ, width * 0.39, 0.058, 0.16, '#987a5b', 'wood')
  m.box(trayX, top + 0.06, trayZ, width * 0.37, 0.013, 0.13, '#675b45', 'ground')
  for (let i = 0; i < 3; i++) {
    const x = trayX + (i - 1) * width * 0.115
    m.beam([x, top + 0.063, trayZ], [x, top + 0.23, trayZ - 0.045], 0.014, 0.015, '#9e865f', 'wood')
    m.box(x, top + 0.21, trayZ - 0.04, 0.11, 0.07, 0.012, '#e0d1a8', 'paper')
  }
  const [bulbX] = benchLamp.position, bearing = high + (outer - high) * (bulbX - left) / width
  m.box(bulbX, bearing - 0.03, (back + front) / 2, 0.047, 0.053, depth, frame, 'zinc')
  lantern(m, benchLamp, bearing - 0.045, zinc, 0.70)
  counterGlow(m, bulbX, top, rackZ, rack * 0.72, 0.54, '#a39563')
  const hookX = left + width * 0.50, hookZ = back + depth * 4 / ribs, basket = 1.24
  pot(m, hookX, basket, hookZ, 0.66, 11, true)
  for (let i = 0; i < 3; i++) {
    const t = i * Math.PI * 2 / 3
    m.rod([hookX + 0.15 * Math.cos(t), basket + 0.23, hookZ + 0.15 * Math.sin(t)],
      [hookX, (high + outer) / 2, hookZ], 0.009, frame, 'iron', 5)
  }
  cutFlowers(m, left + width * 0.68, floor, front - 0.38, bloom[1], 0.21)
}

export function florist(m, { w = 5.8, d = 4.4, id = 0 }, ledger, { lights }) {
  const left = -w / 2 + 0.09, right = -left, joint = left + (right - left) * 0.50
  const back = -d / 2 + 0.13, front = d * 0.29, glassFront = d * 0.45, glassBack = back + d * 0.09
  const shop = joint - left, floor = 0.12, eave = 3.04
  foundation(m, rectangle(left, joint, back, front), floor)
  foundation(m, rectangle(joint, right, glassBack, glassFront), floor)
  foundation(m, rectangle(left, joint, front, glassFront), floor - 0.035)
  const entry = left + shop * 0.72, width = Math.min(0.99, shop * 0.42)
  const endWindow = entry - width / 2
  m.at((left + endWindow) / 2, 0, front, 0, a => windowWall(a, endWindow - left, floor, eave, 0, {
    sill: 0.62, head: 2.08, fill: 0.84, colour: lime, frame, lights: 1,
  }))
  wall(m, entry + width / 2, joint, floor, eave, front, lime)
  wall(m, entry - width / 2, entry + width / 2, 2.11, eave, front, lime)
  door(m, entry, floor, front - 0.10, width, 2.11 - floor, frame, { open: 0.82 })
  signFace(m, left + shop * 0.50, 2.63, front + 0.075, shop * 0.73, 0.36, 9)
  m.at((joint + left) / 2, 0, back, Math.PI, a => windowWall(a, shop, floor, eave, 0, {
    sill: 0.84, head: 2.43, colour: lime, frame, transomGlass: 'pane1',
  }))
  m.at(left, 0, (front + back) / 2, -Math.PI / 2, a => windowWall(a, front - back, floor, eave, 0, {
    sill: 0.88, head: 2.46, colour: lime, frame, lights: 3, transomGlass: 'pane2',
  }))
  // The internal passage opens from the shop straight onto the potting bench.
  m.at(joint, 0, (front + back) / 2, Math.PI / 2, a => {
    const half = (front - back) / 2
    wall(a, -half, -0.43, floor, eave, 0, lime)
    wall(a, 0.43, half, floor, eave, 0, lime)
    wall(a, -0.43, 0.43, 2.08, eave, 0, lime)
  })
  // The projecting glasshouse has a short exposed return beyond the shop front.
  m.at(joint, 0, (front + glassFront) / 2, -Math.PI / 2, a => {
    const half = (glassFront - front) / 2
    wall(a, -half, half, floor, 0.64, 0, '#b39478', 'brick')
    glazing(a, -half, half, 0.64, 2.83, -0.025, 1, frame)
  })
  gableRoof(m, left - 0.13, joint + 0.12, back - 0.12, front + 0.14, eave, 4.11, '#99715b', 'clayTile', lime)
  const [shopLamp, benchLamp] = lights
  glasshouse(m, joint, right, glassBack, glassFront, floor, benchLamp)
  m.box((left + joint) / 2, eave, shopLamp.position[2], shop, 0.10, 0.095, frame, 'outsidewood')
  pendant(m, shopLamp, eave - 0.05, frame, 'lit1')
  counterGlow(m, (left + endWindow) / 2, floor + 0.53, front - 0.42, (endWindow - left) * 0.72, 0.44)
  worktable(m, (left + endWindow) / 2, floor, front - 0.42, (endWindow - left) * 0.78, 0.48, 0.53)
  cutFlowers(m, (left + endWindow) / 2, floor + 0.53, front - 0.42, bloom[(id + 2) % 3], 0.21)
  steps(m, entry, glassFront, width + 0.15, floor - 0.035, 5)
  const stand = endWindow - left - 0.07, standX = (left + endWindow) / 2, standZ = (front + glassFront) / 2
  worktable(m, standX, floor - 0.035, standZ, stand, 0.42, 0.41, frame)
  for (let i = 0; i < 2; i++) cutFlowers(m, standX + (i - 0.5) * stand * 0.51, floor + 0.375, standZ, bloom[(id + i) % 3], 0.18)
  const wrapX = standX - stand * 0.24, wrapY = floor + 0.375
  m.lathe(wrapX, wrapY + 0.16, standZ, [[0, 0.11], [0.22, 0.163], [0.30, 0.21], [0.31, 0.195]], '#c8a678', 'paper', 7)
  m.tri([wrapX - 0.125, wrapY + 0.35, standZ + 0.14], [wrapX + 0.13, wrapY + 0.37, standZ + 0.12],
    [wrapX + 0.075, wrapY + 0.57, standZ + 0.16], '#dfbd87', 'paper')
  pot(m, right - 0.39, floor, glassFront - 0.36, 0.63, id + 4, true)
}
