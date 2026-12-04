import { bank, ground, linksX, tangent } from '#brumere/scene/geography.js'
import { mix, TAU, tint } from '../../objects/brumere-everyday-objects/model.js'

// The millstream feeds this small communal washhouse. Its open side faces the lane.
function linen(m, left, width, length, z, clothesline, colour, stripe) {
  const rows = [0, 0.12, 0.72, 0.78, 0.82, 0.86, 0.91, 1]
  const point = (u, v) => {
    const hem = length * (1 + 0.045 * Math.sin(u * 5.8 + left))
    const x = left + width * u
    return [x + v * 0.038 * Math.sin(u * 8), clothesline(x) - v * hem,
      z + v * (0.047 + Math.sin(u * 12.1 + left) * 0.074)]
  }
  for (let col = 0; col < 9; col++) {
    const u = col / 9, end = (col + 1) / 9
    for (let j = 1; j < rows.length; j++) {
      const v = rows[j - 1], hem = rows[j]
      const dye = j === 3 || j === 5 ? stripe : colour
      m.quad(point(u, hem), point(end, hem), point(end, v), point(u, v), dye, 'linen',
        [[u, 1 - hem], [end, 1 - hem], [end, 1 - v], [u, 1 - v]])
    }
  }
  for (const u of [0.09, 0.89]) {
    const x = left + u * width
    m.box(x, clothesline(x) + 0.008, z + 0.016, 0.029, 0.104, 0.053, '#b29670', 'wood')
  }
}

function willowBasket(m, x, z) {
  const point = (a, v) => [x + (0.207 + v * 0.088) * Math.cos(a), 0.15 + 0.33 * v,
    z + (0.154 + v * 0.06) * Math.sin(a)]
  for (let i = 0; i < 14; i++) {
    const angle = TAU * i / 14
    m.rod(point(angle, 0), point(angle + 0.15, 1), 0.013, '#aa8965', 'outsidewood', 5)
    for (let weave = 0; weave < 7; weave++) {
      const v = 0.075 + weave * 0.15
      const phase = (i % 2 - 0.5) * 0.045
      m.rod(point(angle + phase, v), point(angle + TAU / 14 - phase, v), weave === 6 ? 0.024 : 0.018,
        weave % 2 ? '#a38765' : '#ba9c74', 'outsidewood', 5)
    }
  }
  const handle = (i) => [x + 0.286 * Math.cos(i * Math.PI / 13), 0.44 + 0.3 * Math.sin(i * Math.PI / 13), z]
  for (let i = 0; i < 13; i++) m.rod(handle(i), handle(i + 1), 0.022, '#8f765c', 'outsidewood', 6)
  m.box(x, 0.365, z, 0.41, 0.096, 0.286, '#b5bdaf', 'cloth')
  m.at(x + 0.025, 0.44, z + 0.023, 0.19, (a) => a.box(0, 0, 0, 0.36, 0.055, 0.25, '#d5c9ae', 'cloth'))
}

