import { random, TAU } from './model.js'

export const floorY = 0.068
export const ovenX = -0.41
export function benchFor({ style, w, d }) {
  if (style === 'bindery') return { x: -0.47, z: 0.21, w: 1.83, d: 0.82, y: 0.884 }
  if (style === 'bakery') return { x: -0.53, z: 0.43, w: 1.9, d: 0.86, y: 0.878 }
  return { x: -w * 0.18, z: -d / 2 + 0.57, w: w * 0.51, d: 0.71, y: 0.874 }
}
const iron = '#454740',
  brass = '#91794e',
  oak = '#866745'
// Invert the lot's rotation so the bulb is centred on the existing cutaway point light.
export function workshopLampPosition({ angle = 0 }) {
  const c = Math.cos(angle),
    s = Math.sin(angle)
  return [-0.46 * c + 0.41 * s, 1.99, -0.46 * s - 0.41 * c]
}
function wallLamp(m, lot) {
  const { w, d, style } = lot,
    [x, y, z] = workshopLampPosition(lot)
  const bend = y + 0.55,
    pipe = style === 'boatshop' ? '#696554' : '#666154'
  const sideWall = style === 'bakery'
  const reach = sideWall ? x + w / 2 - 0.15 : z + d / 2 - (style === 'boatshop' ? 0.24 : 0.15)
  // The baker's arm is fixed to the tiled wall, clear of the stove breast and flue.
  m.at(x, bend, z, sideWall ? Math.PI / 2 : 0, (a) => {
    a.box(0, -0.113, -reach + 0.016, 0.132, 0.27, 0.047, '#656455', 'iron')
    for (const yy of [-0.2, -0.014])
      a.rod([0, yy, -reach + 0.037], [0, yy, -reach + 0.056], 0.015, brass, 'brass', 8)
    a.rod([0, -0.011, -reach + 0.041], [0, -0.011, -0.099], 0.019, pipe, 'iron', 9)
    a.rod([0, -0.218, -reach + 0.041], [0, -0.012, -reach + reach * 0.49], 0.012, pipe, 'iron', 7)
    for (let i = 0; i < 5; i++) {
      const end = (n) => [
        0,
        -0.11 + 0.1 * Math.cos((n * Math.PI) / 10),
        -0.1 + 0.1 * Math.sin((n * Math.PI) / 10),
      ]
      a.rod(end(i), end(i + 1), 0.019, pipe, 'iron', 9)
    }
  })
  m.rod([x, bend - 0.11, z], [x, y + 0.225, z], 0.015, '#48453a', 'iron', 8)
  m.lathe(
    x,
    y + 0.13,
    z,
    [
      [0, 0.042],
      [0.116, 0.046],
      [0.131, 0.054],
      [0.154, 0.041],
      [0.159, 0.019],
    ],
    brass,
    'brass',
    14,
  )
  const radius = style === 'boatshop' ? 0.161 : 0.22,
    col = style === 'bakery' ? '#52584c' : '#505e53'
  m.lathe(
    x,
    y + 0.095,
    z,
    [
      [0, radius],
      [0.013, radius + 0.008],
      [0.033, radius - 0.008],
      [0.116, 0.095],
      [0.157, 0.053],
      [0.158, 0.034],
    ],
    col,
    'iron',
    24,
  )
  // The turned-under rim, enamel lining and porcelain socket catch the work light separately.
  m.lathe(
    x,
    y + 0.096,
    z,
    [
      [0.101, 0.047],
      [0.077, 0.091],
      [0.017, radius - 0.02],
      [0, radius],
    ],
    '#c1b89b',
    'inner',
    24,
  )
  m.lathe(
    x,
    y - 0.091,
    z,
    [
      [0, 0.003],
      [0.012, 0.032],
      [0.047, 0.056],
      [0.082, 0.061],
      [0.122, 0.049],
      [0.161, 0.03],
      [0.234, 0.025],
    ],
    '#eddeb7',
    'lamp',
    14,
  )
  if (style === 'boatshop') {
    for (let i = 0; i < 6; i++) {
      const t = (i * TAU) / 6,
        p = (r, h) => [x + r * Math.cos(t), y + h, z + r * Math.sin(t)]
      m.rod(p(0.093, 0.119), p(0.082, -0.095), 0.007, iron, 'iron', 5)
      m.rod(p(0.082, -0.095), p(0.027, -0.119), 0.007, iron, 'iron', 5)
    }
    m.lathe(
      x,
      y - 0.098,
      z,
      [
        [0, 0.082],
        [0.009, 0.083],
      ],
      '#585a4e',
      'iron',
      14,
    )
  }
}
function smallWindow(m, x, y, w, h, boat) {
  m.at(x, y, 0.023, 0, (a) => {
    const frame = boat ? '#747566' : '#6d7366',
      s = boat ? 0.047 : 0.04
    a.box(0, 0, 0, w + 0.13, h + 0.12, 0.065, '#6c6252', 'wood')
    a.quad(
      [-w / 2, -h / 2, 0.036],
      [w / 2, -h / 2, 0.036],
      [w / 2, h / 2, 0.036],
      [-w / 2, h / 2, 0.036],
      '#aab6ac',
      boat ? 'pane0' : 'pane2',
      [
        [0, 0],
        [1, 0],
        [1, 1],
        [0, 1],
      ],
    )
    for (const sign of [-1, 1]) {
      a.box((sign * w) / 2, 0, 0.056, s + 0.021, h + s, 0.047, frame, 'wood')
      a.box(0, (sign * h) / 2, 0.057, w + s, s + 0.017, 0.048, frame, 'wood')
    }
    a.box(0, 0, 0.061, s, h, 0.031, frame, 'wood')
    a.box(0, 0.024, 0.074, w, s, 0.038, frame, 'wood')
    a.box(0.049, 0.044, 0.105, 0.083, 0.014, 0.023, brass, 'brass')
    a.box(0, -h / 2 - 0.047, 0.077, w + 0.2, 0.063, 0.204, '#9a8c72', 'wood')
  })
}
function press(m, x, y, z) {
  m.at(x, y, z, -0.062, (a) => {
    const cast = '#424842'
    a.box(0, 0.032, 0, 0.54, 0.064, 0.41, '#4d4a3d', 'iron')
    a.box(0, 0.079, 0, 0.439, 0.03, 0.34, '#8a7451', 'wood')
    a.box(0.013, 0.111, -0.003, 0.358, 0.044, 0.277, '#c6b497', 'paper')
    for (const yy of [0.104, 0.117]) a.box(0.013, yy, 0.138, 0.34, 0.004, 0.005, '#897b60', 'paper')
    a.box(0, 0.145, 0, 0.426, 0.027, 0.326, '#896e4c', 'wood')
    a.box(0, 0.181, 0, 0.45, 0.052, 0.338, cast, 'iron')
    for (const s of [-1, 1]) {
      a.lathe(
        s * 0.217,
        0.05,
        -0.016,
        [
          [0, 0.042],
          [0.056, 0.041],
          [0.087, 0.026],
          [0.413, 0.028],
          [0.422, 0.04],
          [0.489, 0.039],
        ],
        cast,
        'iron',
        10,
      )
      a.disk(s * 0.217, 0.541, -0.016, 0.042, 0.025, '#787866', 'iron', 6)
    }
    a.extrusion(
      [
        [-0.252, 0.437],
        [-0.15, 0.445],
        [-0.084, 0.497],
        [0.084, 0.497],
        [0.15, 0.445],
        [0.252, 0.437],
        [0.253, 0.521],
        [0.126, 0.55],
        [0.087, 0.575],
        [-0.087, 0.575],
        [-0.126, 0.55],
        [-0.253, 0.521],
      ],
      -0.075,
      0.047,
      cast,
      'iron',
    )
    a.rod([0, 0.204, 0], [0, 0.619, 0], 0.033, '#79796a', 'iron', 12)
    const thread = (i) => [0.036 * Math.cos((i * TAU) / 8), 0.228 + i * 0.0044, 0.036 * Math.sin((i * TAU) / 8)]
    for (let i = 0; i < 67; i++) a.rod(thread(i), thread(i + 1), 0.0055, '#97866a', 'brass', 4)
    a.disk(0, 0.617, 0, 0.052, 0.053, '#716e59', 'brass', 10)
    a.rod([-0.225, 0.62, -0.043], [0.186, 0.62, 0.037], 0.014, '#817962', 'brass', 8)
    for (const [xx, zz] of [
      [-0.225, -0.043],
      [0.186, 0.037],
    ])
      a.disk(xx, 0.62, zz, 0.024, 0.033, oak, 'wood', 9)
  })
}
function taskLamp(m, x, y, z) {
  m.at(x, y, z, 0.09, (a) => {
    a.lathe(
      0,
      0,
      0,
      [
        [0, 0.122],
        [0.019, 0.127],
        [0.035, 0.114],
        [0.058, 0.067],
        [0.068, 0.04],
      ],
      '#82704e',
      'brass',
      16,
    )
    a.rod([0, 0.062, 0], [0, 0.318, 0], 0.017, brass, 'brass', 9)
    a.rod([0, 0.315, 0], [-0.13, 0.437, 0.028], 0.019, brass, 'brass', 9)
    a.rod([-0.13, 0.437, 0.028], [-0.196, 0.42, 0.046], 0.022, brass, 'brass', 9)
    a.ring(0, 0.316, 0, 0.033, 0.008, 0.041, '#7b6c50', 'brass', 12)
    a.at(
      -0.193,
      0.413,
      0.043,
      0,
      (b) => {
        b.lathe(
          0,
          -0.128,
          0,
          [
            [0, 0.121],
            [0.014, 0.128],
            [0.085, 0.084],
            [0.12, 0.038],
            [0.131, 0.027],
          ],
          '#43594b',
          'iron',
          18,
        )
        b.lathe(
          0,
          -0.127,
          0,
          [
            [0.074, 0.031],
            [0, 0.12],
          ],
          '#c8c2a6',
          'inner',
          18,
        )
        b.disk(0, -0.114, 0, 0.049, 0.025, '#eadcbb', 'lit0', 12)
      },
      -0.39,
      -0.26,
    )
  })
}
function sewingFrame(m) {
  m.box(0, 0.02, 0, 0.72, 0.04, 0.43, '#8d704b', 'wood')
  m.box(0, 0.044, 0.152, 0.65, 0.01, 0.015, '#534633', 'wood')
  for (const x of [-0.294, 0.294]) {
    m.lathe(
      x,
      0.04,
      0.148,
      [
        [0, 0.033],
        [0.028, 0.036],
        [0.048, 0.022],
        [0.435, 0.021],
        [0.453, 0.017],
      ],
      '#80633f',
      'wood',
      9,
    )
    m.disk(x, 0.396, 0.148, 0.041, 0.034, '#6b563c', 'wood', 7)
  }
  m.box(0, 0.43, 0.147, 0.69, 0.041, 0.042, '#8d6c45', 'wood')
  for (let j = 0; j < 4; j++) {
    const w = 0.437 - j * 0.008,
      z = 0.015 + (j % 2) * 0.005
    m.box(0.006, 0.053 + j * 0.02, z, w, 0.017, 0.233, j % 2 ? '#d4c6a8' : '#e0d1b1', 'paper')
    m.rod(
      [-w / 2, 0.055 + j * 0.02, z + 0.116],
      [w / 2, 0.055 + j * 0.02, z + 0.116],
      0.009,
      '#c4b393',
      'paper',
      7,
    )
  }
  const W = 0.222
  const page = (i, s) => {
    const t = i / 5
    return [s * W, 0.129 + 0.045 * Math.sin(Math.PI * t) + 0.008 * t, 0.065 - t * 0.17]
  }
  for (let j = 0; j < 5; j++)
    m.quad(page(j, -1), page(j, 1), page(j + 1, 1), page(j + 1, -1), '#e1d4ba', 'paper')
  for (const x of [-0.145, -0.018, 0.139]) {
    m.rod([x, 0.046, 0.142], [x, 0.449, 0.147], 0.0055, '#d7be8e', 'cloth', 5)
    m.box(x, 0.448, 0.148, 0.014, 0.01, 0.045, '#ceba94', 'cloth')
  }
}
function pasteTools(m) {
  m.lathe(
    0,
    0,
    0,
    [
      [0, 0.067],
      [0.019, 0.076],
      [0.093, 0.095],
      [0.127, 0.091],
      [0.129, 0.081],
      [0.106, 0.078],
    ],
    '#a39070',
    'inner',
    15,
  )
  m.disk(0, 0.108, 0, 0.081, 0.009, '#d9ccac', 'inner', 15)
  m.rod([-0.026, 0.12, 0.014], [0.16, 0.222, -0.033], 0.012, '#926e4b', 'wood', 8)
  m.rod([-0.014, 0.128, 0.009], [-0.061, 0.104, 0.025], 0.02, '#c6b28a', 'cloth', 8, 0.029)
}
function bindersTools(m, w, d, b) {
  m.at(-w / 2 + 0.159, 0, -0.11, Math.PI / 2, (a) => {
    smallWindow(a, 0.14, 1.75, 1.06, 0.73, false)
    a.at(0.51, 1.369, 0.131, -0.27, (cup) => {
      cup.lathe(
        0,
        0,
        0,
        [
          [0, 0.049],
          [0.014, 0.055],
          [0.109, 0.059],
          [0.115, 0.062],
          [0.121, 0.061],
          [0.121, 0.052],
          [0.102, 0.052],
        ],
        '#adb09e',
        'inner',
        14,
      )
      cup.lathe(
        0,
        0.114,
        0,
        [
          [0, 0.062],
          [0.007, 0.061],
        ],
        '#5d6862',
        'iron',
        14,
      )
      cup.disk(0, 0.092, 0, 0.05, 0.005, '#53473a', 'inner', 14)
      cup.ring(0.07, 0.071, 0, 0.033, 0.021, 0.014, '#9ea28f', 'inner', 14)
    })
    const y = 0.826
    for (const x of [-0.78, 0.78])
      for (const z of [0.13, 0.59])
        a.lathe(
          x,
          floorY,
          z,
          [
            [0, 0.054],
            [0.04, 0.061],
            [0.094, 0.046],
            [0.47, 0.042],
            [0.51, 0.067],
            [0.55, 0.054],
            [0.698, 0.061],
          ],
          '#6a523d',
          'wood',
          9,
        )
    a.box(0, 0.712, 0.36, 1.67, 0.119, 0.56, '#715941', 'wood')
    a.box(0, y - 0.04, 0.36, 1.79, 0.08, 0.69, '#9c7d58', 'wood')
    press(a, -0.32, y, 0.407)
    taskLamp(a, 0.6, y, 0.256)
    a.box(0.215, y + 0.018, 0.48, 0.25, 0.033, 0.177, '#c5b395', 'paper')
    // Brush left to dry on its peg, with a darker hand-rubbed grip.
    a.box(-1.19, 1.56, 0.055, 0.36, 0.084, 0.057, '#765e44', 'wood')
    a.rod([-1.2, 1.56, 0.075], [-1.2, 1.58, 0.14], 0.015, iron, 'iron')
    a.at(
      -1.2,
      1.565,
      0.131,
      0,
      (h) => {
        h.ring(0, -0.008, 0, 0.024, 0.012, 0.017, '#766146', 'wood', 10)
        h.box(0, -0.108, 0, 0.047, 0.173, 0.027, '#75563a', 'wood')
        h.box(0, -0.219, 0, 0.146, 0.073, 0.034, '#86775e', 'brass')
        for (let i = 0; i < 6; i++)
          h.box(
            -0.061 + i * 0.024,
            -0.282,
            0,
            0.024,
            0.069 + (i % 3) * 0.014,
            0.034,
            i % 2 ? '#b9a886' : '#c5b79a',
            'cloth',
          )
      },
      0,
      -0.077,
    )
  })
  const ladder = -0.32,
    bz = -d / 2 + 0.76
  for (const s of [-1, 1]) {
    m.beam(
      [ladder + s * 0.195, floorY, bz + 0.38],
      [ladder + s * 0.195, 2.09, bz - 0.11],
      0.045,
      0.055,
      '#7b6045',
      'wood',
    )
    m.box(ladder + s * 0.195, floorY + 0.037, bz + 0.37, 0.052, 0.073, 0.067, '#544b3e', 'iron')
  }
  for (let i = 0; i < 7; i++)
    m.box(ladder, 0.24 + i * 0.26, bz + 0.34 - i * 0.063, 0.41, 0.036, 0.067, '#987b55', 'wood')
  m.at(b.x - 0.4, b.y, b.z - 0.043, -0.09, sewingFrame)
  m.at(b.x + 0.64, b.y, b.z - 0.12, -0.22, pasteTools)
  m.at(b.x + 0.01, b.y + 0.004, b.z + 0.274, -0.28, (a) => {
    const points = [
      [-0.146, -0.017],
      [0.081, -0.018],
      [0.149, 0.004],
      [0.073, 0.026],
      [-0.12, 0.023],
    ]
    a.at(0, 0, 0, 0, (h) => h.extrusion(points, 0, 0.016, '#cdbd9b', 'inner'), -Math.PI / 2)
  })
}
function coal(m, x, z, w, len, h, turn, r, heat = '') {
  m.at(x, 0.557, z, turn, (a) => {
    const toe = [],
      lip = [],
      crown = []
    for (let i = 0; i < 7; i++) {
      const t = (i * TAU) / 7,
        u = (0.84 + r() * 0.2) * Math.sin(t),
        v = (0.82 + r() * 0.2) * Math.cos(t)
      toe.push([u * len * 0.9, 0, v * w * 0.9])
      lip.push([u * len, h * (0.38 + r() * 0.22), v * w])
      crown.push([u * len * (0.57 + r() * 0.2), h * (0.71 + r() * 0.26), v * w * 0.66])
    }
    const split = Math.floor(r() * 7)
    for (let i = 0; i < 7; i++) {
      const j = (i + 1) % 7,
        warm = heat && (i === split || j === split)
      a.quad(toe[i], toe[j], lip[j], lip[i], '#40362f', 'inner')
      if (warm) {
        const E = (k, f) => toe[k].map((v, n) => v + f * (lip[k][n] - v) + (n === 0 ? toe[k][n] * 0.02 : 0))
        a.quad(E(i, 0.19), E(j, 0.14), E(j, 0.49), E(i, 0.34), heat, 'oven-glow', undefined, [
          '#702e19',
          heat,
          heat,
          '#71341e',
        ])
      }
      a.quad(lip[i], lip[j], crown[j], crown[i], i % 2 ? '#43403a' : '#373431', 'inner')
      a.tri(crown[i], crown[j], [-len * 0.08, h, 0], i % 3 ? '#49453f' : '#706253', 'inner')
    }
    if (heat && len > 0.13) {
      const crack = [
        [-len * 0.56, h * 0.97, 0],
        [-len * 0.19, h + 0.002, w * 0.16],
        [len * 0.11, h * 0.99, -w * 0.12],
        [len * 0.53, h * 0.96, w * 0.16],
      ]
      for (let j = 1; j < crack.length; j++) a.rod(crack[j - 1], crack[j], 0.0042, heat, 'oven-glow', 5)
    }
  })
}
function bankedEmbers(m) {
  if (!m.materials['oven-glow']) {
    const mat = m.materials.inner.clone()
    mat.name = 'oven-glow'
    mat.emissive.set('#ffffff')
    mat.emissiveIntensity = 0.8
    const baseShader = m.materials.inner.onBeforeCompile
    // Each fractured face supplies its own heat. Town windows have a separate dusk cycle.
    mat.onBeforeCompile = (shader, renderer) => {
      baseShader(shader, renderer)
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <emissivemap_fragment>',
        '#include <emissivemap_fragment>\n totalEmissiveRadiance *= vColor.rgb;',
      )
    }
    mat.customProgramCacheKey = () => 'atelier/banked-embers'
    Object.defineProperty(m.materials, 'oven-glow', { value: mat })
  }
  const r = random(298)
  // Ash blankets the bank. Only the gaps between larger pieces reveal its hot interior.
  for (let i = 0; i < 54; i++) {
    const t = r() * TAU,
      radius = Math.sqrt(r()),
      x = -0.19 + 0.416 * radius * Math.cos(t),
      z = -0.24 + 0.21 * radius * Math.sin(t)
    const dx = 0.012 + r() * 0.043,
      dz = 0.008 + r() * 0.028
    const hot = ['#833818', '#aa4c21', '#cb6328', '#f19344'][i % 4]
    m.quad(
      [x - dx, 0.558, z],
      [x, 0.559, z + dz],
      [x + dx, 0.558, z],
      [x - dx * 0.32, 0.558, z - dz],
      hot,
      'oven-glow',
      undefined,
      ['#542818', hot, i % 3 ? '#9c4623' : '#da7337', '#692d1a'],
    )
  }
  for (const [x, z, len, w, h, turn, heat] of [
    [-0.44, -0.13, 0.153, 0.081, 0.084, 0.49, '#ba5527'],
    [-0.23, -0.136, 0.143, 0.082, 0.092, -0.28, '#d36d31'],
    [-0.31, -0.31, 0.204, 0.076, 0.119, -0.18, '#e4873c'],
    [-0.091, -0.386, 0.116, 0.078, 0.106, 0.72, '#d37231'],
    [0.01, -0.167, 0.128, 0.064, 0.07, 0.16, '#943d21'],
    [0.12, -0.336, 0.152, 0.078, 0.092, -0.43, '#a94a24'],
    [0.27, -0.364, 0.083, 0.059, 0.073, 0.8, ''],
    [0.18, -0.048, 0.133, 0.073, 0.064, 0.41, ''],
    [0.42, -0.126, 0.082, 0.062, 0.061, -0.36, ''],
    [0.34, 0.047, 0.048, 0.035, 0.041, 0.28, ''],
    [-0.49, -0.23, 0.072, 0.059, 0.072, -0.31, '#994122'],
    [-0.118, -0.287, 0.071, 0.046, 0.064, -0.23, '#bd5328'],
  ])
    coal(m, x, z, w, len, h, turn, r, heat)
  for (let i = 0; i < 31; i++) {
    const x = 0.25 + (r() - 0.5) * 0.6,
      z = -0.1 + r() * 0.4,
      dx = 0.012 + r() * 0.032
    const y = 0.558
    m.tri(
      [x, y, z],
      [x + dx * 0.14, y + 0.002, z + 0.015],
      [x + dx, y, z + 0.009],
      i % 3 ? '#8b8070' : '#5f574d',
      'inner',
    )
  }
}
function flourSack(m, x, z) {
  m.at(x, floorY, z, 0.25, (a) => {
    const profile = [
      [0, 0.175],
      [0.058, 0.237],
      [0.26, 0.246],
      [0.376, 0.226],
      [0.42, 0.227],
      [0.443, 0.209],
      [0.418, 0.189],
      [0.359, 0.177],
    ]
    const p = (j, i) => {
      const [h, rad] = profile[j],
        t = (i * TAU) / 20
      const fold = 1 + 0.047 * Math.sin(t * 7 + h * 5) + 0.028 * Math.sin(t * 3)
      return [
        Math.sin(t) * rad * fold * 1.21,
        h + h * 0.063 * Math.sin(t * 5 + h),
        Math.cos(t) * rad * fold * 0.88,
      ]
    }
    for (let j = 0; j < profile.length - 1; j++)
      for (let i = 0; i < 20; i++)
        a.quad(
          p(j, i),
          p(j, i + 1),
          p(j + 1, i + 1),
          p(j + 1, i),
          j === 4 || j === 5 ? '#bbad8a' : ['#aaa183', '#b1a487', '#a69a7f'][i % 3],
          'cloth',
        )
    for (let i = 0; i < 20; i++) a.tri(p(7, i), p(7, i + 1), [0.03, 0.393, 0.009], '#d7c9a8', 'inner')
    for (let i = 1; i < 4; i++) a.rod(p(i, 2), p(i + 1, 2), 0.006, '#82775f', 'cloth', 5)
    a.rod([0.008, 0.388, 0.025], [-0.135, 0.544, -0.03], 0.016, oak, 'wood', 7)
  })
}
function hangingCloth(m, x, y, z) {
  m.at(x, y, z, 0, (a) => {
    const point = (u, t) => {
      const width = 0.022 + t * 0.21,
        fold = Math.sin(u * 3 * Math.PI + 0.8 * t)
      return [
        (u - 0.5) * width + 0.039 * t,
        0.014 - 0.37 * t + 0.025 * u * t,
        0.056 + 0.031 * fold * (0.38 + 0.62 * t) + 0.014 * Math.sin(t * 2.9),
      ]
    }
    for (let i = 0; i < 9; i++)
      for (let j = 0; j < 6; j++) {
        a.quad(
          point(i / 9, j / 6),
          point((i + 1) / 9, j / 6),
          point((i + 1) / 9, (j + 1) / 6),
          point(i / 9, (j + 1) / 6),
          j === 5 ? '#a4a28d' : '#bcbca7',
          'cloth',
        )
      }
    for (const t of [0.76, 0.828])
      for (let i = 0; i < 9; i++) {
        const edge = (u, h) => {
          const p = point(u, h)
          p[2] += 0.002
          return p
        }
        a.quad(
          edge(i / 9, t),
          edge((i + 1) / 9, t),
          edge((i + 1) / 9, t + 0.031),
          edge(i / 9, t + 0.031),
          '#737f72',
          'cloth',
        )
      }
  })
}
function bakerTools(m, w, d, b) {
  const mouth = -d / 2 + 0.91
  m.at(ovenX, 0, mouth, 0, bankedEmbers)
  m.at(-w / 2 + 0.159, 0, -0.18, Math.PI / 2, (a) => {
    // Short shelf over the flour sack, with brackets tied into the wall.
    a.box(0.07, 1.62, 0.144, 1.44, 0.056, 0.28, '#827058', 'wood')
    for (const xx of [-0.47, 0.56]) {
      a.rod([xx, 1.34, 0.025], [xx, 1.594, 0.234], 0.014, iron, 'iron', 7)
      a.box(xx, 1.48, 0.02, 0.036, 0.29, 0.025, iron, 'iron')
    }
    a.lathe(
      0.43,
      1.648,
      0.129,
      [
        [0, 0.099],
        [0.026, 0.109],
        [0.18, 0.112],
        [0.245, 0.088],
        [0.258, 0.093],
        [0.271, 0.091],
        [0.271, 0.073],
        [0.236, 0.071],
      ],
      '#928b73',
      'inner',
      15,
    )
    a.disk(0.43, 1.899, 0.129, 0.078, 0.025, '#776348', 'wood', 14)
    for (let i = 0; i < 2; i++) {
      const x = -0.34 + 0.012 * i
      a.lathe(
        x,
        1.648 + i * 0.058,
        0.132,
        [
          [0, 0.08],
          [0.026, 0.092],
          [0.11, 0.144],
          [0.12, 0.145],
          [0.12, 0.133],
          [0.097, 0.127],
          [0.03, 0.071],
          [0.03, 0],
        ],
        i ? '#a6a18b' : '#787e70',
        'inner',
        15,
      )
    }
    a.rod([-0.86, 1.31, 0.026], [-0.86, 1.315, 0.115], 0.014, '#645c4d', 'iron', 7)
    hangingCloth(a, -0.86, 1.289, 0.054)
  })
  flourSack(m, -w / 2 + 0.54, -0.19)
  // Broad peel blade on the floor. The shaft rests on an iron peg beside the oven.
  m.at(
    ovenX - 1.17,
    floorY + 0.021,
    mouth + 0.29,
    0.2,
    (a) => {
      a.extrusion(
        [
          [-0.172, 0.016],
          [-0.14, 0.387],
          [-0.049, 0.465],
          [0.045, 0.466],
          [0.157, 0.382],
          [0.177, 0.012],
          [0.09, -0.012],
          [-0.091, -0.014],
        ],
        -0.017,
        0.018,
        '#937653',
        'wood',
      )
      a.rod([0, 0.399, 0], [0, 1.77, 0], 0.027, '#896c4b', 'wood', 10, 0.021)
      a.box(0, 0.409, 0.017, 0.065, 0.092, 0.012, '#695c49', 'iron')
    },
    -0.29,
    -0.084,
  )
  m.at(ovenX - 1.0, 1.61, mouth - 0.254, 0, (a) => a.rod([0, 0, -0.24], [0, 0, 0.16], 0.021, iron, 'iron', 8))
  m.at(b.x + 0.47, b.y, b.z - 0.19, 0.19, (a) => {
    a.at(
      -0.31,
      0.052,
      0,
      0,
      (pin) =>
        pin.lathe(
          0,
          0,
          0,
          [
            [0, 0],
            [0.005, 0.019],
            [0.032, 0.023],
            [0.066, 0.017],
            [0.084, 0.018],
            [0.093, 0.044],
            [0.104, 0.053],
            [0.512, 0.053],
            [0.524, 0.044],
            [0.533, 0.018],
            [0.555, 0.017],
            [0.592, 0.023],
            [0.613, 0.019],
            [0.619, 0],
          ],
          '#99774e',
          'wood',
          18,
        ),
      0,
      -Math.PI / 2,
    )
  })
  m.at(b.x - 0.36, b.y, b.z - 0.044, -0.16, (a) => {
    const p = (i, j) => {
      const t = ((i / 5) * Math.PI) / 2,
        v = (j * TAU) / 16
      const edge = 1 + 0.043 * Math.sin(v * 3 + t) + 0.027 * Math.cos(v * 5)
      const x = 0.215 * edge * Math.sin(t) * Math.sin(v),
        z = 0.143 * Math.sin(t) * Math.cos(v)
      const pinch = 0.015 * Math.exp(-((x - 0.085) ** 2 / 0.005 + (z - 0.05) ** 2 / 0.002))
      return [
        x,
        0.13 * Math.cos(t) * (1 + 0.06 * Math.sin(t) * Math.sin(v)) - pinch,
        z + 0.009 * Math.sin(v * 2) * Math.sin(t),
      ]
    }
    const normal = (i, j) => {
      const t = (i * Math.PI) / 10,
        v = (j * TAU) / 16,
        x = 0.6 * Math.sin(t) * Math.sin(v),
        y = Math.cos(t),
        z = 0.91 * Math.sin(t) * Math.cos(v)
      const length = Math.hypot(x, y, z)
      return [x / length, y / length, z / length]
    }
    for (let i = 0; i < 5; i++)
      for (let j = 0; j < 16; j++) {
        a.quad(p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1), '#d4bb91', 'inner', undefined, null, [
          normal(i, j),
          normal(i + 1, j),
          normal(i + 1, j + 1),
          normal(i, j + 1),
        ])
      }
  })
  m.at(b.x + 0.09, b.y + 0.003, b.z + 0.21, -0.18, (a) => {
    a.box(0, 0.006, 0, 0.19, 0.012, 0.116, '#99998a', 'iron')
    a.rod([-0.105, 0.022, -0.052], [0.105, 0.022, -0.052], 0.023, '#785d43', 'wood', 8)
  })
}
function shave(m, x, y, z, size, yaw, loose, col) {
  m.at(x, y, z, yaw, (a) => {
    const ribbons = loose ? 10 : 16,
      sweep = loose ? 1.32 : 2.21
    const p = (j, edge) => {
      const u = j / ribbons,
        t = u * TAU * sweep,
        lift = Math.sin(Math.PI * u) ** 0.45
      return [
        size * (u * 2.18 + Math.sin(t) * 0.54),
        size * lift * 0.55 * (1 - Math.cos(t)) + edge * size * 0.06,
        size * (0.24 * u + Math.sin(t) * 0.25 + edge * (0.13 + 0.12 * lift)),
      ]
    }
    for (let j = 0; j < ribbons; j++) a.quad(p(j, -1), p(j + 1, -1), p(j + 1, 1), p(j, 1), col, 'paper')
  })
}
function plane(m, x, y, z) {
  m.at(x, y, z, 0.075, (a) => {
    a.box(0, 0.014, 0, 0.317, 0.028, 0.083, '#555b54', 'iron')
    a.extrusion(
      [
        [-0.158, 0.028],
        [-0.115, 0.068],
        [0.12, 0.082],
        [0.159, 0.053],
        [0.159, 0.024],
      ],
      -0.041,
      0.041,
      '#755b3e',
      'wood',
    )
    a.beam([-0.028, 0.061, 0], [0.031, 0.165, 0], 0.051, 0.012, '#7c8279', 'iron')
    a.beam([-0.048, 0.064, 0], [0.015, 0.145, 0], 0.041, 0.015, '#a68555', 'wood')
    a.extrusion(
      [
        [0.075, 0.064],
        [0.13, 0.067],
        [0.122, 0.104],
        [0.133, 0.147],
        [0.124, 0.168],
        [0.103, 0.157],
        [0.093, 0.125],
      ],
      -0.019,
      0.019,
      '#75543a',
      'wood',
    )
    a.disk(-0.117, 0.076, 0, 0.022, 0.031, '#8d6946', 'wood', 9)
  })
}
function toolRack(m, w, d) {
  m.at(-w * 0.193, 0, -d / 2 + 0.218, 0, (a) => {
    a.box(0, 1.886, 0.028, 2.13, 0.102, 0.104, '#786347', 'wood')
    for (const x of [-0.94, 0.82]) a.rod([x, 1.886, 0.073], [x, 1.886, 0.088], 0.018, '#4d4b40', 'iron', 8)
    for (const [x, narrow, h] of [
      [-0.8, 0.022, 0.31],
      [-0.65, 0.033, 0.279],
      [-0.24, 0.042, 0.327],
    ]) {
      a.box(x, 1.834, 0.089, 0.096, 0.032, 0.099, '#72644e', 'wood')
      a.lathe(
        x,
        1.627,
        0.117,
        [
          [0, 0.014],
          [0.041, 0.016],
          [0.048, 0.024],
          [0.064, 0.027],
          [h - 0.069, 0.033],
          [h - 0.012, 0.025],
          [h, 0.021],
          [h, 0],
        ],
        '#96734d',
        'wood',
        9,
      )
      a.disk(x, 1.691, 0.117, 0.028, 0.025, '#9b875e', 'brass', 9)
      a.at(x, 1.651, 0.117, 0, (blade) => {
        blade.extrusion(
          [
            [-0.014, 0],
            [0.014, 0],
            [narrow, -0.163],
            [narrow, -0.263],
            [-narrow, -0.252],
            [-narrow, -0.161],
          ],
          -0.01,
          0.009,
          '#838a80',
          'iron',
        )
        blade.quad(
          [-narrow, -0.252, 0.011],
          [narrow, -0.263, 0.011],
          [narrow, -0.24, 0.011],
          [-narrow, -0.23, 0.011],
          '#a1a598',
          'inner',
        )
      })
    }
    a.box(-0.45, 1.834, 0.089, 0.098, 0.032, 0.099, '#72644e', 'wood')
    a.box(-0.45, 1.852, 0.116, 0.041, 0.006, 0.038, '#4f4737', 'inner')
    a.rod([0.484, 1.867, 0.073], [0.484, 1.874, 0.153], 0.013, iron, 'iron', 8)
    a.at(
      0.48,
      1.812,
      0.136,
      0,
      (s) => {
        s.ring(0, 0.018, 0, 0.087, 0.048, 0.039, '#795638', 'wood', 13)
        s.extrusion(
          [
            [-0.053, -0.031],
            [0.087, -0.054],
            [0.058, -0.555],
            [-0.104, -0.598],
          ],
          -0.009,
          0.012,
          '#737970',
          'iron',
        )
        s.quad(
          [-0.104, -0.598, 0.013],
          [-0.092, -0.587, 0.013],
          [-0.04, -0.039, 0.013],
          [-0.053, -0.035, 0.013],
          '#9a9e91',
          'inner',
        )
        for (let j = 0; j < 14; j++) {
          const x = -0.056 - j * 0.0033,
            y = -0.061 - j * 0.038
          s.tri([x, y, 0.014], [x - 0.016, y - 0.023, 0.014], [x - 0.004, y - 0.043, 0.014], '#6b736b', 'iron')
        }
        for (const x of [-0.032, 0.051]) s.rod([x, -0.034, 0.006], [x, -0.034, 0.026], 0.011, brass, 'brass', 7)
      },
      0,
      -0.17,
    )
    a.rod([0.78, 1.871, 0.07], [0.78, 1.865, 0.138], 0.015, iron, 'iron', 8)
    a.box(0.78, 1.686, 0.126, 0.059, 0.359, 0.035, '#816648', 'wood')
    a.box(0.872, 1.526, 0.13, 0.241, 0.043, 0.027, '#757b73', 'iron')
  })
}
function loftTools(m, w, d, b) {
  toolRack(m, w, d)
  m.at(-w / 2 + 0.204, 0, -0.13, Math.PI / 2, (a) => {
    smallWindow(a, 0.22, 1.71, 1.04, 0.71, true)
    // Two section moulds nest on a peg. The different curves also appear on the working drawing.
    for (let j = 0; j < 2; j++) {
      const x = -0.99 - j * 0.033,
        z = 0.091 + j * 0.034,
        h = 1.77 + j * 0.008
      a.rod([x - 0.164, h, 0.005], [x - 0.164, h, 0.158], 0.013, iron, 'iron', 7)
      for (let i = 0; i < 10; i++) {
        const p = (k) => [
          x + (0.166 + 0.045 * j) * Math.cos((k * Math.PI) / 10),
          h - (0.22 + j * 0.036) * Math.sin((k * Math.PI) / 10),
          z,
        ]
        a.beam(p(i), p(i + 1), 0.032, 0.02, j ? '#a18258' : '#8a714f', 'wood')
      }
    }
  })
  m.at(b.x + 0.17, b.y, b.z + 0.01, -0.035, (a) => {
    a.box(0, 0.019, 0, 1.69, 0.038, 0.12, '#b3976c', 'wood')
    a.box(-0.004, 0.022, 0.06, 1.64, 0.022, 0.004, '#a7885c', 'inner')
    plane(a, 0.35, 0.038, -0.001)
    shave(a, 0.12, 0.04, 0.035, 0.031, -0.33, false, '#d5b782')
    shave(a, -0.42, 0.04, -0.012, 0.021, 0.36, true, '#c8a978')
  })
  // Apron vice, fixed jaw against the bench. The loose end of the handle hangs below its screw.
  const vx = b.x - 0.77,
    vz = b.z + b.d / 2 + 0.047
  m.box(vx, 0.739, vz, 0.31, 0.231, 0.081, '#775d40', 'wood')
  m.rod([vx, 0.728, vz + 0.034], [vx, 0.728, vz + 0.09], 0.044, '#605e4e', 'iron', 10)
  m.rod([vx - 0.037, 0.605, vz + 0.074], [vx + 0.023, 0.802, vz + 0.074], 0.011, oak, 'wood', 8)
  // Stock is stickered along the back wall. The long pieces can actually span a strake.
  const right = w / 2 - 0.37,
    sz = -d / 2 + 0.56
  for (let j = 0; j < 3; j++) {
    const y = floorY + j * 0.091,
      len = [3.68, 2.91, 2.12][j],
      cx = right - len / 2 - j * 0.039
    for (const offset of j === 0 ? [-0.38, 0, 0.38] : [-0.36, 0.36])
      m.box(cx + offset * len, y + 0.018, sz, 0.052, 0.036, 0.34, '#78684e', 'wood')
    m.at(cx, y + 0.0635, sz - 0.021 * j, j === 1 ? 0.024 : -0.009, (a) => {
      a.box(0, 0, 0, len, 0.055, 0.268, ['#9a805b', '#b2976f', '#a38960'][j], 'wood')
      for (const side of [-1, 1]) a.box((side * len) / 2, 0.001, 0, 0.005, 0.047, 0.255, '#b09b78', 'inner')
    })
  }
  const r = random(75)
  for (let i = 0; i < 15; i++) {
    const t = r() * TAU,
      rad = Math.sqrt(r())
    const x = -0.8 + 0.62 * rad * Math.cos(t),
      z = -0.87 + 0.19 * rad * Math.sin(t)
    shave(
      m,
      x,
      floorY + 0.004,
      z,
      0.016 + r() * 0.023,
      r() * TAU,
      i % 3 === 0,
      ['#c6aa79', '#b69c6f', '#d4b980'][i % 3],
    )
  }
  // Fairing the last fitted plank leaves longer ribbons beside the near trestle.
  for (let i = 0; i < 13; i++) {
    const x = -0.48 + (r() - 0.5) * 0.66,
      z = 1.09 + (r() - 0.5) * 0.3
    shave(m, x, floorY + 0.006, z, 0.024 + r() * 0.03, r() * TAU, i % 3 === 1, i % 3 ? '#d6ba89' : '#b0976e')
  }
  m.at(-0.64, floorY + 0.007, 1.12, 0.26, (a) => {
    a.tri([-0.105, 0, 0.016], [0.112, 0.009, 0.003], [-0.084, 0.014, -0.021], '#b99763', 'paper')
  })
  // A hot pitch pot has left a dark ring in the floor by the stock, away from the clean bench.
  m.at(1.92, floorY, -0.63, 0.19, (a) => {
    a.lathe(
      0,
      0,
      0,
      [
        [0, 0.115],
        [0.018, 0.127],
        [0.203, 0.157],
        [0.227, 0.161],
        [0.233, 0.151],
        [0.207, 0.145],
      ],
      '#56574d',
      'iron',
      16,
    )
    a.disk(0, 0.16, 0, 0.142, 0.015, '#38352e', 'inner', 15)
    for (let i = 0; i < 10; i++) {
      const p = (k) => [
        0.146 * Math.cos((k * Math.PI) / 10),
        0.196 + 0.173 * Math.sin((k * Math.PI) / 10),
        0.025 * Math.sin((k * Math.PI) / 10),
      ]
      a.rod(p(i), p(i + 1), 0.008, '#736e5e', 'iron', 6)
    }
  })
}
export function tradeDetails(m, lot, bench = benchFor(lot)) {
  const { w, d, style } = lot
  wallLamp(m, lot)
  if (style === 'bindery') bindersTools(m, w, d, bench)
  else if (style === 'bakery') bakerTools(m, w, d, bench)
  else loftTools(m, w, d, bench)
}
