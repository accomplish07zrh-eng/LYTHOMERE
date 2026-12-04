import { instrumentWindow, fruitDryer } from './station-homes.js'
import { Model, TAU, random, tint, blend } from '../../objects/brumere-everyday-objects/model.js'
import { ground } from '#brumere/scene/valley.js'
import { cutMaterials, signFace } from '../../atmosphere/brumere-surface-finishes/surfaces.js'
import { pot, planter } from '../../objects/brumere-everyday-objects/objects.js'
import { hasQuayWindow, buildQuayWindow, quayStall, postalOriel } from './shopwindows.js'
import { facadeCraft, railOffice } from './frontages.js'
import { furnished } from './interiors.js'
import { roofFinish, roofMaterial, buildingFabric, architecturalRoof, streetAddition } from './roofscapes.js'
const woods = ['#566d65', '#655448', '#626877', '#52716d', '#755f57', '#55665c']
const awnings = [
  ['#9d6257', '#d7bf9e'],
  ['#637e75', '#dcccb0'],
  ['#9b7b55', '#dfcba5'],
  ['#6c7986', '#c9c7b7'],
]
const glasses = ['#9caead', '#acbab1', '#b4aa94', '#889c9e', '#92a9ab', '#c7b99e']
const sashViews = [[0,.04,.84,.93],[.94,.21,.18,.93],[.18,.04,.98,.76],[.06,.26,.85,.96],[.88,.13,.07,.87],[.13,.10,.94,.96]]
function face(m, x, y, z, w, h, low, high, kind, crop = [0,0,1,1]) {
  const [u,v,right,top] = crop
  const b = [x - w / 2, y - h / 2, z],
    c = [x + w / 2, y - h / 2, z],
    d = [x + w / 2, y + h / 2, z],
    e = [x - w / 2, y + h / 2, z]
  m.quad(
    b,
    c,
    d,
    e,
    high,
    kind,
    [
      [u,v], [right,v], [right,top], [u,top],
    ],
    [low, low, high, high],
  )
}
export function sash(m, x, y, z, w, h, seed, frame = '#626c63', shutter = false) {
  const r = random(seed * 137 + 41)
  const base = glasses[Math.floor(r() * glasses.length)],
    g = seed % 9 === 0 ? 'glass' : `pane${seed % 4}`
  m.box(x, y, z + 0.022, w + 0.16, h + 0.15, 0.11, '#746e61', 'wood')
  face(m, x, y, z + 0.081, w, h, tint(base, 0.61), tint(base, 1.08), g, sashViews[(seed*7+Math.floor(seed/4))%sashViews.length])
  const f = 0.054
  for (const s of [-1, 1]) {
    m.box(x + s * (w / 2 - f / 2), y, z + 0.099, f, h + 0.035, 0.088, frame, 'wood')
    m.box(x, y + s * (h / 2 - f / 2), z + 0.098, w, f, 0.09, frame, 'wood')
  }
  m.box(x, y, z + 0.107, 0.041, h, 0.05, frame, 'wood')
  m.box(x, y + h * 0.18, z + 0.108, w, 0.037, 0.05, frame, 'wood')
  if (seed % 3 !== 0) {
    const s = seed % 2 ? 1 : -1,
      edge = x + s * (w * 0.46),
      ww = w * (0.12 + r() * 0.19)
    m.quad(
      [edge, y - h * 0.39, z + 0.089],
      [edge - s * ww * 0.65, y - h * 0.36, z + 0.089],
      [edge - s * ww, y + h * 0.45, z + 0.089],
      [edge, y + h * 0.45, z + 0.089],
      '#d3c7ae',
      'cloth',
    )
    for (let k = 0; k < 3; k++)
      m.box(
        edge - s * ww * (0.2 + k * 0.22),
        y + h * 0.04,
        z + 0.092,
        0.012,
        h * 0.74,
        0.006,
        '#bbaf9c',
        'inner',
      )
  }
  m.box(x, y - h / 2 - 0.067, z + 0.12, w + 0.29, 0.095, 0.255, '#c5baa0', 'stone')
  if (shutter) {
    for (const s of [-1, 1]) {
      const xx = x + s * (w * 0.5 + w * 0.155 + 0.074)
      m.box(xx, y, z + 0.026, w * 0.3, h + 0.035, 0.076, frame, 'outsidewood')
      for (let j = 0; j < 6; j++)
        m.box(xx, y - h * 0.37 + j * h * 0.145, z + 0.08, w * 0.248, 0.043, 0.039, tint(frame, 1.24), 'wood')
      for (const hh of [-0.35, 0.35])
        m.box(xx, y + h * hh, z + 0.102, w * 0.28, 0.028, 0.018, '#56594e', 'iron')
    }
  }
}
function balcony(m, x, y, z, w, col) {
  m.box(x, y, z + 0.25, w, 0.13, 0.68, '#b4a58d', 'stone')
  for (let j = 0; j < 3; j++) {
    const xx = x + (j - 1) * w * 0.39
    m.beam([xx, y - 0.4, z], [xx, y - 0.067, z + 0.47], 0.075, 0.075, col, 'iron')
  }
  for (const xx of [x - w / 2, x + w / 2]) {
    m.rod([xx, y + 0.04, z + 0.55], [xx, y + 0.67, z + 0.55], 0.031, col, 'iron')
    m.rod([xx, y + 0.65, z + 0.55], [xx, y + 0.65, z], 0.033, col, 'iron')
  }
  m.rod([x - w / 2, y + 0.65, z + 0.55], [x + w / 2, y + 0.65, z + 0.55], 0.037, col, 'iron')
  m.rod([x - w / 2, y + 0.2, z + 0.55], [x + w / 2, y + 0.2, z + 0.55], 0.023, col, 'iron')
  const n = Math.ceil(w / 0.21)
  for (let j = 1; j < n; j++) {
    const xx = x - w / 2 + (j * w) / n
    m.rod([xx, y + 0.07, z + 0.55], [xx, y + 0.62, z + 0.55], 0.016, col, 'iron', 5)
    if (j % 2) m.ring(xx, y + 0.42, z + 0.55, 0.077, 0.064, 0.025, col, 'iron', 9)
  }
}
function awning(m, x, y, z, w, stripes, drop = 0.8) {
  const n = Math.max(5, Math.round(w / 0.44)),
    sw = w / n
  for (let i = 0; i < n; i++) {
    const a = x - w / 2 + sw * i,
      b = a + sw + 0.001,
      c = stripes[i % 2]
    const p0 = [a, y, z],
      p1 = [a, y - 0.09, z + drop * 0.34],
      p2 = [a, y - 0.32, z + drop * 0.82],
      p3 = [a, y - 0.355, z + drop]
    const next = (p) => [b, p[1], p[2]]
    for (const [l, r] of [
      [p0, p1],
      [p1, p2],
      [p2, p3],
    ])
      m.quad(r, next(r), next(l), l, c, 'cloth')
    let pts = [
      [a, y - 0.34],
      [b, y - 0.34],
      [b, y - 0.47],
      [b - sw * 0.13, y - 0.51],
      [(a + b) / 2, y - 0.54],
      [a + sw * 0.13, y - 0.51],
      [a, y - 0.47],
    ]
    m.extrusion(pts, z + drop - 0.018, z + drop + 0.011, c, 'cloth')
  }
  for (const s of [-1, 1]) {
    const xx = x + s * w * 0.47
    m.rod([xx, y - 0.8, z], [xx, y - 0.37, z + drop], 0.026, '#685c4c', 'iron')
    m.rod([xx, y - 0.05, z], [xx, y - 0.36, z + drop], 0.023, '#71614f', 'iron')
  }
}
function hip(m, w, d, y, h, ridge, color, wall, kind = 'roof') {
  const l = -w / 2,
    r = w / 2,
    f = d / 2,
    b = -f,
    rr = (w * ridge) / 2
  const lf = [l, y, f],
    rf = [r, y, f],
    lb = [l, y, b],
    rb = [r, y, b],
    a = [-rr, y + h, 0],
    c = [rr, y + h, 0]
  m.quad(lf, rf, c, a, color, kind, [
    [0, 0],
    [w, 0],
    [w / 2 + rr, Math.hypot(f, h)],
    [w / 2 - rr, Math.hypot(f, h)],
  ])
  m.quad(rb, lb, a, c, tint(color, 0.97), kind, [
    [0, 0],
    [w, 0],
    [w / 2 + rr, Math.hypot(f, h)],
    [w / 2 - rr, Math.hypot(f, h)],
  ])
  m.tri(lb, lf, a, ridge > 0.99 ? wall : color, ridge > 0.99 ? 'plaster' : kind, [
    [0, 0],
    [d, 0],
    [f, Math.hypot(h, w / 2 - rr)],
  ])
  m.tri(rf, rb, c, ridge > 0.99 ? wall : color, ridge > 0.99 ? 'plaster' : kind, [
    [0, 0],
    [d, 0],
    [f, Math.hypot(h, w / 2 - rr)],
  ])
  for (const zz of [b, f]) m.box(0, y - 0.016, zz, w + 0.055, 0.117, 0.092, '#676b63', 'zinc')
  m.beam(a, c, 0.119, 0.13, tint(color, 1.29), 'zinc')
  if (ridge < 0.99)
    for (const [p, q] of [
      [lf, a],
      [lb, a],
      [rf, c],
      [rb, c],
    ])
      m.beam(p, q, 0.07, 0.085, tint(color, 1.2), 'zinc')
}
function dormer(m, x, y, z, w, col, metal) {
  m.at(x, y, z, 0, (a) => {
    a.box(0, 0.35, -0.16, w, 0.69, 0.67, '#acaa93', 'wood')
    sash(a, 0, 0.37, 0.19, w * 0.69, 0.48, 14, '#6a736b')
    a.at(0, 0, -0.12, Math.PI / 2, (b) => hip(b, 0.93, w + 0.15, 0.7, 0.35, 1, metal, col))
  })
}
function roof(m, lot, eave, trim) {
  const { w, d, style, wall, id } = lot,
    c = roofFinish(lot),
    covering = roofMaterial(lot),
    h = 1.36 + (id % 4) * 0.17
  const replacement = architecturalRoof(m, lot, eave, trim, c)
  if (replacement !== null) return replacement
  let peak = eave + h
  const W = w + 0.48,
    D = d + 0.48
  m.box(0, eave - 0.055, 0, W - 0.08, 0.135, D - 0.08, '#696b60', 'wood')
  m.box(0, eave - 0.17, 0, w + 0.2, 0.1, d + 0.2, trim, 'wood')
  if (style === 'mansard' || style === 'bindery' || style === 'inn') {
    const y = eave + 1.03,
      ww = W - 0.98,
      dd = D - 0.98
    const bg = [
        [-W / 2, eave, D / 2],
        [W / 2, eave, D / 2],
        [W / 2, eave, -D / 2],
        [-W / 2, eave, -D / 2],
      ],
      tp = [
        [-ww / 2, y, dd / 2],
        [ww / 2, y, dd / 2],
        [ww / 2, y, -dd / 2],
        [-ww / 2, y, -dd / 2],
      ]
    for (let j = 0; j < 4; j++) {
      const k = (j + 1) % 4
      m.quad(bg[j], bg[k], tp[k], tp[j], c, covering)
      m.beam(bg[j], tp[j], 0.07, 0.07, tint(c, 1.2), 'zinc')
    }
    hip(m, ww + 0.07, dd + 0.07, y, 0.74, 0.49, tint(c, 1.05), wall, covering)
    for (const s of [-1, 1]) dormer(m, s * w * 0.261, eave + 0.15, d / 2 + 0.04, 0.78, wall, c)
    peak = y + 0.74
  } else if (['gable', 'timber', 'bakery', 'dutch', 'cottage'].includes(style)) {
    m.at(0, 0, 0, Math.PI / 2, (a) => hip(a, D, W, eave, h, 1, c, wall, covering))
    if (style === 'dutch') {
      const ww = w * 0.53,
        outline = [
          [-ww, eave - 0.1],
          [-ww, eave + 0.26],
          [-ww * 0.78, eave + 0.26],
          [-ww * 0.78, eave + 0.68],
          [-ww * 0.56, eave + 0.68],
          [-ww * 0.56, eave + 1.04],
          [-ww * 0.32, eave + 1.04],
          [-ww * 0.32, eave + 1.37],
          [-0.19, eave + 1.37],
          [-0.19, eave + 1.71],
          [0.19, eave + 1.71],
          [0.19, eave + 1.37],
          [ww * 0.32, eave + 1.37],
          [ww * 0.32, eave + 1.04],
          [ww * 0.56, eave + 1.04],
          [ww * 0.56, eave + 0.68],
          [ww * 0.78, eave + 0.68],
          [ww * 0.78, eave + 0.26],
          [ww, eave + 0.26],
          [ww, eave - 0.1],
        ]
      m.extrusion(outline, d / 2 + 0.17, d / 2 + 0.35, wall, 'plaster')
      for (let j = 1; j < outline.length; j++) {
        const a = outline[j - 1],
          b = outline[j]
        if (a[1] === b[1] && a[1] > eave)
          m.box(
            (a[0] + b[0]) / 2,
            a[1] + 0.026,
            d / 2 + 0.3,
            Math.abs(a[0] - b[0]) + 0.08,
            0.064,
            0.27,
            '#d8c7aa',
            'stone',
          )
      }
      sash(m, 0, eave + 0.55, d / 2 + 0.35, 0.5, 0.65, 25, trim)
    } else {
      if (h > 1.4) sash(m, 0, eave + 0.46, d / 2 + 0.253, 0.53, 0.55, id + 12, trim)
      if (style === 'timber') {
        for (const ss of [-1, 1])
          m.beam(
            [ss * w * 0.43, eave + 0.01, d / 2 + 0.25],
            [0, eave + h - 0.1, d / 2 + 0.25],
            0.105,
            0.09,
            trim,
            'wood',
          )
        m.box(0, eave + h * 0.5, d / 2 + 0.29, 0.12, h, 0.1, trim, 'wood')
      }
    }
  } else if (style === 'workshop' || style === 'boatshop') {
    const count = style === 'workshop' ? 3 : 2,
      ww = W / count
    for (let j = 0; j < count; j++) {
      const a = -W / 2 + j * ww,
        b = a + ww,
        up = eave + 0.74
      m.quad([a, eave, D / 2], [b, up, D / 2], [b, up, -D / 2], [a, eave, -D / 2], c, 'zinc')
      m.quad([b, up, D / 2], [b, eave, D / 2], [b, eave, -D / 2], [b, up, -D / 2], '#9aaea9', 'glass')
      m.tri([a, eave, D / 2], [b, eave, D / 2], [b, up, D / 2], wall, 'wood')
      for (let k = 0; k <= 6; k++)
        m.beam(
          [a, eave, -D / 2 + (k * D) / 6],
          [b, up, -D / 2 + (k * D) / 6],
          0.042,
          0.042,
          '#85948b',
          'zinc',
        )
    }
    peak = eave + 0.74
  } else {
    hip(m, W, D, eave, h, style === 'bay' ? 0.62 : 0.42, c, wall, covering)
    if (style === 'hip' || style === 'bay') dormer(m, -w * 0.12, eave + 0.26, d * 0.42, 0.82, wall, c)
  }
  return peak
}
function chimney(m, x, y, z, color) {
  m.box(x, y + 0.58, z, 0.43, 1.16, 0.49, color, 'brick')
  m.box(x, y + 0.14, z, 0.58, 0.14, 0.64, '#747976', 'zinc')
  m.box(x, y + 1.11, z, 0.53, 0.12, 0.59, '#b7a083', 'stone')
  for (const dx of [-0.12, 0.12])
    m.lathe(
      x + dx,
      y + 1.16,
      z,
      [
        [0, 0.088],
        [0.2, 0.078],
        [0.225, 0.098],
        [0.266, 0.095],
        [0.266, 0.065],
        [0.205, 0.058],
      ],
      '#a47559',
      'brick',
      8,
    )
}
function groundFacade(m, L, trim, eave) {
  if (hasQuayWindow(L)) {
    buildQuayWindow(m, L, eave, trim)
    return
  }
  const { w, d, id, style, sign } = L,
    z = d / 2,
    shop = sign >= 0
  const xDoor = shop ? w * 0.275 : -w * 0.12,
    dw = shop ? 0.88 : 0.85
  m.box(0, eave / 2, 0, w, eave, d, L.wall, L.wallMaterial)
  const panel = blend(trim, '#3c4944', 0.34)
  m.box(0, 0.2, z + 0.021, w + 0.035, 0.39, 0.13, '#ad9e86', 'stone')
  if (shop) {
    m.box(0, 1.04, z + 0.068, w - 0.19, 1.86, 0.115, panel, 'wood')
    const start = -w / 2 + 0.27,
      end = xDoor - dw / 2 - 0.18,
      ww = end - start
    const winC = `pane${(id + 1) % 4}`
    face(m, (start + end) / 2, 1.05, z + 0.145, ww, 1.28, '#84796c', '#beae93', winC)
    for (let i = 0; i <= 3; i++)
      m.box(start + (ww * i) / 3, 1.09, z + 0.173, 0.054, 1.33, 0.077, trim, 'wood')
    m.box((start + end) / 2, 1.52, z + 0.179, ww, 0.048, 0.081, trim, 'wood')
    m.box((start + end) / 2, 0.397, z + 0.178, ww + 0.095, 0.105, 0.22, trim, 'wood')
    for (let i = 0; i < 6; i++) {
      const xx = start + 0.21 + ((ww - 0.37) * i) / 5
      if (style === 'bindery' || style === 'dutch') {
        m.box(
          xx,
          0.53 + (i % 3) * 0.022,
          z + 0.155,
          0.11,
          0.24 + (i % 3) * 0.045,
          0.025,
          ['#947564', '#627973', '#a49472'][i % 3],
          'inner',
        )
      } else if (i % 2 === 0)
        m.lathe(
          xx,
          0.45,
          z + 0.159,
          [
            [0, 0.07],
            [0.11, 0.082],
            [0.17, 0.045],
            [0.23, 0.037],
            [0.23, 0],
          ],
          '#b4a286',
          'inner',
          7,
        )
    }
    for (const s of [-1, 1]) {
      m.box(s * (w / 2 - 0.155), 0.99, z + 0.146, 0.105, 1.87, 0.14, trim, 'wood')
      m.box(s * (w / 2 - 0.155), 0.26, z + 0.16, 0.17, 0.43, 0.17, tint(trim, 1.2), 'wood')
    }
    signFace(m, 0, 2.27, z + 0.095, w - 0.34, 0.42, sign)
    if (!['workshop', 'boatshop', 'mill', 'bay', 'inn'].includes(style))
      awning(
        m,
        (start + end) / 2,
        1.96,
        z + 0.17,
        ww + 0.26,
        style === 'bindery'
          ? ['#668578', '#779184']
          : style === 'mansard'
            ? ['#a4746a', '#b28375']
            : awnings[id % 4],
        0.67 + 0.1 * (id % 3),
      )
  }
  m.box(xDoor, 0.99, z + 0.145, dw + 0.12, 1.96, 0.105, '#60594d', 'wood')
  m.box(xDoor, 0.945, z + 0.206, dw - 0.02, 1.81, 0.08, trim, 'wood')
  face(m, xDoor, 1.21, z + 0.252, dw - 0.21, 0.96, '#9a9989', '#c1bd9f', `lit${id % 4}`)
  m.box(xDoor, 1.43, z + 0.264, dw - 0.2, 0.038, 0.035, trim, 'wood')
  m.box(xDoor, 0.43, z + 0.255, dw - 0.2, 0.33, 0.038, tint(trim, 1.18), 'wood')
  m.box(xDoor + dw * 0.31, 0.8, z + 0.29, 0.045, 0.14, 0.041, '#c7a36e', 'brass')
  m.box(xDoor, 0.036, z + 0.32, dw + 0.25, 0.085, 0.45, '#cec0a6', 'stone')
  if (!shop) {
    if (L.ridgePorch && style === 'bay') instrumentWindow(m,L)
    else if (L.ridgePorch && style === 'dutch') fruitDryer(m,L)
    else sash(m, w * 0.265, 1.29, z, 0.83, 1.02, id + 22, trim, id % 2 === 0)
    m.box(xDoor, 2.03, z + 0.26, dw + 0.45, 0.105, 0.66, '#6d7872', 'zinc')
  }
}
function usual(m, L) {
  const { w, d, n, wall, id, style } = L,
    trim = woods[(id * 3 + 1 + Math.floor(id / 3)) % woods.length],
    eave = 2.59 + (n - 1) * 1.99
  groundFacade(m, L, trim, eave)
  for (let k = 1; k < n; k++) {
    const y = 2.56 + (k - 1) * 1.99
    m.box(
      0,
      y - 0.035,
      0,
      w + 0.15,
      0.15,
      d + 0.16,
      style === 'timber' ? trim : blend(wall, '#e2d3b5', 0.39),
      'wood',
    )
    const postWindow = k === 1 && L.zone === 'quay' && L.sign === 5
    const cnt = w > 5.35 ? 3 : 2
    for (let j = 0; j < cnt; j++) {
      const x = ((j - (cnt - 1) / 2) * w) / (cnt + 0.12),
        seed = id * 11 + k * 3 + j
      if (postWindow && x > 0) continue
      const wWin = Math.min(1.04, (w / cnt) * 0.57)
      sash(
        m,
        x,
        y + 0.96,
        d / 2,
        wWin,
        1.2,
        seed,
        trim,
        (style === 'cottage' || style === 'hip' || (id + j) % 5 === 2) && cnt < 3,
      )
      if ((seed % 5 === 1 || style === 'bindery') && style !== 'bay')
        planter(m, x, y + 0.23, d / 2 + 0.17, wWin + 0.06, seed)
    }
    for (let j = 0; j < 2; j++)
      m.at(w / 2, y + 0.96, (j - 0.5) * d * 0.49, Math.PI / 2, (a) =>
        sash(a, 0, 0, 0, 0.81, 1.1, id + k + j * 3, trim, id % 7 === 0),
      )
    if (style === 'timber') {
      for (const x of [-w / 2 + 0.08, 0, w / 2 - 0.08])
        m.box(x, y + 0.99, d / 2 + 0.05, 0.11, 1.99, 0.11, trim, 'wood')
      for (const s of [-1, 1])
        m.beam(
          [s * w * 0.48, y + 0.14, d / 2 + 0.072],
          [s * w * 0.32, y + 0.72, d / 2 + 0.072],
          0.085,
          0.08,
          trim,
          'wood',
        )
    }
    if ((style === 'inn' || style === 'mansard' || style === 'bay') && k === 1) {
      if (postWindow) postalOriel(m, L, y, trim)
      else if (style === 'bay') {
        const xx = w * 0.16
        m.box(xx, y + 0.79, d / 2 + 0.24, w * 0.42, 1.53, 0.52, wall, 'plaster')
        sash(m, xx, y + 0.84, d / 2 + 0.5, w * 0.27, 1.05, id + 5, trim)
        m.box(xx, y + 1.63, d / 2 + 0.27, w * 0.48, 0.14, 0.7, '#738983', 'zinc')
        for (const s of [-1, 1])
          m.beam(
            [xx + s * w * 0.14, y - 0.24, d / 2],
            [xx + s * w * 0.14, y + 0.03, d / 2 + 0.46],
            0.09,
            0.1,
            trim,
            'wood',
          )
      } else balcony(m, 0, y + 0.065, d / 2, style === 'inn' ? w * 0.83 : w * 0.56, trim)
    }
  }
  m.at(w / 2, 1.3, -d * 0.2, Math.PI / 2, (a) => sash(a, 0, 0, 0, 1.0, 1.03, id + 62, trim))
  if (style === 'workshop')
    m.at(w / 2, 1.3, d * 0.23, Math.PI / 2, (a) => sash(a, 0, 0, 0, 0.95, 1.04, id + 66, trim))
  facadeCraft(m, L, eave, trim)
  streetAddition(m, L, eave, trim)
  const peak = roof(m, L, eave, trim),
    cx = w * (id % 2 ? 0.29 : -0.3),
    cz = -d * 0.2
  chimney(m, cx, peak - 0.48, cz, id % 2 ? '#9a7564' : '#ad8c72')
  const pipeX = w / 2 - 0.12
  m.rod([pipeX, 0.14, d / 2 + 0.094], [pipeX, eave - 0.16, d / 2 + 0.094], 0.053, '#77847c', 'zinc', 8)
  for (let y = 0.65; y < eave; y += 1.45) m.box(pipeX, y, d / 2 + 0.09, 0.15, 0.048, 0.14, '#636c64', 'iron')
  if (L.ridgePorch) {
    const u=w/2+.19, v=d/2-.31, c=Math.cos(L.angle), s=Math.sin(L.angle)
    const foot=ground(L.x+c*u+s*v,L.z-s*u+c*v)-L.y
    const bend=[u,.014,d/2+.092], elbow=[u,-.20,v], shoe=[u+.10,foot+.11,v]
    m.rod([pipeX,.14,d/2+.094],bend,.053,'#77847c','zinc',9)
    m.rod(bend,elbow,.053,'#77847c','zinc',9)
    m.rod(elbow,[u,foot+.25,v],.053,'#77847c','zinc',9)
    m.rod([u,foot+.25,v],shoe,.056,'#717e77','zinc',9)
    m.box(u+.09,foot+.040,v,.25,.095,.24,'#858779','stone')
    for(const offset of [-.060,0,.06])m.box(u+.09+offset,foot+.090,v,.027,.012,.17,'#586860','iron')
    m.box(u-.047,(foot-.19)/2,v,.13,.041,.085,'#737e75','iron')
  }
  if (n === 3 && id % 3 === 0)
    m.at(w / 2 + 0.07, 2.8, -d * 0.36, Math.PI / 2, (a) => {
      a.box(0, 0, 0, 0.68, 0.44, 0.24, '#abae9c', 'iron')
      a.ring(0, 0, 0.127, 0.163, 0.13, 0.015, '#68736d', 'iron', 14)
      for (let j = 0; j < 5; j++) a.box(0.2, 0.13 - j * 0.057, 0.135, 0.17, 0.016, 0.015, '#747c71', 'iron')
    })
  return [cx + 0.12, peak + 0.95, cz]
}