function springBasin(m) {
  const limestone = '#bab09a', inside = '#7f8a7b', rim = '#cec1a5'
  m.box(-0.17, 0.24, 0.41, 3.39, 0.29, 1.23, limestone, 'stone')
  for (const z of [-0.16, 0.96]) {
    m.box(-0.17, 0.49, z, 3.39, 0.42, 0.14, limestone, 'stone')
    for (let i = 0; i < 6; i++)
      m.box(-1.58 + i * 0.563, 0.693, z, 0.556, 0.085, 0.203, rim, 'stone')
  }
  for (const x of [-1.79, -0.67, 1.45])
    m.box(x, 0.488, 0.4, 0.15, 0.435, 1.13, limestone, 'stone')
  for (const [left, right, waterY] of [[-1.71, -0.75, 0.62], [-0.59, 1.37, 0.565]]) {
    const back = -0.087, front = 0.887
    const plane = [[left, waterY, front], [right, waterY, front], [right, waterY, back], [left, waterY, back]]
    m.quad(...plane, '#738e87', 'springWater', plane.map(([x,,z]) => [x + 1.2, z - 0.21]))
  }
  // A copper spout fills the little settling tank first. The notch overflows into the larger trough.
  m.box(-1.19, 0.69, -0.29, 0.44, 0.95, 0.28, inside, 'stone')
  m.box(-1.19, 1.17, -0.29, 0.51, 0.09, 0.37, rim, 'stone')
  m.rod([-1.19, 0.98, -0.18], [-1.19, 0.98, 0.075], 0.057, '#7a8875', 'brass', 10)
  m.rod([-1.19, 0.98, 0.075], [-1.19, 0.94, 0.131], 0.049, '#84937d', 'brass', 10)
  const stream = t => [-1.19, 0.94 - 0.32 * t * t, 0.134 + 0.08 * t]
  for (let i = 0; i < 5; i++) m.rod(stream(i / 5), stream((i + 1) / 5), 0.017, '#abc8be', 'glass', 7)
  m.box(-0.67, 0.705, 0.12, 0.21, 0.043, 0.26, inside, 'stone')
  // A pair of sloping rubbing stones, and a wooden board left across the water.
  for (const [x, w] of [[-1.14, 0.52], [0.07, 0.78]]) {
    m.at(x, 0.65, 0.85, 0, a => {
      a.box(0, 0, 0, w, 0.09, 0.43, limestone, 'stone')
      for (let i = 0; i < 8; i++) a.box(0, 0.046, -0.16 + 0.044 * i, w - 0.08, 0.014, 0.018, rim, 'stone')
    }, -0.34)
  }
  m.at(0.97, 0.735, 0.43, 0.1, a => {
    for (const s of [-1, 1]) a.box(s * 0.165, 0.042, 0, 0.045, 0.088, 1.2, '#998064', 'wood')
    for (let i = 0; i < 11; i++) a.box(0, 0.06, -0.38 + i * 0.072, 0.30, 0.052, 0.043, '#ac9374', 'wood')
    a.box(0, 0.059, 0.46, 0.32, 0.047, 0.16, '#a18a69', 'wood')
  })
}

function timberShelter(m) {
  const post = '#7e7665', beam = '#93816a', slate = '#7e9089'
  const roof = [[-1.27, 1.96], [-1.12, 2.02], [-0.48, 2.62], [0.58, 2.23], [0.77, 2.21]]
  const endX = 2.16
  for (let j = 0; j < roof.length - 1; j++) {
    const [z, y] = roof[j], [endZ, endY] = roof[j + 1]
    const face = [[-endX, endY, endZ], [endX, endY, endZ], [endX, y, z], [-endX, y, z]]
    const v = Math.hypot(endZ - z, endY - y)
    m.quad(...face, tint(slate, j === 1 ? 0.88 : 1.04), 'roof', [[0,v],[2*endX,v],[2*endX,0],[0,0]])
    for (const x of [-endX, endX]) m.beam([x, y - 0.046, z], [x, endY - 0.046, endZ], 0.085, 0.086, post, 'wood')
    m.quad(...face.slice().reverse().map(([x, y, z]) => [x, y - 0.075, z]), '#97866d', 'outsidewood')
  }
  for (let i = 0; i < 16; i++) {
    const x = -2.18 + i * 0.272
    m.rod([x, 2.64, -0.48], [x + 0.265, 2.64, -0.48], 0.075, '#96a195', 'zinc', 9)
  }
  for (const z of [-1.04, 0.46]) {
    const upper = z > 0 ? 2.16 : 1.96
    m.box(0, upper - 0.085, z, 4.11, 0.155, 0.13, beam, 'outsidewood')
    for (const x of [-1.88, 1.88]) {
      m.box(x, 0.316, z, 0.305, 0.45, 0.29, '#a79e89', 'stone')
      m.box(x, 0.53, z, 0.34, 0.092, 0.325, '#baaf94', 'stone')
      m.box(x, (upper + 0.53) / 2, z, 0.126, upper - 0.53, 0.132, post, 'outsidewood')
      m.beam([x, upper - 0.54, z], [x - Math.sign(x) * 0.46, upper - 0.11, z], 0.081, 0.076, beam, 'outsidewood')
    }
  }
  for (const x of [-1.88, 0, 1.88]) {
    m.beam([x, 1.98, -1.1], [x, 2.56, -0.48], 0.096, 0.084, beam, 'outsidewood')
    m.beam([x, 2.56, -0.48], [x, 2.14, 0.62], 0.096, 0.084, beam, 'outsidewood')
    m.beam([x, 1.98, -1.1], [x, 2.09, 0.54], 0.10, 0.10, post, 'outsidewood')
    m.rod([x, 2.035, -0.48], [x, 2.55, -0.48], 0.05, beam, 'outsidewood')
  }
  m.rod([-2.21, 1.935, -1.28], [2.21, 1.915, -1.28], 0.063, '#72867e', 'zinc', 10)
  m.rod([-2.05, 1.90, -1.28], [-2.05, 0.137, -1.28], 0.049, '#778781', 'zinc', 10)
  for (const y of [0.42, 1.52]) m.box(-2.05, y, -1.26, 0.15, 0.04, 0.14, '#746f60', 'iron')
}

