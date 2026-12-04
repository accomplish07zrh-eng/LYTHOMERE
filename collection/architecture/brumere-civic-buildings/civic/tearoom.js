import { cafeTable, chair, cup } from '../../../objects/brumere-everyday-objects/objects.js'
import { counterGlow, lantern } from './lamplight.js'
import { signFace } from '../../../atmosphere/brumere-surface-finishes/surfaces.js'
import { door, foundation, lotPoint, pendant, rectangle, roofPanel, steps, wall, windowWall, worktable } from './parts.js'

const cypress = '#688174', dark = '#596554', boarding = '#9b8062', lime = '#d4c6a6'

function range(m, left, right, back, front, eave, peak, colour, kind, ends) {
  const ridge = back + (front - back) * 0.46
  for (const [z0, h0, z1, h1] of [[front, eave, ridge, peak], [ridge, peak, back, eave]])
    roofPanel(m, [left, h0, z0], [right, h0, z0], [right, h1, z1], [left, h1, z1], colour, kind)
  for (const [x, side] of ends) {
    const points = [[x, eave, front], [x, eave, back], [x, peak, ridge]]
    m.tri(...(side > 0 ? points : points.reverse()), lime, 'plaster')
  }
  m.box((left + right) / 2, peak, ridge, right - left + 0.06, 0.083, 0.13, colour, 'zinc')
}

function teaService(m, x, floor, z, size) {
  const y = floor + 0.697
  cafeTable(m, x, floor, z, size)
  cup(m, x + size * 0.45, y, z + 0.028, 0.78)
  cup(m, x - size * 0.40, y, z - 0.076, 0.73)
  m.lathe(x, y, z + 0.073, [[0, 0.066], [0.067, 0.105], [0.14, 0.089], [0.16, 0.066],
    [0.175, 0.071], [0.19, 0.023]], '#789486', 'ceramic', 10)
  m.beam([x + 0.065, y + 0.07, z + 0.073], [x + 0.15, y + 0.16, z + 0.073], 0.044, 0.046, '#789486', 'ceramic')
  chair(m, x + size + 0.17, floor, z + 0.035, -Math.PI / 2 - 0.12)
}

