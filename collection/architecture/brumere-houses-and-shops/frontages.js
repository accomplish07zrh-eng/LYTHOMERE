import { TAU, tint, random } from '../../objects/brumere-everyday-objects/model.js'
import { barrel, crate, leaves, pot, bench } from '../../objects/brumere-everyday-objects/objects.js'
import { signFace } from '../../atmosphere/brumere-surface-finishes/surfaces.js'

export function oriel(m, x, y, z, r, height) {
  m.at(x, y, z, 0, (a) => {
    const base = '#a9a387',
      frame = '#6b7e70'
    a.lathe(
      0,
      0,
      0,
      [
        [0, 0.19 * r],
        [0.22, 0.67 * r],
        [0.34, r],
        [0.45, r * 1.04],
        [0.49, r],
      ],
      base,
      'stone',
      8,
    )
    a.lathe(
      0,
      0.49,
      0,
      [
        [0, r],
        [height, r],
      ],
      '#bcb49b',
      'plaster',
      8,
    )
    for (let j = 0; j < 8; j++) {
      const ang = ((j + 0.5) * TAU) / 8,
        dist = r * 0.924,
        ww = r * 0.61
      a.at(Math.sin(ang) * dist, height * 0.49 + 0.5, Math.cos(ang) * dist, ang, (b) => {
        b.box(0, 0, 0.021, ww, 0.77 * height, 0.067, frame, 'wood')
        b.quad(
          [-ww * 0.41, -height * 0.32, 0.061],
          [ww * 0.41, -height * 0.32, 0.061],
          [ww * 0.41, height * 0.32, 0.061],
          [-ww * 0.41, height * 0.32, 0.061],
          '#c5bc9a',
          'pane1',
          [
            [0, 0],
            [1, 0],
            [1, 1],
            [0, 1],
          ],
        )
        b.box(0, height * 0.12, 0.079, ww * 0.82, 0.05, 0.035, frame, 'wood')
        b.box(0, -height * 0.39, 0.055, ww + 0.1, 0.072, 0.15, '#bcb89a', 'stone')
      })
    }
    const ry = height + 0.48
    a.lathe(
      0,
      ry,
      0,
      [
        [0, r * 1.09],
        [0.09, r * 1.14],
        [0.17, r * 1.07],
        [0.46, r * 0.81],
        [0.68, r * 0.61],
        [0.88, r * 0.53],
        [1.08, r * 0.34],
        [1.23, r * 0.14],
        [1.33, r * 0.077],
        [1.48, 0.024],
      ],
      '#77998c',
      'zinc',
      8,
    )
    for (let j = 0; j < 8; j++) {
      const t = (j * TAU) / 8,
        p = (r, h) => [Math.sin(t) * r, h + ry, Math.cos(t) * r]
      a.beam(p(r * 1.09, 0.12), p(r * 0.56, 0.83), 0.037, 0.04, '#9aa997', 'brass')
      a.beam(p(r * 0.56, 0.83), p(0.075, 1.27), 0.028, 0.032, '#9aa997', 'brass')
    }
    a.lathe(
      0,
      ry + 1.39,
      0,
      [
        [0, 0.036],
        [0.1, 0.094],
        [0.16, 0.079],
        [0.19, 0.033],
        [0.43, 0],
      ],
      '#b2a06f',
      'brass',
      8,
    )
  })
}
function plaque(m, x, y, z, id) {
  m.at(x, y, z, 0, (b) => {
    b.box(0, 0, 0.025, 0.22, 0.3, 0.06, '#82938a', 'iron')
    b.box(0, 0.036, 0.067, 0.16, 0.11, 0.022, '#c9c2aa', 'paper')
    for (let j = 0; j < 3; j++)
      b.box(0, -0.045 - j * 0.033, 0.08, 0.12 - j * 0.018, 0.009, 0.012, '#887e6a', 'iron')
  })
}
function hangingSign(m, x, y, z, theme) {
  m.at(x, y, z, 0, (a) => {
    a.rod([0, 0, 0], [0, 0, 0.67], 0.032, '#6b6859', 'iron')
    a.rod([0, -0.26, 0], [0, -0.016, 0.5], 0.025, '#6b6859', 'iron')
    for (const q of [0.22, 0.54]) a.rod([0, -0.018, q], [0, -0.167, q], 0.011, '#a19370', 'brass')
    a.at(0, -0.36, 0.39, Math.PI / 2, (b) => {
      b.box(0, 0, 0, 0.49, 0.39, 0.068, '#806e54', 'wood')
      b.box(0, 0, 0.04, 0.445, 0.345, 0.023, theme === 'bindery' ? '#49655e' : '#946c54', 'paint')
      if (theme === 'bindery') {
        for (const s of [-1, 1])
          b.quad(
            [0, -0.086, 0.058],
            [s * 0.13, -0.058, 0.058],
            [s * 0.13, 0.092, 0.058],
            [0, 0.058, 0.058],
            '#dfc89e',
            'paper',
          )
      } else {
        b.at(
          0,
          0,
          0.06,
          0,
          (c) => {
            c.box(0, 0, 0, 0.271, 0.091, 0.025, '#e9cf9b', 'paint')
            for (let i = 0; i < 3; i++)
              c.box(-0.073 + i * 0.069, 0.012, 0.016, 0.016, 0.059, 0.011, '#a48662', 'paint')
          },
          0,
          0.23,
        )
      }
    })
  })
}
function boarding(m, x, y, z, w, d, trim) {
  m.at(x, y, z, 0, (a) => {
    for (const s of [-1, 1]) {
      a.box(s * w * 0.46, 1.03, d * 0.89, 0.092, 2.04, 0.096, trim, 'wood')
      a.beam(
        [s * w * 0.46, 1.57, d * 0.89],
        [s * (w * 0.46 - 0.33), 1.95, d * 0.89],
        0.07,
        0.07,
        trim,
        'wood',
      )
    }
    a.box(0, 1.97, d * 0.89, w, 0.11, 0.12, trim, 'wood')
    a.quad([-w / 2, 1.99, d], [w / 2, 1.99, d], [w / 2, 2.25, 0], [-w / 2, 2.25, 0], '#84948a', 'zinc')
    a.box(0, 2.0, d, w + 0.04, 0.11, 0.11, '#b6ac90', 'wood')
    const L = w * 0.27
    for (const s of [-1, 1]) {
      a.box(s * w * 0.337, 0.69, d * 0.87, L, 0.057, 0.058, trim, 'wood')
      for (let i = 0; i < 4; i++)
        a.box(s * w * 0.337 + ((i - 1.5) * L) / 4, 0.44, d * 0.87, 0.035, 0.46, 0.032, trim, 'wood')
    }
    a.box(0, 0.04, d * 0.48, w + 0.02, 0.12, d, '#ac9779', 'outsidewood')
  })
}
function coveredArcade(m, w, z, col) {
  const count = 3,
    span = w / count
  for (let j = 0; j < count; j++) {
    const xx = -w / 2 + (j + 0.5) * span,
      r = span * 0.425,
      yy = 1.18,
      arch = 0.64
    const pts = [
      [-span / 2, 2.0],
      [span / 2, 2.0],
      [span / 2, 0],
      [r, 0],
    ]
    for (let k = 0; k <= 14; k++) {
      const a = (k * Math.PI) / 14
      pts.push([r * Math.cos(a), yy + arch * Math.sin(a)])
    }
    pts.push([-r, 0], [-span / 2, 0])
    m.at(xx, 0, z, 0, (a) => {
      a.extrusion(pts, -0.11, 0.12, col, 'stone')
      for (let k = 0; k < 9; k++) {
        const v = (k * Math.PI) / 9 + 0.015,
          u = ((k + 1) * Math.PI) / 9 - 0.015,
          p = (t, s) => [(r + s) * Math.cos(t), yy + (arch + s) * Math.sin(t)]
        a.extrusion(
          [p(v, 0), p(v, 0.1), p(u, 0.1), p(u, 0)],
          0.118,
          0.158,
          k === 4 ? '#d8c8aa' : '#c5b79b',
          'stone',
        )
      }
      for (const s of [-1, 1]) {
        a.box(s * (r + 0.038), 0.64, 0.015, 0.093, 1.21, 0.25, '#c7b9a0', 'stone')
        a.box(s * (r + 0.038), 1.19, 0.044, 0.18, 0.091, 0.32, '#d3c3a6', 'stone')
      }
    })
  }
  m.box(0, 2.0, z - 0.075, w + 0.15, 0.105, 0.53, '#b4a88d', 'stone')
  m.box(0, 2.08, z - 0.075, w + 0.19, 0.065, 0.56, '#879486', 'zinc')
}
function gallery(m, L, trim) {
  const { w, d } = L,
    side = w / 2 + 0.1
  m.at(side, 0, -d * 0.02, Math.PI / 2, (a) => {
    a.box(0, 2.52, 0.4, d * 0.8, 0.15, 0.86, '#a69071', 'outsidewood')
    for (const xx of [-d * 0.35, 0, d * 0.35]) {
      a.box(xx, 1.24, 0.71, 0.1, 2.48, 0.11, trim, 'wood')
      a.beam([xx, 1.82, 0.71], [xx, 2.43, 0.12], 0.077, 0.077, trim, 'wood')
    }
    for (const xx of [-d * 0.35, 0, d * 0.35]) a.box(xx, 2.89, 0.78, 0.067, 0.73, 0.065, trim, 'wood')
    a.box(0, 3.25, 0.78, d * 0.77, 0.065, 0.075, trim, 'wood')
    for (let j = 0; j < 13; j++)
      a.box(-d * 0.34 + j * d * 0.055, 2.87, 0.78, 0.035, 0.55, 0.043, trim, 'wood')
    for (let j = 0; j < 15; j++) {
      const xx = d * 0.36 + (j + 0.5) * 0.12,
        h = 2.45 - j * 0.158
      a.box(xx, h, 0.4, 0.132, 0.074, 0.67, '#ab9574', 'outsidewood')
      if (j % 4 === 0) a.rod([xx, h, 0.72], [xx, h + 0.63, 0.72], 0.024, trim, 'iron')
      a.beam([xx, h + 0.63, 0.72], [xx + 0.12, h + 0.473, 0.72], 0.04, 0.044, trim, 'wood')
    }
    for (const zz of [0.12, 0.68])
      a.beam([d * 0.36, 2.41, zz], [d * 0.36 + 1.8, 0.036, zz], 0.087, 0.09, trim, 'wood')
  })
}
export function facadeCraft(m, L, eave, trim) {
  const { w, d, id, style, n } = L,
    face = d / 2
  plaque(m, w * 0.45, 1.4, face + 0.03, id)
  if (L.sign >= 0 && (id % 2 === 1 || L.hero)) hangingSign(m, -w * 0.43, 2.2, face + 0.11, style)
  if ((style === 'bay' && L.zone === 'quay') || style === 'mill')
    coveredArcade(m, w * 0.96, face + 0.54, style === 'mill' ? '#ad9b7c' : '#bdaf95')
  if ((id === 2 || id === 21) && n > 1) gallery(m, L, trim)
  if (style === 'inn' && n >= 2) oriel(m, w * 0.47, 1.8, d * 0.34, Math.min(0.88, w * 0.18), eave - 1.97)
  if (style === 'cottage' || (style === 'hip' && L.zone === 'hill'))
    boarding(m, -w * 0.065, 0, face, w * 0.75, 0.8, trim)
  if (n > 1 && (id % 3 === 1 || style === 'bakery')) {
    for (const s of [-1, 1])
      for (let j = 0; j < Math.floor(eave / 0.41); j++) {
        const ww = j % 2 ? 0.22 : 0.33
        m.box(s * (w / 2 - ww / 2 + 0.025), 0.23 + j * 0.41, face + 0.055, ww, 0.33, 0.12, '#c6b79c', 'stone')
        m.box(
          s * (w / 2 + 0.018),
          0.23 + j * 0.41,
          face - 0.11,
          0.1,
          0.33,
          j % 2 ? 0.31 : 0.21,
          '#c1b299',
          'stone',
        )
      }
  }
  if (L.zone === 'quay' && id % 3 === 0) {
    m.at(w / 2 + 0.06, 0, d * 0.05, Math.PI / 2, (a) => {
      a.box(0, 0.69, 0, 0.49, 0.66, 0.16, '#899487', 'iron')
      a.box(0, 0.72, 0.092, 0.41, 0.49, 0.043, '#99a195', 'iron')
      for (let j = 0; j < 4; j++) a.box(0, 0.83 - j * 0.054, 0.12, 0.27, 0.012, 0.03, '#768479', 'iron')
      a.rod([-0.1, 0.35, 0], [-0.1, 0.09, 0], 0.026, '#9c9785', 'zinc')
    })
  }
  if (style === 'mill') {
    const z = -d * 0.36
    m.at(0, eave + 0.63, z, 0, (a) => {
      a.box(0, 0.32, 0, 1.78, 0.72, 1.31, '#ac9676', 'outsidewood')
      for (let i = 0; i < 5; i++) a.box(-0.62 + i * 0.305, 0.38, 0.671, 0.14, 0.33, 0.06, '#6e7060', 'wood')
      a.quad([-1, 0.67, 0.79], [1, 0.67, 0.79], [1, 1.16, 0], [-1, 1.16, 0], '#82958b', 'zinc')
      a.quad([1, 0.67, -0.79], [-1, 0.67, -0.79], [-1, 1.16, 0], [1, 1.16, 0], '#7b8c81', 'zinc')
    })
    m.box(-w * 0.29, 2.43, face + 0.47, 0.15, 0.21, 1.03, '#77654d', 'outsidewood')
    m.ring(-w * 0.29, 2.29, face + 0.91, 0.13, 0.076, 0.094, '#686954', 'iron', 12)
    m.rod([-w * 0.29, 2.28, face + 0.91], [-w * 0.29, 1.04, face + 0.91], 0.012, '#a28e6d', 'wood', 5)
  }
  if (style === 'bindery' || style === 'bakery') {
    m.at(-w * 0.25, 0, face + 0.68, -0.19, (a) => {
      a.at(
        0,
        0.48,
        0,
        0,
        (b) => {
          b.box(0, 0, 0, 0.47, 0.66, 0.048, '#aa8b63', 'wood')
          b.box(0, 0, 0.029, 0.4, 0.58, 0.018, '#53635a', 'paint')
          for (let j = 0; j < 5; j++)
            b.box(0, 0.14 - j * 0.06, 0.042, j % 2 ? 0.25 : 0.32, 0.012, 0.012, '#cec8aa', 'paper')
        },
        -0.14,
      )
      for (const xx of [-0.19, 0.19]) {
        a.beam([xx, 0, -0.2], [xx, 0.79, 0.02], 0.035, 0.035, '#957d5c', 'wood')
        a.beam([xx, 0, 0.12], [xx, 0.79, 0.02], 0.035, 0.035, '#957d5c', 'wood')
      }
    })
  }
  if (n >= 2 && id % 4 === 0) {
    m.at(-w * 0.17, eave - 0.04, -d * 0.48, 0, (a) => {
      a.rod([0, 0, 0], [0, 0.91, 0], 0.025, '#8c9388', 'iron', 6)
      for (let j = 0; j < 3; j++)
        a.rod([-0.28, 0.57 + j * 0.094, 0], [0.28, 0.57 + j * 0.094, 0], 0.013, '#8c9388', 'iron', 5)
    })
  }
}
export function railOffice(m, L) {
  const { w, d, style } = L,
    wall = style === 'kiln' ? '#aa8b77' : '#aab8a8',
    H = style === 'kiln' ? 3.4 : 2.38
  m.box(0, 0.2, 0, w + 0.23, 0.39, d + 0.22, '#9c927b', 'stone')
  m.box(0, H / 2 + 0.2, 0, w, H, d, wall, style === 'kiln' ? 'brick' : 'outsidewood')
  const e = H + 0.2
  if (style === 'kiln') {
    const f = d / 2,
      W = w + 0.45
    m.quad(
      [-W / 2, e, f + 0.2],
      [W / 2, e, f + 0.2],
      [W / 2, e + 1.44, 0],
      [-W / 2, e + 1.44, 0],
      '#7b7c78',
      'roof',
    )
    m.quad(
      [W / 2, e, -f - 0.2],
      [-W / 2, e, -f - 0.2],
      [-W / 2, e + 1.44, 0],
      [W / 2, e + 1.44, 0],
      '#827d78',
      'roof',
    )
    m.tri([w / 2, e, f], [w / 2, e, -f], [w / 2, e + 1.44, 0], wall, 'brick')
    m.lathe(
      -w * 0.32,
      0,
      -d * 0.35,
      [
        [0, 0.7],
        [0.41, 0.7],
        [0.49, 0.61],
        [5.24, 0.49],
        [5.31, 0.54],
        [5.47, 0.49],
        [7.59, 0.35],
        [7.65, 0.41],
        [7.83, 0.41],
        [7.83, 0.27],
        [7.52, 0.26],
      ],
      '#9e7966',
      'brick',
      16,
    )
    for (let j = 0; j < 3; j++) {
      const xx = (j - 1) * w * 0.29
      m.box(xx, 1.88, f + 0.026, 0.94, 1.52, 0.09, '#e1c6a0', 'stone')
      m.box(xx, 1.87, f + 0.08, 0.78, 1.36, 0.045, '#78918c', 'pane2')
      for (let k = 0; k < 3; k++) m.box(xx, 1.37 + k * 0.43, f + 0.12, 0.79, 0.055, 0.05, '#758279', 'iron')
      m.box(xx, 1.86, f + 0.12, 0.049, 1.36, 0.05, '#758279', 'iron')
    }
    signFace(m, 0, 2.96, f + 0.04, w * 0.48, 0.32, 15)
  } else {
    const f = d / 2
    for (let j = 0; j < 5; j++) {
      const xx = (j - 2) * w * 0.182
      m.box(xx, 1.53, f + 0.03, w * 0.17, 1.26, 0.09, '#657e70', 'wood')
      m.box(xx, 1.55, f + 0.085, w * 0.151, 1.07, 0.036, '#c1c8b1', 'pane3')
      m.box(xx, 1.74, f + 0.12, w * 0.155, 0.047, 0.05, '#738477', 'wood')
    }
    m.box(0, 0.8, f + 0.1, w + 0.17, 0.115, 0.21, '#d4c7aa', 'wood')
    m.box(0, e + 0.08, 0, w + 0.37, 0.2, d + 0.39, '#7a8c80', 'zinc')
    const h = 0.78,
      l = w * 0.33
    m.quad(
      [-w * 0.56, e + 0.16, d * 0.57],
      [w * 0.56, e + 0.16, d * 0.57],
      [l, e + h, 0],
      [-l, e + h, 0],
      '#89968c',
      'zinc',
    )
    m.quad(
      [w * 0.56, e + 0.16, -d * 0.57],
      [-w * 0.56, e + 0.16, -d * 0.57],
      [-l, e + h, 0],
      [l, e + h, 0],
      '#859086',
      'zinc',
    )
    m.tri([w * 0.56, e + 0.16, d * 0.57], [w * 0.56, e + 0.16, -d * 0.57], [l, e + h, 0], '#8e9b8d', 'zinc')
    m.tri(
      [-w * 0.56, e + 0.16, -d * 0.57],
      [-w * 0.56, e + 0.16, d * 0.57],
      [-l, e + h, 0],
      '#8e9b8d',
      'zinc',
    )
    signFace(m, 0, 0.47, f + 0.075, w * 0.51, 0.33, 8)
  }
}
