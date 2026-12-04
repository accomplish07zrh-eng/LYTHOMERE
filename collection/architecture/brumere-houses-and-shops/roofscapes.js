import { foldingLoft } from './binding-loft.js'
import { Color } from 'three'
import { blend, noise, tint } from '../../objects/brumere-everyday-objects/model.js'

// Two ends of each finish, before and after exposure. Neighbours share the weather.
// The old quay combines Honfleur's slate frontages with the slatted drying lofts at Pont-Audemer.
const slate = [0x515c67, 0x798488],
  soot = [0x55524e, 0x706d65]
const zinc = [0x727e7d, 0x9aa5a0],
  tile = [0x95624e, 0xb27b5c]
const chalk = [0xd1cec0, 0xe8e5d7],
  ochre = [0xc6b59d, 0xe0ceb0]
const rubble = [0xa6a497, 0xc6c6b6],
  ashlar = [0xbeb6a6, 0xd6cfbe]
const oldBrick = [0x996e61, 0xb68778],
  firedBrick = [0xa16d59, 0xbe8a73]
const boards = [0x796f62, 0xa89a85],
  tarredBoards = [0x64645e, 0x848579]
const lead = '#716e65',
  iron = '#514e47',
  putty = '#b9ae95'

function weathered(pair, lot) {
  const amount = 0.14 + 0.72 * noise(lot.x * 0.072 + 8.7, lot.z * 0.065 + 1.3)
  return '#' + new Color(pair[0]).lerp(new Color(pair[1]), amount).getHexString()
}

function covering({ zone, style, sign, x }) {
  if (
    style === 'bakery' ||
    (zone === 'quay' && sign === 15) ||
    (zone === 'hill' && style === 'gable' && x < -35) ||
    (zone === 'fore' && style === 'cottage' && x > 35)
  )
    return tile
  if (
    style === 'boatshop' ||
    style === 'signal' ||
    style === 'glasshouse' ||
    (style === 'workshop' && zone !== 'fore') ||
    (zone === 'upper' && style === 'mansard')
  )
    return zinc
  if (zone === 'railward' || style === 'mill' || (zone === 'quay' && style === 'timber')) return soot
  return slate
}

export function roofFinish(lot) {
  return weathered(covering(lot), lot)
}

export function roofMaterial(lot) {
  const finish = covering(lot)
  if (finish === tile) return 'clayTile'
  if (finish === zinc) return 'zinc'
  return 'roof'
}

export function buildingFabric(lot) {
  const { zone, style, sign, x } = lot
  let pair = chalk,
    material = 'plaster'
  if (style === 'mill' || (zone === 'hill' && ['gable', 'hip'].includes(style))) {
    pair = rubble
    material = 'stone'
  } else if (style === 'hall' || style === 'bay' || (zone === 'quay' && sign === 14)) {
    pair = ashlar
    material = 'stone'
  } else if (style === 'kiln' || (zone === 'quay' && [7, 15].includes(sign))) {
    pair = firedBrick
    material = 'brick'
  } else if (zone === 'railward' && ['hip', 'cottage'].includes(style)) {
    pair = oldBrick
    material = 'brick'
  } else if (style === 'boatshop' || style === 'workshop' || style === 'signal') {
    pair = zone === 'fore' ? tarredBoards : boards
    material = 'outsidewood'
  } else if (style === 'bakery' || style === 'inn' || (zone === 'fore' && x > 35)) {
    pair = ochre
  }
  return { wall: weathered(pair, lot), material }
}

