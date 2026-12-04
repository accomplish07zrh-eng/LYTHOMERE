import { signFace } from '../../../atmosphere/brumere-surface-finishes/surfaces.js'
import { door, glazing, onEdge, roofPanel, wall, windowWall } from './parts.js'

const frame = '#586c63',
  oak = '#94765a',
  clay = '#bf997c',
  lime = '#d4c5a7'
const valance = (rib, z) => rib.height + 0.067 * z

// A single bent roof with a continuous clear strip. Each facet is planar, including the soffit.
export function lanternRoof(m, { stations }) {
  const ribs = stations.map((r, i) => ({
    ...r,
    x: r.x + (i === 0 ? -0.13 : i === stations.length - 1 ? 0.13 : 0),
    front: r.front + 0.21,
    back: r.back - 0.18,
  }))
  const point = (rib, t, lift = 0) => {
    const z = rib.front + (rib.back - rib.front) * t
    return [rib.x, valance(rib, z) + lift, z]
  }
  for (let i = 0; i < ribs.length - 1; i++) {
    const a = ribs[i],
      b = ribs[i + 1]
    for (const [start, end] of [
      [0, 0.31],
      [0.62, 1],
    ])
      roofPanel(
        m,
        point(a, start),
        point(b, start),
        point(b, end),
        point(a, end),
        i < 2 ? '#83958b' : '#778e85',
        'zinc',
        0.1,
      )
    m.quad(point(a, 0.31), point(b, 0.31), point(b, 0.62), point(a, 0.62), '#b9cec3', 'greenGlass')
    for (const t of [0, 0.31, 0.47, 0.62, 1])
      m.beam(point(a, t, 0.014), point(b, t, 0.014), 0.056, 0.059, frame, 'zinc')
    const half = {
      x: (a.x + b.x) / 2,
      front: (a.front + b.front) / 2,
      back: (a.back + b.back) / 2,
      height: (a.height + b.height) / 2,
    }
    m.beam(point(half, 0.31, 0.007), point(half, 0.62, 0.007), 0.04, 0.048, '#829389', 'zinc')
  }
  for (const rib of ribs) {
    m.beam(point(rib, 0, -0.105), point(rib, 1, -0.105), 0.105, 0.13, oak, 'wood')
    m.beam(point(rib, 0, 0.022), point(rib, 1, 0.022), 0.048, 0.052, '#8e9d91', 'zinc')
  }
}

function portal(m, span, floor, ceiling, width, recess, colour, double) {
  const jamb = width / 2,
    head = floor + 1.95
  wall(m, -span / 2, -jamb, floor, ceiling, 0, colour, 'plaster', 0.17)
  wall(m, jamb, span / 2, floor, ceiling, 0, colour, 'plaster', 0.17)
  if (ceiling > head + 0.08) glazing(m, -jamb, jamb, head, ceiling, -0.075, 2, frame)
  door(m, 0, floor, -recess, width, head - floor, frame, { double, open: 1.09, otherOpen: 0.86 })
}

export function upperFace(m, { stations, upper }, rear) {
  const head = upper + 1.96,
    field = rear ? 'back' : 'front'
  for (let i = 0; i < stations.length - 1; i++) {
    const a = stations[rear ? i + 1 : i],
      b = stations[rear ? i : i + 1]
    const start = [a.x, a[field]],
      end = [b.x, b[field]]
    onEdge(m, start, end, (side, span) => {
      if (rear && i === 0) {
        portal(side, span, upper, head, Math.min(0.99, span * 0.72), 0.07, clay, false)
      } else if (!rear && i === 1) {
        portal(side, span, upper, head, Math.min(1.02, span * 0.76), 0.07, lime, false)
        side.beam([-0.54, upper + 2.025, -0.015], [-0.54, upper + 2.025, 0.18], 0.044, 0.052, frame, 'iron')
      } else {
        const sill = upper + (rear && i === 0 ? 0.83 : i === 4 ? 0.64 : 0.41)
        windowWall(side, span, upper, head + 0.018, 0, {
          sill,
          head: head - 0.095,
          fill: 0.87,
          lights: 2,
          colour: i % 3 === 0 ? clay : lime,
          frame,
        })
      }
      const ha = valance(a, a[field]) - 0.083,
        hb = valance(b, b[field]) - 0.083,
        z = -0.066
      side.quad(
        [-span / 2, head, z],
        [span / 2, head, z],
        [span / 2, hb, z],
        [-span / 2, ha, z],
        '#bdcec0',
        'greenGlass',
      )
      side.beam([-span / 2, ha, z], [span / 2, hb, z], 0.09, 0.1, frame, 'wood')
      side.beam([-span / 2, upper, z], [-span / 2, ha, z], 0.11, 0.14, frame, 'outsidewood')
      if (Math.max(ha, hb) - head > 0.65) side.beam([0, head, z], [0, (ha + hb) / 2, z], 0.048, 0.061, oak, 'wood')
    })
  }
}

