import { CanvasTexture, SRGBColorSpace } from 'three'
import { blend, noise, random, TAU } from '../../objects/brumere-everyday-objects/model.js'
import { chair } from '../../objects/brumere-everyday-objects/objects.js'
import { benchFor, floorY, ovenX, tradeDetails } from '../../objects/brumere-everyday-objects/trades.js'

const wallH = 2.62
const rooms = {
  bindery: { seed: 171, floor: '#846847', wall: '#b8ae97', base: '#50594d', wood: '#6c4d36', top: '#a78259' },
  bakery: { seed: 302, floor: '#956f59', wall: '#c1b59d', base: '#78705e', wood: '#72533e', top: '#c09d72' },
  boatshop: { seed: 486, floor: '#847969', wall: '#a9a698', base: '#65675a', wood: '#685443', top: '#947652' },
}
// Regions share one material per workshop. Floor, wall and bench marks use metres in their own planes.
const atlasW = 1536,
  atlasH = 1024
const panels = {
  floor: [3, 3, 780, 650],
  back: [791, 3, 742, 342],
  left: [791, 351, 742, 342],
  bench: [3, 662, 660, 241],
  grain: [3, 912, 660, 108],
  special: [680, 704, 550, 316],
  hearth: [1238, 704, 292, 316],
}
const white = '#ffffff'
const faceUV = [
  [0, 0],
  [1, 0],
  [1, 1],
  [0, 1],
]
function shade(hex, shift) {
  const n = parseInt(hex.slice(1), 16)
  return `rgb(${(n >> 16) + shift},${((n >> 8) & 255) + shift},${(n & 255) + shift})`
}
function stroke(c, points, color, width) {
  c.beginPath()
  c.moveTo(...points[0])
  for (const p of points.slice(1)) c.lineTo(...p)
  c.strokeStyle = color
  c.lineWidth = width
  c.stroke()
}
function haze(c, x, y, rx, ry, color) {
  c.save()
  c.translate(x, y)
  c.scale(rx, ry)
  const g = c.createRadialGradient(0, 0, 0, 0, 0, 1)
  g.addColorStop(0, color)
  g.addColorStop(1, 'transparent')
  c.fillStyle = g
  c.fillRect(-1, -1, 2, 2)
  c.restore()
}
function flecks(c, r, x, y, rx, ry, count, size, color) {
  c.fillStyle = color
  for (let i = 0; i < count; i++) {
    const t = r() * TAU,
      radius = r() * r(),
      d = size * (0.18 + r())
    c.fillRect(x + Math.cos(t) * radius * rx, y + Math.sin(t) * radius * ry, d * (0.35 + r()), d)
  }
}
function board(c, r, x, y, w, h, color) {
  c.save()
  c.beginPath()
  c.rect(x, y, w, h)
  c.clip()
  c.fillStyle = shade(color, Math.round(r() * 16 - 8))
  c.fillRect(x, y, w, h)
  const knot = r() < 0.46,
    kx = x + w * (0.15 + r() * 0.7),
    ky = y + h * (0.15 + r() * 0.7)
  for (let i = 0; i < 9; i++) {
    const xx = x + w * r(),
      yy = y + h * r()
    haze(
      c,
      xx,
      yy,
      w * (0.12 + 0.46 * r()),
      h * (0.15 + r() * 0.29),
      i % 3 ? 'rgba(58,43,31,.13)' : 'rgba(235,210,166,.21)',
    )
  }
  for (let i = 0; i < Math.ceil(h * 98); i++) {
    const y0 = y + r() * h,
      phase = r() * 2.1,
      v = (y0 - ky) / h
    const start = x + (r() * 1.2 - 0.25) * w,
      length = w * (0.09 + r() * 0.58)
    const line = []
    for (let j = 0; j <= 15; j++) {
      const xx = start + (length * j) / 15,
        k = (xx - kx) / 0.27
      const bend = knot ? (v < 0 ? -1 : 1) * Math.exp(-k * k - 5 * Math.abs(v)) * h * 0.22 : 0
      line.push([xx, y0 + bend + h * 0.033 * Math.sin(xx * 4 + phase)])
    }
    stroke(c, line, i % 4 ? 'rgba(49,37,29,.14)' : 'rgba(237,214,170,.15)', 0.002 + r() * 0.006)
  }
  if (knot) {
    c.strokeStyle = 'rgba(44,33,22,.51)'
    for (let j = 1; j <= 3; j++) {
      c.beginPath()
      c.ellipse(kx, ky, 0.025 * j, h * 0.029 * j, -0.035, 0, TAU)
      c.lineWidth = 0.004
      c.stroke()
    }
  }
  for (let i = 0; i < w * 12; i++) {
    const xx = x + r() * w,
      yy = y + r() * h
    stroke(
      c,
      [
        [xx, yy],
        [xx + r() * 0.29, yy + (r() - 0.5) * 0.008],
      ],
      'rgba(47,33,24,.22)',
      0.003,
    )
  }
  c.fillStyle = 'rgba(36,29,23,.5)'
  c.fillRect(x, y, w, 0.008)
  c.fillRect(x, y, 0.009, h)
  c.fillStyle = 'rgba(232,211,170,.18)'
  c.fillRect(x, y + 0.009, w, 0.005)
  c.restore()
}
function floorboards(c, r, w, d, room, boat) {
  const rows = boat ? 18 : 23,
    h = d / rows
  for (let j = 0; j < rows; j++) {
    const y = j * h - d / 2
    let x = -w / 2
    while (x < w / 2 - 0.001) {
      const span = Math.min(w / 2 - x, x === -w / 2 ? 0.47 + r() * 2.5 : 1.7 + r() * 1.7)
      board(c, r, x, y, span, h, room.floor)
      if (x > -w / 2) {
        for (const yy of [0.21, 0.77]) {
          c.fillStyle = 'rgba(46,41,33,.6)'
          c.beginPath()
          c.arc(x + 0.032, y + h * yy, 0.009, 0, TAU)
          c.fill()
        }
      }
      x += span
    }
  }
}
function quarryTiles(c, r, w, d) {
  const size = 0.36
  c.fillStyle = '#655b4d'
  c.fillRect(-w / 2, -d / 2, w, d)
  for (let j = 0; j < Math.ceil(d / size); j++) {
    for (let i = -1; i < Math.ceil(w / size); i++) {
      const x = -w / 2 + (i + (j % 2) * 0.5) * size,
        y = -d / 2 + j * size
      c.fillStyle = shade(['#96755e', '#a17b63', '#8b6a55', '#9a7864'][Math.floor(r() * 4)], r() * 12 - 6)
      c.beginPath()
      c.roundRect(x + 0.006, y + 0.006, size - 0.011, size - 0.011, 0.013 + r() * 0.012)
      c.fill()
      haze(c, x + size * r(), y + size * r(), 0.18, 0.13, 'rgba(71,56,49,.16)')
      stroke(
        c,
        [
          [x + 0.025, y + 0.012],
          [x + size * 0.75, y + 0.012],
        ],
        'rgba(225,195,153,.33)',
        0.006,
      )
    }
  }
}
function weatheredFloor(c, r, w, d, style, bench) {
  if (style === 'bakery') quarryTiles(c, r, w, d)
  else floorboards(c, r, w, d, rooms[style], style === 'boatshop')
  const shadow = 'rgba(30,24,19,.57)'
  haze(c, -w / 2, 0, 0.44, d, shadow)
  haze(c, 0, -d / 2, w, 0.57, shadow)
  haze(c, bench.x, bench.z, bench.w * 0.64, bench.d * 0.84, 'rgba(34,27,21,.31)')
  for (const s of [-1, 1])
    for (const t of [-1, 1])
      haze(c, bench.x + s * (bench.w / 2 - 0.14), bench.z + t * (bench.d / 2 - 0.12), 0.18, 0.15, shadow)
  if (style === 'bindery') {
    haze(c, -w * 0.19, -d / 2 + 0.35, 1.58, 0.57, shadow)
    haze(c, w / 2 - 0.62, 0.63, 0.76, 0.86, shadow)
    haze(c, -0.33, 1.16, 0.48, 0.42, 'rgba(207,179,127,.26)')
    for (let i = 0; i < 17; i++) {
      const x = -0.28 + (r() - 0.5) * 0.54,
        z = 1.06 + r() * 0.35
      stroke(
        c,
        [
          [x, z],
          [x + 0.045, z + 0.025],
          [x + 0.09, z + 0.08],
        ],
        'rgba(53,43,36,.39)',
        0.005 + r() * 0.007,
      )
    }
  } else if (style === 'bakery') {
    haze(c, ovenX - 0.05, -d / 2 + 1.14, 1.04, 0.62, shadow)
    haze(c, -w / 2 + 0.57, -0.2, 0.49, 0.34, 'rgba(232,219,178,.46)')
    flecks(c, r, -w / 2 + 0.61, -0.11, 0.57, 0.37, 540, 0.012, 'rgba(239,223,185,.60)')
    for (let i = 0; i < 47; i++) {
      const x = ovenX - 0.65 + r() * 1.09,
        z = -d / 2 + 1.13 + r() * 0.27
      stroke(
        c,
        [
          [x, z],
          [x + 0.045, z + r() * 0.12],
        ],
        'rgba(86,77,68,.21)',
        0.007,
      )
    }
  } else {
    for (const x of [-1.13, 1.13]) for (const z of [-0.15, 0.81]) haze(c, x, z, 0.39, 0.19, shadow)
    haze(c, -0.73, -0.89, 0.81, 0.27, 'rgba(220,192,134,.26)')
    flecks(c, r, -0.8, -0.88, 0.92, 0.27, 430, 0.015, 'rgba(228,200,143,.56)')
    haze(c, -0.49, 1.1, 0.39, 0.18, 'rgba(209,177,124,.25)')
    flecks(c, r, -0.49, 1.1, 0.41, 0.19, 210, 0.012, 'rgba(204,180,135,.45)')
    haze(c, 1.94, -0.62, 0.31, 0.32, shadow)
  }
}
function limewash(c, r, length, style, left) {
  const room = rooms[style],
    w = length,
    h = wallH
  if (style === 'boatshop') {
    const rows = 12,
      widths = [0.44, 0.76, 0.27]
    for (let j = 0; j < rows; j++) {
      const y = (h * j) / rows,
        split = w * widths[j % 3]
      const base = j < 7 ? room.wall : j === 7 ? '#84877a' : room.base
      board(c, r, 0, y, split, h / rows, base)
      board(c, r, split, y, w - split, h / rows, base)
    }
  } else {
    c.fillStyle = room.wall
    c.fillRect(0, 0, w, h)
    if (style === 'bindery') {
      c.fillStyle = room.base
      c.fillRect(0, h - 0.92, w, 0.92)
    }
    for (let i = 0; i < w * 11; i++) {
      const x = r() * w,
        y = r() * h
      haze(
        c,
        x,
        y,
        0.12 + r() * 0.61,
        0.12 + r() * 0.52,
        i % 4 ? 'rgba(94,76,60,.09)' : 'rgba(246,232,200,.20)',
      )
    }
    for (let i = 0; i < 1300; i++) {
      const x = r() * w,
        y = r() * h
      stroke(
        c,
        [
          [x, y],
          [x + 0.007 + r() * 0.08, y + (r() - 0.5) * 0.02],
        ],
        i % 3 ? 'rgba(95,80,63,.12)' : 'rgba(247,233,202,.24)',
        0.003 + r() * 0.006,
      )
    }
    if (style === 'bakery' && left) {
      const size = 0.215,
        top = h - 1.36
      c.fillStyle = '#7e7868'
      c.fillRect(0, top, w, h - top)
      for (let y = top; y < h; y += size)
        for (let x = 0; x < w; x += size) {
          c.fillStyle = shade('#c6bfab', r() * 17 - 10)
          c.fillRect(x + 0.005, y + 0.006, size - 0.009, size - 0.01)
          stroke(
            c,
            [
              [x + 0.014, y + size - 0.014],
              [x + 0.014, y + 0.013],
              [x + size - 0.015, y + 0.013],
            ],
            'rgba(251,243,216,.38)',
            0.008,
          )
        }
    }
    const sx = w * (left ? 0.29 : 0.56)
    stroke(
      c,
      [
        [sx, 0],
        [sx + 0.018, 0.095],
        [sx - 0.045, 0.19],
        [sx - 0.029, 0.25],
        [sx - 0.081, 0.33],
      ],
      'rgba(83,72,59,.43)',
      0.006,
    )
    if (style === 'bakery' && !left) {
      haze(c, w / 2 + ovenX, 0.38, 1.04, 0.52, 'rgba(63,56,49,.47)')
      haze(c, w / 2 + ovenX - 0.29, 0.06, 0.44, 0.64, 'rgba(72,64,53,.27)')
    }
  }
  haze(c, left ? w : 0, h * 0.55, 0.27, h, 'rgba(54,45,34,.39)')
  const wash = c.createLinearGradient(0, h - 0.42, 0, h)
  wash.addColorStop(0, 'transparent')
  wash.addColorStop(1, 'rgba(45,39,32,.54)')
  c.fillStyle = wash
  c.fillRect(0, h - 0.42, w, 0.42)
}
function benchWear(c, r, b, style) {
  const { w, d } = b
  for (let j = 0; j < 3; j++) board(c, r, -w / 2, -d / 2 + (d * j) / 3, w, d / 3, rooms[style].top)
  haze(c, 0.1, d * 0.45, w * 0.45, 0.15, 'rgba(232,205,149,.30)')
  if (style === 'bindery') {
    // Dried paste left by a lifted pot and a brush wiped toward the near edge.
    for (const [start, end, width] of [
      [0.68, 2.03, 0.01],
      [2.12, 2.51, 0.007],
      [3.21, 4.65, 0.012],
    ]) {
      c.beginPath()
      c.ellipse(0.44, 0.025, 0.096, 0.087, -0.16, start, end)
      c.strokeStyle = 'rgba(218,205,167,.56)'
      c.lineWidth = width
      c.stroke()
    }
    haze(c, 0.265, 0.115, 0.17, 0.075, 'rgba(222,207,168,.43)')
    for (let i = 0; i < 34; i++) {
      const z = 0.083 + r() * 0.059,
        x = 0.1 + r() * 0.12
      const end = 0.27 + r() * 0.16
      c.beginPath()
      c.moveTo(x, z)
      c.quadraticCurveTo(x + 0.09, z - 0.014, end, z + (end - x) * 0.24)
      c.strokeStyle = `rgba(221,209,175,${0.11 + r() * 0.25})`
      c.lineWidth = 0.002 + r() * 0.008
      c.stroke()
    }
  } else if (style === 'bakery') {
    haze(c, -0.11, 0.01, 0.73, 0.37, 'rgba(248,236,199,.78)')
    flecks(c, r, -0.11, -0.01, 0.83, 0.42, 1800, 0.009, 'rgba(253,238,199,.71)')
    for (let j = 0; j < 4; j++) {
      const y = 0.17 + j * 0.022
      stroke(
        c,
        [
          [-0.51 + j * 0.018, y],
          [-0.39, y - 0.039],
          [-0.3 + j * 0.016, y - 0.06],
        ],
        'rgba(130,98,65,.53)',
        0.012,
      )
    }
  } else {
    for (let i = 0; i < 5; i++) {
      const x = -0.85 + i * 0.34
      c.fillStyle = '#493e30'
      c.fillRect(x - 0.016, 0.219, 0.034, 0.034)
    }
  }
  for (let i = 0; i < 42; i++) {
    const x = (r() - 0.5) * w * 0.84,
      y = r() * d * 0.43
    stroke(
      c,
      [
        [x, y],
        [x + 0.033 + r() * 0.17, y - r() * 0.1],
      ],
      'rgba(67,50,35,.31)',
      0.003,
    )
  }
}
function paintAtlas(style, w, d, bench) {
  const canvas = document.createElement('canvas')
  canvas.width = atlasW
  canvas.height = atlasH
  const c = canvas.getContext('2d'),
    r = random(rooms[style].seed)
  function panel(name, width, height, centred, paint) {
    const [x, y, pw, ph] = panels[name]
    c.save()
    c.beginPath()
    c.rect(x, y, pw, ph)
    c.clip()
    c.translate(x, y)
    c.scale(pw / width, ph / height)
    if (centred) c.translate(width / 2, height / 2)
    paint()
    c.restore()
  }
  panel('floor', w, d, true, () => weatheredFloor(c, r, w, d, style, bench))
  panel('back', w, wallH, false, () => limewash(c, r, w, style, false))
  panel('left', d, wallH, false, () => limewash(c, r, d, style, true))
  panel('bench', bench.w, bench.d, true, () => benchWear(c, r, bench, style))
  panel('grain', 2.8, 0.32, false, () => board(c, r, 0, 0, 2.8, 0.32, '#e9e1d0'))
  if (style === 'bindery')
    panel('special', 0.45, 0.32, false, () => {
      // Fine combed endpaper beneath a half-leather binding.
      c.fillStyle = '#a19072'
      c.fillRect(0, 0, 0.45, 0.32)
      for (let i = -8; i < 135; i++) {
        const xx = i * 0.0039,
          points = []
        for (let j = 0; j <= 80; j++) {
          const y = j * 0.004
          const wave = 0.012 * Math.sin(y * 123 + xx * 36) + 0.009 * Math.sin(y * 61 - xx * 45)
          points.push([xx + wave + 0.018 * Math.sin(y * 21 + xx * 12), y])
        }
        stroke(
          c,
          points,
          ['#655f4f', '#a78c69', '#564c40', '#7d8478', '#b09a79', '#775c43'][(i + 12) % 6],
          0.0016 + r() * 0.0033,
        )
      }
    })
  if (style === 'bakery')
    panel('special', 2.06, 2.24, false, () => {
      c.fillStyle = '#8a7867'
      c.fillRect(0, 0, 2.06, 2.24)
      const brickW = 0.29,
        brickH = 0.113
      for (let j = 0; j < 20; j++)
        for (let i = -1; i < 8; i++) {
          const x = (i + (j % 2) * 0.5) * brickW,
            y = j * brickH
          c.fillStyle = shade(
            ['#9f664e', '#865941', '#a37055', '#916752', '#8e5947'][Math.floor(r() * 5)],
            r() * 12 - 6,
          )
          c.beginPath()
          c.roundRect(x + 0.004, y + 0.004, brickW - 0.009, brickH - 0.009, 0.009)
          c.fill()
          stroke(
            c,
            [
              [x + 0.015, y + 0.008],
              [x + brickW - 0.023, y + 0.008],
            ],
            'rgba(227,194,154,.35)',
            0.004,
          )
        }
      haze(c, 0.92, 1.05, 0.88, 0.64, 'rgba(39,32,30,.89)')
      haze(c, 0.93, 0.68, 0.44, 0.6, 'rgba(38,35,32,.52)')
      for (let i = 0; i < 1900; i++) {
        c.fillStyle = i % 2 ? 'rgba(243,215,181,.15)' : 'rgba(44,34,31,.20)'
        c.fillRect(r() * 2.06, r() * 2.24, 0.003 + r() * 0.015, 0.004 + r() * 0.008)
      }
    })
  if (style === 'bakery')
    panel('hearth', 1.77, 1.05, true, () => {
      c.fillStyle = '#856f5c'
      c.fillRect(-0.89, -0.53, 1.78, 1.06)
      haze(c, 0, -0.42, 1.25, 0.52, 'rgba(36,30,26,.86)')
      haze(c, -0.19, -0.1, 0.53, 0.32, 'rgba(81,44,28,.75)')
      haze(c, 0.19, 0.15, 0.49, 0.23, 'rgba(179,166,142,.62)')
      flecks(c, r, 0.22, 0.14, 0.48, 0.23, 1500, 0.009, 'rgba(193,185,167,.48)')
      for (let i = 0; i < 45; i++) {
        const x = -0.24 + r() * 0.98,
          z = 0.01 + r() * 0.24
        stroke(
          c,
          [
            [x, z],
            [x - 0.016, z + 0.067],
            [x - 0.045, z + 0.1 + r() * 0.12],
          ],
          i % 3 ? 'rgba(52,47,41,.25)' : 'rgba(192,176,145,.37)',
          0.003 + r() * 0.009,
        )
      }
      for (const x of [-0.29, 0.3])
        stroke(
          c,
          [
            [x, 0.02],
            [x, 0.53],
          ],
          '#605245',
          0.009,
        )
    })
  if (style === 'boatshop')
    panel('special', 1.32, 0.77, false, () => {
      c.fillStyle = '#c0b295'
      c.fillRect(0, 0, 1.32, 0.77)
      haze(c, 0.08, 0.72, 0.37, 0.25, 'rgba(122,90,60,.32)')
      stroke(
        c,
        [
          [0.67, 0],
          [0.666, 0.77],
        ],
        'rgba(113,95,73,.36)',
        0.004,
      )
      stroke(
        c,
        [
          [0.674, 0],
          [0.671, 0.77],
        ],
        'rgba(245,229,195,.7)',
        0.003,
      )
      const ink = '#535c54'
      stroke(
        c,
        [
          [0.08, 0.26],
          [1.24, 0.26],
        ],
        '#887d66',
        0.003,
      )
      for (const s of [-1, 1]) {
        c.beginPath()
        c.moveTo(0.09, 0.26)
        c.bezierCurveTo(0.36, 0.26 + s * 0.16, 0.81, 0.26 + s * 0.16, 1.23, 0.26)
        c.lineWidth = 0.009
        c.strokeStyle = ink
        c.stroke()
      }
      for (let i = 1; i < 11; i++) {
        const x = 0.09 + i * 0.102,
          h = 0.121 * Math.sin((i * Math.PI) / 11)
        stroke(
          c,
          [
            [x, 0.26 - h],
            [x, 0.26 + h + 0.025],
          ],
          ink,
          0.004,
        )
      }
      for (let j = 0; j < 3; j++) {
        const x = 0.12 + j * 0.276,
          bottom = 0.65 - j * 0.017
        c.strokeStyle = ink
        c.lineWidth = 0.007
        c.beginPath()
        c.moveTo(x, 0.47)
        c.bezierCurveTo(x + 0.015, bottom, x + 0.19, bottom, x + 0.21, 0.47)
        c.stroke()
        stroke(
          c,
          [
            [x - 0.018, 0.48],
            [x + 0.23, 0.48],
          ],
          '#93876e',
          0.003,
        )
      }
      c.fillStyle = ink
      c.save()
      c.scale(0.001, 0.001)
      c.font = 'italic 53px Georgia'
      c.fillText('Canot  ·  III', 90, 105)
      c.font = '36px Georgia'
      c.fillText('1 : 10', 1035, 662)
      c.restore()
    })
  // One fine common tooth keeps plaster, paper and rubbed timber legible at close range.
  const pixels = c.getImageData(0, 0, atlasW, atlasH)
  for (let i = 0; i < pixels.data.length; i += 4) {
    const grit = (r() - 0.5) * 12
    for (let ch = 0; ch < 3; ch++) pixels.data[i + ch] += grit
  }
  c.putImageData(pixels, 0, 0)
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace
  texture.anisotropy = 4
  return texture
}
function makeFinish(m, style, w, d, bench) {
  const key = `atelier-${style}-${w}x${d}`
  if (!m.materials[key]) {
    const mat = m.materials.inner.clone()
    mat.name = key
    if (!mat.userData.geometryOnly) mat.map = paintAtlas(style, w, d, bench)
    mat.onBeforeCompile = m.materials.inner.onBeforeCompile
    mat.customProgramCacheKey = m.materials.inner.customProgramCacheKey
    mat.roughness = 0.87
    mat.bumpMap = mat.map
    mat.bumpScale = 0.008
    // Exterior cut materials enumerate the town palette. These finishes belong only to the fixed room.
    Object.defineProperty(m.materials, key, { value: mat })
  }
  return key
}
function panelUV(name, uv) {
  const [x, y, w, h] = panels[name]
  return uv.map(([u, v]) => [(x + 1 + (w - 2) * u) / atlasW, 1 - (y + 1 + (h - 2) * (1 - v)) / atlasH])
}
function horizontal(m, key, panel, x, y, z, w, d, col = white) {
  const l = x - w / 2,
    r = x + w / 2,
    f = z + d / 2,
    b = z - d / 2
  m.quad([l, y, f], [r, y, f], [r, y, b], [l, y, b], col, key, panelUV(panel, faceUV))
}
function front(m, key, panel, x, y, z, w, h, col = white) {
  const l = x - w / 2,
    r = x + w / 2,
    t = y + h / 2,
    b = y - h / 2
  m.quad([l, b, z], [r, b, z], [r, t, z], [l, t, z], col, key, panelUV(panel, faceUV))
}
function shell(m, key, w, d, style) {
  const room = rooms[style]
  const wall = (a, length, panel) => {
    a.box(0, wallH / 2, 0, length, wallH, 0.16, room.wall, 'plaster')
    front(a, key, panel, 0, wallH / 2, 0.081, length, wallH)
    const base = style === 'bakery' ? '#685a4b' : room.base
    a.box(0, 0.122, 0.102, length - 0.025, 0.14, 0.056, base, 'wood')
    if (style === 'bindery') a.box(0, 0.92, 0.11, length - 0.02, 0.063, 0.064, '#5f5d4a', 'wood')
    if (style === 'boatshop') {
      for (const u of [-0.43, -0.03, 0.42]) {
        a.box(length * u, 1.36, 0.124, 0.105, 2.51, 0.1, '#6b5e4d', 'wood')
        for (const y of [0.35, 1.92])
          a.box(length * u + 0.018, y, 0.177, 0.018, 0.019, 0.009, '#403d33', 'iron')
      }
    }
    a.box(0, wallH + 0.014, 0, length, 0.048, 0.183, style === 'boatshop' ? '#70614c' : '#9a8a72', 'wood')
  }
  m.box(0, 0.018, 0, w - 0.09, 0.097, d - 0.1, room.floor, 'inner')
  horizontal(m, key, 'floor', 0, floorY, 0, w - 0.09, d - 0.1)
  m.at(0, 0, -d / 2 + 0.067, 0, (a) => wall(a, w, 'back'))
  m.at(-w / 2 + 0.067, 0, 0, Math.PI / 2, (a) => wall(a, d, 'left'))
}
function workbench(m, key, b, style) {
  const { x, z, w, d, y } = b,
    room = rooms[style]
  m.at(x, 0, z, 0, (a) => {
    for (const sx of [-1, 1])
      for (const sz of [-1, 1]) {
        const xx = sx * (w / 2 - 0.14),
          zz = sz * (d / 2 - 0.12)
        a.box(xx, (y - 0.065 + floorY) / 2, zz, 0.094, y - 0.065 - floorY, 0.102, room.wood, 'wood')
        a.box(xx, floorY + 0.036, zz, 0.097, 0.072, 0.105, '#564735', 'wood')
        if (sz === 1) a.box(xx, y - 0.155, zz + 0.054, 0.019, 0.018, 0.009, '#b09366', 'wood')
      }
    for (const sz of [-1, 1]) a.box(0, y - 0.152, sz * (d / 2 - 0.12), w - 0.27, 0.17, 0.072, room.wood, 'wood')
    for (const sx of [-1, 1]) {
      a.box(sx * (w / 2 - 0.14), y - 0.14, 0, 0.072, 0.15, d - 0.2, room.wood, 'wood')
      a.box(sx * (w / 2 - 0.14), 0.27, 0, 0.068, 0.072, d - 0.19, room.wood, 'wood')
    }
    a.box(0, 0.27, -d * 0.18, w - 0.21, 0.086, 0.068, room.wood, 'wood')
    a.box(0, y - 0.043, 0, w, 0.084, d, room.top, 'wood')
    horizontal(a, key, 'bench', 0, y, 0, w, d)
    front(a, key, 'grain', 0, y - 0.046, d / 2 + 0.001, w, 0.073, room.top)
  })
}
function cabinet(m, x, z, w, h, d, paint) {
  const foot = 0.126,
    bottom = floorY + foot
  m.at(x, 0, z, 0, (a) => {
    for (const sx of [-1, 1])
      for (const sz of [-1, 1])
        a.box(
          sx * (w / 2 - 0.082),
          floorY + foot / 2,
          sz * (d / 2 - 0.074),
          0.116,
          foot,
          0.103,
          '#544733',
          'wood',
        )
    a.box(0, (bottom + h - 0.053) / 2, 0, w, h - 0.053 - bottom, d, paint, 'wood')
    a.box(0, bottom + 0.018, 0, w + 0.019, 0.047, d + 0.017, '#594b39', 'wood')
    for (const s of [-1, 1]) {
      const centre = s * w * 0.243,
        mid = (h + bottom) / 2 - 0.022
      a.box(centre, mid, d / 2 + 0.013, w * 0.462, h - bottom - 0.11, 0.032, paint, 'wood')
      a.box(centre, mid, d / 2 + 0.031, w * 0.462 - 0.083, h - bottom - 0.212, 0.007, '#695a45', 'wood')
      a.rod(
        [s * 0.058, mid + 0.052, d / 2 + 0.031],
        [s * 0.058, mid + 0.052, d / 2 + 0.078],
        0.021,
        '#928063',
        'brass',
        8,
        0.028,
      )
    }
    a.box(0, h - 0.028, 0, w + 0.066, 0.056, d + 0.054, '#846b4e', 'wood')
  })
}
function shelfBooks(m, x, y, z, length, seed) {
  const r = random(seed),
    palette = ['#574234', '#4e4e3c', '#763f31', '#514b40', '#404849', '#816a4e', '#655442']
  for (let used = 0; used < length - 0.066; ) {
    const w = Math.min(0.062 + r() * 0.062, length - used),
      h = 0.24 + r() * 0.12,
      d = 0.18 + r() * 0.07
    const xx = x + used + w / 2,
      zz = z + r() * 0.025,
      cover = palette[Math.floor(r() * palette.length)]
    m.box(xx, y + h / 2, zz, w, h, d, cover, 'inner')
    m.box(xx, y + h + 0.001, zz - 0.007, w - 0.018, 0.004, d - 0.026, '#b7a286', 'paper')
    if (r() < 0.34) m.box(xx, y + h * 0.68, zz + d / 2 + 0.002, w * 0.72, 0.047, 0.006, '#b7a386', 'paper')
    else if (r() < 0.65)
      for (const v of [0.18, 0.77])
        m.box(xx, y + h * v, zz + d / 2 + 0.002, w * 0.9, 0.009, 0.006, '#958262', 'inner')
    used += w + 0.003
  }
}
function bundle(m, x, y, z, w, d, angle) {
  m.at(x, y, z, angle, (a) => {
    a.box(0, 0.047, 0, w, 0.094, d, '#c3b294', 'paper')
    for (const h of [0.022, 0.052, 0.074])
      a.box(0.005, h, 0.006, w + 0.002, 0.006, d + 0.002, '#a99779', 'paper')
    a.box(0, 0.097, 0, w + 0.01, 0.009, d + 0.012, '#bcaa87', 'paper')
    for (const xx of [-w * 0.25, w * 0.25]) {
      a.box(xx, 0.106, 0, 0.012, 0.008, d + 0.019, '#73624b', 'cloth')
      a.box(xx, 0.053, d / 2 + 0.01, 0.012, 0.104, 0.007, '#73624b', 'cloth')
    }
  })
}
function binderyShelf(m, x, z, w, h, seed) {
  m.at(x, 0, z, 0, (a) => {
    const wood = '#6c543d'
    a.box(0, (h + 0.14) / 2, -0.155, w, h - 0.14, 0.065, '#524435', 'wood')
    for (const s of [-1, 1]) {
      a.box(s * (w / 2 - 0.034), (h + floorY) / 2, 0, 0.069, h - floorY, 0.385, wood, 'wood')
      a.box(s * (w / 2 - 0.034), 0.118, 0, 0.077, 0.1, 0.393, '#504332', 'wood')
    }
    const levels = [0.22, 0.22 + (h - 0.25) / 4, 0.22 + (2 * (h - 0.25)) / 4, 0.22 + (3 * (h - 0.25)) / 4]
    levels.forEach((level, j) => {
      a.box(0, level - 0.027, 0.006, w - 0.065, 0.054, 0.381, '#86694b', 'wood')
      const left = -w / 2 + 0.085
      if (j === 2) {
        bundle(a, left + 0.32, level, 0.043, 0.49, 0.244, -0.029)
        bundle(a, left + 0.29, level + 0.111, 0.032, 0.45, 0.23, 0.038)
        shelfBooks(a, left + 0.8, level, 0.035, w * 0.34, seed + j)
      } else {
        shelfBooks(a, left + (j === 0 ? 0.15 : 0), level, 0.033, w * [0.64, 0.82, 0.72, 0.53][j], seed + j * 29)
        if (j === 3) {
          for (let i = 0; i < 2; i++)
            a.at(w / 2 - 0.32 + i * 0.014, level + i * 0.061, 0.048, 0.033 - i * 0.072, (book) => {
              book.box(0, 0.031, 0, 0.4, 0.044, 0.22, '#c6b294', 'paper')
              for (const yy of [0.005, 0.055]) book.box(0, yy, 0, 0.42, 0.011, 0.235, '#644738', 'inner')
              book.box(0, 0.03, 0.116, 0.42, 0.058, 0.018, '#694b39', 'inner')
            })
        }
        if (j === 0)
          a.at(
            w / 2 - 0.34,
            level + 0.005,
            0.041,
            0.02,
            (v) => {
              v.box(0, 0.182, 0, 0.112, 0.364, 0.256, '#705443', 'inner')
              v.box(0, 0.364, 0, 0.093, 0.008, 0.227, '#bba98c', 'paper')
            },
            0,
            -0.22,
          )
      }
    })
    a.box(0, h, 0, w + 0.068, 0.087, 0.44, '#82694e', 'wood')
  })
}
function paperDrawers(m, x, z) {
  m.at(x, 0, z, 0, (a) => {
    const w = 1.4,
      d = 0.62,
      y = 1.21,
      wood = '#68543e'
    for (const sign of [-1, 1]) {
      a.box(sign * (w / 2 - 0.041), (y + floorY) / 2, 0, 0.082, y - floorY, d, wood, 'wood')
      a.box(sign * (w / 2 - 0.041), floorY + 0.051, 0, 0.092, 0.102, d + 0.008, '#504537', 'wood')
    }
    a.box(0, (y + 0.2) / 2, -0.008, w - 0.09, y - 0.2, d - 0.075, '#544635', 'wood')
    for (let i = 0; i < 4; i++) {
      const yy = 0.264 + i * 0.249,
        zz = d / 2 + (i === 2 ? 0.12 : 0.003)
      if (i === 2) {
        a.box(0, yy + 0.022, d / 2 + 0.041, w - 0.16, 0.088, 0.166, '#7a6348', 'wood')
        a.box(-0.06, yy + 0.073, d / 2 + 0.027, w - 0.32, 0.012, 0.24, '#c6b89b', 'paper')
      }
      a.box(0, yy + 0.034, zz, w - 0.16, 0.222, 0.051, i % 2 ? '#7e6448' : '#786049', 'wood')
      for (const dx of [-0.38, 0.38]) {
        a.box(dx, yy + 0.045, zz + 0.032, 0.111, 0.048, 0.016, '#776849', 'brass')
        a.rod(
          [dx - 0.039, yy + 0.042, zz + 0.048],
          [dx + 0.039, yy + 0.042, zz + 0.048],
          0.011,
          '#ac9873',
          'brass',
          8,
        )
      }
      a.box(0, yy + 0.039, zz + 0.027, 0.14, 0.051, 0.009, '#8a7958', 'brass')
      a.box(0, yy + 0.039, zz + 0.033, 0.11, 0.028, 0.005, '#c6b28e', 'paper')
    }
    a.box(0, y, 0, w + 0.05, 0.066, d + 0.076, '#8c7050', 'wood')
    // A single roll of bookcloth is kept above the shallow stock drawers.
    a.at(-0.13, y + 0.129, -0.052, 0.027, (r) => {
      r.at(
        -0.4,
        0,
        0,
        0,
        (roll) => {
          roll.lathe(
            0,
            0,
            0,
            [
              [0, 0.039],
              [0, 0.096],
              [0.8, 0.096],
              [0.8, 0.039],
              [0, 0.039],
            ],
            '#908574',
            'cloth',
            18,
          )
          roll.lathe(
            0,
            0,
            0,
            [
              [0.798, 0.039],
              [0.806, 0.039],
              [0.807, 0.03],
              [0.72, 0.03],
            ],
            '#928368',
            'paper',
            16,
          )
        },
        0,
        -Math.PI / 2,
      )
      r.quad(
        [-0.4, -0.052, 0.08],
        [0.4, -0.052, 0.08],
        [0.4, -0.094, 0.254],
        [-0.4, -0.094, 0.24],
        '#918474',
        'cloth',
      )
    })
  })
}
function finishedBinding(m, key, x, z) {
  m.at(x, 0.812, z, -0.19, (a) => {
    a.box(0, 0.039, 0, 0.495, 0.059, 0.315, '#c4b599', 'paper')
    for (const y of [0.005, 0.074]) a.box(0, y, 0, 0.522, 0.013, 0.332, '#724d3a', 'inner')
    horizontal(a, key, 'special', 0.037, 0.082, 0, 0.42, 0.324)
    a.box(-0.213, 0.082, 0, 0.096, 0.009, 0.337, '#694b38', 'inner')
    for (const sign of [-1, 1]) {
      a.tri(
        [0.183, 0.084, sign * 0.164],
        [0.259, 0.084, sign * 0.164],
        [0.259, 0.084, sign * 0.099],
        '#77533d',
        'paper',
      )
      a.box(-0.24, 0.083, sign * 0.11, 0.043, 0.013, 0.018, '#8d7052', 'inner')
    }
    a.box(0.097, 0.057, 0.166, 0.024, 0.005, 0.039, '#6b614a', 'cloth')
  })
}
function bindery(m, key, w, d, b) {
  const z = -d / 2 + 0.4
  binderyShelf(m, -w * 0.252, z, 1.97, 2.17, 48)
  paperDrawers(m, w * 0.13, z + 0.095)
  workbench(m, key, b, 'bindery')
  chair(m, b.x + 0.04, floorY, b.z + 0.78, Math.PI + 0.51)
  cabinet(m, w / 2 - 0.69, 0.65, 0.91, 0.81, 0.86, '#68604d')
  finishedBinding(m, key, w / 2 - 0.77, 0.61)
}
function vaultPoint(t, rx, ry) {
  return [rx * Math.cos(t), 0.96 + ry * Math.sin(t)]
}
function brickOven(m, key, z) {
  m.at(ovenX, 0, z, 0, (a) => {
    const width = 2.06,
      top = 2.24,
      sill = 0.555,
      depth = 0.68
    const brickUV = ([x, y]) => [(x + width / 2) / width, y / top]
    const face = (p, q, s, t) =>
      a.quad(
        ...[p, q, s, t].map(([x, y]) => [x, y, 0]),
        white,
        key,
        panelUV('special', [p, q, s, t].map(brickUV)),
      )
    // The mouth goes through the face. The inner vault contracts toward the rear wall.
    a.box(0, (top + floorY) / 2, -depth - 0.023, width, top - floorY, 0.046, '#39332d', 'inner')
    for (const s of [-1, 1]) {
      a.box(
        s * (width / 2 - 0.065),
        (top + floorY) / 2,
        -depth / 2,
        0.13,
        top - floorY,
        depth,
        '#8b6954',
        'brick',
      )
      const p = s < 0 ? -width / 2 : 0.69,
        q = s < 0 ? -0.69 : width / 2
      face([p, sill], [q, sill], [q, top], [p, top])
      const x = s * 0.69,
        xb = s * 0.545
      const jamb = [
        [x, sill, 0],
        [x, 0.96, 0],
        [xb, 0.96, -depth],
        [xb, sill, -depth],
      ]
      a.quad(...(s < 0 ? jamb.reverse() : jamb), '#594336', 'inner')
      for (let j = 0; j < 3; j++)
        a.box(
          s * 0.744,
          sill + 0.07 + j * 0.134,
          0.015,
          0.117,
          0.127,
          0.074,
          j === 1 ? '#8e6451' : '#a4785c',
          'inner',
        )
    }
    face([-width / 2, floorY], [width / 2, floorY], [width / 2, sill], [-width / 2, sill])
    for (let i = 0; i < 15; i++) {
      const t = (i * Math.PI) / 15,
        u = ((i + 1) * Math.PI) / 15
      const p = vaultPoint(t, 0.69, 0.455),
        q = vaultPoint(u, 0.69, 0.455)
      face(q, p, [p[0], top], [q[0], top])
      const p0 = vaultPoint(t + 0.007, 0.69, 0.455),
        p1 = vaultPoint(t + 0.007, 0.816, 0.598)
      const q1 = vaultPoint(u - 0.007, 0.816, 0.598),
        q0 = vaultPoint(u - 0.007, 0.69, 0.455)
      const edgeColor = ['#9e735a', '#b58665', '#93644c', '#a47c60', '#8c6251'][i % 5]
      a.extrusion([p0, p1, q1, q0], -0.012, i === 7 ? 0.071 : 0.052, edgeColor, 'inner')
      const qi = vaultPoint(u, 0.545, 0.31),
        pi = vaultPoint(t, 0.545, 0.31)
      a.quad([...p, 0], [...q, 0], [...qi, -depth], [...pi, -depth], '#4a3931', 'inner')
    }
    a.box(0, sill - 0.041, -0.29, 1.4, 0.081, 0.86, '#685044', 'inner')
    a.box(0, 0.486, 0.105, 1.79, 0.137, 0.59, '#756353', 'inner')
    horizontal(a, key, 'hearth', 0, 0.556, -0.131, 1.77, 1.05)
    // Firebrick at the back picks up the dull reflected heat on the banked side.
    for (let row = 0; row < 6; row++) {
      const y = sill + row * 0.128,
        colors = ['#703b28', '#704534', '#5e4031', '#4b352b', '#41332c', '#382f29']
      for (let j = -2; j <= 2; j++) {
        const xx = j * 0.32 + (row % 2) * 0.155
        if (Math.abs(xx) < 0.75) a.box(xx, y + 0.061, -depth + 0.009, 0.314, 0.121, 0.018, colors[row], 'inner')
      }
    }
    a.box(0, top - 0.043, -depth / 2, width + 0.042, 0.086, depth + 0.08, '#735c4a', 'inner')
    // A shallow gathering hood on the brick breast returns into the back wall.
    a.quad(
      [-0.9, 1.72, 0.105],
      [0.9, 1.72, 0.105],
      [0.44, 2.19, -0.022],
      [-0.44, 2.19, -0.022],
      '#4c4640',
      'iron',
    )
    a.box(0, 1.72, 0.07, 1.82, 0.038, 0.105, '#575048', 'iron')
    for (const x of [-0.75, 0.0, 0.75]) a.box(x, 1.72, 0.128, 0.021, 0.021, 0.015, '#82786a', 'iron')
    for (const side of [-1, 1]) {
      a.box(-0.15 + side * 0.19, 2.425, -0.45, 0.076, 0.38, 0.44, '#806650', 'brick')
      a.box(-0.15, 2.425, -0.45 + side * 0.183, 0.31, 0.38, 0.074, '#78614e', 'brick')
      a.quad(
        [side * 0.9, 1.72, 0.105],
        [side * 0.44, 2.19, -0.022],
        [side * 0.44, 2.19, -0.079],
        [side * 0.9, 1.72, -0.01],
        '#514940',
        'iron',
      )
    }
    a.box(-0.15, 2.37, -0.45, 0.31, 0.025, 0.33, '#37332e', 'inner')
  })
}
function bakedLoaf(m, x, y, z, len, radius, angle, color, seed) {
  const r = random(seed)
  m.at(x, y, z, angle, (a) => {
    const n = 16,
      sides = 18
    function sample(t, v) {
      const bulge = Math.max(0.012, Math.sin(t * Math.PI) ** 0.59)
      return [
        (t - 0.5) * len,
        radius * bulge * (0.69 + 0.72 * Math.cos(v)),
        Math.sin(v) * radius * bulge + 0.008 * Math.sin(t * TAU),
      ]
    }
    const normal = (t, v) => {
      const u = -Math.cos(t * Math.PI) * 0.83,
        y = Math.cos(v),
        z = Math.sin(v),
        l = Math.hypot(u, y, z)
      return [u / l, y / l, z / l]
    }
    const crust = (t, v) =>
      blend(
        color,
        '#82502d',
        0.16 + 0.19 * (1 - Math.cos(v)) + 0.21 * noise(seed + t * 13, 8 + Math.cos(v) * 6),
      )
    for (let i = 0; i < n; i++)
      for (let j = 0; j < sides; j++) {
        const uv = [
          [i / n, (j * TAU) / sides],
          [i / n, ((j + 1) * TAU) / sides],
          [(i + 1) / n, ((j + 1) * TAU) / sides],
          [(i + 1) / n, (j * TAU) / sides],
        ]
        a.quad(
          ...uv.map(([t, v]) => sample(t, v)),
          color,
          'inner',
          undefined,
          uv.map(([t, v]) => crust(t, v)),
          uv.map(([t, v]) => normal(t, v)),
        )
      }
    for (let i = 0; i < 3; i++) {
      const t = 0.245 + i * 0.205 + 0.025 * r()
      const edge = (j, side) => {
        const k = j / 6,
          width = Math.sin(k * Math.PI) * 0.025
        const p = sample(t + (k - 0.5) * 0.11 + side * width, -0.51 + k * 1.04)
        p[1] += 0.003 + width * (side === 0 ? 0.15 : 0.01)
        return p
      }
      for (let j = 0; j < 6; j++)
        for (const side of [-1, 1]) {
          const color = side > 0 ? '#dab179' : '#be8c54',
            a0 = edge(j, 0),
            a1 = edge(j, side),
            b0 = edge(j + 1, 0),
            b1 = edge(j + 1, side)
          if (j > 0) a.tri(a0, side < 0 ? a1 : b1, side < 0 ? b1 : a1, color, 'paper')
          if (j < 5) a.tri(a0, side < 0 ? b1 : b0, side < 0 ? b0 : b1, color, 'paper')
        }
    }
  })
}
function bakery(m, key, w, d, b) {
  brickOven(m, key, -d / 2 + 0.91)
  workbench(m, key, b, 'bakery')
  const cx = w * 0.291,
    cz = 0.72,
    base = 0.8
  cabinet(m, cx, cz, 0.94, base, 1.2, '#685948')
  m.at(cx, base, cz, 0, (a) => {
    a.box(0, 0.018, 0, 0.85, 0.035, 1.1, '#846c4f', 'wood')
    a.box(0, 0.041, 0, 0.79, 0.013, 1.04, '#b9a986', 'cloth')
    bakedLoaf(a, -0.065, 0.049, -0.3, 0.55, 0.115, -0.16, '#ad773e', 6)
    bakedLoaf(a, 0.051, 0.049, -0.007, 0.48, 0.132, 0.19, '#b3824c', 44)
    bakedLoaf(a, -0.115, 0.049, 0.32, 0.36, 0.136, 0.36, '#a36d3e', 2)
    const back = -0.55,
      nose = 0.53,
      peak = 0.49,
      lip = 0.35
    for (const s of [-1, 1]) {
      const x = s * 0.437
      a.rod([x, 0.04, back], [x, peak, back], 0.015, '#756b54', 'brass')
      a.rod([x, 0.04, nose], [x, lip, nose], 0.015, '#756b54', 'brass')
      a.beam([x, peak, back], [x, lip, nose], 0.026, 0.025, '#877858', 'brass')
    }
    for (const [z, h] of [
      [back, peak],
      [nose, lip],
    ])
      a.box(0, h, z, 0.897, 0.025, 0.027, '#786c55', 'brass')
    a.quad(
      [-0.43, lip, nose],
      [0.43, lip, nose],
      [0.43, peak, back],
      [-0.43, peak, back],
      '#a5b4ad',
      'greenGlass',
    )
    a.quad(
      [-0.43, 0.047, nose],
      [0.43, 0.047, nose],
      [0.43, lip, nose],
      [-0.43, lip, nose],
      '#a5b4ad',
      'greenGlass',
    )
  })
}
function boatFrame(m) {
  const hull = (k, t, side) => {
    const u = k / 10,
      round = Math.sin(u * Math.PI),
      half = 0.018 + 0.53 * round ** 0.8
    return [
      -1.73 + 3.47 * u,
      0.72 + 0.19 * (1 - round) + t * t * 0.39,
      0.33 + side * half * 0.98 * Math.sin(t * 1.39),
    ]
  }
  for (const k of [1.72, 8.23]) {
    const [x, keel, z] = hull(k, 0, 1)
    for (const s of [-1, 1])
      for (const q of [-1, 1])
        m.beam(
          [x + q * 0.21, floorY, z + s * 0.48],
          [x + q * 0.048, 0.655, z + s * 0.31],
          0.071,
          0.082,
          '#715e47',
          'wood',
        )
    m.box(x, 0.63, z, 0.165, 0.093, 0.85, '#79654c', 'wood')
    const bottom = 0.676,
      height = keel - 0.032 - bottom
    m.box(x, bottom + height / 2, z, 0.16, height, 0.21, '#71604a', 'wood')
    for (const side of [-1, 1]) {
      const [, y, zz] = hull(k, 0.54, side)
      m.beam([x, 0.656, z + side * 0.32], [x, y - 0.026, zz], 0.14, 0.095, '#73634e', 'wood')
    }
    m.beam([x - 0.166, 0.22, z - 0.405], [x + 0.166, 0.22, z - 0.405], 0.061, 0.055, '#6f614c', 'wood')
  }
  const planks = ['#9b7752', '#a17b52', '#ad885b']
  for (let k = 0; k <= 10; k++)
    for (const s of [-1, 1]) {
      const rib = ['#b69467', '#c2a072', '#cbae7d', '#b99c6d'][k % 4]
      for (let j = 0; j < 5; j++) m.beam(hull(k, j / 5, s), hull(k, (j + 1) / 5, s), 0.04, 0.052, rib, 'wood')
      if (k === 10) continue
      m.beam(hull(k, 1, s), hull(k + 1, 1, s), 0.054, 0.067, '#75543c', 'wood')
      if (s < 0) m.beam(hull(k, 0, s), hull(k + 1, 0, s), 0.078, 0.073, '#856443', 'wood')
      if (s < 0 || k < 3)
        for (let j = 0; j < (s < 0 ? 3 : 2); j++) {
          const t0 = j * 0.23,
            t1 = t0 + 0.219
          const outside = (station, t) => {
            const p = hull(station, t, s)
            p[1] -= 0.022 * (1 - t)
            p[2] += s * (0.006 + t * 0.033) * Math.sin((station * Math.PI) / 10)
            return p
          }
          const quad = [outside(k, t0), outside(k + 1, t0), outside(k + 1, t1), outside(k, t1)]
          m.quad(...quad, planks[j], 'wood')
          m.quad(...quad.reverse(), planks[j], 'wood')
        }
    }
  // A temporary edge clamp draws the unfinished sheer onto the forward frame.
  const [x, y, z] = hull(2.61, 1, 1)
  m.at(x, y, z, 0, (a) => {
    a.box(0, 0.048, 0.036, 0.026, 0.028, 0.123, '#53534a', 'iron')
    a.box(0, -0.012, 0.091, 0.026, 0.141, 0.026, '#53534a', 'iron')
    a.box(0, -0.076, 0.062, 0.026, 0.024, 0.081, '#53534a', 'iron')
    a.rod([0, -0.113, 0.031], [0, -0.038, 0.031], 0.008, '#8c8877', 'iron', 8)
    a.rod([-0.034, -0.111, 0.031], [0.031, -0.111, 0.031], 0.006, '#aaa38d', 'iron', 6)
  })
}
export function furnished(m, lot) {
  const { w, d, style } = lot,
    bench = benchFor(lot)
  const finish = makeFinish(m, style, w, d, bench)
  shell(m, finish, w, d, style)
  if (style === 'bindery') bindery(m, finish, w, d, bench)
  else if (style === 'bakery') bakery(m, finish, w, d, bench)
  else {
    workbench(m, finish, bench, style)
    boatFrame(m)
    const px = w * 0.213,
      py = 1.93,
      pz = -d / 2 + 0.292
    m.box(px, py, pz, 1.4, 0.85, 0.062, '#796951', 'wood')
    front(m, finish, 'special', px - 0.004, py + 0.005, pz + 0.033, 1.32, 0.77)
    for (const [xx, yy] of [
      [-0.61, 0.35],
      [0.605, 0.346],
      [-0.59, -0.346],
    ])
      m.rod([px + xx, py + yy, pz + 0.027], [px + xx, py + yy, pz + 0.045], 0.014, '#6b5e48', 'brass', 7)
  }
  tradeDetails(m, lot, bench)
}
