import { worktable } from './parts.js'

const iron = '#485e58',
  oak = '#977554',
  paper = '#ead9b1'

// Two relief prints share the same size. The second block has a different subject and a second ink.
function impression(m, width, height, reed) {
  const point = (x, y, z) => [x * width, y * height, z]
  const shape = (points, colour, z) =>
    m.extrusion(
      points.map(([x, y]) => [width * x, height * y]),
      z,
      z + 0.0015,
      colour,
      'paper',
    )
  m.quad(point(-0.5, 0, 0), point(0.5, 0, 0), point(0.5, 1, 0), point(-0.5, 1, 0), paper, 'paper')
  if (reed) {
    shape(
      [
        [-0.34, 0.17],
        [0.28, 0.21],
        [0.36, 0.31],
        [-0.11, 0.27],
      ],
      '#a86f54',
      0.004,
    )
    for (let i = 0; i < 3; i++) {
      const x = -0.2 + i * 0.17,
        top = [0.7, 0.83, 0.67][i]
      shape(
        [
          [x, 0.23],
          [x + 0.025, 0.23],
          [x + 0.09, top],
          [x + 0.07, top],
        ],
        iron,
        0.008,
      )
      shape(
        [
          [x + 0.055, top - 0.18],
          [x - 0.08, top - 0.11],
          [x - 0.12, top + 0.005],
          [x - 0.03, top - 0.035],
        ],
        '#677e67',
        0.011,
      )
      shape(
        [
          [x + 0.067, top - 0.09],
          [x + 0.14, top + 0.09],
          [x + 0.18, top + 0.11],
          [x + 0.15, top - 0.018],
        ],
        iron,
        0.013,
      )
    }
  } else {
    shape(
      [
        [-0.39, 0.32],
        [-0.39, 0.58],
        [-0.22, 0.66],
        [-0.1, 0.61],
        [0.12, 0.77],
        [0.39, 0.68],
        [0.39, 0.45],
        [0.11, 0.47],
        [-0.14, 0.37],
      ],
      '#7f9080',
      0.004,
    )
    shape(
      [
        [-0.39, 0.15],
        [-0.39, 0.33],
        [-0.12, 0.39],
        [0.17, 0.38],
        [0.39, 0.46],
        [0.39, 0.33],
        [0.09, 0.29],
        [-0.08, 0.25],
      ],
      '#3d615b',
      0.008,
    )
    shape(
      [
        [-0.32, 0.43],
        [-0.31, 0.52],
        [0.24, 0.58],
        [0.27, 0.53],
        [0.16, 0.51],
        [0.13, 0.44],
        [0.1, 0.44],
        [0.09, 0.5],
        [-0.1, 0.48],
        [-0.14, 0.4],
        [-0.18, 0.4],
        [-0.18, 0.47],
      ],
      iron,
      0.012,
    )
  }
  m.box(width * 0.31, height * 0.095, 0.008, width * 0.075, height * 0.043, 0.008, '#a5664e', 'paint')
}

export function printRack(m, x, floor, z, width, yaw = 0) {
  m.at(x, floor, z, yaw, (a) => {
    for (const side of [-1, 1]) {
      const u = side * width * 0.45
      a.beam([u, 0, 0.28], [u, 1.64, -0.18], 0.067, 0.072, oak, 'wood')
      a.beam([u, 0, -0.37], [u, 1.28, -0.08], 0.052, 0.063, oak, 'wood')
    }
    for (let i = 0; i < 2; i++) {
      const h = 0.31 + 0.44 * i,
        depth = 0.28 - h * 0.28,
        shift = (i - 0.5) * width * 0.16
      a.at(shift, h, depth + 0.026, 0, (b) => impression(b, width * 0.77, 0.73, i === 0), -0.27)
      a.box(0, h, depth, width, 0.057, 0.15, oak, 'wood')
      a.box(0, h + 0.036, depth + 0.079, width, 0.081, 0.031, '#b49161', 'wood')
    }
    a.box(0, 1.59, -0.16, width, 0.079, 0.067, oak, 'wood')
  })
}