// The steep bank of lights has glazing bars outside and a braced purlin behind the glass.
function rooflightBand(m, left, right, [front, sill], [rear, head]) {
  const span = right - left,
    count = Math.ceil(span / 0.83),
    pitch = span / count
  const point = (x, t, inset = 0) => [x, sill + (head - sill) * t, front + (rear - front) * t - inset]
  const reveal = 0.28
  m.quad(
    point(left, 0, reveal),
    point(right, 0, reveal),
    point(right, 1, reveal),
    point(left, 1, reveal),
    iron,
    'wood',
    undefined,
    ['#3b3e37', '#46493f', '#8a8c7d', '#737b70'],
  )
  for (let i = 0; i < count; i++) {
    const x = left + i * pitch,
      next = x + pitch
    m.quad(point(x, 0), point(next, 0), point(next, 1), point(x, 1), '#96a69f', 'greenGlass', undefined, [
      '#57665e',
      '#596960',
      '#a9b9af',
      '#a1b2a9',
    ])
    if (i % 3 === 1) m.beam(point(x, 0.05, 0.19), point(next, 0.95, 0.19), 0.054, 0.062, '#635e50', 'iron')
  }
  for (let i = 0; i <= count; i++) {
    const x = left + i * pitch
    m.beam(point(x, 0), point(x, 1), 0.053, 0.066, iron, 'iron')
  }
  for (const t of [0, 0.7, 1]) {
    const [x, y, z] = point((left + right) / 2, t, -0.015)
    m.box(x, y, z, span, t === 0.7 ? 0.044 : 0.074, 0.071, iron, 'iron')
  }
}

// A section runs along X. Its outline is read from the street (+Z) to the yard.
// An optional third entry names the surface going out of that point.
function plane(m, left, right, near, far, colour, material = 'roof') {
  if (material === 'glass') {
    rooflightBand(m, left, right, near, far)
    return
  }
  const [z, y] = near,
    [zz, yy] = far,
    length = Math.hypot(zz - z, yy - y)
  const u = (x) => [x, y, z],
    v = (x) => [x, yy, zz]
  const lo = yy < y ? length : 0,
    hi = length - lo
  m.quad(u(left), u(right), v(right), v(left), colour, material, [
    [left, lo],
    [right, lo],
    [right, hi],
    [left, hi],
  ])
  if (material !== 'zinc') return
  const sheets = Math.ceil((right - left) / 0.64)
  for (let i = 1; i < sheets; i++) {
    const x = left + ((right - left) * i) / sheets
    m.beam(u(x), v(x), 0.029, 0.037, tint(colour, 1.13), 'zinc')
  }
}

function endWall(m, x, side, near, far, base, fabric) {
  const [z, y] = near,
    [zz, yy] = far
  if (z === zz) return
  const a = [x, base, z],
    b = [x, base, zz],
    c = [x, yy, zz],
    d = [x, y, z]
  const triangle = (p, q, r) => {
    const points = side > 0 ? [p, q, r] : [r, q, p]
    m.tri(
      ...points,
      fabric.wall,
      fabric.material,
      points.map((p) => [-side * p[2], p[1]]),
    )
  }
  if (yy > base) triangle(a, b, c)
  if (y > base) triangle(a, c, d)
}

function crest(m, left, right, z, y, colour) {
  m.box((left + right) / 2, y + 0.025, z, right - left + 0.022, 0.09, 0.13, colour, 'zinc')
  return y + 0.07
}

function range(m, left, right, outline, base, fabric, colour, cover = 'roof', ends = [true, true]) {
  let peak = base
  for (let i = 0; i < outline.length - 1; i++) {
    const a = outline[i],
      b = outline[i + 1],
      skin = a[2] || cover
    const face = skin === 'wall' ? fabric.material : skin
    const colourHere = skin === 'wall' ? fabric.wall : colour
    plane(m, left, right, a, b, colourHere, face)
    if (ends[0]) endWall(m, left + 0.09, -1, a, b, base, fabric)
    if (ends[1]) endWall(m, right - 0.09, 1, a, b, base, fabric)
  }
  for (let i = 0; i < outline.length; i++) {
    const [z, y] = outline[i]
    if (y > (outline[i - 1]?.[1] ?? -Infinity) && y >= (outline[i + 1]?.[1] ?? -Infinity))
      peak = Math.max(peak, crest(m, left, right, z, y, blend(colour, lead, 0.48)))
  }
  for (const [z, y] of [outline[0], outline.at(-1)])
    m.box((left + right) / 2, y - 0.045, z, right - left, 0.1, 0.085, lead, 'zinc')
  return peak
}

