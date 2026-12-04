import { bench, books, bookStack, lamp } from '../../../objects/brumere-everyday-objects/objects.js'
import { counterGlow, shadeLamp, wallGlow } from './lamplight.js'
import { signFace } from '../../../atmosphere/brumere-surface-finishes/surfaces.js'
import { door, foundation, gableRoof, lotPoint, pendant, roofPanel, steps, wall, windowWall, worktable } from './parts.js'

const stone = '#c8b99e', brick = '#ac826c', frame = '#596f69', slate = '#687375'

function archedWindow(m, span, z, floor, eave) {
  const radius = span * 0.395, sill = 0.81, spring = 2.20, rise = 0.98
  const segments = 12
  const arc = (i, border) => {
    const angle = Math.PI * i / segments
    return [-Math.cos(angle) * (radius + border), spring + Math.sin(angle) * (rise + border)]
  }
  wall(m, -span / 2, -radius, floor, eave, z, stone, 'stone')
  wall(m, radius, span / 2, floor, eave, z, stone, 'stone')
  wall(m, -radius, radius, floor, sill, z, stone, 'stone')
  // The masonry above the fan is cut to the same ellipse as the glazing.
  const inside = Array.from({ length: segments + 1 }, (_, i) => arc(i, 0))
  m.extrusion([...inside, [radius, eave], [-radius, eave]], z - 0.21, z, stone, 'stone')
  const pane = z - 0.105
  m.quad([-radius, sill, pane], [radius, sill, pane], [radius, spring, pane], [-radius, spring, pane], '#b6c7bf', 'greenGlass')
  for (let i = 0; i < segments; i++) {
    const [x, y] = inside[i], [xx, yy] = inside[i + 1]
    m.tri([0, spring, pane], [xx, yy, pane], [x, y, pane], '#b7c9c1', 'greenGlass')
    const proud = i === 5 || i === 6 ? 0.215 : 0.158
    m.extrusion([inside[i], inside[i + 1], arc(i + 1, proud), arc(i, proud)], z, z + 0.105,
      i % 3 === 1 ? '#c8b99e' : '#dac9ad', 'stone')
    if (i > 0 && i % 2 === 0) m.beam([0, spring, pane], [x, y, pane], 0.046, 0.057, frame, 'wood')
  }
  for (const t of [-1, -1 / 3, 1 / 3, 1])
    m.box(t * radius, (sill + spring) / 2, pane, 0.072, spring - sill, 0.095, frame, 'wood')
  for (const y of [sill, spring]) m.box(0, y, pane + 0.02, radius * 2, 0.087, 0.091, frame, 'wood')
  for (const side of [-1, 1]) m.box(side * (radius + 0.077), (sill + spring) / 2, z, 0.154, spring - sill, 0.25, '#d7c9af', 'stone')
  m.box(0, sill - 0.073, z, radius * 2 + 0.46, 0.15, 0.38, '#d7c9af', 'stone')
}

function bookEmblem(m, x, y, front) {
  m.at(x, y, front, 0, a => {
    for (const s of [-1, 1]) {
      const page = [[0, 0.12], [s * 0.19, 0.20], [s * 0.45, 0.17], [s * 0.45, -0.13], [s * 0.21, -0.11], [0, -0.19]]
      a.extrusion(page.map(([u, v]) => [1.12 * u, v - 0.042]), 0, 0.075, frame, 'zinc')
      a.extrusion(page, 0.069, 0.12, '#e0cfac', 'stone')
      for (const h of [-0.041, 0.035])
        a.beam([s * 0.084, h, 0.126], [s * 0.35, h + 0.026, 0.126], 0.016, 0.016, '#ae9979', 'stone')
    }
  })
}

function lectern(m, x, floor, z) {
  m.box(x, floor + 0.046, z, 0.46, 0.092, 0.35, frame, 'wood')
  m.box(x, floor + 0.51, z, 0.13, 0.95, 0.13, frame, 'wood')
  m.at(x, floor + 1.04, z, 0.09, a => {
    a.box(0, 0, 0, 0.62, 0.059, 0.40, '#978465', 'wood')
    a.quad([-0.25, 0.047, 0.16], [0, 0.072, 0.14], [0, 0.072, -0.14], [-0.25, 0.047, -0.16], '#dbcb9e', 'paper')
    a.quad([0, 0.072, 0.14], [0.25, 0.049, 0.16], [0.25, 0.049, -0.16], [0, 0.072, -0.14], '#f0e2bf', 'paper')
  }, -0.24)
}