// A shallow proofing case lets the visitor compare an inked block with its impression.
export function proofCase(m, x, floor, z) {
  m.at(x, floor, z, -0.21, (a) => {
    worktable(a, 0, 0, 0, 1.25, 0.54, 0.79, oak)
    a.at(
      0,
      0.82,
      0.18,
      0,
      (tray) => {
        tray.box(0, 0.22, -0.043, 1.22, 0.49, 0.075, '#a28a6a', 'wood')
        tray.box(-0.27, 0.219, 0.005, 0.44, 0.39, 0.028, '#776855', 'wood')
        for (const s of [-1, 0, 1])
          tray.beam(
            [-0.41, 0.13 + s * 0.06, 0.025],
            [-0.12, 0.23 + s * 0.06, 0.025],
            0.016,
            0.019,
            '#a08e6f',
            'wood',
          )
        tray.at(0.28, 0.012, 0.005, 0, (face) => impression(face, 0.45, 0.42, false))
        tray.quad(
          [-0.6, -0.015, 0.056],
          [0.6, -0.015, 0.056],
          [0.6, 0.46, 0.056],
          [-0.6, 0.46, 0.056],
          '#b3c7bc',
          'greenGlass',
        )
        for (const u of [-0.6, 0.6]) tray.box(u, 0.22, 0.043, 0.035, 0.49, 0.049, iron, 'brass')
      },
      -0.97,
    )
  })
}

export function dryingLine(m, x, y, z, span) {
  m.rod([x - span / 2, y, z], [x + span / 2, y, z], 0.016, '#b6a282', 'cloth', 6)
  for (let i = 0; i < 3; i++) {
    const xx = x + (i - 1) * span * 0.306,
      width = span * 0.245,
      h = 0.59 + 0.07 * (i % 2)
    // The ink faces uphill and the paper backs can be seen from the lower courtyard.
    m.at(xx, y - h, z - 0.005, Math.PI + (i - 1) * 0.055, (a) => impression(a, width, h, i === 1))
    for (const s of [-1, 1]) m.box(xx + s * width * 0.3, y - 0.009, z, 0.032, 0.078, 0.054, '#ab8764', 'wood')
  }
}

export function ceramic(m, x, y, z, r, h, tone, broad = false) {
  const profile = broad
    ? [
        [0, 0.42],
        [0.06, 0.51],
        [0.22, 0.8],
        [0.67, 1],
        [0.84, 1.04],
        [0.91, 1.02],
        [0.91, 0.91],
        [0.75, 0.89],
        [0.3, 0.6],
      ]
    : [
        [0, 0.5],
        [0.06, 0.55],
        [0.25, 0.86],
        [0.53, 1],
        [0.74, 0.79],
        [0.81, 0.44],
        [0.96, 0.38],
        [1, 0.47],
        [1, 0.32],
        [0.86, 0.32],
      ]
  m.lathe(
    x,
    y,
    z,
    profile.map(([v, u]) => [v * h, u * r]),
    tone,
    'ceramic',
    16,
  )
  const band = broad
    ? [
        [0.64, 0.992],
        [0.68, 1.012],
      ]
    : [
        [0.51, 1.002],
        [0.54, 1.006],
        [0.58, 0.972],
      ]
  m.lathe(
    x,
    y,
    z,
    band.map(([v, u]) => [v * h, u * r]),
    '#d3b687',
    'ceramic',
    16,
  )
}

