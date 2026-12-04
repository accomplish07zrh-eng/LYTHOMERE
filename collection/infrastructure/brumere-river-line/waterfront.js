import { archBridge, ironBridge } from './railway.js'
import { Model, TAU } from '../../objects/brumere-everyday-objects/model.js'
import { ground, bank, quay, upper, lane, tangent, crossings } from '#brumere/scene/geography.js'
import { bench, bike, barrel, lamp, fence, cafeTable, chair, cup } from '../../objects/brumere-everyday-objects/objects.js'

function dock(m, x, s, len, side) {
  const z = bank(x, s),
    w = 2.05,
    y = 0.56
  m.at(x, 0, z, 0, (a) => {
    for (let i = 0; i < len / 0.24; i++)
      a.box(0, y, -s * (i * 0.24), w, 0.12, 0.225, i % 3 ? '#a18b6e' : '#af9474', 'outsidewood')
    for (const dx of [-0.81, 0.81]) {
      a.box(dx, y - 0.13, (-s * len) / 2, 0.13, 0.17, len + 0.2, '#776c59', 'outsidewood')
      for (const q of [0, 0.8])
        a.lathe(
          dx,
          -0.55,
          -s * q * len,
          [
            [0, 0.093],
            [1.27, 0.093],
            [1.34, 0.07],
          ],
          '#81735b',
          'outsidewood',
          8,
        )
    }
    for (let i = 0; i < 4; i++)
      a.box(0, y + (i + 1) * 0.15, s * (i + 1) * 0.24, 1.16, 0.15, 0.3, '#b9a88a', 'outsidewood')
    barrel(a, 0.64, 0.62, -s * 1.01, 0.69)
    const cx = side * 0.73, cz = -s * (len - 0.36)
    a.box(cx, 0.636, cz, 0.31, 0.045, 0.11, '#777c70', 'iron')
    for (const sign of [-1, 1])
      a.rod([cx + sign * 0.052, 0.65, cz], [cx + sign * 0.17, 0.724, cz], 0.033, '#69746b', 'iron', 8, 0.024)
    const coil = t => [cx - side * 0.36 + Math.cos(t) * (0.05 + 0.0068 * t), 0.64,
      cz + s * 0.22 + Math.sin(t) * (0.05 + 0.005 * t)]
    for (let i = 0; i < 37; i++) a.rod(coil(i * 0.53), coil((i + 1) * 0.53), 0.015, '#ad9b76', 'outsidewood', 5)
    a.rod(coil(37 * 0.53), [cx - side * 0.06, 0.68, cz], 0.015, '#ad9b76', 'outsidewood', 5)
  })
  return { x: x + side * 2.64, z: z - s * (len + 0.29), side,
    yaw: tangent(xx => bank(xx, s), x) + side * s * 0.12, post: [x + side * 0.73, 0.70, z - s * (len - 0.36)] }
}
export function millWheel(mats) {
  const m = new Model(mats),
    R = 1.15
  for (const z of [-0.33, 0.33]) {
    m.ring(0, 0, z, R, R - 0.1, 0.078, '#817458', 'outsidewood', 32)
    m.ring(0, 0, z, R * 0.79, R * 0.74, 0.066, '#747c6a', 'iron', 26)
    for (let i = 0; i < 12; i++) {
      const a = (i * TAU) / 12
      m.beam(
        [0, 0, z],
        [R * 0.94 * Math.cos(a), R * 0.94 * Math.sin(a), z],
        0.073,
        0.071,
        '#8a785b',
        'outsidewood',
      )
    }
  }
  for (let i = 0; i < 20; i++) {
    const a = (i * TAU) / 20
    m.at(
      R * Math.cos(a),
      R * Math.sin(a),
      0,
      0,
      (b) => b.box(0, 0, 0, 0.25, 0.07, 0.81, '#918167', 'outsidewood'),
      0,
      a + 0.3,
    )
  }
  m.rod([0, 0, -0.58], [0, 0, 0.5], 0.135, '#6b7061', 'iron', 12)
  return m.finish('Undershot wheel')
}
export function waterfrontLife(m, ledger) {
  archBridge(m, crossings[0])
  ironBridge(m, crossings[1])
  for (const [x, bankSide, length, berthSide] of [[-40, -1, 2.9, 1], [-11, 1, 2.9, 1], [12, -1, 2.9, 1], [33, 1, 2.5, -1]])
    ledger.berths.push(dock(m, x, bankSide, length, berthSide))
  for (const [i, x] of [-42, -33, -26, -17, -8, 2, 12, 20, 30, 39, 44].entries()) {
    const z = bank(x, -1) - 0.78,
      y = ground(x, z) + 0.09
    lamp(m, x, y, z, (...args) => ledger.lamps.push(args), i % 3 === 0 ? 2.6 : 2.27)
    if (i % 2 === 0) {
      const side = x === -26 || x === 20 ? -1 : 1
      const benchX = x + side * 1.45, binX = x + side * 2.65
      const benchZ = bank(benchX, -1) - 0.67, binZ = bank(binX, -1) - 0.84
      bench(m, benchX, ground(benchX, benchZ) + 0.09, benchZ, Math.PI + tangent(quay, benchX))
      m.at(binX, ground(binX, binZ) + 0.09, binZ, 0, (a) => {
        a.lathe(
          0,
          0,
          0,
          [
            [0, 0.135],
            [0.43, 0.18],
            [0.48, 0.19],
            [0.48, 0.13],
          ],
          '#737d68',
          'iron',
          9,
        )
      })
    }
    if (i % 3 === 1) bike(m, x - 0.74, y, z - 0.16, tangent(quay, x) - 0.16)
  }
  for (const x of [-30, -15, 8, 32]) {
    const z = bank(x, 1) + 1.08
    lamp(m, x, ground(x, z) + 0.08, z, (...args) => ledger.lamps.push(args), 2.24)
  }
  for (const [a, b, s] of [
    [-39, -26, -1],
    [-20, -12, -1],
    [-6, 5, -1],
    [15, 21, -1],
    [28, 39, -1],
    [-30, -20, 1],
    [17, 22, 1],
    [27, 32, 1],
  ])
    for (let x = a; x < b; x += 2.4) {
      const e = Math.min(b, x + 2.4),
        p = (xx) => [xx, ground(xx, bank(xx, s)) + 0.16, bank(xx, s) + s * 0.13]
      if (!crossings.some((cx) => Math.max(x, cx - 1.82) < Math.min(e, cx + 1.82)))
        fence(m, p(x), p(e), 0.68, '#73847a')
    }
  for (const x of [-36, -18, -6, 9, 19, 29]) {
    const z = upper(x) + 1.55
    lamp(m, x, ground(x, z) + 0.08, z, (...args) => ledger.lamps.push(args), 2.5)
  }
  for (const x of [-38, -15, 6, 31]) {
    const z = lane(x) - 1.4
    lamp(m, x, ground(x, z) + 0.08, z, (...args) => ledger.lamps.push(args), 2.23)
  }
  for (const [x, zz] of [
    [-12, -1.85],
    [6.8, -1.85],
    [30.3, -1.78],
  ]) {
    const z = quay(x) + zz,
      y = ground(x, z) + 0.11
    m.at(x, y, z, tangent(quay, x), (a) => {
      cafeTable(a, 0, 0, 0, 0.36)
      chair(a, -0.52, 0, 0.02, -1.41)
      chair(a, 0.48, 0, 0.08, 1.59)
      cup(a, 0.04, 0.7, 0.05, 0.85)
    })
  }
  for (const x of [-42, -35, -10, 4, 18, 35]) {
    const z = bank(x, -1) + 0.14
    m.at(x, 0.53, z, tangent(quay, x), (a) => {
      a.ring(0, 0, 0, 0.15, 0.117, 0.065, '#64746a', 'iron', 13)
      a.box(0, 0.16, -0.02, 0.17, 0.11, 0.1, '#797a6b', 'iron')
    })
  }
  // The mill race has a timber sluice and a little gate house over the wheel shaft.
  const mx = -44,
    mz = bank(mx, -1) + 0.92
  m.at(mx, 0, mz, 0, (a) => {
    a.box(0.02, 0.35, -0.68, 6.07, 1.8, 1.34, '#998f77', 'stone')
    for (let i = 0; i < 16; i++)
      a.box(-0.44 + i * 0.25, 1.34, 0.46, 0.238, 0.105, 1.06, '#a48b6a', 'outsidewood')
    for (const xx of [-0.31, 1.18, 3.25])
      a.rod([xx, -0.65, 0.83], [xx, 1.42, 0.83], 0.092, '#807258', 'outsidewood', 8)
    for (let j = 0; j < 21; j++)
      a.box(3.38, 1.34, 0.89 - j * 0.25, 0.85, 0.099, 0.238, '#a28b6c', 'outsidewood')
    barrel(a, 2.45, 1.39, 0.36, 0.72)
  })
  ledger.wheelAt = [mx - 1.55, 1.08, mz + 0.47]

}
