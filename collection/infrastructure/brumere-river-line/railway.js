import { buildPlatformCanopy } from './platform-canopy.js'
import { railPoint, riverSpan, buildEstuaryTruss } from './rail-crossing.js'
import { ground, riverZ, halfRiver, bank, railZ, railY, tangent } from '#brumere/scene/geography.js'
import { bench } from '../../objects/brumere-everyday-objects/objects.js'
import { signFace } from '../../atmosphere/brumere-surface-finishes/surfaces.js'

function vault(m, L, width, spring, arch, deck, bottom, col, rich = true) {
  const rad = L * .445, front = width / 2, blocks = rich ? 17 : 15
  const point = (a, r) => [Math.cos(a) * (rad + r), spring + Math.sin(a) * (arch + r)]
  const pts = [[-L / 2, deck], [L / 2, deck], [L / 2, bottom], [rad, bottom]]
  for (let j = 0; j <= blocks * 2; j++) pts.push(point(j * Math.PI / (blocks * 2), 0))
  pts.push([-rad, bottom], [-L / 2, bottom])
  m.extrusion(pts, -front, front, col, 'stone')

  // Each dressed block has a single quarry face. Horizontal mortar belongs to the wall behind it.
  const patch = [[.22,.105],[.39,.115],[.38,.238],[.21,.225]]
  const tones = ['#b9b09b', '#c2b7a1', '#beb39d', '#b7ae99', '#c1b7a4']
  for (const side of [-1, 1]) {
    const zz = side * front
    function face(points, colour) {
      m.quad(...(side > 0 ? points : points.reverse()), colour, 'stone', patch)
    }
    for (let j = 0; j < blocks; j++) {
      const key = j === (blocks - 1) / 2, rim = key ? .276 : .22
      const t = Math.PI * j / blocks + .0028, u = Math.PI * (j + 1) / blocks - .0028
      const depth = key ? .059 : .045, colour = tones[(j * 3 + (rich ? 1 : 0)) % tones.length]
      const outline = (inset, z) => [
        point(t + inset / rad, -.012 + inset), point(t + inset / rad, rim - inset),
        point(u - inset / rad, rim - inset), point(u - inset / rad, -.012 + inset),
      ].map(([x,y]) => [x,y,z])
      const root = outline(0, zz - side * .012), lip = outline(0, zz + side * (depth - .018))
      const cut = outline(.016, zz + side * depth)
      face([...cut], colour)
      for (let i = 0; i < 4; i++) {
        const k = (i + 1) % 4
        face([root[i], root[k], lip[k], lip[i]], colour)
        face([lip[i], lip[k], cut[k], cut[i]], colour)
      }
    }
    m.box(0, deck - .06, zz, L, .14, .13, '#c5b397', 'stone')
  }
}

