import { worktable } from './parts.js'
import { counterGlow, lantern, soffitGlow, wallGlow } from './lamplight.js'

const wicker = '#b49462'
function basket(m, x, y, z, r, height) {
  m.lathe(
    x,
    y,
    z,
    [
      [0, r * 0.65],
      [height * 0.12, r * 0.74],
      [height * 0.8, r],
      [height, r * 0.97],
      [height, r * 0.86],
      [height * 0.67, r * 0.84],
    ],
    wicker,
    'wood',
    12,
  )
  for (const t of [0.3, 0.58, 0.88])
    m.lathe(
      x,
      y,
      z,
      [
        [height * t, r * (0.7 + 0.31 * t)],
        [height * t + 0.023, r * (0.72 + 0.31 * t)],
      ],
      '#cfac76',
      'wood',
      12,
    )
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4,
      p = (radius, h) => [x + radius * Math.cos(a), y + h, z + radius * Math.sin(a)]
    m.beam(p(r * 0.7, 0.02), p(r * 0.99, height), 0.018, 0.017, '#97764d', 'wood')
  }
  for (let i = 0; i < 7; i++) {
    const p = (j) => [
      x + r * 0.88 * Math.cos((j * Math.PI) / 7),
      y + height + r * 0.73 * Math.sin((j * Math.PI) / 7),
      z,
    ]
    m.rod(p(i), p(i + 1), 0.016, '#a98c5e', 'wood', 5)
  }
}
function crocks(m, x, y, z, r, h, glaze) {
  m.lathe(
    x,
    y,
    z,
    [
      [0, 0.62 * r],
      [0.08 * h, 0.78 * r],
      [0.44 * h, r],
      [0.66 * h, r * 0.91],
      [0.8 * h, 0.54 * r],
      [0.95 * h, 0.52 * r],
      [h, 0.64 * r],
      [h, r * 0.43],
      [0.89 * h, r * 0.43],
    ],
    glaze,
    'ceramic',
    12,
  )
  m.ring(x + r * 0.87, y + h * 0.56, z, (0.105 * h) / 0.38, (0.075 * h) / 0.38, 0.03, glaze, 'ceramic', 9)
}
function ticket(m, x, y, z) {
  m.beam([x, y - 0.06, z - 0.03], [x, y + 0.11, z], 0.022, 0.025, '#8f7252', 'wood')
  m.box(x, y + 0.16, z, 0.19, 0.13, 0.014, '#e0d1a5', 'paper')
  for (const s of [-1, 1]) m.box(x + s * 0.033, y + 0.16, z + 0.01, 0.017, 0.048, 0.008, '#695a42', 'inner')
}
function onionBraids(m, outerPost, postZ, pitch) {
  const arm = Math.min(0.9, pitch * 0.32),
    y = 2.46,
    z = postZ - 0.09
  m.beam([outerPost, y, postZ], [outerPost + arm, y, z], 0.064, 0.074, '#806b4c', 'wood')
  m.beam([outerPost, y - 0.31, postZ], [outerPost + arm * 0.62, y, z], 0.043, 0.054, '#806b4c', 'wood')
  for (let i = 0; i < 2; i++) {
    const x = outerPost + arm * (0.55 + i * 0.39),
      length = 0.7 - i * 0.13
    m.rod([x, y, z], [x + 0.026, y - length, z], 0.023, '#a29061', 'cloth', 6)
    for (let j = 0; j < 6; j++) {
      const u = x + (j % 2 ? 0.071 : -0.065) * (1 - 0.085 * j),
        h = y - 0.2 - (j * (length - 0.19)) / 6
      m.lathe(
        u,
        h,
        z + 0.015,
        [
          [0, 0.014],
          [0.024, 0.062],
          [0.079, 0.084],
          [0.12, 0.061],
          [0.155, 0.022],
          [0.18, 0.013],
        ],
        i ? '#b47f59' : '#d4c298',
        'inner',
        8,
      )
    }
  }
}

