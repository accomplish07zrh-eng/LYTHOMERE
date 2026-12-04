import { counterGlow, lantern, shadeLamp } from './lamplight.js'
import { barrel, crate } from '../../../objects/brumere-everyday-objects/objects.js'
import { foundation, pendant, rectangle, roofPanel, steps, wall, windowWall, worktable } from './parts.js'

const brick = '#a3735c', tar = '#555c53', putty = '#b5ab90', chalk = '#dfd0ad'

function sailOnLoft(m, x, z, width) {
  const tack = [x - width * 0.47, 0.96, z + 0.02], head = [x - width * 0.34, 2.53, z], clew = [x + width * 0.47, 1.07, z + 0.085]
  const belly = [x - width * 0.09, 1.53, z + 0.24]
  m.tri(tack, belly, head, '#d7c9a9', 'linen')
  m.tri(tack, clew, belly, chalk, 'linen')
  m.tri(belly, clew, head, '#d4c7a5', 'linen')
  for (const [p, q] of [[tack, head], [head, clew], [clew, tack], [tack, belly], [belly, head]])
    m.rod(p, q, 0.012, '#ad9470', 'cloth', 5)
  m.rod([head[0], 3.12, z], head, 0.014, tar, 'cloth', 5)
  m.rod(clew, [x + width * 0.51, 1.42, z - 0.16], 0.012, tar, 'cloth', 5)
  const along = (a, b, t) => a.map((v, k) => v + t * (b[k] - v) + (k === 2 ? 0.016 : 0))
  // Reinforced clew and a rust-coloured bolt of replacement canvas follow the belly of the sail.
  m.tri(along(clew, head, 0.01), along(clew, belly, 0.50), along(clew, head, 0.34), '#7e8f83', 'cloth')
  m.tri(along(clew, tack, 0.01), along(clew, tack, 0.29), along(clew, belly, 0.50), '#778b80', 'cloth')
  for (const point of [tack, clew]) {
    const corner = point === tack ? '#b38062' : '#bd8969'
    m.quad(along(head, point, 0.37), along(head, belly, 0.37), along(head, belly, 0.50), along(head, point, 0.50), corner, 'cloth')
    m.rod(along(head, point, 0.62), along(head, belly, 0.62), 0.012, '#b99c75', 'cloth', 5)
  }
  m.ring(clew[0] - 0.065, clew[1] + 0.044, clew[2] + 0.023, 0.046, 0.028, 0.018, '#9f8660', 'brass', 9)
  m.box(head[0], 3.14, z, 0.12, 0.085, 0.63, tar, 'wood')
}

function clothRoll(m, x, y, z, length, radius, colour) {
  m.rod([x - length / 2, y, z], [x + length / 2, y, z], radius, colour, 'linen', 12)
  for (const side of [-1, 1]) {
    const end = x + side * length / 2
    m.at(end, y, z, side * Math.PI / 2, a => {
      a.ring(0, 0, 0, radius, radius * 0.21, 0.013, colour, 'linen', 12)
      a.ring(0, 0, 0.009, radius * 0.66, radius * 0.58, 0.009, '#a68e6f', 'cloth', 12)
    })
    const tie = x + side * length * 0.29
    m.rod([tie - 0.018, y, z], [tie + 0.018, y, z], radius + 0.007, '#9c7355', 'cloth', 10)
  }
}

function sewingBench(m, x, z, width) {
  const top = 0.89, enamel = '#475c54'
  worktable(m, x, 0.12, z, width, 0.54, top - 0.12)
  m.at(x, top, z, -0.24, a => {
    a.box(0, 0.033, 0, 0.69, 0.066, 0.25, enamel, 'iron')
    a.lathe(0.22, 0.055, 0, [[0, 0.11], [0.10, 0.095], [0.26, 0.070], [0.36, 0.092]], enamel, 'iron', 8)
    a.beam([0.22, 0.38, 0], [-0.18, 0.34, 0], 0.105, 0.12, enamel, 'iron')
    a.box(-0.18, 0.26, 0, 0.10, 0.21, 0.12, enamel, 'iron')
    a.rod([-0.18, 0.17, 0], [-0.18, 0.071, 0], 0.012, '#c5b697', 'brass', 5)
    a.at(0.32, 0.36, 0, Math.PI / 2, wheel => {
      wheel.ring(0, 0, 0, 0.15, 0.119, 0.046, enamel, 'iron', 12)
      for (let i = 0; i < 3; i++) {
        const angle = i * Math.PI / 3, u = 0.13 * Math.cos(angle), v = 0.13 * Math.sin(angle)
        wheel.beam([-u, -v, 0], [u, v, 0], 0.023, 0.022, enamel, 'iron')
      }
    })
  })
}