function greenhouse(m, w, d, y = 0) {
  const base = '#718980',
    rib = '#79968a'
  m.box(0, y - 0.06, 0, w, 1.49, d, '#b5ad92', 'stone')
  m.box(0, y + 0.7, 0, w - 0.15, 0.055, d - 0.15, '#b4aa89', 'pave')
  for (const side of [-1, 1]) {
    const xx = side * w * 0.27
    m.box(xx, y + 0.98, 0, w * 0.24, 0.1, d * 0.73, '#a48e6c', 'wood')
    for (const j of [-1, 0, 1]) {
      m.box(xx, y + 0.832, j * d * 0.28, 0.12, 0.28, 0.43, '#92866b', 'wood')
      pot(m, xx, y + 1.035, j * d * 0.27, 0.72 + (j + 1) * 0.21, 19 + j * 2 + side, j === 1)
    }
  }
  const eave = y + 1.91,
    rr = w / 2
  for (let k = 0; k < 10; k++) {
    const a = (k * Math.PI) / 10,
      b = ((k + 1) * Math.PI) / 10
    const p = (t, z) => [Math.cos(t) * rr, eave + Math.sin(t) * 1.06, z]
    m.quad(p(b, d / 2), p(a, d / 2), p(a, -d / 2), p(b, -d / 2), k % 3 ? '#9eb9ae' : '#afc4b6', 'greenGlass')
    m.beam(p(a, -d / 2), p(a, d / 2), 0.042, 0.048, rib, 'zinc')
    for (let j = 0; j <= 5; j++) {
      const z = -d / 2 + (d * j) / 5
      m.beam(p(a, z), p(b, z), 0.065, 0.073, base, 'zinc')
    }
    m.tri([0, eave, d / 2], p(a, d / 2), p(b, d / 2), '#b4c7b9', 'greenGlass')
  }
  for (const s of [-1, 1]) {
    m.box(s * (rr - 0.012), y + 1.3, 0, 0.065, 1.23, d, '#a0b8ab', 'greenGlass')
    for (let j = 0; j <= 5; j++)
      m.box(s * rr, y + 1.28, -d / 2 + (j * d) / 5, 0.09, 1.33, 0.072, base, 'zinc')
    m.box(s * rr, eave, 0, 0.13, 0.105, d + 0.11, base, 'zinc')
  }
  for (const s of [-1, 1]) {
    m.box(0, y + 1.29, (s * d) / 2, w, 1.24, 0.064, '#abbdac', 'greenGlass')
    for (let j = 0; j < 7; j++) {
      const x = -rr + (w * j) / 6,
        h = 1.24 + Math.sqrt(Math.max(0, 1 - (x / rr) ** 2)) * 1.06
      m.box(x, y + 0.68 + h / 2, s * (d / 2 + 0.038), 0.065, h, 0.079, base, 'zinc')
    }
    m.box(0, eave, s * (d / 2 + 0.055), w, 0.086, 0.09, rib, 'zinc')
    m.box(0, y + 1.28, s * (d / 2 + 0.04), w, 0.058, 0.09, rib, 'zinc')
  }
  m.box(0, y + 0.95, d / 2 + 0.1, 0.8, 1.84, 0.1, base, 'wood')
  sash(m, 0, y + 1.26, d / 2 + 0.16, 0.58, 0.94, 21, base)
  m.lathe(
    0,
    eave + 1.045,
    -d * 0.27,
    [
      [0, 0.08],
      [0.12, 0.07],
      [0.24, 0],
    ],
    '#a4a37d',
    'brass',
    8,
  )
}
function clock(m, x, y, z, angle = 0) {
  m.at(x, y, z, angle, (a) => {
    a.ring(0, 0, 0.02, 0.73, 0.61, 0.115, '#b7a378', 'brass', 36)
    const pts = []
    for (let k = 0; k < 32; k++) pts.push([0.61 * Math.cos((k * TAU) / 32), 0.61 * Math.sin((k * TAU) / 32)])
    a.extrusion(pts, -0.02, 0.08, '#ded3ab', 'lit3')
    for (let k = 0; k < 12; k++) {
      const t = (k * TAU) / 12
      a.beam(
        [0.49 * Math.sin(t), 0.49 * Math.cos(t), 0.095],
        [0.565 * Math.sin(t), 0.565 * Math.cos(t), 0.095],
        0.035,
        0.022,
        '#4f554d',
        'iron',
      )
    }
    a.ring(0, 0, 0.14, 0.066, 0.01, 0.02, '#9d8256', 'brass', 12)
  })
}
function civic(m, L) {
  const { w, d } = L
  m.at(1.07, 0, -0.1, 0, (a) => greenhouse(a, w - 0.99, d))
  const x = -w * 0.32,
    z = d * 0.18,
    tw = 2.26
  m.at(x, 0, z, 0, (a) => {
    a.box(0, 3.1, 0, tw, 6.2, tw, '#c0ad8e', 'stone')
    for (const h of [0.28, 2.51, 4.21, 6.12]) a.box(0, h, 0, tw + 0.23, 0.18, tw + 0.23, '#d9c6a7', 'stone')
    for (const s of [-1, 1])
      for (const t of [-1, 1])
        a.box(s * (tw / 2 - 0.07), 3.32, t * (tw / 2 - 0.07), 0.16, 5.62, 0.16, '#d6c4a7', 'stone')
    sash(a, 0, 3.31, tw / 2, 0.53, 1.08, 25, '#758679')
    clock(a, 0, 5.12, tw / 2 + 0.07)
    clock(a, tw / 2 + 0.07, 5.12, 0, Math.PI / 2)
    a.at(0, 6.2, 0, Math.PI / 4, (b) =>
      b.lathe(
        0,
        0,
        0,
        [
          [0, 1.81],
          [0.17, 1.77],
          [0.48, 1.36],
          [0.79, 0.94],
          [1.02, 0.68],
          [1.11, 0.66],
        ],
        '#678c82',
        'zinc',
        4,
      ),
    )
    a.lathe(
      0,
      7.25,
      0,
      [
        [0, 0.57],
        [0.49, 0.55],
        [0.54, 0.62],
        [0.59, 0.66],
        [0.84, 0.44],
        [1.13, 0.21],
        [1.31, 0.09],
        [1.71, 0.03],
      ],
      '#759789',
      'zinc',
      8,
    )
    for (let j = 0; j < 8; j++) {
      const t = (j * TAU) / 8
      a.rod(
        [0.54 * Math.sin(t), 7.29, 0.54 * Math.cos(t)],
        [0.54 * Math.sin(t), 7.71, 0.54 * Math.cos(t)],
        0.031,
        '#465f56',
        'iron',
        6,
      )
    }
    a.rod([0, 8.7, 0], [0, 9.35, 0], 0.033, '#b59960', 'brass')
    a.beam([-0.28, 9.18, 0], [0.35, 9.18, 0], 0.035, 0.035, '#a38c62', 'brass')
    a.tri([0.27, 9.08, 0], [0.51, 9.2, 0], [0.29, 9.33, 0], '#aa9260', 'brass')
    signFace(a, 0, 1.68, tw / 2 + 0.05, 1.55, 0.37, 13)
  })
}
export function makeBuilding(staticModel, L, materials, scene, ledger) {
  const fabric = buildingFabric(L)
  L = { ...L, wall: fabric.wall, wallMaterial: fabric.material }
  let closer = staticModel,
    fade,
    skin
  if (L.hero) {
    fade = { value: 0 }
    skin = cutMaterials(materials)
    closer = new Model(skin)
  }
  const place = (model, fn) => model.at(L.x, L.y, L.z, L.angle, fn)
  place(staticModel, (m) => {
    const c = Math.cos(L.angle), s = Math.sin(L.angle)
    function footing(x, z, w, d, top, minimumDepth, stone) {
      let bottom = top - minimumDepth
      for (const u of [x-w/2,x+w/2]) for (const v of [z-d/2,z+d/2])
        bottom = Math.min(bottom, ground(L.x+c*u+s*v,L.z-s*u+c*v) - L.y - .13)
      m.box(x, (top+bottom)/2, z, w, top-bottom, d, stone, 'stone')
    }
    footing(0, 0, L.w+.14, L.d+.15, .015, .81, '#928b78')
    m.box(0, -0.015, 0, L.w + 0.21, 0.12, L.d + 0.22, '#c2b299', 'stone')
    if (L.hero) furnished(m, L)
    const doorX = L.sign >= 0 ? L.w * 0.275 : -L.w * 0.12
    if (!L.hillEntry && !L.ridgePorch) for (let i=0; i<3; i++)
      footing(doorX, L.d/2+.27+i*.2, 1.16+i*.09, .50, -.035-i*.115, .17, '#b9ad97')
    if (L.zone === 'quay') quayStall(m, L)
  })
  let smoke
  place(closer, (m) => {
    if (L.style === 'glasshouse') greenhouse(m, L.w, L.d)
    else if (L.style === 'hall') civic(m, L)
    else if (L.style === 'kiln' || L.style === 'signal') railOffice(m, L)
    else smoke = usual(m, L)
  })
  if (L.hero) {
    const group = closer.finish(L.style + ' · removable exterior')
    scene.add(group)
    ledger.rooms.push({ L, fade, skin, group })
  }
  if (smoke && L.id % 3 === 0) {
    const [x, y, z] = smoke
    ledger.chimneys.push([
      L.x + x * Math.cos(L.angle) + z * Math.sin(L.angle),
      L.y + y,
      L.z - x * Math.sin(L.angle) + z * Math.cos(L.angle),
      L.id,
    ])
  }
}