// A pierced stoneware form. The offset eye goes all the way through the twisted shoulder.
export function piercedClay(m, x, y, z, scale, yaw) {
  m.at(x, y, z, yaw, (a) => {
    const sample = (i, eye, face) => {
      const t = (2 * Math.PI * i) / 18,
        s = Math.sin(t),
        c = Math.cos(t)
      const u = eye ? 0.07 + 0.1 * s + 0.22 * c : 0.12 * s + 0.44 * c * (1 - 0.18 * s)
      const v = eye ? 0.76 + 0.32 * s : 0.68 + 0.65 * s
      return [u * scale, v * scale, (face * (eye ? 0.095 : 0.165) + 0.095 * c * s) * scale]
    }
    for (let i = 0; i < 18; i++) {
      const outer = sample(i, false, 1),
        next = sample(i + 1, false, 1),
        inner = sample(i, true, 1),
        innerNext = sample(i + 1, true, 1)
      const back = sample(i, false, -1),
        backNext = sample(i + 1, false, -1),
        hole = sample(i, true, -1),
        holeNext = sample(i + 1, true, -1)
      a.quad(inner, outer, next, innerNext, '#b57452', 'ceramic')
      a.quad(holeNext, backNext, back, hole, '#a26e53', 'ceramic')
      a.quad(outer, back, backNext, next, '#ba8060', 'ceramic')
      a.quad(innerNext, holeNext, hole, inner, '#778d80', 'ceramic')
    }
    a.lathe(
      0,
      0,
      0,
      [
        [0, 0.24 * scale],
        [0.07 * scale, 0.26 * scale],
        [0.13 * scale, 0.19 * scale],
      ],
      '#a97354',
      'ceramic',
      12,
    )
  })
}

export function etchingPress(m, x, floor, z, width) {
  const top = floor + 0.78
  worktable(m, x, floor, z, width, 0.76, 0.78, oak)
  m.at(x, top, z, 0, (a) => {
    const bed = width * 0.94
    for (const v of [-0.257, 0.257]) {
      a.box(0, 0.046, v, bed, 0.092, 0.09, iron, 'iron')
      a.extrusion(
        [
          [-0.21, 0.08],
          [0.21, 0.08],
          [0.145, 0.52],
          [-0.145, 0.52],
        ],
        v - 0.034,
        v + 0.034,
        '#536b60',
        'iron',
      )
      a.rod([0, 0.49, v], [0, 0.63, v], 0.027, '#ac9570', 'brass', 7)
      a.beam([-0.1, 0.63, v], [0.1, 0.63, v], 0.026, 0.031, iron, 'iron')
    }
    a.box(-0.05, 0.164, 0, bed, 0.039, 0.47, '#a7987b', 'iron')
    for (const h of [0.101, 0.307])
      a.rod([0, h, -0.225], [0, h, 0.225], h < 0.2 ? 0.051 : 0.122, '#b1b1a0', 'zinc', 14)
    a.rod([0, 0.3, 0.26], [0, 0.3, 0.42], 0.041, '#b2a17e', 'brass', 8)
    a.ring(0, 0.3, 0.409, 0.275, 0.245, 0.049, iron, 'iron', 20)
    for (let i = 0; i < 5; i++) {
      const t = (i * Math.PI * 2) / 5
      a.beam([0, 0.3, 0.41], [0.249 * Math.cos(t), 0.3 + 0.249 * Math.sin(t), 0.41], 0.03, 0.029, iron, 'iron')
    }
    a.rod([0.23, 0.42, 0.41], [0.23, 0.42, 0.54], 0.027, oak, 'wood', 7)
    a.at(-bed * 0.27, 0.187, 0.21, -0.025, (b) => impression(b, bed * 0.35, 0.39, false), -Math.PI / 2)
    a.box(bed * 0.32, 0.198, 0.02, bed * 0.2, 0.033, 0.26, '#896d54', 'wood')
    a.rod([bed * 0.28, 0.27, -0.05], [bed * 0.38, 0.27, -0.05], 0.042, iron, 'iron', 8)
    a.beam([bed * 0.33, 0.28, -0.05], [bed * 0.33, 0.25, 0.13], 0.03, 0.032, oak, 'wood')
  })
}