function ropeCoil(m, x, y, z, size) {
  m.rod([x, y + size * 0.44, z - 0.09], [x, y + size * 0.44, z + 0.12], 0.041, '#826b50', 'wood', 7)
  for (let turn = 0; turn < 3; turn++) {
    const point = i => {
      const a = Math.PI * 2 * i / 12, r = size * (0.35 - 0.035 * turn)
      return [x + r * Math.cos(a) * (1 - 0.24 * Math.sin(a)), y + size * 0.50 * Math.sin(a), z + 0.02 * turn + 0.016 * Math.cos(a)]
    }
    for (let i = 0; i < 12; i++) m.rod(point(i), point(i + 1), 0.025, turn % 2 ? '#b69b70' : '#c4a978', 'cloth', 5)
  }
  m.rod([x + 0.08, y - size * 0.39, z + 0.04], [x + 0.21, y - size * 0.73, z + 0.02], 0.024, '#b69b70', 'cloth', 5)
}

function sailLoftTools(m, x, y, z) {
  m.at(x, y + 0.017, z, -0.30, a => {
    for (const side of [-1, 1]) {
      a.ring(side * 0.076, -0.103, 0, 0.063, 0.042, 0.024, '#565b51', 'iron', 9)
      a.tri([side * 0.097, -0.066, 0], [0, 0.030, 0], [-side * 0.062, 0.23, 0], '#b6b3a0', 'brass')
    }
  }, -Math.PI / 2)
  m.box(x + 0.16, y + 0.012, z - 0.04, 0.047, 0.024, 0.51, '#d3af74', 'wood')
}