function loftWindow(m, x, bottom, z, width, height, bays, trim) {
  const y = bottom + height / 2
  m.box(x, y, z, width + 0.1, height + 0.1, 0.1, trim, 'outsidewood')
  for (let i = 0; i < bays; i++) {
    const xx = x - width / 2 + ((i + 0.5) * width) / bays
    const left = xx - width / bays / 2 + 0.03,
      right = xx + width / bays / 2 - 0.03
    const low = bottom + 0.043,
      high = bottom + height - 0.043,
      face = z + 0.065
    m.quad(
      [left, low, face],
      [right, low, face],
      [right, high, face],
      [left, high, face],
      '#818e84',
      'glass',
      undefined,
      ['#4d5b52', '#515e55', '#99a59b', '#89988e'],
    )
  }
  m.box(x, bottom + height * 0.65, z + 0.074, width, 0.046, 0.036, trim, 'wood')
  m.box(x, bottom - 0.046, z + 0.043, width + 0.19, 0.081, 0.18, putty, 'stone')
}

// Intersecting pitches. The two valleys actually remove the V from the street slope.
function crossGable(m, lot, e, trim, colour) {
  const { w, d } = lot,
    fabric = buildingFabric(lot),
    mill = lot.style === 'mill'
  const h = mill ? 2.48 : 2.08,
    lower = mill ? 1.91 : 1.64
  const f = d / 2 + 0.15,
    b = -f,
    rz = -d * 0.12,
    top = e + h,
    edge = w / 2 + 0.14
  const cx = w * (mill ? -0.27 : 0.19),
    half = w * (mill ? 0.185 : 0.235)
  const a = cx - half,
    c = cx + half,
    valley = f - ((f - rz) * lower) / h,
    nose = f + (mill ? 0.76 : 0.2)
  const onRoof = (x, z) => [x, e + (h * (f - z)) / (f - rz), z]
  const streetPlane = (xl, zl, xr, zr) => {
    const v = [onRoof(xl, zl), onRoof(xr, zr), onRoof(xr, rz), onRoof(xl, rz)]
    m.quad(
      ...v,
      colour,
      'roof',
      v.map(([x, y, z]) => [x, Math.hypot(f - z, y - e)]),
    )
  }
  streetPlane(-edge, f, a, f)
  streetPlane(a, f, cx, valley)
  streetPlane(cx, valley, c, f)
  streetPlane(c, f, edge, f)
  plane(m, -edge, edge, [rz, top], [b, e], colour)
  for (const s of [-1, 1]) {
    endWall(m, s * (edge - 0.1), s, [f, e], [rz, top], e, fabric)
    endWall(m, s * (edge - 0.1), s, [rz, top], [b, e], e, fabric)
  }
  const peak = [cx, e + lower, nose],
    join = [cx, e + lower, valley]
  for (const side of [-1, 1]) {
    const x = cx + side * half,
      run = Math.hypot(half, lower)
    const v = [[x, e, nose], peak, join, [x, e, f]]
    if (side > 0) v.reverse()
    m.quad(
      ...v,
      colour,
      'roof',
      v.map(([xx, , z]) => [side * z, run * (1 - Math.abs(xx - cx) / half)]),
    )
    m.beam([x, e + 0.014, f], join, 0.083, 0.031, lead, 'zinc')
    m.box((x + side * edge) / 2, e - 0.042, f, Math.abs(side * edge - x), 0.1, 0.09, lead, 'zinc')
  }
  const front = nose - 0.07
  const gable = mill ? { wall: '#8b7761', material: 'outsidewood' } : fabric
  m.tri([a, e, front], [c, e, front], [cx, e + lower, front], gable.wall, gable.material, [
    [a, e],
    [c, e],
    [cx, e + lower],
  ])
  m.box(cx, e + lower + 0.017, (nose + valley) / 2, 0.115, 0.065, nose - valley + 0.02, lead, 'zinc')
  if (mill) {
    // A cantilevered taking-in door over the mill arcade. The ground stays open below the hoist.
    const root = lot.d / 2 - 0.055
    m.box(cx, e - 0.17, (root + front) / 2, half * 2 - 0.13, 0.35, front - root, gable.wall, gable.material)
    for (const side of [-1, 1]) {
      const x = cx + side * half * 0.75
      m.beam([x, e - 0.94, root + 0.04], [x, e - 0.32, front - 0.055], 0.14, 0.15, '#665848', 'outsidewood')
    }
    m.box(cx, e + 0.53, front + 0.03, 1.02, 1.14, 0.09, '#665849', 'outsidewood')
    for (const s of [-1, 1])
      m.box(cx + s * 0.25, e + 0.53, front + 0.09, 0.46, 1.04, 0.048, '#8f7961', 'outsidewood')
    m.box(cx, e + 1.28, front + 0.22, 0.14, 0.16, 0.52, trim, 'outsidewood')
  } else loftWindow(m, cx, e + 0.19, front + 0.035, 0.76, 0.66, 2, trim)
  return crest(m, -edge, edge, rz, top, lead)
}