export function teaRoom(m, l, ledger, { lights }) {
  const { w = 6.5, d = 4.5 } = l, left = -w / 2 + 0.08, right = -left
  const back = -d / 2 + 0.10, joint = left + w * 0.35, length = right - joint
  const highFront = d * 0.13, lowFront = d * 0.19, edge = d / 2 - 0.06
  const highFloor = 0.61, lowFloor = 0.27, eave = 2.46, tall = 2.98
  foundation(m, rectangle(left, joint, back, highFront), highFloor)
  foundation(m, rectangle(joint, right, back, lowFront), lowFloor)
  const entry = (left + joint) / 2, width = Math.min(1.04, (joint - left) * 0.55)
  wall(m, left, entry - width / 2, highFloor, tall, highFront, lime)
  wall(m, entry + width / 2, joint, highFloor, tall, highFront, lime)
  wall(m, entry - width / 2, entry + width / 2, highFloor + 1.91, tall, highFront, lime)
  door(m, entry, highFloor, highFront - 0.085, width, 1.91, dark, { open: 0.69 })
  signFace(m, entry, 2.74, highFront + 0.03, Math.min(1.36, joint - left - 0.13), 0.26, 11)
  const windows = { sill: 0.77, head: 2.24, frame: cypress, colour: lime, fill: 0.88, lights: 3, transomGlass: 'pane0' }
  const galleryDoor = Math.min(0.91, length * 0.31), jamb = joint + 0.10, windowStart = jamb + galleryDoor
  wall(m, joint, jamb, lowFloor, eave, lowFront, cypress, 'wood')
  wall(m, jamb, windowStart, 2.17, eave, lowFront, cypress, 'wood')
  door(m, jamb + galleryDoor / 2, lowFloor, lowFront - 0.035, galleryDoor, 2.17 - lowFloor, cypress, { open: 1.12 })
  m.at((windowStart + right) / 2, 0, lowFront, 0, a => windowWall(a, right - windowStart, lowFloor, eave, 0, windows))
  for (const [x0, x1, floor, ceiling] of [[left, joint, highFloor, tall], [joint, right, lowFloor, eave]])
    m.at((x0 + x1) / 2, 0, back, Math.PI, a => windowWall(a, x1 - x0, floor, ceiling, 0, {
      sill: floor + 0.66, head: ceiling - 0.21, lights: x0 === left ? 2 : 4, colour: lime, frame: cypress, transomGlass: 'pane0',
    }))
  for (const [x, front, floor, ceiling, angle] of [[left, highFront, highFloor, tall, -Math.PI / 2], [right, lowFront, lowFloor, eave, Math.PI / 2]])
    m.at(x, 0, (back + front) / 2, angle, a => windowWall(a, front - back, floor, ceiling, 0, {
      sill: floor + 0.64, head: ceiling - 0.19, colour: lime, frame: cypress, transomGlass: x === left ? 'pane1' : 'greenGlass',
    }))
  // Only the raised cheek between the roofs is closed; both rooms meet below it.
  m.at(joint, 0, (back + highFront) / 2, Math.PI / 2, a =>
    wall(a, -(highFront - back) / 2, (highFront - back) / 2, eave, tall, 0, lime))
  m.at(joint, 0, (highFront + lowFront) / 2, -Math.PI / 2, a =>
    wall(a, -(lowFront - highFront) / 2, (lowFront - highFront) / 2, lowFloor, eave, 0, lime))
  range(m, left - 0.13, joint + 0.075, back - 0.13, highFront + 0.15, tall, 3.91, '#a67459', 'clayTile', [[left, -1], [joint, 1]])
  range(m, joint, right + 0.13, back - 0.13, lowFront + 0.17, eave, 3.03, '#758477', 'zinc', [[joint, -1], [right, 1]])

  // The boards and piles carry a separate, open riverside veranda.
  const landing = highFront + 0.55, turn = lowFront + 0.70
  const stairRight = entry + (width + 0.08) / 2 + 0.055
  for (const [a, b, start, end, floor] of [
    [left, joint, highFront, landing, highFloor], [stairRight, joint, landing, turn, highFloor],
    [joint, right, lowFront, edge, lowFloor],
  ]) {
    for (const x of [a + 0.12, b - 0.12]) {
      m.box(x, (floor - 0.83) / 2, end - 0.12, 0.17, floor + 0.83, 0.19, dark, 'outsidewood')
      m.box(x, floor - 0.16, (end + start) / 2, 0.11, 0.20, end - start, boarding, 'wood')
    }
    m.box((a + b) / 2, floor - 0.14, end - 0.07, b - a, 0.17, 0.13, dark, 'wood')
    const n = Math.ceil((end - start) / 0.19), board = (end - start) / n
    for (let i = 0; i < n; i++) m.box((a + b) / 2, floor - 0.046, start + (i + 0.5) * board, b - a, 0.092, board - 0.009, boarding, 'outsidewood')
  }
  steps(m, entry, landing, width + 0.08, highFloor, 9)
  m.box(joint + 0.13, lowFloor + 0.082, (turn + lowFront) / 2, 0.26, 0.164, turn - lowFront, boarding, 'wood')
  m.box(joint + 0.13, lowFloor + 0.082, lowFront - 0.87, 0.26, 0.164, 0.70, boarding, 'wood')
  const posts = [joint + 0.13, (joint + right) / 2, right - 0.13]
  for (const x of posts) {
    m.box(x, (lowFloor + 2.30) / 2, edge - 0.10, 0.105, 2.30 - lowFloor, 0.12, cypress, 'outsidewood')
    m.beam([x, 1.98, edge - 0.10], [x, 2.32, edge - 0.47], 0.065, 0.078, cypress, 'wood')
  }
  for (const h of [0.52, 0.90, 2.30]) m.box((joint + right) / 2, h, edge - 0.10, length - 0.14, 0.058, 0.084, cypress, 'outsidewood')
  for (let i = 0; i < 7; i++) {
    const a = joint + length * i / 7, b = a + length / 7
    m.quad([a, 2.33, edge + 0.035], [b, 2.33, edge + 0.035], [b, 2.57, lowFront - 0.10], [a, 2.57, lowFront - 0.10],
      i % 2 ? '#c5c6a6' : '#dcd4b4', 'linen')
  }
  const seatZ = (lowFront + edge) / 2
  teaService(m, joint + length * 0.31, lowFloor, seatZ, 0.29)
  teaService(m, joint + length * 0.73, lowFloor, seatZ - 0.06, 0.27)
  const seat = length * 0.79
  m.box((joint + right) / 2, lowFloor + 0.19, back + 0.43, seat, 0.38, 0.47, boarding, 'wood')
  m.box((joint + right) / 2, lowFloor + 0.41, back + 0.43, seat + 0.03, 0.10, 0.49, '#9c9273', 'cloth')
  m.box((joint + right) / 2, lowFloor + 0.67, back + 0.24, seat, 0.47, 0.079, '#b5a37d', 'cloth')
  const [serviceLamp, tableLamp] = lights, [serviceX, , serviceZ] = serviceLamp.position
  const counterZ = lowFront - 0.72, counterW = length * 0.53, top = lowFloor + 0.64
  worktable(m, serviceX, lowFloor, counterZ, counterW, 0.54, 0.64, boarding)
  for (let i = 0; i < 3; i++) {
    const x = serviceX + (i - 1.1) * counterW * 0.24, h = 0.24 + 0.04 * (i % 2)
    m.lathe(x, top, counterZ, [[0, 0.11], [0.024, 0.13], [h, 0.13], [h + 0.018, 0.115]],
      ['#688779', '#aa7759', '#b6a076'][i], 'ceramic', 10)
    m.disk(x, top + h + 0.03, counterZ, 0.137, 0.035, '#ac9974', 'brass', 10)
    m.box(x, top + h * 0.52, counterZ + 0.126, 0.10, 0.085, 0.012, '#ded1ab', 'paper')
  }
  cup(m, serviceX + counterW * 0.34, top, counterZ + 0.08, 0.85)
  m.box((joint + right) / 2, eave - 0.025, serviceZ, length, 0.074, 0.10, dark, 'wood')
  pendant(m, serviceLamp, eave, cypress, 'lit0')
  const [tableX, , lightZ] = tableLamp.position
  const railHeight = 2.30 + 0.22 * (edge - lightZ) / (edge - lowFront)
  m.beam([tableX, 2.30, edge - 0.09], [tableX, 2.52, lowFront - 0.08], 0.058, 0.067, dark, 'wood')
  lantern(m, tableLamp, railHeight, cypress, 0.80)
  counterGlow(m, serviceX, top, counterZ, counterW * 0.93, 0.51)
  counterGlow(m, tableX, lowFloor + 0.697, seatZ - 0.06, 0.42, 0.36)
  const chimneyX = left + (joint - left) * 0.36, chimneyZ = back + (highFront - back) * 0.36
  m.box(chimneyX, 3.76, chimneyZ, 0.41, 1.04, 0.41, '#a47a63', 'brick')
  m.box(chimneyX, 4.25, chimneyZ, 0.49, 0.12, 0.49, '#b5987e', 'stone')
  m.lathe(chimneyX, 4.30, chimneyZ, [[0, 0.13], [0.18, 0.12], [0.20, 0.15], [0.24, 0.15], [0.24, 0.095], [0.16, 0.095]], '#a97359', 'ceramic', 10)
  ledger?.chimneys?.push([...lotPoint(l, chimneyX, 4.54, chimneyZ), l.id])
}