export function sailWorks(m, { w = 8, d = 5 }, ledger, { lights }) {
  const end = w / 2 - 0.12, front = d / 2 - 0.13, back = -front
  const pitch = end * 2 / 3, curb = 3.09, peak = 4.43, floor = 0.12
  foundation(m, rectangle(-end, end, back, front), floor)
  for (let i = 0; i < 3; i++) {
    const left = -end + i * pitch, right = left + pitch, high = right - pitch * 0.23
    const centre = (left + right) / 2
    roofPanel(m, [left, curb, front + 0.11], [high, peak, front + 0.11], [high, peak, back - 0.11], [left, curb, back - 0.11],
      i === 1 ? '#85847a' : '#797c76', 'zinc', 0.076)
    for (let j = 1; j < 6; j++) {
      const z = back + j * (front - back) / 6
      m.beam([left, curb + 0.012, z], [high, peak + 0.012, z], 0.032, 0.032, '#a09c8e', 'zinc')
    }
    m.quad([high, peak, front + 0.11], [right, curb, front + 0.11], [right, curb, back - 0.11], [high, peak, back - 0.11], '#b0c4bc', 'greenGlass')
    for (let j = 0; j <= 6; j++) {
      const z = back - 0.11 + (front - back + 0.22) * j / 6
      m.beam([high, peak, z], [right, curb, z], 0.058, 0.065, tar, 'iron')
    }
    for (const [x, y] of [[left, curb], [high, peak], [(high + right) / 2, (curb + peak) / 2]])
      m.box(x, y, 0, 0.066, 0.059, front - back + 0.26, tar, 'iron')
    for (const side of [-1, 1]) {
      const z = side * front, face = [[left, curb - 0.01, z], [right, curb - 0.01, z], [high, peak, z]]
      m.tri(...(side === 1 ? face : face.reverse()), i === 2 ? '#84745f' : '#957d64', 'outsidewood')
      m.beam([left, curb, z], [high, peak, z], 0.11, 0.11, tar, 'outsidewood')
      m.beam([high, peak, z], [right, curb, z], 0.11, 0.11, tar, 'outsidewood')
      m.box(high, (peak + curb) / 2, z, 0.09, peak - curb, 0.13, tar, 'outsidewood')
    }
    if (i === 1) {
      const patchZ = front + 0.065
      m.tri([left + pitch * 0.35, curb + 0.16, patchZ], [high - 0.10, curb + 0.16, patchZ], [high - 0.10, peak - 0.33, patchZ], '#dbcfab', 'linen')
      m.tri([left + pitch * 0.35, curb + 0.16, patchZ + 0.007], [high - 0.10, curb + 0.16, patchZ + 0.007], [high - 0.10, curb + 0.37, patchZ + 0.007], '#a96f54', 'cloth')
    }
    m.at(centre, 0, back, Math.PI, a => windowWall(a, pitch, floor, curb, 0, {
      sill: 1.49, head: 2.91, fill: 0.80, kind: 'brick', colour: brick, frame: putty, transomGlass: i === 1 ? 'pane2' : 'greenGlass',
    }))
    if (i !== 1) m.at(centre, 0, front, 0, a => windowWall(a, pitch, floor, curb, 0, {
      sill: 0.94, head: 2.82, fill: 0.78, lights: 3, kind: 'brick', colour: brick, frame: tar,
    }))
    else {
      const opening = pitch * 0.82, jamb = opening / 2
      wall(m, left, -jamb, floor, curb, front, brick, 'brick')
      wall(m, jamb, right, floor, curb, front, brick, 'brick')
      wall(m, -jamb, jamb, 2.65, curb, front, tar, 'wood')
      m.box(centre, 2.72, front + 0.09, opening * 1.84, 0.078, 0.11, '#525851', 'iron')
      for (const side of [-1, 1]) {
        const leaf = opening / 2, x = side * (jamb + leaf * 0.29)
        m.box(x, 1.36, front + 0.11, leaf, 2.43, 0.092, '#85816c', 'outsidewood')
        m.beam([x - side * leaf * 0.42, 0.31, front + 0.17], [x + side * leaf * 0.42, 2.41, front + 0.17], 0.083, 0.086, tar, 'wood')
        for (const y of [0.29, 2.43]) m.box(x, y, front + 0.16, leaf, 0.09, 0.06, tar, 'wood')
        m.box(x, 2.63, front + 0.12, 0.07, 0.14, 0.07, tar, 'iron')
      }
      steps(m, centre, front, opening, floor, 6)
    }
    m.box(high, 3.09, 0, 0.10, 0.13, 2 * front, tar, 'wood')
  }
  for (const side of [-1, 1]) m.at(side * end, 0, 0, side * Math.PI / 2, a => windowWall(a, front - back, floor, curb, 0, {
    bays: 2, sill: 1.10, head: 2.74, colour: brick, kind: 'brick', frame: putty, glass: side === 1 ? 'greenGlass' : 'pane2',
  }))
  const tableZ = front * 0.30
  worktable(m, -pitch, floor, tableZ, pitch * 0.80, 0.79, 0.84)
  for (let i = 0; i < 3; i++) clothRoll(m, -pitch * 1.09 + 0.025 * i, 1.08, tableZ + (i - 1) * 0.24, pitch * (0.51 - i * 0.05), 0.12,
    [chalk, '#ae8e71', '#c5b89c'][i])
  sailLoftTools(m, -pitch * 0.80, 0.96, tableZ + 0.04)
  ropeCoil(m, -pitch * 0.56, 1.50, front + 0.233, 0.73)
  const hangingZ = front - Math.min(0.71, d * 0.13)
  sailOnLoft(m, pitch, hangingZ, pitch * 0.83)
  m.box(pitch, 3.14, hangingZ, pitch * 0.98, 0.13, 0.12, tar, 'wood')
  for (const side of [-1, 1]) m.box(pitch + side * pitch * 0.45, 1.63, hangingZ, 0.11, 3.02, 0.12, tar, 'wood')
  sewingBench(m, -pitch * 0.12, -front * 0.49, Math.min(1.36, pitch * 0.79))
  barrel(m, pitch, floor, -front * 0.53, 0.93)
  crate(m, -pitch, floor, -front * 0.56, 1.07)
  const [cuttingLamp, sewingLamp, doorLamp] = lights
  const [cx, , cz] = cuttingLamp.position, [dx, , dz] = doorLamp.position
  m.beam([-pitch * 1.49, curb, cz], [-pitch * 0.49, curb, cz], 0.085, 0.096, tar, 'wood')
  pendant(m, cuttingLamp, curb, '#687665', 'lit2')
  shadeLamp(m, sewingLamp, 0.89, '#63766a')
  m.beam([pitch * 0.42, 2.92, dz], [dx, 2.92, dz], 0.069, 0.068, tar, 'iron')
  lantern(m, doorLamp, 2.92, tar, 0.82)
  counterGlow(m, cx, 0.96, tableZ, pitch * 0.57, 0.70)
  counterGlow(m, -pitch * 0.12, 0.89, -front * 0.49, 1.02, 0.49)
  // A short loading jib and its fall sit clear of the open door.
  const jib = pitch * 0.42
  m.box(jib, 2.94, front + 0.25, 0.13, 0.15, 0.81, tar, 'outsidewood')
  m.beam([jib, 2.44, front], [jib, 2.91, front + 0.57], 0.086, 0.086, tar, 'wood')
  m.ring(jib, 2.79, front + 0.55, 0.102, 0.048, 0.071, '#9b855a', 'brass', 10)
  m.rod([jib + 0.082, 2.79, front + 0.55], [jib + 0.082, 0.96, front + 0.55], 0.013, '#9d896b', 'cloth', 5)
  m.ring(jib + 0.082, 0.90, front + 0.55, 0.066, 0.047, 0.029, tar, 'iron', 8)
}