function pottersBarrow(m, x, z) {
  m.at(x, 0.12, z, -0.27, (a) => {
    // The axle carries the low end; the handles rest on two trestle feet by the stall.
    a.rod([-0.36, 0.2, -0.05], [-0.36, 0.2, 0.43], 0.03, '#727465', 'iron', 7)
    for (const v of [-0.06, 0.43]) {
      a.ring(-0.36, 0.2, v, 0.203, 0.161, 0.046, '#746d54', 'iron', 12)
      for (let i = 0; i < 3; i++) {
        const t = (i * Math.PI) / 3,
          u = 0.167 * Math.cos(t),
          h = 0.167 * Math.sin(t)
        a.beam([-0.36 - u, 0.2 - h, v], [-0.36 + u, 0.2 + h, v], 0.029, 0.027, '#987e59', 'wood')
      }
    }
    for (const v of [0, 0.36]) {
      a.beam([-0.43, 0.32, v], [0.67, 0.46, v], 0.054, 0.062, '#8d7653', 'wood')
      a.beam([0.32, 0.012, v], [0.25, 0.39, v], 0.056, 0.066, '#8d7653', 'wood')
    }
    a.box(-0.03, 0.38, 0.18, 0.8, 0.075, 0.46, '#a89068', 'wood')
    for (const v of [-0.042, 0.402]) a.box(-0.03, 0.456, v, 0.82, 0.14, 0.036, '#b49b73', 'wood')
    for (const u of [-0.43, 0.37]) a.box(u, 0.456, 0.18, 0.042, 0.14, 0.43, '#a18661', 'wood')
    crocks(a, -0.2, 0.418, 0.16, 0.119, 0.34, '#b67c57')
    crocks(a, 0.085, 0.418, 0.22, 0.142, 0.28, '#84a49a')
  })
}