export function upperEnd(m, { stations, upper }, east) {
  const r = stations[east ? stations.length - 1 : 0],
    centre = (r.front + r.back) / 2,
    span = r.front - r.back,
    head = upper + 1.96
  m.at(r.x, 0, centre, east ? Math.PI / 2 : -Math.PI / 2, (a) => {
    if (east)
      windowWall(a, span, upper, head + 0.018, 0, {
        sill: upper + 0.51,
        head: head - 0.12,
        fill: 0.85,
        lights: 3,
        colour: clay,
        frame,
      })
    else portal(a, span, upper, head, 1.0, 0.06, clay, false)
    const hl = valance(r, east ? r.front : r.back) - 0.08,
      hr = valance(r, east ? r.back : r.front) - 0.08
    a.quad(
      [-span / 2, head, -0.07],
      [span / 2, head, -0.07],
      [span / 2, hr, -0.07],
      [-span / 2, hl, -0.07],
      lime,
      'plaster',
    )
    a.beam([-span / 2, hl, -0.04], [span / 2, hr, -0.04], 0.1, 0.12, frame, 'wood')
    a.box(0, head - 0.015, -0.055, span, 0.075, 0.14, oak, 'wood')
  })
}

export function studioFace(m, p, rear) {
  const { end, west, floor, upper } = p,
    x = rear ? p.rearEntry : p.entry,
    z = rear ? p.backWall : p.frontWall,
    span = rear ? 1.45 : 1.77
  for (const [a, b] of [
    [west, x - span / 2],
    [x + span / 2, end],
  ]) {
    const count = b - a > 3 ? 2 : 1
    m.at((a + b) / 2, 0, z, rear ? Math.PI : 0, (side) =>
      windowWall(side, b - a, floor, upper - 0.15, 0, {
        bays: count,
        sill: floor + (rear ? 0.83 : 0.57),
        head: upper - 0.39,
        fill: rear ? 0.71 : 0.82,
        lights: 2,
        colour: rear ? clay : lime,
        frame,
      }),
    )
  }
  m.at(x, 0, z, rear ? Math.PI : 0, (side) => {
    portal(side, span, floor, upper - 0.15, rear ? 1.04 : 1.31, rear ? 0.08 : 0.09, clay, !rear)
    if (!rear) {
      signFace(side, 0, upper - 0.3, 0.055, 1.32, 0.235, 15)
      side.beam([-0.78, floor + 2.1, -0.03], [-0.78, floor + 2.1, 0.23], 0.047, 0.057, frame, 'iron')
    }
  })
}

export function studioEnd(m, { end, west, frontWall, backWall, floor, upper }, east) {
  m.at(east ? end : west, 0, (frontWall + backWall) / 2, east ? Math.PI / 2 : -Math.PI / 2, (a) =>
    windowWall(a, frontWall - backWall, floor, upper - 0.15, 0, {
      sill: floor + (east ? 0.64 : 1.22),
      head: upper - 0.42,
      fill: 0.78,
      lights: 3,
      colour: clay,
      frame,
    }),
  )
}

export function rail(m, a, b) {
  const count = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[2] - a[2]) / 0.83))
  for (let i = 0; i <= count; i++) {
    const t = i / count,
      p = a.map((v, j) => v + (b[j] - v) * t)
    m.beam(p, [p[0], p[1] + 0.83, p[2]], 0.041, 0.047, frame, 'iron')
  }
  for (const h of [0.31, 0.83])
    m.beam(
      [a[0], a[1] + h, a[2]],
      [b[0], b[1] + h, b[2]],
      h > 0.8 ? 0.068 : 0.033,
      h > 0.8 ? 0.071 : 0.04,
      h > 0.8 ? oak : frame,
      h > 0.8 ? 'wood' : 'iron',
    )
}

export function edgeDepth(lip, x) {
  const i = lip.findIndex((p) => p[0] >= x)
  if (i <= 0) return i === 0 ? lip[0][1] : lip[lip.length - 1][1]
  const [a, f] = lip[i - 1],
    [b, g] = lip[i]
  return f + ((g - f) * (x - a)) / (b - a)
}

export function colonnade(m, { w, west, end, floor, upper, lip }) {
  for (const x of [west + 0.16, -w * 0.132, w * 0.242, end - 0.17]) {
    const z = edgeDepth(lip, x) - 0.12,
      fork = upper - 0.76
    m.box(x, floor + 0.14, z, 0.33, 0.28, 0.36, '#b79676', 'stone')
    m.beam([x, floor + 0.22, z], [x, fork, z], 0.19, 0.21, '#a67e60', 'outsidewood')
    m.box(x, fork - 0.04, z, 0.22, 0.11, 0.235, frame, 'iron')
    for (const side of [-1, 1]) {
      const tip = Math.min(end - 0.075, Math.max(west + 0.075, x + side * 0.3))
      m.beam([x, fork - 0.06, z], [tip, upper - 0.17, edgeDepth(lip, tip) - 0.12], 0.12, 0.14, oak, 'wood')
    }
  }
  for (let i = 1; i < lip.length; i++) {
    const [x, z] = lip[i - 1],
      [xx, zz] = lip[i]
    m.beam([x, upper - 0.17, z - 0.12], [xx, upper - 0.17, zz - 0.12], 0.14, 0.17, oak, 'wood')
    rail(m, [x + 0.004, upper, z - 0.045], [xx - 0.004, upper, zz - 0.045])
  }
}