// A folded broadsheet has a raised spine. Ink and blank margins follow both leaves.
function newspaper(m, width, height, edition) {
  const fold = u => 0.035 * (1 - Math.abs(2 * u - 1))
  function patch(a, b, low, high, colour, lift) {
    const point = (u, v) => [(u - 0.5) * width, v * height, fold(u) + lift]
    m.quad(point(a, low), point(b, low), point(b, high), point(a, high), colour, 'paper')
  }
  patch(0, 0.5, 0, 1, '#e7dabd', 0)
  patch(0.5, 1, 0.02, 0.97, '#d8cbad', 0)
  patch(0.07, 0.46, 0.79, 0.87, '#655f50', 0.003)
  patch(0.55, 0.92, 0.80, 0.85, '#746a58', 0.003)
  patch(0.09, 0.25, 0.38, 0.65, edition ? '#828c7d' : '#9a816b', 0.003)
  for (let i = 0; i < 3; i++) {
    const u = [0.31, 0.55, 0.77][i]
    for (let row = 0; row < 4; row++) patch(u, u + (row === 3 ? 0.09 : 0.14), 0.19 + row * 0.13, 0.22 + row * 0.13, '#958b76', 0.003)
  }
}

function periodicals(m, x, floor, z, width) {
  m.at(x, floor, z, 0.36, a => {
    for (const side of [-1, 1]) {
      const u = side * width * 0.48
      a.beam([u, 0, 0.18], [u, 1.44, -0.15], 0.052, 0.060, frame, 'wood')
      a.beam([u, 0, -0.30], [u, 1.04, -0.08], 0.048, 0.054, frame, 'wood')
    }
    for (let i = 0; i < 2; i++) {
      const h = 0.36 + i * 0.43, v = 0.17 - h * 0.23
      a.at((i - 0.5) * 0.07, h, v, 0, b => newspaper(b, width * 0.73, 0.52, i), -0.23)
      a.box(0, h + 0.07, v + 0.033, width, 0.09, 0.047, '#a4845a', 'wood')
    }
    a.box(0, 1.40, -0.14, width, 0.06, 0.065, frame, 'wood')
  })
}