// The bookbinder's long window replaces part of the steep street pitch.
function binderyRoof(m, lot, e, trim, colour) {
  const { w, d } = lot,
    fabric = buildingFabric(lot),
    edge = w / 2 + 0.14,
    f = d / 2 + 0.13
  const toe = [f, e],
    bend = [f - 0.83, e + 1.53],
    ridge = [-d * 0.13, e + 2.06],
    back = [-f, e]
  const l = -w * 0.33,
    r = w * 0.2,
    sill = [f - 0.11, e + 0.2],
    head = [sill[0], e + 1.37]
  for (const [a, b] of [
    [-edge, l],
    [r, edge],
  ])
    plane(m, a, b, toe, bend, colour)
  plane(m, l, r, toe, sill, colour)
  plane(m, l - 0.065, r + 0.065, [head[0] + 0.085, head[1]], bend, '#82837d', 'zinc')
  for (const [x, side] of [
    [l, -1],
    [r, 1],
  ]) {
    const cheek = [
      [x, sill[1], sill[0]],
      [x, bend[1], bend[0]],
      [x, head[1], head[0]],
    ]
    if (side < 0) cheek.reverse()
    m.tri(...cheek, '#898478', 'zinc')
  }
  foldingLoft(m, lot, sill, head, l, r, trim)
  plane(m, -edge, edge, bend, ridge, colour)
  plane(m, -edge, edge, ridge, back, colour)
  for (const s of [-1, 1]) {
    const x = s * (edge - 0.09)
    for (const [a, b] of [
      [toe, bend],
      [bend, ridge],
      [ridge, back],
    ])
      endWall(m, x, s, a, b, e, fabric)
  }
  m.box(0, e - 0.04, f, edge * 2, 0.1, 0.09, lead, 'zinc')
  return crest(m, -edge, edge, ridge[0], ridge[1], lead)
}

function bakehouseRoof(m, lot, e, trim, colour) {
  const { w, d } = lot,
    edge = w / 2 + 0.14,
    depth = d / 2 + 0.13,
    fabric = buildingFabric(lot)
  const joint = w * 0.16,
    ridge = -w * 0.155
  let peak
  m.at(0, 0, 0, Math.PI / 2, (a) => {
    peak = range(
      a,
      -depth,
      depth,
      [
        [edge, e],
        [joint, e + 0.77, 'wall'],
        [joint, e + 1.37],
        [ridge, e + 2.43],
        [-edge, e],
      ],
      e,
      fabric,
      colour,
      roofMaterial(lot),
    )
  })
  loftWindow(m, ridge, e + 0.31, depth - 0.058, 0.64, 0.83, 2, trim)
  return peak
}