export function washhouse(m, ledger) {
  const x = -26.7, z = bank(x, 1) + 3.55, y = ground(x, z) + 0.085
  const az = tangent(xx => bank(xx, 1), x)
  m.at(x, y, z, az, a => {
    a.box(0, -0.055, 0.12, 4.83, 0.31, 2.97, '#a89f88', 'stone')
    a.box(0, 0.104, 0.12, 4.88, 0.072, 3.01, '#c2b9a0', 'pave')
    timberShelter(a)
    springBasin(a)
    a.at(1.94, 0, 1.17, -0.22, b => willowBasket(b, 0, 0))
    a.box(-2.05, 0.34, 0.88, 0.55, 0.095, 0.65, '#a38868', 'wood')
    for (const dx of [-0.17, 0.17]) a.box(-2.05 + dx, 0.23, 0.88, 0.07, 0.22, 0.52, '#8a775f', 'wood')
    a.box(-2.03, 0.412, 0.82, 0.19, 0.054, 0.13, '#d5c89e', 'inner')
    // A short line on the sunny apron leaves the working side of the trough clear.
    const height = xx => 1.66 + 0.087 * (xx - 1.2) ** 2 + 0.031 * xx
    const lip = 1.53
    for (const xx of [0.26, 2.22]) {
      a.box(xx, 0.195, lip, 0.21, 0.36, 0.22, '#a59b82', 'stone')
      a.rod([xx, 0.33, lip], [xx, height(xx) + 0.066, lip], 0.048, '#968567', 'outsidewood', 8, 0.038)
    }
    for (let i = 0; i < 7; i++) {
      const lo = mix(0.26, 2.22, i / 7), hi = mix(0.26, 2.22, (i + 1) / 7)
      a.rod([lo,height(lo),lip], [hi,height(hi),lip], 0.012, '#9a937a', 'wood', 5)
    }
    linen(a, 0.46, 0.76, 0.86, lip, height, '#e0d3b5', '#a4877f')
    linen(a, 1.45, 0.51, 0.67, lip, height, '#a7b6b3', '#818e8c')
    a.rod([1.44, 2.33, -0.35], [1.44, 1.92, -0.35], 0.013, '#736b56', 'brass', 6)
    a.lathe(1.44, 1.67, -0.35, [[0, 0.025],[0.045, 0.074],[0.123, 0.058],[0.15, 0.033]], '#c9bb94', 'lamp', 12)
    a.lathe(1.44, 1.80, -0.35, [[0,0.148],[0.032,0.147],[0.08,0.062],[0.123,0.032]], '#657f75','zinc',14)
  })
  const pathZ = z + 0.72, entrance = x + 2.37, road = linksX(-23.1, pathZ)
  for (let i = 0; i < 4; i++) {
    const xx = mix(entrance, road, (i + 0.5) / 4)
    m.at(xx, ground(xx, pathZ) + 0.081, pathZ, az - 0.1, p =>
      p.box(0, 0, 0, (road - entrance) / 4 + 0.06, 0.085, 1.04, '#b9ad94', 'pave'))
  }
  ledger.shadows.push([x, y - 0.058, z, 6.2, 3.75, az])
}