export function readingRoom(m, l, ledger, { lights }) {
  const { w = 7, d = 5, id = 0 } = l, left = -w / 2 + 0.10, right = -left
  const back = -d / 2 + 0.13, front = d / 2 - 0.12, elbow = left + (right - left) * 0.47
  const wing = elbow - left, hall = right - elbow, centre = (right + elbow) / 2
  const entry = (left + elbow) / 2, wingFront = -d * 0.035, floor = 0.24, eave = 3.74, peak = 4.98
  const aperture = Math.min(1.50, wing * 0.63), porch = Math.min(0.78, d * 0.18)
  const landing = wingFront + porch
  foundation(m, [[left, landing], [elbow, landing], [elbow, front], [right, front], [right, back], [left, back]], floor)
  // The low entrance wing turns sideways against the taller, street-facing reading hall.
  wall(m, left, entry - aperture / 2, floor, 2.73, wingFront, brick, 'brick')
  wall(m, entry + aperture / 2, elbow, floor, 2.73, wingFront, brick, 'brick')
  wall(m, entry - aperture / 2, entry + aperture / 2, 2.25, 2.73, wingFront, brick, 'brick')
  door(m, entry, floor, wingFront - 0.11, aperture, 2.25 - floor, frame, { double: true, open: 0.84, otherOpen: 0.68 })
  signFace(m, entry, 2.49, wingFront + 0.067, Math.min(wing * 0.79, 1.94), 0.33, 13)
  steps(m, entry, landing, wing * 0.75, floor, 4)
  const board = (wing - aperture) * 0.39, boardX = (elbow + entry + aperture / 2) / 2
  m.box(boardX, 1.59, wingFront + 0.045, board, 0.76, 0.085, frame, 'outsidewood')
  m.box(boardX, 1.59, wingFront + 0.092, board - 0.06, 0.67, 0.020, '#ae9576', 'wood')
  m.at(boardX - board * 0.10, 1.39, wingFront + 0.107, 0, a => newspaper(a, board * 0.61, 0.43, 1))
  m.box(boardX + board * 0.29, 1.58, wingFront + 0.11, board * 0.19, 0.23, 0.012, '#d9bb91', 'paper')
  for (const x of [left + 0.15, elbow - 0.15]) {
    m.box(x, 0.44, landing - 0.14, 0.28, 0.39, 0.31, stone, 'stone')
    m.box(x, 1.60, landing - 0.14, 0.16, 2.00, 0.17, frame, 'outsidewood')
    m.box(x, 2.58, landing - 0.14, 0.24, 0.13, 0.24, stone, 'stone')
  }
  roofPanel(m, [left - 0.13, 2.65, landing + 0.06], [elbow, 2.65, landing + 0.06],
    [elbow, 2.86, wingFront - 0.06], [left - 0.13, 2.86, wingFront - 0.06], '#7c8c80', 'zinc')
  const ridge = (back + wingFront) / 2, lowRidge = 3.54
  for (const [z0, h0, z1, h1] of [[wingFront + 0.07, 2.79, ridge, lowRidge], [ridge, lowRidge, back - 0.13, 2.79]])
    roofPanel(m, [left - 0.13, h0, z0], [elbow, h0, z0], [elbow, h1, z1], [left - 0.13, h1, z1], slate, 'roof')
  m.tri([left, 2.73, back - 0.08], [left, 2.73, wingFront + 0.02], [left, lowRidge, ridge], brick, 'brick')
  m.at(left, 0, ridge, -Math.PI / 2, a => windowWall(a, wingFront - back, floor, 2.79, 0, {
    sill: 0.86, head: 2.35, colour: brick, kind: 'brick', frame, glass: 'pane3',
  }))
  m.at(entry, 0, back, Math.PI, a => windowWall(a, wing, floor, 2.79, 0, {
    sill: 0.85, head: 2.31, colour: brick, kind: 'brick', frame, glass: 'pane1',
  }))
  m.at(centre, 0, 0, 0, a => archedWindow(a, hall, front, floor, eave))
  m.at(centre, 0, back, Math.PI, a => windowWall(a, hall, floor, eave, 0, {
    sill: 1.03, head: 2.96, colour: stone, kind: 'stone', frame, transomGlass: 'pane2',
  }))
  m.at(right, 0, (front + back) / 2, Math.PI / 2, a => windowWall(a, front - back, floor, eave, 0, {
    bays: 2, sill: 1.00, head: 2.95, colour: stone, kind: 'stone', frame,
  }))
  m.at(elbow, 0, (wingFront + front) / 2, -Math.PI / 2, a => windowWall(a, front - wingFront, floor, eave, 0, {
    sill: 1.05, head: 2.85, colour: stone, kind: 'stone', frame,
  }))
  m.at(elbow, 0, ridge, -Math.PI / 2, a => {
    const half = (wingFront - back) / 2, passage = Math.min(0.53, half * 0.53)
    wall(a, -half, -passage, floor, eave, 0, stone, 'stone')
    wall(a, passage, half, floor, eave, 0, stone, 'stone')
    wall(a, -passage, passage, 2.43, eave, 0, stone, 'stone')
  })
  gableRoof(m, elbow - 0.085, right + 0.10, back - 0.13, front + 0.085, eave, peak, slate, 'roof', stone, false)
  // The stepped parapet rises above the pitch and has a stone coping on every shoulder.
  m.tri([elbow, eave - 0.07, front], [right, eave - 0.07, front], [centre, peak, front], stone, 'stone')
  const bands = 7, pitch = hall / bands
  for (let i = 0; i < bands; i++) {
    const x = elbow + (i + 0.5) * pitch, tier = Math.min(i, bands - 1 - i)
    const top = eave + 0.44 + tier * 0.37
    wall(m, x - pitch / 2, x + pitch / 2, eave - 0.025, top, front + 0.16, stone, 'stone', 0.24)
    m.box(x, top + 0.04, front + 0.05, pitch + 0.045, 0.089, 0.34, '#dacdb3', 'stone')
  }
  bookEmblem(m, centre, eave + 0.32, front + 0.16)
  // A public reading desk is visible from the street through the clear fan window.
  const deskZ = front - Math.min(0.81, d * 0.17)
  worktable(m, centre, floor, deskZ, hall * 0.70, 0.65, 0.76)
  bookStack(m, centre + hall * 0.19, floor + 0.76, deskZ - 0.03, 3)
  m.at(centre - hall * 0.16, floor + 0.766, deskZ + 0.24, -0.11, a => newspaper(a, Math.min(0.72, hall * 0.22), 0.43, 0), -Math.PI / 2)
  periodicals(m, right - 0.52, floor, deskZ - 0.79, 0.68)
  const [hallLamp, deskLamp, postLamp] = lights
  shadeLamp(m, deskLamp, floor + 0.76)
  counterGlow(m, centre - hall * 0.12, floor + 0.76, deskZ, hall * 0.39, 0.62)
  const shelfZ = back + 0.52
  for (const y of [0.81, 1.33, 1.85]) {
    m.box(centre, y, shelfZ, hall * 0.80, 0.082, 0.36, '#8c7458', 'wood')
    books(m, centre - hall * 0.34, y + 0.041, shelfZ, hall * 0.47, id + Math.round(y * 100), 0.90)
  }
  for (const s of [-1, 1]) m.box(centre + s * hall * 0.39, 1.24, shelfZ, 0.072, 2.00, 0.37, '#8c7458', 'wood')
  const tie = eave - 0.16
  pendant(m, hallLamp, tie - 0.05, frame, 'lit3')
  m.box(centre, tie, deskZ - 0.31, hall - 0.04, 0.11, 0.12, frame, 'wood')
  lectern(m, left + wing * 0.24, floor, wingFront - 0.78)
  bench(m, centre, floor, deskZ - 0.73, Math.PI, hall * 0.57)
  const [lampX, lampY, lampZ] = postLamp.position
  wallGlow(m, boardX, 1.58, wingFront + 0.103, board * 0.90, 0.65, '#947d5c')
  m.box(lampX, -0.30, lampZ, 0.44, 1.04, 0.44, stone, 'stone')
  lamp(m, lampX, lampY - (2.34 - 0.25), lampZ, (x, y, z, h) => ledger?.lamps?.push([...lotPoint(l, x, y, z), h]), 2.34)
}
