import { TAU, random, tint } from './model.js'

const bookColors = ['#744c46', '#355b57', '#ab8754', '#66576a', '#364958', '#ab654a', '#a1a08a', '#657d78']
export function books(m, x, y, z, length, seed = 1, scale = 1) {
  const r = random(seed)
  let u = 0
  while (u < length - 0.065) {
    const w = (0.055 + r() * 0.075) * scale,
      h = (0.24 + r() * 0.15) * scale,
      d = (0.2 + r() * 0.07) * scale
    if (u + w > length) break
    const c = bookColors[Math.floor(r() * bookColors.length)]
    m.box(x + u + w / 2, y + h / 2, z, w, h, d, c, 'inner')
    if (r() > 0.32) {
      for (const a of [0.16, 0.81])
        m.box(x + u + w / 2, y + h * a, z + d / 2 + 0.002, w * 0.78, 0.009 * scale, 0.007, '#d9bd84', 'brass')
    }
    u += w + 0.009 * scale
  }
}
export function bookStack(m, x, y, z, n = 3) {
  for (let i = 0; i < n; i++)
    m.at(x, y + 0.031 + i * 0.067, z, i * 0.115 - 0.15, (a) => {
      a.box(0, 0, 0, 0.38, 0.047, 0.26, '#e0cdb0', 'paper')
      for (const h of [-0.027, 0.027])
        a.box(0, h, 0.002, 0.4, 0.014, 0.273, bookColors[(i * 3 + 2) % 8], 'inner')
    })
}
export function leaves(m, x, y, z, size, seed = 2, flower = false) {
  const rand = random(seed * 23 + 8),
    count = flower ? 7 : 9
  for (let stem = 0; stem < count; stem++) {
    const ang = ((stem + 0.4 * rand()) * TAU) / count,
      dx = Math.cos(ang),
      dz = Math.sin(ang),
      reach = (0.13 + 0.23 * rand()) * size,
      h = (0.28 + 0.42 * rand()) * size
    const end = [x + dx * reach, y + h, z + dz * reach],
      joint = [x + dx * reach * 0.52, y + h * 0.67, z + dz * reach * 0.52]
    m.beam([x, y, z], joint, 0.012 * size, 0.012 * size, '#78866a', 'grass')
    m.beam(joint, end, 0.009 * size, 0.009 * size, '#819173', 'grass')
    for (let j = 0; j < 3; j++) {
      const t = 0.38 + j * 0.21,
        bx = x + (end[0] - x) * t,
        by = y + h * t,
        bz = z + (end[2] - z) * t,
        a = ang + (j % 2 ? -0.78 : 0.71),
        vx = Math.cos(a),
        vz = Math.sin(a),
        length = (0.16 + 0.14 * rand()) * size,
        width = length * (flower ? 0.38 : 0.25),
        c = ['#5e7967', '#739078', '#829875', '#537766'][(stem + j) % 4]
      const P = (u, side) => {
        const spread = Math.sin(u * Math.PI) * width * side
        return [
          bx + vx * u * length - vz * spread,
          by + length * (0.37 * Math.sin(u * Math.PI) + u * 0.19) - Math.abs(side) * width * 0.23,
          bz + vz * u * length + vx * spread,
        ]
      }
      for (let k = 0; k < 3; k++) {
        const u = k / 3,
          v = (k + 1) / 3
        m.quad(P(u, -1), P(v, -1), P(v, 0), P(u, 0), c, 'grass')
        m.quad(P(u, 0), P(v, 0), P(v, 1), P(u, 1), tint(c, 1.12), 'grass')
      }
    }
    if (flower && stem % 2 === 0) {
      for (let j = 0; j < 4; j++) {
        const a = (j * TAU) / 4,
          fx = end[0] + Math.cos(a) * 0.044 * size,
          fz = end[2] + Math.sin(a) * 0.044 * size,
          fy = end[1] + 0.018 * size * (j % 2)
        for (let k = 0; k < 5; k++) {
          const q = (k * TAU) / 5,
            r = 0.049 * size,
            p = (angle, len, up) => [fx + Math.cos(angle) * len, fy + up, fz + Math.sin(angle) * len]
          m.quad(
            [fx, fy, fz],
            p(q - 0.43, r * 0.64, 0.012 * size),
            p(q, r, 0.017 * size),
            p(q + 0.43, r * 0.64, 0.012 * size),
            stem % 4 ? '#bc8285' : '#dca292',
            'petal',
          )
        }
      }
    }
  }
}
export function pot(m, x, y, z, size = 1, seed = 1, flow = false) {
  const h = size * 0.39,
    r = size * 0.24
  m.lathe(
    x,
    y,
    z,
    [
      [0, r * 0.64],
      [0.03 * size, r * 0.69],
      [h * 0.85, r * 0.96],
      [h * 0.87, r * 1.04],
      [h, r],
      [h, r * 0.83],
      [h * 0.92, r * 0.8],
    ],
    ['#a06e54', '#97745e', '#6a7971', '#a47c60'][seed % 4],
    seed % 4 === 2 ? 'ceramic' : 'plaster',
    16,
  )
  m.disk(x, y + h * 0.92, z, r * 0.83, 0.025, '#4e4738', 'inner', 10)
  leaves(m, x, y + h * 0.92, z, size, seed, flow)
}
export function planter(m, x, y, z, w, seed) {
  m.box(x, y + 0.115, z, w, 0.23, 0.32, '#915f4a', 'wood')
  m.box(x, y + 0.23, z, w + 0.055, 0.06, 0.37, '#aa795c', 'wood')
  m.box(x, y + 0.255, z, w - 0.045, 0.018, 0.28, '#514d3b', 'inner')
  for (let i = 0; i < Math.round(w / 0.32); i++)
    leaves(m, x - w * 0.38 + i * 0.31, y + 0.25, z, 0.42, seed + i, true)
}
export function cafeTable(m, x, y, z, r = 0.4) {
  m.lathe(
    x,
    y,
    z,
    [
      [0, 0.27],
      [0.045, 0.27],
      [0.1, 0.12],
      [0.16, 0.057],
      [0.56, 0.046],
      [0.62, 0.14],
    ],
    '#394b45',
    'iron',
    10,
  )
  m.disk(x, y + 0.66, z, r, 0.073, '#a8805f', 'wood', 20)
}
export function chair(m, x, y, z, rot = 0) {
  m.at(x, y, z, rot, (a) => {
    for (const xx of [-0.145, 0.145])
      for (const zz of [-0.145, 0.145])
        a.rod([xx * 1.18, 0, zz * 1.18], [xx, 0.43, zz], 0.022, '#584b3c', 'wood', 6)
    a.disk(0, 0.43, 0, 0.229, 0.065, '#a8845f', 'wood', 14)
    for (const xx of [-0.15, 0.15])
      a.rod([xx, 0.44, -0.13], [xx * 0.92, 0.81, -0.19], 0.022, '#645441', 'wood', 7)
    a.box(0, 0.73, -0.17, 0.32, 0.095, 0.036, '#ab8e67', 'wood')
  })
}
export function cup(m, x, y, z, s = 1) {
  m.disk(x, y + 0.012 * s, z, 0.106 * s, 0.022 * s, '#e7d9bd', 'inner', 12)
  m.lathe(
    x,
    y + 0.018 * s,
    z,
    [
      [0, 0.046 * s],
      [0.02 * s, 0.061 * s],
      [0.113 * s, 0.074 * s],
      [0.113 * s, 0.056 * s],
      [0.085 * s, 0.054 * s],
    ],
    '#eee2c9',
    'inner',
    12,
  )
  m.disk(x, y + 0.1 * s, z, 0.055 * s, 0.012 * s, '#584033', 'inner', 10)
  m.ring(x + 0.073 * s, y + 0.082 * s, z, 0.038 * s, 0.022 * s, 0.02 * s, '#eee2c9', 'inner', 10)
}
export function bench(m, x, y, z, angle = 0, w = 1.6) {
  m.at(x, y, z, angle, (a) => {
    for (const xx of [-w * 0.35, w * 0.35]) {
      a.beam([xx, 0.05, -0.22], [xx, 0.47, 0.12], 0.075, 0.08, '#43574f', 'iron')
      a.beam([xx, 0.02, 0.24], [xx, 0.49, -0.16], 0.075, 0.08, '#43574f', 'iron')
      a.beam([xx, 0.36, -0.14], [xx, 0.91, -0.26], 0.055, 0.065, '#43574f', 'iron')
    }
    for (let i = 0; i < 4; i++) a.box(0, 0.46, -0.16 + i * 0.11, w, 0.06, 0.088, '#aa825a', 'outsidewood')
    for (let i = 0; i < 3; i++)
      a.box(0, 0.64 + i * 0.105, -0.22 - i * 0.018, w, 0.07, 0.055, '#a88260', 'outsidewood')
  })
}
export function bike(m, x, y, z, angle = 0) {
  m.at(x, y, z, angle, (a) => {
    for (const xx of [-0.43, 0.43]) {
      a.ring(xx, 0.34, 0, 0.327, 0.288, 0.055, '#434746', 'iron', 20)
      a.ring(xx, 0.34, 0, 0.289, 0.277, 0.025, '#b8b4a6', 'iron', 18)
      for (let j = 0; j < 8; j++) {
        const t = (j * TAU) / 8
        a.rod(
          [xx, 0.34, 0],
          [xx + 0.28 * Math.cos(t), 0.34 + 0.28 * Math.sin(t), 0],
          0.008,
          '#acada3',
          'iron',
          4,
        )
      }
    }
    for (const [p, q] of [
      [
        [-0.43, 0.34, 0],
        [-0.14, 0.68, 0],
      ],
      [
        [-0.14, 0.68, 0],
        [0.02, 0.32, 0],
      ],
      [
        [0.02, 0.32, 0],
        [-0.43, 0.34, 0],
      ],
      [
        [-0.14, 0.68, 0],
        [0.32, 0.67, 0],
      ],
      [
        [0.02, 0.32, 0],
        [0.32, 0.67, 0],
      ],
      [
        [0.43, 0.34, 0],
        [0.3, 0.79, 0],
      ],
    ])
      a.rod(p, q, 0.024, '#567c72', 'iron', 6)
    a.box(-0.15, 0.74, 0, 0.2, 0.055, 0.14, '#664b3a', 'wood')
    a.rod([0.31, 0.79, -0.16], [0.31, 0.79, 0.16], 0.026, '#797d74', 'iron', 6)
    a.box(0.42, 0.69, 0, 0.25, 0.19, 0.245, '#ae9067', 'wood')
  })
}
export function barrel(m, x, y, z, s = 1) {
  m.lathe(
    x,
    y,
    z,
    [
      [0, 0.24 * s],
      [0.08 * s, 0.27 * s],
      [0.33 * s, 0.31 * s],
      [0.58 * s, 0.28 * s],
      [0.65 * s, 0.25 * s],
      [0.65 * s, 0],
    ],
    '#9b7759',
    'wood',
    12,
  )
  for (const h of [0.11, 0.51])
    m.disk(x, y + h * s, z, (h < 0.2 ? 0.284 : 0.294) * s, 0.04 * s, '#595e56', 'iron', 12)
}
export function crate(m, x, y, z, s = 1) {
  m.box(x, y + 0.21 * s, z, 0.7 * s, 0.42 * s, 0.49 * s, '#ae8964', 'wood')
  for (const xx of [-0.3, 0.3])
    m.box(x + xx * s, y + 0.21 * s, z + 0.26 * s, 0.071 * s, 0.44 * s, 0.04 * s, '#c29970', 'wood')
  for (const h of [0.08, 0.35])
    m.box(x, y + h * s, z + 0.265 * s, 0.66 * s, 0.055 * s, 0.04 * s, '#bf9870', 'wood')
}
export function lamp(m, x, y, z, registrar, h = 2.72) {
  const iron = '#455752'
  m.lathe(
    x,
    y,
    z,
    [
      [0, 0.16],
      [0.09, 0.175],
      [0.13, 0.13],
      [0.26, 0.105],
      [0.34, 0.078],
      [h - 0.54, 0.05],
      [h - 0.48, 0.105],
      [h - 0.39, 0.125],
    ],
    iron,
    'iron',
    10,
  )
  m.lathe(
    x,
    y,
    z,
    [
      [h - 0.41, 0.123],
      [h - 0.13, 0.174],
      [h - 0.08, 0.15],
    ],
    '#f2d39a',
    'lamp',
    6,
  )
  for (let k = 0; k < 6; k++) {
    const a = (k * TAU) / 6
    m.rod(
      [x + 0.124 * Math.sin(a), y + h - 0.41, z + 0.124 * Math.cos(a)],
      [x + 0.174 * Math.sin(a), y + h - 0.11, z + 0.174 * Math.cos(a)],
      0.014,
      iron,
      'iron',
      5,
    )
  }
  m.lathe(
    x,
    y,
    z,
    [
      [h - 0.12, 0.203],
      [h - 0.08, 0.203],
      [h + 0.065, 0.062],
      [h + 0.095, 0.042],
      [h + 0.13, 0],
    ],
    iron,
    'iron',
    6,
  )
  registrar?.(x, y, z, h)
}
export function fence(m, a, b, h = 0.85, color = '#66746b') {
  const L = Math.hypot(b[0] - a[0], b[2] - a[2]),
    n = Math.ceil(L / 1.65)
  for (let i = 0; i <= n; i++) {
    const t = i / n,
      x = a[0] + (b[0] - a[0]) * t,
      y = a[1] + (b[1] - a[1]) * t,
      z = a[2] + (b[2] - a[2]) * t
    m.lathe(
      x,
      y,
      z,
      [
        [0, 0.051],
        [h - 0.04, 0.042],
        [h, 0.067],
        [h + 0.07, 0.018],
      ],
      color,
      'iron',
      7,
    )
  }
  for (const v of [0.34, h - 0.13])
    m.rod([a[0], a[1] + v, a[2]], [b[0], b[1] + v, b[2]], 0.03, color, 'iron', 6)
}