function workLights(m, lot, e, colour) {
  const { w, d, style } = lot,
    f = d / 2 + 0.16,
    edge = w / 2 + 0.16
  // The boat hall spans its launching slip in one piece. The glazier occupies two ranges.
  const profile =
    style === 'boatshop'
      ? [
          [f, e],
          [d * 0.15, e + 0.46, 'glass'],
          [d * 0.06, e + 1.65],
          [-f, e + 0.035],
        ]
      : [
          [f, e],
          [d * 0.4, e + 0.035, 'glass'],
          [d * 0.29, e + 1.3],
          [d * 0.035, e + 0.22, 'glass'],
          [-d * 0.09, e + 1.83],
          [-f, e + 0.035],
        ]
  return range(m, -edge, edge, profile, e, buildingFabric(lot), colour, 'zinc')
}

function dryingLoft(m, lot, e, trim, colour) {
  const { w, d } = lot,
    edge = w / 2 + 0.18,
    f = d / 2 + 0.17,
    plate = e + 0.91
  const wood = '#796652',
    boarded = { wall: '#8d7861', material: 'outsidewood' }
  m.box(0, e - 0.035, 0, w + 0.06, 0.14, d + 0.05, wood, 'outsidewood')
  for (const s of [-1, 1]) {
    const z = s * (d / 2 - 0.045)
    m.box(0, plate - 0.055, z, w + 0.1, 0.15, 0.16, wood, 'outsidewood')
    for (let i = 0; i <= 4; i++) {
      const x = (w - 0.16) * (i / 4 - 0.5)
      m.box(x, (plate + e) / 2, z, 0.115, plate - e, 0.14, trim, 'outsidewood')
    }
    for (let i = 0; i < 3; i++)
      m.box(s * w * 0.25, e + 0.18 + i * 0.205, z, w * 0.49, 0.109, 0.076, '#9a856c', 'outsidewood')
    m.beam([-s * w * 0.48, e + 0.11, z], [-s * w * 0.26, plate - 0.12, z], 0.085, 0.083, wood, 'wood')
  }
  return range(
    m,
    -edge,
    edge,
    [
      [f, plate],
      [-d * 0.09, plate + 1.52],
      [-f, plate],
    ],
    plate,
    boarded,
    colour,
  )
}

function halfHip(m, lot, e, trim, colour, h) {
  const f = lot.d / 2 + 0.14,
    b = -f,
    edge = lot.w / 2 + 0.15,
    q = -lot.w * 0.055
  const brow = 0.61,
    cut = Math.min(1.0, lot.d * 0.23),
    fabric = buildingFabric(lot),
    cover = roofMaterial(lot)
  const browY = e + h * brow,
    zRidge = f - cut,
    top = e + h
  const shoulder = (side) => side * edge + (q - side * edge) * brow
  for (const s of [-1, 1]) {
    const toe = [s * edge, e, f],
      corner = [shoulder(s), browY, f]
    const ridge = [q, top, zRidge],
      heel = [q, top, b],
      rear = [s * edge, e, b]
    const slope = Math.hypot(s * edge - q, h)
    for (const triangle of [
      [toe, corner, ridge],
      [toe, ridge, heel],
      [toe, heel, rear],
    ]) {
      if (s > 0) triangle.reverse()
      m.tri(
        ...triangle,
        colour,
        cover,
        triangle.map((p) => [s * p[2], ((p[1] - e) * slope) / h]),
      )
    }
    m.beam(corner, ridge, 0.075, 0.07, blend(colour, lead, 0.45), 'zinc')
    m.box(s * edge, e - 0.045, 0, 0.09, 0.1, f - b, lead, 'zinc')
  }
  m.tri([shoulder(-1), browY, f], [shoulder(1), browY, f], [q, top, zRidge], colour, cover, [
    [shoulder(-1), 0],
    [shoulder(1), 0],
    [q, Math.hypot(cut, top - browY)],
  ])
  m.quad(
    [-edge, e, f - 0.09],
    [edge, e, f - 0.09],
    [shoulder(1), browY, f - 0.09],
    [shoulder(-1), browY, f - 0.09],
    fabric.wall,
    fabric.material,
    [
      [-edge, e],
      [edge, e],
      [shoulder(1), browY],
      [shoulder(-1), browY],
    ],
  )
  m.tri([edge, e, b + 0.09], [-edge, e, b + 0.09], [q, top, b + 0.09], fabric.wall, fabric.material, [
    [edge, e],
    [-edge, e],
    [q, top],
  ])
  m.box(q, top + 0.025, (b + zRidge) / 2, 0.13, 0.09, zRidge - b + 0.035, lead, 'zinc')
  if (lot.n > 1) loftWindow(m, q, e + 0.17, f - 0.062, 0.54, 0.63, 1, trim)
  return top + 0.07
}