export function marketGoods(m, { d, pitch, post, curb }, lights) {
  const left = -pitch,
    right = pitch,
    leftZ = d * 0.13,
    rightZ = d * 0.03
  const r = Math.min(0.28, pitch * 0.15)
  onionBraids(m, -pitch * 1.5, post, pitch)
  pottersBarrow(m, right + pitch * 0.13, curb - 0.63)
  // Stock spills out around two front tables; the middle bay stays clear at floor level.
  for (const [x, z, fruit] of [
    [left + pitch * 0.31, leftZ + 0.59, '#a47949'],
    [right + pitch * 0.23, rightZ + 0.56, '#9d8254'],
  ]) {
    basket(m, x, 0.12, z, r, 0.31)
    for (let i = 0; i < 6; i++) {
      const t = i * 2.4,
        xx = x + Math.cos(t) * r * 0.54,
        zz = z + Math.sin(t) * r * 0.5
      m.lathe(
        xx,
        0.34,
        zz,
        [
          [0, 0.05],
          [0.06, 0.083],
          [0.12, 0.064],
          [0.145, 0.02],
        ],
        fruit,
        'paint',
        7,
      )
    }
  }
  const rear = -post + 0.49,
    x = -pitch * 0.69,
    cheeseW = Math.min(1.79, pitch * 0.66)
  worktable(m, x, 0.12, rear, cheeseW, 0.68, 0.83, '#957951')
  for (const side of [-1, 1]) {
    m.box(x + side * (cheeseW / 2 - 0.055), 1.22, rear - 0.3, 0.075, 2.2, 0.085, '#826e51', 'wood')
    m.beam(
      [x + side * cheeseW * 0.47, 2.26, rear - 0.33],
      [x + side * cheeseW * 0.47, 2.12, rear + 0.39],
      0.06,
      0.06,
      '#826e51',
      'wood',
    )
  }
  m.box(x, 2.3, rear - 0.3, cheeseW + 0.09, 0.085, 0.08, '#826e51', 'wood')
  for (let i = 0; i < 5; i++) {
    const a = x - cheeseW / 2 + (i * cheeseW) / 5,
      b = a + cheeseW / 5
    m.quad(
      [a, 2.13, rear + 0.4],
      [b, 2.13, rear + 0.4],
      [b, 2.32, rear - 0.35],
      [a, 2.32, rear - 0.35],
      i % 2 ? '#9f7359' : '#c9af85',
      'linen',
    )
  }
  for (let i = 0; i < 3; i++) {
    const xx = x + (i - 1) * cheeseW * 0.25,
      radius = Math.min(0.17, cheeseW * 0.13)
    m.disk(xx, 1.01, rear, radius, 0.12, '#d8af69', 'inner', 12)
    if (i !== 1) m.disk(xx - 0.016, 1.11, rear + 0.015, radius * 0.86, 0.09, '#d4ba85', 'inner', 12)
  }
  ticket(m, x + cheeseW * 0.24, 1.0, rear + 0.22)
  m.box(x, 1.48, rear - 0.3, cheeseW * 0.9, 0.44, 0.04, '#a18760', 'wood')
  wallGlow(m, x, 1.48, rear - 0.277, cheeseW * 0.85, 0.43, '#a88354')
  const shelfX = right + pitch * 0.09,
    shelfW = pitch * 0.68,
    shelfZ = -post + 0.31
  for (const s of [-1, 1])
    m.box(shelfX + s * (shelfW / 2 - 0.05), 0.88, shelfZ, 0.1, 1.52, 0.17, '#7a6550', 'wood')
  for (const y of [0.48, 0.96, 1.42]) m.box(shelfX, y, shelfZ, shelfW, 0.073, 0.42, '#ad8964', 'wood')
  for (let i = 0; i < 4; i++) {
    const xx = shelfX + (i - 1.5) * shelfW * 0.23
    crocks(m, xx, 1.0, shelfZ, 0.12, 0.26 + (i % 2) * 0.1, ['#be8862', '#80978e', '#c5a77d', '#9a7464'][i])
    m.box(xx, 0.55, shelfZ, 0.23, 0.075, 0.28, i % 2 ? '#aa806c' : '#c3b69a', 'linen')
  }
  for (let i = 0; i < 3; i++)
    crocks(
      m,
      right + (i - 1) * pitch * 0.17,
      0.98,
      rightZ - 0.27,
      0.135,
      0.31 + 0.075 * (i % 2),
      ['#c89467', '#698d85', '#b4a27f'][i],
    )
  ticket(m, left - pitch * 0.28, 1.01, leftZ + 0.34)
  ticket(m, right + pitch * 0.21, 0.99, rightZ + 0.31)
  for (let i = 0; i < 3; i++) {
    const xx = left + (i - 1) * pitch * 0.2
    m.lathe(
      xx,
      0.98,
      leftZ - 0.29,
      [
        [0, 0.13],
        [0.06, 0.154],
        [0.13, 0.13],
        [0.18, 0.064],
        [0.2, 0.01],
      ],
      '#b98955',
      'inner',
      9,
    )
  }
  for (const fixture of lights) {
    const [u, , v] = fixture.position
    let ceiling = 3.2
    if (fixture.name === 'cheese') {
      ceiling = 2.22
      m.beam([x, ceiling, rear - 0.28], [u, ceiling, v], 0.06, 0.07, '#7c654c', 'wood')
    } else {
      const fromX = fixture.name === 'entry' ? pitch / 2 : u
      m.beam([fromX, ceiling, post], [u, ceiling, v], 0.08, 0.09, '#626b56', 'iron')
    }
    lantern(
      m,
      fixture,
      ceiling,
      fixture.name === 'pottery' ? '#8d7760' : '#667462',
      fixture.name === 'entry' ? 1.05 : 1.29,
    )
  }
  // From the square the vertical table fronts and roof lining catch more light than the floor.
  const eave = d / 2 + 0.07,
    monitor = d * 0.115
  const lining = (z) => 3.15 + (eave - z) / (eave - monitor)
  for (const [centre, tableZ, width, tone] of [
    [left, leftZ, pitch * 0.76, '#bf885b'],
    [right, rightZ, pitch * 0.73, '#a39569'],
  ]) {
    const a = centre - 0.02,
      b = centre + width * 0.43,
      face = tableZ + 0.423
    m.box((a + b) / 2, 0.825, face, b - a, 0.25, 0.028, '#a1825d', 'outsidewood')
    wallGlow(m, (a + b) / 2, 0.825, face + 0.014, b - a, 0.245, tone)
    const near = post + 0.12,
      far = monitor + 0.09
    soffitGlow(m, centre, pitch * 0.91, near, lining(near), far, lining(far), '#897455')
    wallGlow(m, centre, 3.25, post + 0.11, pitch * 0.81, 0.17, '#92805b')
  }
  counterGlow(m, left, 0.12, Math.min(curb - 0.74, leftZ + 0.48), Math.min(pitch * 0.92, 2.58), 1.42, '#b59668')
  counterGlow(m, right, 0.12, rightZ + 0.53, Math.min(pitch * 0.89, 2.41), 1.58, '#b49a71')
  counterGlow(m, 0, 0.12, curb - 0.95, Math.min(1.74, pitch * 0.79), 0.63, '#9b8058')
  counterGlow(m, left, 0.98, leftZ, pitch * 0.73, 0.82)
  counterGlow(m, right, 0.98, rightZ, pitch * 0.7, 0.83)
  counterGlow(m, x, 0.95, rear, cheeseW, 0.65)
}