export function archBridge(m, cx) {
  const mid = riverZ(cx),
    len = halfRiver(cx) * 2 + 2.0,
    w = 3.04,
    ry = -Math.PI / 2 + 0.057,
    by = Math.max(ground(cx, bank(cx, -1)), ground(cx, bank(cx, 1)))
  m.at(cx, 0, mid, ry, (a) => {
    const n = 3,
      span = len / n,
      top = (x) => by + 0.16 + 0.71 * Math.cos((Math.min(1, Math.abs(x) / (len / 2)) * Math.PI) / 2)
    for (let i = 0; i < n; i++) {
      const x = -len / 2 + (i + 0.5) * span
      a.at(x, 0, 0, 0, (b) => vault(b, span, w, 0.12, 1.01, by + 0.28, -0.92, '#9d9582'))
    }
    for (let j = 0; j < 28; j++) {
      const x = -len / 2 + (len * j) / 28,
        e = -len / 2 + (len * (j + 1)) / 28,
        h = top(x),
        h2 = top(e)
      a.quad([x, h, w / 2], [e, h2, w / 2], [e, h2, -w / 2], [x, h, -w / 2], '#beae96', 'pave', [
        [x, w],
        [e, w],
        [e, 0],
        [x, 0],
      ])
      for (const s of [-1, 1]) {
        const z = s * (w / 2 - 0.1)
        a.box((x + e) / 2, (h + h2) / 2 + 0.27, z, e - x + 0.013, 0.56, 0.21, '#b9a98f', 'stone')
        a.box((x + e) / 2, (h + h2) / 2 + 0.575, z, e - x + 0.023, 0.1, 0.31, '#d1c2a4', 'stone')
        a.box(
          (x + e) / 2,
          (h + by + 0.22) / 2,
          z,
          e - x + 0.02,
          Math.max(0.1, h - by - 0.2),
          0.2,
          '#ae9f88',
          'stone',
        )
      }
    }
    for (const x of [-len / 2, len / 2])
      for (const z of [-w / 2, w / 2]) {
        a.box(x, by + 0.54, z, 0.41, 0.97, 0.39, '#b3a28b', 'stone')
        a.box(x, by + 1.06, z, 0.53, 0.12, 0.5, '#d1c2a4', 'stone')
        a.lathe(
          x,
          by + 1.12,
          z,
          [
            [0, 0.14],
            [0.13, 0.16],
            [0.22, 0.1],
            [0.26, 0],
          ],
          '#bba98b',
          'stone',
          9,
        )
      }
  })
}
export function ironBridge(m, cx) {
  const mid = riverZ(cx),
    L = halfRiver(cx) * 2 + 1.65,
    w = 1.69,
    y = Math.max(ground(cx, bank(cx, -1)), ground(cx, bank(cx, 1))) + 0.28,
    metal = '#607e77'
  m.at(cx, y, mid, -Math.PI / 2 + 0.05, (a) => {
    a.box(0, -0.1, 0, L, 0.22, w, '#786c58', 'outsidewood')
    for (let j = 0; j < Math.ceil(L / 0.25); j++)
      a.box(
        -L / 2 + 0.12 + j * 0.25,
        0.022,
        0,
        0.235,
        0.042,
        w - 0.09,
        j % 3 ? '#b39e78' : '#ab9573',
        'outsidewood',
      )
    for (const s of [-1, 1]) {
      const z = s * w * 0.51,
        fn = (t) => [-L / 2 + t * L, 0.84 + 1.25 * Math.sin(t * Math.PI), z]
      a.box(0, 0.15, z, L, 0.15, 0.085, metal, 'iron')
      a.box(0, 0.71, z, L, 0.057, 0.055, metal, 'iron')
      for (let j = 0; j < 12; j++) {
        const t = j / 12,
          u = (j + 1) / 12,
          p = fn(t),
          q = fn(u)
        a.beam(p, q, 0.098, 0.11, metal, 'iron')
        a.beam([p[0], 0.17, z], p, 0.055, 0.067, metal, 'iron')
        a.beam(
          [p[0], j < 6 ? 0.19 : p[1], z],
          [q[0], j < 6 ? q[1] : 0.19, z],
          0.046,
          0.054,
          '#75918a',
          'iron',
        )
        a.disk(p[0], p[1] + 0.037, z, 0.066, 0.028, '#a39c7e', 'brass', 7)
      }
      for (const xx of [-L / 2, L / 2]) {
        a.box(xx, 0.24, z, 0.36, 0.75, 0.34, '#baac93', 'stone')
        a.box(xx, 0.65, z, 0.44, 0.1, 0.42, '#d1c1a3', 'stone')
      }
    }
  })
}
function station(m, x) {
  const z = railZ(x),
    y = railY(x)
  m.at(x, y, z, tangent(railZ, x), (a) => {
    const L = 14.4
    a.box(0, 0.05, -2.04, L, 0.42, 1.91, '#ada491', 'stone')
    a.box(0, 0.285, -2.04, L + 0.1, 0.13, 2.08, '#c9bca1', 'pave')
    a.box(0, 0.365, -1.12, L - 0.2, 0.035, 0.1, '#e0c995', 'stone')
    for (const xx of [-5.8, -1.95, 1.95, 5.8]) {
      a.lathe(
        xx,
        0.35,
        -2.17,
        [
          [0, 0.11],
          [0.15, 0.12],
          [0.2, 0.066],
          [1.92, 0.056],
          [2.06, 0.095],
        ],
        '#58736b',
        'iron',
        9,
      )
      for (const s of [-1, 1])
        a.beam([xx, 1.79, -2.17], [xx, 2.47, -2.17 + s * 0.84], 0.056, 0.065, '#66857a', 'iron')
    }
    buildPlatformCanopy(a)
    for (const xx of [-4.2, 2.5]) bench(a, xx, 0.37, -2.55, 0, 1.8)
    signFace(a, 0, 1.91, -2.22, 2.15, 0.53, 8)
    a.box(-6.45, 1.03, -2.6, 0.82, 1.37, 0.56, '#8b9a87', 'wood')
    a.box(-6.45, 1.23, -2.3, 0.57, 0.63, 0.04, '#b5b29b', 'glass')
    for (let i = 0; i < 29; i++) {
      const xx = 7.27 + i * 0.24,
        top = 0.29 - i * 0.195,
        g = ground(x + xx*Math.cos(tangent(railZ,x)) - 2.1*Math.sin(tangent(railZ,x)), z - xx*Math.sin(tangent(railZ,x)) - 2.1*Math.cos(tangent(railZ,x))) - y
      if (top < g - 0.04) break
      a.box(xx, (top + g - 0.18) / 2, -2.1, 0.29, Math.max(0.16, top - g + 0.18), 1.13, '#b4a892', 'stone')
      if (i % 3 === 0) a.rod([xx, top, -2.66], [xx, top + 0.7, -2.66], 0.03, '#667b72', 'iron')
      a.beam([xx, top + 0.69, -2.66], [xx + 0.24, top + 0.49, -2.66], 0.048, 0.048, '#667b72', 'iron')
    }
  })
}
export function railway(m) {
  const p = railPoint
  for (let x = -126; x < 126; x += 2) {
    const e = x + 2,
      mid = x + 1,
      stony = (mid < -8 && mid > -52) || (mid > 30 && mid < 58)
    m.at(mid, railY(mid), railZ(mid), tangent(railZ, mid), (a) => {
      const W = 2.02 * Math.sqrt(1 + ((railZ(e) - railZ(x)) / 2) ** 2)
      a.box(0, -0.31, 0, W, 0.39, 2.04, '#8b887c', stony ? 'stone' : 'iron')
      a.box(0, -0.082, 0, W, 0.14, 1.93, '#938b7d', 'ground')
      for (const s of [-1, 1]) {
        a.box(0, -0.43, s * 0.99, W, 0.28, 0.093, stony ? '#b8ad96' : '#566e68', stony ? 'stone' : 'iron')
        if (!stony) {
          a.box(0, -0.64, s * 0.99, W, 0.092, 0.12, '#6c8176', 'iron')
          a.beam([-W * 0.47, -0.62, s * 0.99], [W * 0.47, -0.26, s * 0.99], 0.065, 0.072, '#75897d', 'iron')
        }
      }
    })
    for (const s of [-1, 1]) {
      m.beam(p(x, s * 0.535, 0.081), p(e, s * 0.535, 0.081), 0.085, 0.088, '#777c74', 'iron')
      m.beam(p(x, s * 0.535, 0.132), p(e, s * 0.535, 0.132), 0.055, 0.045, '#b6afa0', 'iron')
    }
  }
  for (let x = -126; x < 126; x += 0.47 * Math.cos(tangent(railZ, x)))
    m.at(x, railY(x) + 0.012, railZ(x), tangent(railZ, x), (a) =>
      a.box(0, 0, 0, 0.145, 0.092, 1.49, '#766e5e', 'outsidewood'),
    )
  for (let x = -124; x < 122; x += 6) {
    const mid = x + 3,
      y = railY(mid),
      z = railZ(mid),
      g = ground(mid, z)
    if (mid >= riverSpan[0] - 2.1 && mid <= riverSpan[1] + 2.1) continue
    m.at(mid, y, z, tangent(railZ, mid), (a) => {
      if ((mid < -8 && mid > -52) || (mid > 30 && mid < 58))
        vault(a, 6.24 / Math.cos(tangent(railZ, mid)), 1.9, g - y + 0.55, Math.max(0.85, y - g - 1.49), -0.5, g - y - 0.48, '#9e9682', false)
      else {
        const h = Math.max(0.4, y - g - 0.63)
        a.box(0, -h * 0.5 - 0.61, 0, 0.64, h, 1.04, '#a49d89', 'stone')
        a.box(0, -0.68, 0, 0.95, 0.33, 1.68, '#b5aa93', 'stone')
        a.box(0, -h - 0.58, 0, 1.03, 0.28, 1.53, '#a39782', 'stone')
      }
    })
  }
  for (let x = -120; x <= 120; x += 12) {
    const y = railY(x),
      z = railZ(x)
    m.rod(p(x,-1.04,-.25),p(x,-1.04,2.78),.047,'#667a70','iron',7)
    m.rod(p(x,-1.04,2.74),p(x,.29,2.74),.037,'#738779','iron')
    m.rod(p(x,-1.04,2.18),p(x,.09,2.72),.027,'#738779','iron')
    if (x < 120) {
      for (let j = 0; j < 4; j++) {
        const a = x + 3 * j,
          b = a + 3
        const wire = xx => p(xx,.1,2.7-.18*Math.sin((xx-x)*Math.PI/12))
        m.rod(wire(a), wire(b), 0.014, '#797c6b', 'iron', 4)
      }
    }
  }
  buildEstuaryTruss(m)
  station(m, 14)
}