function steppedRoofs(m, lot, e, colour) {
  const { w, d } = lot,
    f = d / 2 + 0.14,
    edge = w / 2 + 0.14,
    joint = w * 0.105
  const fabric = buildingFabric(lot),
    cover = roofMaterial(lot),
    tall = [
      [f, e],
      [-d * 0.11, e + 2.22],
      [-f, e + 0.11],
    ]
  const low = [
    [f - 0.045, e],
    [d * 0.07, e + 1.03],
    [-f, e],
  ]
  const high = range(m, -edge, joint, tall, e, fabric, colour, cover, [true, false])
  range(m, joint, edge, low, e, fabric, tint(colour, 0.9), cover, [false, true])
  // This masonry return is visible only above the lower range; its flashing follows that pitch.
  for (let i = 0; i < tall.length - 1; i++) endWall(m, joint, 1, tall[i], tall[i + 1], e, fabric)
  for (let i = 0; i < low.length - 1; i++) {
    const [z, y] = low[i],
      [zz, yy] = low[i + 1]
    m.beam([joint + 0.035, y + 0.035, z], [joint + 0.035, yy + 0.035, zz], 0.115, 0.073, lead, 'zinc')
  }
  return high
}

function stairPlan(lot) {
  return { x: lot.w / 2 + 0.065, z: -lot.d / 2 - 0.3, r: 0.92 }
}

function stairCap(m, lot, e, colour) {
  const { x, z, r } = stairPlan(lot),
    spring = e + 0.32,
    top = spring + 1.42
  m.lathe(
    x,
    spring - 0.09,
    z,
    [
      [0, r],
      [0.08, r + 0.09],
      [0.14, r + 0.09],
    ],
    '#bbaf95',
    'stone',
    12,
  )
  // A shallow kick at the foot turns rain away from the curved wall.
  const point = (angle, radius, y) => [x + Math.sin(angle) * radius, y, z + Math.cos(angle) * radius]
  for (let i = 0; i < 12; i++) {
    const a = (Math.PI * i) / 6,
      b = (Math.PI * (i + 1)) / 6
    m.quad(
      point(a, r + 0.13, spring + 0.05),
      point(b, r + 0.13, spring + 0.05),
      point(b, r * 0.76, spring + 0.28),
      point(a, r * 0.76, spring + 0.28),
      colour,
      'roof',
    )
    m.tri(point(a, r * 0.76, spring + 0.28), point(b, r * 0.76, spring + 0.28), [x, top, z], colour, 'roof', [
      [0, 0],
      [r * 0.4, 0],
      [r * 0.2, 1.38],
    ])
  }
  return top
}

function mainRoof(m, lot, e, trim, colour) {
  const { style, zone, w, d, x } = lot,
    f = d / 2 + 0.15,
    edge = w / 2 + 0.15
  if (style === 'bindery') return binderyRoof(m, lot, e, trim, colour)
  if (style === 'bakery') return bakehouseRoof(m, lot, e, trim, colour)
  if (style === 'boatshop' || (style === 'workshop' && zone === 'quay')) return workLights(m, lot, e, colour)
  if (style === 'mill' || (zone === 'hill' && style === 'gable' && Math.abs(x) < 5))
    return crossGable(m, lot, e, trim, colour)
  if (zone === 'quay' && lot.sign === 6) return dryingLoft(m, lot, e, trim, colour)
  if (zone === 'quay' && lot.sign === 14)
    return Math.max(halfHip(m, lot, e, trim, colour, 2.24), stairCap(m, lot, e, colour))
  if ((zone === 'quay' && lot.sign === 15) || (zone === 'hill' && style === 'dutch'))
    return steppedRoofs(m, lot, e, colour)
  if (zone === 'hill' && style === 'gable' && x < -35) return halfHip(m, lot, e, trim, colour, 1.5)
  if (zone === 'upper' && style === 'mansard')
    return range(
      m,
      -edge,
      edge,
      [
        [f, e],
        [f - 0.64, e + 1.23],
        [-d * 0.13, e + 1.9],
        [-f, e],
      ],
      e,
      buildingFabric(lot),
      colour,
      'zinc',
    )
  if (style === 'workshop' || (zone === 'fore' && style === 'cottage' && x > 0)) {
    const h = zone === 'railward' ? 0.98 : 1.43
    return range(
      m,
      -edge,
      edge,
      [
        [f, e],
        [-d * 0.19, e + h],
        [-f, e + 0.035],
      ],
      e,
      buildingFabric(lot),
      colour,
      roofMaterial(lot),
    )
  }
  return null
}

// Local Y includes the eave, exactly as roof() expects. All geometry stays in the caller's cuttable model.
export function architecturalRoof(m, lot, eave, trim, colour) {
  const peak = mainRoof(m, lot, eave, trim, colour)
  if (peak === null) return null
  m.box(0, eave - 0.079, 0, lot.w + 0.18, 0.133, lot.d + 0.16, trim, 'outsidewood')
  // Carry the existing chimney down to the roof even where an off-centre pitch falls away beneath it.
  const flueX = lot.w * (lot.id % 2 ? 0.29 : -0.3),
    flueZ = -lot.d * 0.2,
    foot = peak - 0.47
  m.box(
    flueX,
    (foot + eave) / 2,
    flueZ,
    0.428,
    foot - eave,
    0.488,
    lot.id % 2 ? '#9a7564' : '#ad8c72',
    'brick',
  )
  return peak
}

function stairTower(m, lot, e, trim) {
  const { x, z, r } = stairPlan(lot),
    { wall } = buildingFabric(lot)
  m.lathe(
    x,
    0,
    z,
    [
      [-0.7, r + 0.07],
      [0.33, r + 0.07],
      [0.43, r],
      [e + 0.24, r],
    ],
    wall,
    'stone',
    12,
  )
  for (const [angle, y] of [
    [(Math.PI * 7) / 12, 1.16],
    [(Math.PI * 3) / 12, 2.66],
    [(Math.PI * 9) / 12, 4.28],
    [(Math.PI * 5) / 12, 5.72],
  ]) {
    const dist = r * Math.cos(Math.PI / 12)
    m.at(x + Math.sin(angle) * dist, y, z + Math.cos(angle) * dist, angle, (a) => {
      a.box(0, 0, 0.012, 0.3, 0.69, 0.065, putty, 'stone')
      a.box(0, 0, 0.052, 0.16, 0.51, 0.027, trim, 'wood')
      a.box(0, 0.035, 0.07, 0.095, 0.36, 0.017, '#686f67', 'glass')
    })
  }
}

function ovenBack(m, lot) {
  const cx = lot.w * 0.2,
    start = -lot.d / 2 + 0.024,
    radius = 1.04,
    length = 1.27
  const ring = [
    [-1, 0],
    [1, 0],
    [1, -0.4],
    [0.78, -0.81],
    [0.36, -1],
    [-0.36, -1],
    [-0.78, -0.81],
    [-1, -0.4],
  ]
  const point = ([x, z], margin, lift) => [
    cx + x * (radius + margin),
    2.34 + z * 0.55 + lift,
    start + z * (length + margin),
  ]
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i],
      b = ring[(i + 1) % ring.length],
      p = point(a, 0, 0),
      q = point(b, 0, 0)
    if (i > 0) m.quad([p[0], -0.58, p[2]], [q[0], -0.58, q[2]], q, p, '#ab7d61', 'brick')
    const r = point(a, 0.075, 0.06),
      s = point(b, 0.075, 0.06),
      t = [cx, 2.39, start - 0.02]
    if (i > 0)
      m.tri(
        r,
        s,
        t,
        '#9a6c53',
        'clayTile',
        [r, s, t].map((v) => [v[0], v[2]]),
      )
    m.quad([r[0], r[1] - 0.085, r[2]], [s[0], s[1] - 0.085, s[2]], s, r, '#88654e', 'brick')
  }
}

function rearWing(m, lot, e, trim) {
  const { w, d } = lot,
    x = w * 0.285,
    half = w * 0.195,
    back = -d / 2 - 1.32,
    front = -d / 2 + 0.06
  const plate = e - 0.88,
    fabric = buildingFabric(lot)
  m.box(
    x,
    (plate - 0.76) / 2,
    (front + back) / 2,
    half * 2,
    plate + 0.76,
    front - back,
    fabric.wall,
    fabric.material,
  )
  m.at(x, 0, (back + front) / 2, Math.PI / 2, (a) => {
    const length = (front - back) / 2 + 0.08
    range(
      a,
      -length,
      length,
      [
        [half + 0.09, plate],
        [-0.09, plate + 1.23],
        [-half - 0.09, plate],
      ],
      plate,
      fabric,
      roofFinish(lot),
      roofMaterial(lot),
    )
  })
  m.at(x + half, 0, (front + back) / 2, Math.PI / 2, (a) =>
    loftWindow(a, 0, 1.32, 0.028, 0.53, 0.73, 1, trim),
  )
}

function woodStore(m, lot, e, trim) {
  const { w, d } = lot,
    width = d * 0.54,
    reach = 1.28,
    high = e - 0.17,
    low = e - 0.87
  m.at(w / 2, 0, -d * 0.18, Math.PI / 2, (a) => {
    plane(
      a,
      -width / 2 - 0.08,
      width / 2 + 0.08,
      [reach + 0.1, low],
      [-0.045, high],
      roofFinish(lot),
      roofMaterial(lot),
    )
    a.box(0, low - 0.071, reach, width + 0.09, 0.16, 0.14, trim, 'outsidewood')
    for (const s of [-1, 1]) {
      const x = s * (width / 2 - 0.08)
      a.box(x, (low + 0.04) / 2, reach, 0.13, low - 0.04, 0.13, trim, 'outsidewood')
      a.box(x, -0.15, reach, 0.29, 0.48, 0.29, '#a39780', 'stone')
      a.beam([x, low - 0.49, reach], [x, low + 0.11, reach - 0.44], 0.079, 0.088, trim, 'wood')
    }
    for (let i = 0; i < 5; i++)
      a.box(width / 2 - 0.08, 0.31 + i * 0.21, reach / 2, 0.08, 0.16, reach - 0.06, '#958068', 'outsidewood')
  })
}

export function streetAddition(m, lot, eave, trim) {
  if (lot.style === 'bakery') ovenBack(m, lot)
  if (lot.zone === 'quay' && lot.sign === 14) stairTower(m, lot, eave, trim)
  if (lot.zone === 'hill' && lot.style === 'gable' && Math.abs(lot.x) < 5) rearWing(m, lot, eave, trim)
  if (lot.zone === 'fore' && lot.style === 'cottage' && lot.x > 35) woodStore(m, lot, eave, trim)
}
