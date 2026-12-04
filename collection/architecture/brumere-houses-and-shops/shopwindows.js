import { Vector4 } from 'three'
import { Model, TAU, blend, random, tint } from '../../objects/brumere-everyday-objects/model.js'
import { cup } from '../../objects/brumere-everyday-objects/objects.js'
import { ground } from '#brumere/scene/geography.js'
import { air, signFace } from '../../atmosphere/brumere-surface-finishes/surfaces.js'
import { frontageLightLevels } from '#brumere/scene/shop-light-field.js'

// All dimensions are metres. +Z faces the quay. Goods are drawn on a common
// work surface, then translated to the actual height of each opening.
const sill = 0.45,
  back = -0.69
const walnut = '#55483b',
  oak = '#897355',
  brass = '#a98c54',
  ivory = '#d2c4a4'
const iron = '#474d49',
  rebate = '#47423a'

// Use the town's own surface response and cutaway shader. Only the display
// batches see these bulbs. Shops can still share one draw per material per district.
const displayDistricts = new WeakMap()
function receiverMaterial(base, kind, { bulbs, shifts }) {
  const mat = base.clone()
  if (kind === 'bottle') {
    mat.roughness = 0.19
    mat.emissiveIntensity = 0
  }
  // Cabinet bulbs follow the same day/night emission as the town lamps before applying their own shift.
  if (kind === 'lamp')
    mat.onBeforeRender = () => {
      mat.emissiveIntensity = base.emissiveIntensity
    }
  mat.onBeforeCompile = (shader, renderer) => {
    base.onBeforeCompile(shader, renderer)
    shader.uniforms.caseBulbs = { value: bulbs }
    shader.uniforms.caseShifts = { value: shifts }
    shader.uniforms.caseShiftGains = air.shiftGains
    shader.uniforms.caseCurrent = air.lamplight
    shader.vertexShader = shader.vertexShader.replace(
      '#include <common>',
      `#include <common>
      uniform vec4 caseBulbs[${bulbs.length}], caseShifts[${bulbs.length}];
      uniform vec4 caseShiftGains;
      varying vec3 caseRay, caseShade;`,
    )
    shader.vertexShader = shader.vertexShader.replace(
      '#include <project_vertex>',
      `#include <project_vertex>
      vec3 casePoint = (modelMatrix * vec4(transformed, 1.)).xyz;
      int nearest = 0;
      vec3 rayToBulb = caseBulbs[0].xyz - casePoint;
      for (int k = 1; k < ${bulbs.length}; k++) {
        vec3 ray = caseBulbs[k].xyz - casePoint;
        if (dot(ray, ray) < dot(rayToBulb, rayToBulb)) {
          nearest = k;
          rayToBulb = ray;
        }
      }
      caseRay = mat3(viewMatrix) * rayToBulb;
      caseShade = vec3(rayToBulb.y, caseBulbs[nearest].w, dot(caseShifts[nearest], caseShiftGains));`,
    )
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <common>',
      `#include <common>
      uniform float caseCurrent; varying vec3 caseRay, caseShade;`,
    )
    if (kind === 'lamp') {
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
        totalEmissiveRadiance *= caseShade.z;`,
      )
      return
    }
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <lights_fragment_end>',
      `#include <lights_fragment_end>
      float r2 = max(dot(caseRay, caseRay), .0064);
      float cone = mix(caseShade.y, 1., smoothstep(-.06, .58, caseShade.x * inversesqrt(r2)));
      float power = caseCurrent * caseShade.z * cone * (1. - smoothstep(2.5, 6.25, r2)) / (.18 + r2);
      IncidentLight cabinetLight;
      cabinetLight.visible = true;
      cabinetLight.direction = caseRay * inversesqrt(r2);
      cabinetLight.color = vec3(2.20, 1.36, .70) * power;
      RE_Direct(cabinetLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);`,
    )
  }
  mat.customProgramCacheKey = () =>
    base.customProgramCacheKey() + (kind === 'lamp' ? '/case-lamp/' : '/case/') + bulbs.length
  return mat
}

class DisplayModel extends Model {
  constructor(parent, lot) {
    super(parent.materials)
    this.parent = parent
    this.lightLevels = frontageLightLevels(lot)
    this.windowShift = this.lightLevels.windowShift
    this.matrix = parent.matrix
    let district = displayDistricts.get(parent)
    if (!district) {
      district = { bulbs: [], shifts: [], materials: Object.create(parent.materials) }
      displayDistricts.set(parent, district)
      parent.materials = district.materials
    }
    this.district = district
  }
  bulb(x, y, z, spill, shift = this.windowShift) {
    const p = new Vector4(x, y, z, 1).applyMatrix4(this.matrix)
    p.w = spill
    this.district.bulbs.push(p)
    this.district.shifts.push(shift)
  }
  batch(kind) {
    if (kind === 'greenGlass') return this.parent.batch(kind)
    const { materials } = this.district
    // The Model's lit batches, including this almost-clear shop glass, cast no shadow.
    const key = kind === 'clearPane' ? 'litQuayPane' : 'case.' + kind
    if (!materials[key]) {
      if (kind === 'clearPane') {
        const base = materials.greenGlass,
          pane = base.clone()
        pane.opacity = 0.085
        pane.emissiveIntensity = 0.014
        pane.onBeforeCompile = base.onBeforeCompile
        pane.customProgramCacheKey = base.customProgramCacheKey
        materials[key] = pane
      } else {
        const baseKind = kind === 'bottle' ? 'glass' : kind
        materials[key] = receiverMaterial(materials[baseKind], kind, this.district)
      }
    }
    return this.parent.batch(key)
  }
}

function openWall(m, lot, height, left, right, shop, entry) {
  const { w, d, wall, style } = lot
  const a = -w / 2,
    b = w / 2,
    z = d / 2,
    kind = lot.wallMaterial ?? (style === 'mill' ? 'stone' : 'plaster')
  m.quad([b, 0, -z], [a, 0, -z], [a, height, -z], [b, height, -z], wall, kind)
  m.quad([b, 0, z], [b, 0, -z], [b, height, -z], [b, height, z], wall, kind)
  m.quad([a, 0, -z], [a, 0, z], [a, height, z], [a, height, -z], wall, kind)
  m.quad([a, height, z], [b, height, z], [b, height, -z], [a, height, -z], wall, kind)
  m.quad([a, 0, -z], [b, 0, -z], [b, 0, z], [a, 0, z], wall, kind)
  function strip(x0, y0, x1, y1) {
    m.quad([x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z], wall, kind, [
      [x0 - a, y0],
      [x1 - a, y0],
      [x1 - a, y1],
      [x0 - a, y1],
    ])
  }
  strip(a, 0, left, height)
  strip(left, 0, right, shop.sill)
  strip(left, shop.head, right, height)
  strip(right, 0, entry.left, height)
  strip(entry.left, entry.head, entry.right, height)
  strip(entry.right, 0, b, height)
  for (const [x0, x1] of [
    [a - 0.018, entry.left],
    [entry.right, b + 0.018],
  ])
    m.box((x0 + x1) / 2, 0.166, z + 0.025, x1 - x0, 0.33, 0.115, '#8e8777', 'stone')
}

function pane(m, x0, x1, y0, y1, z, color = '#a6aaa1', kind = 'clearPane') {
  m.quad([x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z], color, kind)
}

function cabinet(m, w, shop, frame) {
  const edge = w / 2,
    front = shop.projection,
    post = edge - (front > 0.28 ? 0.135 : 0.072)
  const { sill: base, head, transom, split, lights } = shop
  const height = head - base,
    mid = (base + head) / 2,
    metal = shop.ironwork
  const stock = metal ? 0.043 : 0.067,
    kind = metal ? 'iron' : 'wood'
  const lining = shop.lining,
    depth = front - back
  m.box(0, mid, back - 0.035, w, height, 0.07, lining, 'wood')
  for (const side of [-1, 1]) {
    m.box(side * (edge - 0.023), mid, back / 2, 0.046, height, -back, tint(lining, 0.75), 'wood')
    m.box(side * (edge - 0.035), mid, 0.004, 0.081, height + 0.1, 0.155, frame, kind)
    m.box(side * post, mid, front, stock, height, 0.085, frame, kind)
    m.quad(
      [side * edge, base, 0],
      [side * post, base, front],
      [side * post, head, front],
      [side * edge, head, 0],
      '#9aafa8',
      'clearPane',
    )
  }
  const plan = [
    [-edge, -back],
    [edge, -back],
    [edge, -0.06],
    [post, -front - 0.055],
    [-post, -front - 0.055],
    [-edge, -0.06],
  ]
  m.at(
    0,
    base,
    0,
    0,
    (a) => a.extrusion(plan, -0.105, 0, metal ? '#817b6c' : oak, metal ? 'inner' : 'wood'),
    -Math.PI / 2,
  )
  m.box(0, base - 0.092, front + 0.029, 2 * post, 0.03, 0.059, frame, kind)
  const apron = base - 0.105
  m.box(0, apron / 2, front / 2 - 0.028, w - 0.14, apron, front - 0.065, tint(frame, 0.76), 'wood')
  if (shop.glazed) {
    const rail = 0.064
    for (const yy of [0.065, apron - 0.045]) m.box(0, yy, front - 0.049, 2 * post, rail, 0.063, frame, 'wood')
    for (const xx of [-post + 0.035, w * split, post - 0.035])
      m.box(xx, apron / 2 + 0.01, front - 0.049, rail, apron - 0.1, 0.063, frame, 'wood')
  } else if (shop.shutter) {
    for (const side of [-1, 1]) {
      const xx = side * post * 0.62
      m.box(xx, base - 0.109, front + 0.052, 0.05, 0.085, 0.014, iron, 'iron')
      m.rod(
        [xx - 0.058, base - 0.075, front + 0.065],
        [xx + 0.058, base - 0.075, front + 0.065],
        0.016,
        iron,
        'iron',
        8,
      )
    }
  }
  m.box(0, head - 0.018, (back + front) / 2, w, 0.04, depth, tint(lining, 0.62), 'wood')
  m.box(0, head + 0.006, front, 2 * post + stock, metal ? 0.085 : 0.108, 0.12, frame, kind)
  if (transom) {
    pane(m, -post, post, transom, head - 0.029, front - 0.026)
    m.box(0, transom, front - 0.003, 2 * post, stock * 0.69, 0.064, frame, kind)
    for (let j = 1; j < lights; j++)
      m.box(
        post * ((2 * j) / lights - 1),
        (transom + head) / 2,
        front - 0.005,
        stock * 0.59,
        head - transom,
        0.052,
        frame,
        kind,
      )
  }
  if (split !== undefined) {
    const bar = split * w,
      top = transom || head
    m.box(bar, (base + top) / 2, front, stock * 0.72, top - base, 0.073, frame, kind)
    if (shop.glazed) pane(m, bar, post, base + 0.013, top - 0.013, front - 0.034)
  }
}

function doorway(m, entry, shop, frame) {
  const { x, left, right, head } = entry,
    z = -shop.recess,
    side = shop.sidelight || 0
  const h = head - 0.085,
    stock = 0.085,
    leafL = x - 0.43,
    leafR = x + 0.43
  const y0 = shop.ironwork ? 1.06 : 0.79,
    y1 = h - 0.15
  for (const xx of [left + 0.027, right - 0.027])
    m.box(xx, head / 2, z / 2 + 0.015, 0.055, head, -z + 0.08, rebate, 'wood')
  m.box((left + right) / 2, head - 0.032, z / 2, right - left, 0.064, -z + 0.11, frame, 'wood')
  m.box((left + right) / 2, 0.038, z / 2 + 0.05, right - left, 0.075, -z + 0.13, '#a89b82', 'stone')
  m.box(x, 0.036, 0.32, 1.13, 0.085, 0.45, '#b6aa90', 'stone')
  m.box(x, y0 / 2, z - 0.067, 0.88, y0, 0.054, rebate, 'wood')
  m.box(x, h - 0.065, z - 0.06, 0.86, 0.13, 0.12, frame, 'wood')
  for (const xx of [leafL + 0.024, leafR - 0.024])
    m.box(xx, (y0 + y1) / 2, z - 0.13, 0.048, y1 - y0, 0.36, rebate, 'wood')
  for (const xx of [leafL + stock / 2, leafR - stock / 2]) m.box(xx, h / 2, z, stock, h, 0.105, frame, 'wood')
  m.box(x, y0 * 0.48, z - 0.012, 0.71, y0 * 0.85, 0.065, tint(frame, 0.83), 'wood')
  for (const yy of [0.13, y0 - 0.053, h - 0.072]) m.box(x, yy, z + 0.009, 0.73, 0.13, 0.092, frame, 'wood')
  // The little panes look into a dark vestibule. The moulding stands proud of the glass.
  const paneL = leafL + stock,
    paneR = leafR - stock,
    glassZ = z - (shop.display === bindery ? 0.54 : 0.292)
  m.quad(
    [paneL, y0, glassZ],
    [paneR, y0, glassZ],
    [paneR, y1, glassZ],
    [paneL, y1, glassZ],
    '#858679',
    'inner',
    undefined,
    ['#635849', '#71634d', '#a39e85', '#8d9180'],
  )
  if (shop.display === bindery) {
    // A low opal sconce behind the door glass lights the reveals and the first step.
    const lx = x - 0.12,
      ly = 1.69,
      lz = z - 0.37
    m.box(lx, ly + 0.008, glassZ + 0.011, 0.11, 0.18, 0.022, iron, 'iron')
    m.rod([lx, ly - 0.025, glassZ + 0.02], [lx, ly - 0.025, lz], 0.014, brass, 'brass', 8)
    m.lathe(
      lx,
      ly - 0.064,
      lz,
      [
        [0, 0.047],
        [0.027, 0.057],
        [0.082, 0.05],
        [0.113, 0.022],
      ],
      '#e2d7be',
      'lamp',
      12,
    )
    m.lathe(
      lx,
      ly + 0.039,
      lz,
      [
        [0, 0.091],
        [0.018, 0.095],
        [0.054, 0.046],
        [0.061, 0.025],
      ],
      '#676351',
      'brass',
      12,
    )
    m.bulb(lx, ly, lz, 0.45, m.lightLevels.doorShift)
  }
  pane(m, paneL, paneR, y0, y1, z + 0.008)
  m.box(x, y1 - (y1 - y0) * 0.28, z + 0.021, 0.71, 0.031, 0.043, frame, 'wood')
  if (side || shop.ironwork) m.box(x, (y0 + y1) / 2, z + 0.02, 0.031, y1 - y0, 0.044, frame, 'wood')
  if (side) {
    const x0 = left + 0.047,
      x1 = leafL - 0.025,
      mid = (x0 + x1) / 2
    m.box(mid, h / 2, z - 0.048, x1 - x0, h, 0.059, '#66685c', 'wood')
    pane(m, x0, x1, 0.62, y1, z + 0.011)
    for (const yy of [0.61, 1.08, y1]) m.box(mid, yy, z + 0.025, x1 - x0, 0.038, 0.054, frame, 'wood')
  }
  if (shop.ironwork) {
    for (const yy of [0.27, 0.94]) {
      m.box(leafL + 0.118, yy, z + 0.051, 0.235, 0.044, 0.022, iron, 'iron')
      m.rod([leafL + 0.011, yy - 0.05, z + 0.056], [leafL + 0.011, yy + 0.05, z + 0.056], 0.016, iron, 'iron')
    }
  } else if (shop.display === bindery || shop.display === postOffice) {
    m.box(x, y0 - 0.075, z + 0.061, 0.225, 0.049, 0.016, brass, 'brass')
    m.box(x, y0 - 0.075, z + 0.072, 0.175, 0.014, 0.008, rebate, 'inner')
  }
  const latch = leafR - 0.059
  m.box(latch, 0.86, z + 0.06, 0.048, 0.156, 0.021, '#726344', 'brass')
  m.rod([latch, 0.89, z + 0.07], [latch, 0.89, z + 0.124], 0.019, brass, 'brass')
  m.rod([latch + 0.008, 0.89, z + 0.123], [latch - 0.085, 0.881, z + 0.123], 0.02, '#b19a68', 'brass')
}

function backPanel(m, x, y, w, h, color = '#918372') {
  m.box(x, y, back + 0.021, w + 0.06, h + 0.06, 0.044, walnut, 'wood')
  m.box(x, y, back + 0.048, w, h, 0.024, color, 'plaster')
}

function shelf(m, x, top, z, w, depth, color = oak) {
  m.box(x, top - 0.032, z, w, 0.064, depth, color, 'wood')
  for (const s of [-1, 1]) {
    const xx = x + s * w * 0.36
    m.beam(
      [xx, top - 0.23, z - depth * 0.43],
      [xx, top - 0.055, z + depth * 0.32],
      0.046,
      0.048,
      walnut,
      'wood',
    )
  }
}

function pendant(m, x, z, bottom, enamel, globe = false) {
  const head = m.ceiling
  m.bulb(x, bottom + (globe ? 0.078 : 0.002), z, globe ? 0.56 : 0.055)
  const r = globe ? 0.096 : 0.185,
    neck = bottom + (globe ? 0.24 : 0.2)
  m.disk(x, head - 0.063, z, 0.072, 0.022, brass, 'brass', 10)
  m.rod([x, neck, z], [x, head - 0.065, z], 0.014, '#635844', 'iron', 6)
  if (globe) {
    m.lathe(
      x,
      bottom,
      z,
      [
        [0, 0],
        [0.022, 0.07],
        [0.084, r],
        [0.15, r],
        [0.206, 0.064],
      ],
      '#f0dfb9',
      'lamp',
      12,
    )
    m.disk(x, bottom + 0.222, z, 0.071, 0.037, enamel, 'brass', 12)
  } else {
    m.lathe(
      x,
      bottom,
      z,
      [
        [0.038, r],
        [0.055, r],
        [0.122, 0.107],
        [0.17, 0.048],
        [0.2, 0.036],
      ],
      enamel,
      'paint',
      14,
    )
    m.lathe(
      x,
      bottom,
      z,
      [
        [-0.026, 0],
        [0.002, 0.102],
        [0.03, r * 0.92],
        [0.05, r * 0.94],
      ],
      '#f4d6a0',
      'lamp',
      14,
    )
  }
}

function pictureLight(m, x, y, z, w) {
  m.bulb(x, y - 0.055, z + 0.034, 0.075)
  for (const s of [-1, 1]) {
    const xx = x + s * w * 0.35
    m.rod([xx, y + 0.07, back], [xx, y + 0.13, z - 0.025], 0.019, brass, 'brass', 6)
    m.rod([xx, y + 0.13, z - 0.025], [xx, y + 0.04, z], 0.018, brass, 'brass', 6)
  }
  m.at(x, y, z, Math.PI / 2, (a) =>
    a.extrusion(
      [
        [-0.073, -0.04],
        [-0.059, 0.031],
        [-0.023, 0.062],
        [0.053, 0.046],
        [0.087, -0.014],
      ],
      -w / 2,
      w / 2,
      brass,
      'brass',
    ),
  )
  m.rod(
    [x - w / 2 + 0.039, y - 0.043, z + 0.016],
    [x + w / 2 - 0.039, y - 0.043, z + 0.016],
    0.021,
    '#ebcf9e',
    'lamp',
    10,
  )
  for (const side of [-1, 1])
    m.box(x + side * (w / 2 - 0.013), y - 0.003, z + 0.012, 0.027, 0.078, 0.117, brass, 'brass')
}

// Profiles are measured in fractions of the finished height and radius.
function turned(m, x, y, z, r, h, profile, color, material = 'inner', sides = 12) {
  m.lathe(
    x,
    y,
    z,
    profile.map(([v, u]) => [v * h, u * r]),
    color,
    material,
    sides,
  )
}

// Average neighbouring slopes along a wheel-thrown or blown curve. Sharp feet,
// rolled rims and soldered joints use separate profiles and keep their edges.
function curvedBody(m, x, y, z, r, h, profile, color, material, sides = 20) {
  const rings = profile.map(([v, u], i) => {
    const before = profile[Math.max(i - 1, 0)],
      after = profile[Math.min(i + 1, profile.length - 1)]
    const rise = h * (after[0] - before[0]),
      flare = r * (after[1] - before[1]),
      slope = Math.hypot(rise, flare)
    return { y: y + h * v, r: r * u, radial: rise / slope, vertical: -flare / slope }
  })
  const point = (p, a) => [x + p.r * Math.sin(a), p.y, z + p.r * Math.cos(a)]
  const normal = (p, a) => [p.radial * Math.sin(a), p.vertical, p.radial * Math.cos(a)]
  for (let i = 1; i < rings.length; i++) {
    const l = rings[i - 1],
      u = rings[i]
    for (let k = 0; k < sides; k++) {
      const a = (TAU * k) / sides,
        b = (TAU * (k + 1)) / sides
      m.quad(point(l, a), point(l, b), point(u, b), point(u, a), color, material, undefined, undefined, [
        normal(l, a),
        normal(l, b),
        normal(u, b),
        normal(u, a),
      ])
    }
  }
}

function laidBooks(m, x, y, z, count) {
  const covers = ['#504137', '#52574c', '#745341', '#4b4840']
  for (let i = 0; i < count; i++) {
    m.at(x, y + i * 0.067, z, i * 0.073 - 0.14, (a) => {
      a.box(0, 0.034, 0.004, 0.37, 0.043, 0.25, i % 2 ? '#b3a689' : '#c2b091', 'paper')
      for (const h of [0.008, 0.059]) a.box(0, h, 0, 0.395, 0.013, 0.274, covers[i % 4], 'inner')
      a.box(-0.19, 0.034, 0, 0.015, 0.052, 0.266, covers[i % 4], 'inner')
      if (i === 1) a.box(0.095, 0.029, 0.131, 0.092, 0.005, 0.015, '#8b634d', 'cloth')
    })
  }
}

function folio(m, x, z) {
  m.at(x, sill + 0.038, z, -0.13, (a) => {
    a.box(0, 0.012, -0.12, 0.69, 0.043, 0.36, walnut, 'wood')
    a.beam([0, 0.024, -0.28], [0, 0.36, -0.14], 0.07, 0.048, oak, 'wood')
    a.at(
      0,
      0.043,
      0.048,
      0,
      (stand) => {
        for (const side of [-1, 1])
          stand.at(0, 0, 0, -side * 0.16, (leaf) => {
            const x = side * 0.192
            leaf.box(x, 0.258, -0.023, 0.394, 0.54, 0.039, '#7b493d', 'inner')
            leaf.box(x, 0.26, 0.006, 0.375, 0.51, 0.033, side < 0 ? '#ddc599' : '#f2dfb6', 'paper')
            if (side < 0) {
              leaf.beam([x - 0.065, 0.1, 0.028], [x + 0.032, 0.39, 0.028], 0.01, 0.004, '#78816a', 'paper')
              for (let i = 0; i < 5; i++) {
                const xx = x - 0.045 + i * 0.015,
                  yy = 0.17 + i * 0.038,
                  s = i % 2 ? -1 : 1
                leaf.quad(
                  [xx, yy, 0.03],
                  [xx + s * 0.054, yy + 0.022, 0.03],
                  [xx + s * 0.087, yy + 0.07, 0.03],
                  [xx + s * 0.025, yy + 0.05, 0.03],
                  '#7d896c',
                  'paper',
                )
              }
            } else {
              leaf.box(x, 0.372, 0.025, 0.19, 0.024, 0.006, '#9b6951', 'paper')
              for (let i = 0; i < 5; i++)
                leaf.box(
                  x - (i === 4 ? 0.048 : 0),
                  0.3 - i * 0.037,
                  0.026,
                  i === 4 ? 0.12 : 0.216,
                  0.009,
                  0.005,
                  '#9b8d74',
                  'paper',
                )
            }
          })
        stand.box(0.021, 0.036, 0.032, 0.027, 0.15, 0.008, '#a45144', 'cloth')
      },
      -0.5,
    )
  })
}

function leatherBooks(m, x, y, z, length, seed, scale) {
  const rand = random(seed),
    leather = ['#493d35', '#49524b', '#61493c', '#575347', '#53473f']
  let used = 0
  for (let i = 0; used < length - 0.075; i++) {
    const width = (0.071 + 0.06 * rand()) * scale,
      h = (0.25 + 0.134 * rand()) * scale
    if (used + width > length) break
    const d = (0.19 + 0.055 * rand()) * scale,
      xx = x + used + width / 2
    const color = leather[Math.floor(rand() * leather.length)]
    m.box(xx, y + h / 2, z, width - 0.008, h - 0.012, d, '#a39474', 'paper')
    for (const side of [-1, 1])
      m.box(xx + side * (width / 2 - 0.004), y + h / 2, z, 0.009, h, d + 0.014, color, 'inner')
    const spine = (u, yy) => [xx + width * (u - 0.5), yy, z + d / 2 + 0.002 + 0.023 * Math.sin(Math.PI * u)]
    for (let k = 0; k < 3; k++) {
      const l = k / 3,
        r = (k + 1) / 3
      m.quad(spine(l, y), spine(r, y), spine(r, y + h), spine(l, y + h), color, 'inner')
    }
    if (i % 3 !== 1) {
      for (const yy of [0.2, 0.79])
        m.box(xx, y + yy * h, z + d / 2 + 0.024, width * 0.67, 0.009, 0.005, '#ac925e', 'inner')
    }
    used += width + 0.008
  }
}

function bindery(m, w) {
  const caseX = -0.19 * w,
    caseW = 0.55 * w
  backPanel(m, 0.265 * w, 0.985, 0.33 * w, 0.83, '#827b69')
  for (const y of [0.67, 1.18]) {
    shelf(m, caseX, y, -0.41, caseW, 0.43)
    leatherBooks(m, caseX - caseW * 0.46, y, -0.39, caseW * 0.69, y < 1 ? 31 : 156, 1.21)
    laidBooks(m, caseX + caseW * 0.34, y, -0.385, 2)
  }
  pictureLight(m, w * 0.21, 1.47, 0.265, w * 0.197)
  folio(m, w * 0.215, 0.18)
  shelf(m, -w * 0.23, 0.594, 0.268, w * 0.37, 0.39, walnut)
  m.at(-w * 0.3, 0.594, 0.29, 0.17, (a) => laidBooks(a, 0, 0, 0, 4))
  leatherBooks(m, -w * 0.2, 0.594, 0.28, w * 0.142, 85, 1.03)
}

function baguette(m, x, y, z, length, r, lean) {
  m.at(
    x,
    y,
    z,
    -0.08,
    (a) => {
      a.lathe(
        0,
        0,
        0,
        [
          [0, 0.014],
          [length * 0.1, r * 0.73],
          [length * 0.22, r],
          [length * 0.78, r],
          [length * 0.92, r * 0.72],
          [length, 0.009],
          [length, 0],
        ],
        '#b47d42',
        'inner',
        12,
      )
      for (let i = 0; i < 4; i++) {
        const h = length * (0.29 + i * 0.139)
        const left = [-r * 0.72, h - 0.045, r * 0.733],
          right = [r * 0.71, h + 0.049, r * 0.736]
        const bottom = [0, h - 0.02, r * 1.047],
          lip = [0, h + 0.025, r * 1.067]
        a.tri(left, bottom, lip, '#c99a65', 'inner')
        a.tri(bottom, right, lip, '#dcaf78', 'inner')
      }
    },
    -0.19,
    lean,
  )
}

function boule(m, x, y, z, r, angle) {
  m.at(x, y, z, angle, (a) => {
    const sides = 20,
      rows = 8,
      foot = 1.91
    function point(t, az) {
      const radial = Math.sin(t) * (1 + 0.021 * Math.sin(3 * az + angle) + 0.014 * Math.cos(5 * az))
      return [
        r * radial * 1.08 * Math.sin(az),
        r * (0.25 + 0.71 * Math.cos(t)),
        r * radial * 0.88 * Math.cos(az),
      ]
    }
    function normal(t, az) {
      const x = (Math.sin(t) * Math.sin(az)) / 1.08,
        y = Math.cos(t) / 0.71,
        z = (Math.sin(t) * Math.cos(az)) / 0.88
      const l = Math.hypot(x, y, z)
      return [x / l, y / l, z / l]
    }
    function crust(t, az) {
      const grain = 0.045 * Math.sin(az * 3.0 + t * 5.0 + angle)
      return blend('#965e34', '#c39764', Math.min(1, Math.max(0, 1.11 - t * 0.5 + grain)))
    }
    for (let row = 0; row < rows; row++) {
      const t = foot * (1 - row / rows),
        u = foot * (1 - (row + 1) / rows)
      for (let k = 0; k < sides; k++) {
        const az = (TAU * k) / sides,
          bz = (TAU * (k + 1)) / sides
        a.quad(
          point(t, az),
          point(t, bz),
          point(u, bz),
          point(u, az),
          '#bc8e57',
          'inner',
          undefined,
          [crust(t, az), crust(t, bz), crust(u, bz), crust(u, az)],
          [normal(t, az), normal(t, bz), normal(u, bz), normal(u, az)],
        )
      }
    }
    for (const band of [-0.31, 0.29]) {
      function score(t, side) {
        const width = Math.sin(Math.PI * t)
        const xx = band + (t - 0.5) * 0.46 + side * 0.118 * width,
          zz = 0.62 - t * 1.24
        const p = point(Math.asin(Math.hypot(xx, zz)), Math.atan2(xx, zz))
        p[1] += (0.01 + (side === 0.38 ? 0.017 * width : 0)) * r
        return p
      }
      for (const [l, h, color] of [
        [-1, 0.38, '#dead73'],
        [0.38, 1, '#94603a'],
      ]) {
        a.tri(score(0, 0), score(0.25, h), score(0.25, l), color, 'inner')
        for (const t of [0.25, 0.5])
          a.quad(score(t, l), score(t, h), score(t + 0.25, h), score(t + 0.25, l), color, 'inner')
        a.tri(score(0.75, l), score(0.75, h), score(1, 0), color, 'inner')
      }
    }
  })
}

function breadBasket(m, x, y, z) {
  const weave = '#967947'
  turned(
    m,
    x,
    y,
    z,
    0.29,
    0.38,
    [
      [0, 0.64],
      [0.91, 1],
      [1, 1.02],
      [1, 0.91],
      [0.77, 0.84],
    ],
    weave,
    'wood',
  )
  for (let j = 0; j < 4; j++) {
    const h = j * 0.074 + 0.09,
      r = 0.29 * (0.64 + (0.36 * h) / 0.35)
    m.lathe(
      x,
      y + h,
      z,
      [
        [0, r + 0.004],
        [0.018, r + 0.006],
      ],
      '#b89a6b',
      'inner',
      12,
    )
  }
  for (let k = 0; k < 12; k++) {
    const a = (TAU * k) / 12,
      dx = Math.sin(a),
      dz = Math.cos(a)
    m.beam(
      [x + dx * 0.194, y + 0.025, z + dz * 0.194],
      [x + dx * 0.293, y + 0.355, z + dz * 0.293],
      0.018,
      0.017,
      '#987240',
      'wood',
    )
  }
  for (let i = 0; i < 5; i++) {
    const s = i - 2
    baguette(
      m,
      x + s * 0.067,
      y + 0.19,
      z + (i % 2 ? 0.063 : -0.055),
      0.65 + (i % 3) * 0.095,
      0.068,
      -s * 0.14,
    )
  }
}

function bakery(m, w) {
  backPanel(m, w * 0.19, 1.08, w * 0.49, 0.93)
  for (const h of [0.74, 1.14]) {
    shelf(m, w * 0.16, h, -0.4, w * 0.55, 0.41, '#75614b')
    for (let i = 0; i < 3; i++) boule(m, w * (0.005 + i * 0.15), h, -0.39, 0.17 + 0.021 * (i % 2), i * 0.6)
  }
  pendant(m, -w * 0.18, 0.105, 1.4, '#625c4e')
  breadBasket(m, -w * 0.32, sill, 0.137)
  const x = w * 0.2
  shelf(m, x, 0.58, 0.34, w * 0.42, 0.55)
  m.box(x, 0.59, 0.36, w * 0.36, 0.018, 0.47, '#c0ad88', 'cloth')
  m.box(x, 0.55, 0.595, w * 0.36, 0.085, 0.018, '#b5a383', 'cloth')
  for (const s of [-1, 1]) m.box(x + s * w * 0.144, 0.55, 0.606, 0.024, 0.085, 0.006, '#8b5945', 'cloth')
  boule(m, x - 0.24, 0.6, 0.36, 0.224, 0.46)
  boule(m, x + 0.22, 0.6, 0.33, 0.2, -0.41)
}

function cutFlowers(m, x, y, z, size, bloom, seed) {
  const pail = [
    [0, 0.65],
    [0.1, 0.71],
    [0.89, 0.97],
    [0.93, 1.04],
    [1, 1.04],
    [1, 0.91],
    [0.76, 0.84],
  ]
  const r = 0.18 * size,
    h = 0.37 * size
  turned(m, x, y, z, r, h, pail, '#7c8072', 'iron')
  m.ring(x, y + h * 0.82, z, r * 0.98, r * 0.9, 0.018, '#65756b', 'iron', 14)
  m.disk(x, y + h * 0.81, z, r * 0.85, 0.012, '#526b62', 'inner', 10)
  for (let i = 0; i < 8; i++) {
    const a = i * 2.39996 + seed,
      dx = Math.cos(a),
      dz = Math.sin(a)
    const spread = size * (i === 0 ? 0.02 : 0.19 + 0.058 * (i % 3))
    const xx = x + dx * spread,
      zz = z + dz * spread,
      yy = y + size * (0.82 + 0.082 * (i % 3))
    m.rod(
      [x + dx * r * 0.26, y + h * 0.76, z + dz * r * 0.26],
      [xx, yy, zz],
      0.011 * size,
      '#586345',
      'inner',
      5,
    )
    m.at((x + xx) / 2, (y + h + yy) / 2, (z + zz) / 2, Math.PI / 2 - a, (b) => {
      const l = size * 0.24,
        v = size * 0.048
      b.quad(
        [0, 0, 0],
        [-v, l * 0.49, l * 0.34],
        [0, l, l * 0.55],
        [v, l * 0.46, l * 0.4],
        '#667650',
        'cloth',
      )
    })
    m.at(
      xx,
      yy,
      zz,
      a,
      (flower) => {
        const petal = 0.116 * size
        for (let j = 0; j < 6; j++) {
          const q = (j * TAU) / 6,
            tip = (t, v, hh) => [Math.cos(t) * v * petal, hh * petal, Math.sin(t) * v * petal]
          flower.quad(
            tip(q, 0.12, 0),
            tip(q - 0.53, 0.68, 0.27),
            tip(q - 0.15, 1.04, 0.41),
            tip(q + 0.43, 0.84, 0.48),
            bloom,
            'cloth',
          )
        }
        flower.disk(0, petal * 0.14, 0, petal * 0.3, petal * 0.2, '#b59450', 'inner', 7)
      },
      0.44,
    )
  }
}

function wateringCan(m, x, y, z) {
  const metal = '#67766b'
  turned(
    m,
    x,
    y,
    z,
    0.194,
    0.34,
    [
      [0, 0.88],
      [0.08, 1],
      [0.85, 0.89],
      [1, 0.73],
      [1, 0.41],
      [0.88, 0.38],
    ],
    metal,
    'iron',
  )
  m.ring(x + 0.151, y + 0.235, z, 0.142, 0.119, 0.042, metal, 'iron', 14)
  m.rod([x - 0.13, y + 0.1, z], [x - 0.43, y + 0.39, z + 0.035], 0.058, metal, 'iron', 8, 0.026)
  m.rod([x - 0.426, y + 0.39, z + 0.035], [x - 0.47, y + 0.43, z + 0.043], 0.025, brass, 'brass', 8, 0.081)
}

function willow(m, x, y, z) {
  const h = 0.28
  turned(
    m,
    x,
    y,
    z,
    0.116,
    h,
    [
      [0, 0.7],
      [0.15, 0.78],
      [0.91, 1],
      [0.94, 1.08],
      [1, 1.04],
      [1, 0.89],
      [0.8, 0.87],
    ],
    '#706e5d',
    'iron',
  )
  for (let i = 0; i < 7; i++) {
    const a = i * 2.4,
      dx = Math.cos(a),
      dz = Math.sin(a),
      height = 0.48 + (i % 3) * 0.085
    const stem = (t) => [x + dx * (0.026 + t * t * 0.17), y + h * 0.68 + t * height, z + dz * t * 0.13]
    m.rod(stem(0), stem(0.58), 0.009, '#5b5740', 'inner', 5, 0.007)
    m.rod(stem(0.58), stem(1), 0.007, '#655c43', 'inner', 5, 0.003)
    for (const t of [0.5, 0.71, 0.9]) {
      const [xx, yy, zz] = stem(t)
      turned(
        m,
        xx + dx * 0.009,
        yy,
        zz,
        0.024,
        0.073,
        [
          [0, 0.36],
          [0.3, 0.94],
          [0.61, 1],
          [0.92, 0.49],
          [1, 0],
        ],
        '#b9ad8c',
        'inner',
        7,
      )
    }
  }
}

function florist(m, w) {
  backPanel(m, -0.24 * w, 1.09, w * 0.36, 0.97, '#827b69')
  shelf(m, -0.19 * w, 0.68, -0.24, w * 0.51, 0.42, '#737462')
  cutFlowers(m, -w * 0.32, 0.68, -0.22, 0.77, '#925454', 2)
  willow(m, -w * 0.08, 0.68, -0.26)
  pendant(m, w * 0.32, 0.083, 1.37, '#776b50', true)
  cutFlowers(m, w * 0.19, sill, 0.11, 0.8, '#cfbd92', 5)
  wateringCan(m, -w * 0.24, sill, 0.17)
}

function streetBouquets(m) {
  const green = '#5f6756'
  for (const s of [-1, 1]) {
    m.beam([s * 0.48, 0.01, -0.22], [s * 0.48, 0.6, 0.21], 0.054, 0.057, green, 'wood')
    m.beam([s * 0.48, 0.01, 0.22], [s * 0.48, 0.6, -0.21], 0.054, 0.057, green, 'wood')
  }
  m.box(0, 0.306, 0.075, 1.12, 0.069, 0.42, '#82775d', 'wood')
  m.box(0, 0.569, -0.18, 1.12, 0.06, 0.25, green, 'wood')
  cutFlowers(m, -0.3, 0.6, -0.16, 0.75, '#944d51', 3)
  cutFlowers(m, 0.22, 0.341, 0.1, 0.83, '#bd8652', 1)
}

function showGlobe(m, x, y, z, r, color) {
  turned(
    m,
    x,
    y,
    z,
    r,
    r,
    [
      [0, 0.55],
      [0.12, 0.65],
      [0.24, 0.42],
      [0.42, 0.38],
    ],
    brass,
    'brass',
  )
  const body = y + r * 0.38
  curvedBody(
    m,
    x,
    body,
    z,
    r,
    r,
    [
      [0, 0.4],
      [0.26, 0.77],
      [0.66, 1],
      [0.98, 1.01],
      [1.19, 0.92],
    ],
    color,
    'bottle',
    16,
  )
  curvedBody(
    m,
    x,
    body,
    z,
    r,
    r,
    [
      [1.19, 0.92],
      [1.44, 0.72],
      [1.65, 0.42],
      [1.78, 0.3],
      [2.13, 0.29],
      [2.2, 0.4],
      [2.26, 0.4],
    ],
    '#a2ac91',
    'greenGlass',
    20,
  )
  m.disk(x, body + r * 1.187, z, r * 0.917, r * 0.014, color, 'bottle', 16)
  m.disk(x, body + r * 2.2, z, r * 0.412, r * 0.13, brass, 'brass', 16)
  turned(
    m,
    x,
    body + r * 2.25,
    z,
    r,
    r,
    [
      [0, 0.26],
      [0.12, 0.27],
      [0.32, 0.38],
      [0.46, 0.27],
      [0.53, 0],
    ],
    '#9b9c85',
    'bottle',
    8,
  )
  m.lathe(
    x,
    body + r * 1.15,
    z,
    [
      [0, r * 0.929],
      [r * 0.05, r * 0.92],
    ],
    tint(color, 0.67),
    'bottle',
    16,
  )
}

function pharmacy(m, w) {
  const x = -w * 0.22,
    cw = w * 0.48
  m.box(x, 0.97, -0.44, cw, 0.97, 0.29, '#65503e', 'wood')
  for (let i = 0; i < 3; i++)
    for (let j = 0; j < 3; j++) {
      const xx = x + ((i - 1) * cw) / 3,
        yy = 0.67 + j * 0.278
      m.box(xx, yy, -0.278, cw / 3 - 0.025, 0.25, 0.044, j % 2 ? '#80684d' : '#746147', 'wood')
      m.box(xx, yy + 0.035, -0.248, 0.134, 0.06, 0.018, brass, 'brass')
      m.box(xx, yy + 0.037, -0.236, 0.106, 0.034, 0.007, ivory, 'paper')
      m.disk(xx, yy - 0.039, -0.232, 0.029, 0.028, brass, 'brass', 8)
    }
  m.box(x, 1.45, -0.42, cw + 0.065, 0.071, 0.39, oak, 'wood')
  backPanel(m, w * 0.25, 0.94, w * 0.37, 0.82, '#8b8069')
  pictureLight(m, w * 0.2, 1.48, 0.244, w * 0.29)
  m.box(w * 0.22, sill + 0.043, 0.005, w * 0.42, 0.086, 0.55, '#85765e', 'wood')
  showGlobe(m, w * 0.32, sill + 0.086, -0.025, 0.245, '#496b52')
  showGlobe(m, w * 0.095, sill + 0.086, 0.07, 0.17, '#815132')
  const mx = -w * 0.32,
    mz = 0.164
  turned(
    m,
    mx,
    sill,
    mz,
    0.231,
    0.265,
    [
      [0, 0.58],
      [0.14, 0.68],
      [0.27, 0.5],
      [0.75, 0.98],
      [0.9, 1.03],
      [1, 0.99],
      [1, 0.79],
      [0.38, 0.41],
      [0.33, 0],
    ],
    '#b9b198',
  )
  m.rod(
    [mx - 0.045, sill + 0.15, mz],
    [mx + 0.2, sill + 0.57, mz - 0.025],
    0.044,
    '#988b6c',
    'inner',
    9,
    0.032,
  )
}

function pitcher(m, x, y, z, r, h, glaze) {
  turned(
    m,
    x,
    y,
    z,
    r,
    h,
    [
      [0, 0.55],
      [0.08, 0.63],
      [0.15, 0.72],
    ],
    '#987855',
    'inner',
    18,
  )
  curvedBody(
    m,
    x,
    y,
    z,
    r,
    h,
    [
      [0.15, 0.72],
      [0.3, 0.93],
      [0.4, 1],
      [0.55, 0.99],
      [0.77, 0.62],
      [0.94, 0.57],
      [0.985, 0.65],
    ],
    glaze,
    'ceramic',
    20,
  )
  turned(
    m,
    x,
    y,
    z,
    r,
    h,
    [
      [0.985, 0.65],
      [1, 0.67],
      [1, 0.5],
      [0.81, 0.45],
      [0.79, 0],
    ],
    glaze,
    'ceramic',
    20,
  )
  m.ring(x + r * 0.83, y + h * 0.6, z, r * 0.69, r * 0.48, r * 0.29, glaze, 'ceramic', 18)
  m.quad(
    [x - r * 0.25, y + h, z - r * 0.49],
    [x - r * 0.8, y + h * 1.06, z - r * 0.19],
    [x - r * 0.8, y + h * 1.06, z + r * 0.19],
    [x - r * 0.25, y + h, z + r * 0.49],
    glaze,
    'cloth',
  )
  m.lathe(
    x,
    y + h * 0.5,
    z,
    [
      [0, r * 1.01],
      [h * 0.044, r],
    ],
    tint(glaze, 0.75),
    'ceramic',
    18,
  )
}

function plate(m, x, y, z, r, glaze, band, painted = false) {
  turned(
    m,
    x,
    y,
    z,
    r,
    r,
    [
      [0, 0.46],
      [0.055, 0.53],
      [0.18, 0.98],
      [0.23, 1],
      [0.25, 0.94],
      [0.14, 0.7],
      [0.1, 0],
    ],
    glaze,
    'ceramic',
    18,
  )
  m.lathe(
    x,
    y,
    z,
    [
      [r * 0.245, r * 0.905],
      [r * 0.218, r * 0.847],
    ],
    band,
    'ceramic',
    18,
  )
  if (painted) {
    for (let i = 0; i < 7; i++) {
      const angle = (i * TAU) / 7
      const p = (v, a) => [x + Math.sin(a) * v * r, y + r * (0.11 + 0.059 * v), z + Math.cos(a) * v * r]
      m.quad(
        p(0.16, angle),
        p(0.38, angle - 0.19),
        p(0.54, angle + 0.06),
        p(0.33, angle + 0.22),
        band,
        'paper',
      )
    }
  }
}

function pottery(m, w) {
  const sx = -w * 0.2
  backPanel(m, sx, 1.14, w * 0.49, 0.85, '#827b69')
  shelf(m, sx, 0.735, -0.385, w * 0.56, 0.44)
  for (let i = 0; i < 3; i++) {
    const r = [0.235, 0.32, 0.245][i],
      xx = sx + (i - 1) * w * 0.148
    m.at(
      xx,
      0.735 + r * 0.93,
      -0.361,
      0.08 * (i - 1),
      (a) => plate(a, 0, 0, 0, r, [ivory, '#617b71', '#a4835a'][i], i === 1 ? '#cbbf9d' : '#537c7a', i === 1),
      1.17,
    )
  }
  pictureLight(m, sx, 1.44, 0.135, w * 0.24)
  m.disk(w * 0.228, sill + 0.044, -0.14, 0.36, 0.088, '#a27b56', 'wood', 16)
  pitcher(m, w * 0.206, sill + 0.088, -0.115, 0.239, 0.62, '#546f71')
  pitcher(m, w * 0.037, sill, 0.145, 0.14, 0.34, '#946c51')
  for (let j = 0; j < 4; j++)
    plate(m, -w * 0.25, sill + j * 0.045, 0.15, 0.275 - j * 0.012, ivory, '#547d7a', j === 3)
}

function streetPottery(m) {
  for (const x of [-0.5, 0.5]) {
    m.box(x, 0.23, 0, 0.094, 0.46, 0.43, '#927359', 'wood')
    m.box(x, 0.052, 0, 0.17, 0.07, 0.49, oak, 'wood')
  }
  m.box(0, 0.225, 0, 1.03, 0.075, 0.056, '#9c805e', 'wood')
  m.box(0, 0.48, 0, 1.29, 0.095, 0.54, oak, 'outsidewood')
  pitcher(m, -0.33, 0.528, -0.016, 0.19, 0.41, '#717f68')
  for (const [x, r] of [
    [0.09, 0.16],
    [0.39, 0.13],
  ])
    turned(
      m,
      x,
      0.528,
      0.037,
      r,
      r,
      [
        [0, 0.44],
        [0.12, 0.54],
        [0.76, 1],
        [0.86, 0.98],
        [0.86, 0.86],
        [0.29, 0.46],
        [0.23, 0],
      ],
      '#9b7050',
    )
}

function ironScale(m, x, y, z) {
  const iron = '#405b59'
  m.box(x, y + 0.039, z, 0.43, 0.078, 0.29, iron, 'iron')
  turned(
    m,
    x,
    y + 0.078,
    z,
    0.14,
    0.23,
    [
      [0, 1],
      [0.22, 0.92],
      [0.46, 0.62],
      [0.88, 0.59],
      [1, 0.82],
    ],
    iron,
    'iron',
  )
  m.ring(x, y + 0.21, z + 0.103, 0.106, 0.088, 0.033, brass, 'brass', 12)
  m.at(x, y + 0.21, z + 0.113, 0, (a) => a.disk(0, 0, 0, 0.088, 0.017, ivory, 'inner', 12), Math.PI / 2)
  m.beam([x, y + 0.21, z + 0.125], [x - 0.046, y + 0.257, z + 0.125], 0.011, 0.009, '#4e524a', 'iron')
  turned(
    m,
    x,
    y + 0.31,
    z,
    0.224,
    0.1,
    [
      [0, 0.32],
      [0.12, 0.54],
      [0.9, 1],
      [1, 0.93],
      [0.25, 0.46],
      [0.2, 0],
    ],
    '#bba174',
    'brass',
  )
}

function fruitBin(m, x, y, z, w, fruit, tall) {
  m.at(
    x,
    y,
    z,
    0,
    (a) => {
      a.box(0, 0, 0, w, 0.046, 0.48, walnut, 'wood')
      for (const s of [-1, 1]) {
        a.box(s * (w / 2 - 0.018), 0.072, 0, 0.035, 0.18, 0.5, oak, 'wood')
        a.box(0, 0.07, s * 0.23, w, 0.088, 0.035, '#8c7758', 'wood')
      }
      const r = Math.min(0.106, w * 0.15)
      const profile = tall
        ? [
            [0, 0.44],
            [0.2, 0.92],
            [0.48, 1],
            [0.75, 0.57],
            [1, 0.33],
            [1.02, 0],
          ]
        : [
            [0, 0.51],
            [0.28, 0.94],
            [0.63, 1],
            [0.95, 0.64],
            [0.9, 0],
          ]
      for (let i = 0; i < 3; i++)
        for (let j = 0; j < 2; j++) {
          const xx = (i - 1) * w * 0.267 + j * 0.018,
            zz = (j - 0.5) * 0.182,
            h = r * (tall ? 2.15 : 1.62)
          curvedBody(
            a,
            xx + 0.014 * Math.sin(i + 3 * j),
            0.033,
            zz,
            r * (0.91 + 0.055 * ((i + j) % 3)),
            h,
            profile,
            fruit[(i + j) % 2],
            'inner',
            12,
          )
          a.beam([xx, 0.03 + h * 0.9, zz], [xx + 0.012, 0.06 + h, zz], 0.015, 0.017, walnut, 'wood')
        }
    },
    0.22,
  )
}

function tin(m, x, y, z, r, h, enamel) {
  m.lathe(
    x,
    y,
    z,
    [
      [0, r * 0.88],
      [0.025, r],
      [h - 0.05, r],
      [h - 0.04, r * 0.88],
    ],
    enamel,
    'paint',
    10,
  )
  m.disk(x, y + h - 0.029, z, r * 1.035, 0.043, '#b59b70', 'brass', 10)
  m.box(x, y + 0.51 * h, z + r * 0.98, r * 0.88, h * 0.27, 0.015, ivory, 'paper')
}

function grocer(m, w) {
  backPanel(m, w * 0.2, 1.04, w * 0.43, 0.89)
  shelf(m, -w * 0.19, 0.9, -0.38, w * 0.52, 0.44)
  for (let i = 0; i < 4; i++)
    tin(m, w * (-0.38 + i * 0.119), 0.9, -0.38, 0.117, 0.28 + 0.089 * (i % 2), i % 2 ? '#66705c' : '#8d674a')
  pendant(m, w * 0.28, 0.115, 1.28, '#738174')
  ironScale(m, w * 0.26, sill, -0.04)
  shelf(m, -w * 0.12, 0.58, 0.24, w * 0.68, 0.56)
  fruitBin(m, -w * 0.295, 0.64, 0.27, w * 0.292, ['#954b3d', '#a87246'], false)
  fruitBin(m, w * 0.037, 0.64, 0.27, w * 0.3, ['#828348', '#ab9458'], true)
}

function sack(m, x, y, z, size, tied) {
  const profile = tied
    ? [
        [0, 0.66],
        [0.1, 0.96],
        [0.4, 1],
        [0.72, 0.83],
        [0.89, 0.34],
        [0.96, 0.45],
        [1, 0.47],
        [0.97, 0],
      ]
    : [
        [0, 0.62],
        [0.13, 0.94],
        [0.53, 1],
        [0.88, 0.84],
        [0.92, 0.95],
        [1, 0.95],
        [1, 0.81],
        [0.83, 0.74],
      ]
  const h = size * 0.58,
    r = size * 0.25
  turned(m, x, y, z, r, h, profile, tied ? '#b69a73' : '#c4ae82', 'cloth', 10)
  if (tied) m.disk(x, y + h * 0.892, z, r * 0.37, 0.026, walnut, 'wood', 10)
  else
    turned(
      m,
      x,
      y + h * 0.92,
      z,
      r * 0.82,
      size * 0.075,
      [
        [0, 1],
        [0.55, 0.65],
        [1, 0],
      ],
      '#dfc590',
      'inner',
      10,
    )
}

function mill(m, w) {
  backPanel(m, -w * 0.23, 1.12, w * 0.37, 0.9, '#827b69')
  shelf(m, w * 0.23, 0.87, -0.39, w * 0.41, 0.42)
  for (let i = 0; i < 3; i++) sack(m, w * (0.073 + 0.145 * i), 0.87, -0.395, 0.69 + (i % 2) * 0.12, true)
  sack(m, -w * 0.32, sill, 0.025, 1.16, true)
  sack(m, -w * 0.13, sill, 0.102, 0.91, false)
  ironScale(m, w * 0.23, sill, 0.11)
  pendant(m, -w * 0.17, -0.12, 1.43, '#807966')
}

function teapot(m, x, y, z, r) {
  const glaze = '#758477'
  turned(
    m,
    x,
    y,
    z,
    r,
    r,
    [
      [0, 0.61],
      [0.17, 0.83],
      [0.55, 1],
      [0.9, 0.87],
      [1.12, 0.57],
      [1.17, 0.61],
      [1.27, 0.3],
      [1.29, 0],
    ],
    glaze,
  )
  m.disk(x, y + r * 1.34, z, r * 0.14, r * 0.16, brass, 'brass', 8)
  m.ring(x + r * 0.91, y + r * 0.68, z, r * 0.52, r * 0.36, r * 0.2, glaze, 'inner', 12)
  const bend = [x - r * 1.1, y + r * 0.63, z]
  m.rod([x - r * 0.69, y + r * 0.3, z], bend, r * 0.28, glaze, 'inner', 9, r * 0.18)
  m.rod(bend, [x - r * 1.45, y + r * 1.18, z], r * 0.18, glaze, 'inner', 9, r * 0.135)
}

function teaRoom(m, w) {
  const x = -w * 0.22
  backPanel(m, w * 0.22, 0.98, w * 0.37, 0.86)
  shelf(m, x, 0.82, -0.39, w * 0.48, 0.42)
  for (let i = 0; i < 3; i++)
    tin(
      m,
      x + (i - 1) * w * 0.124,
      0.82,
      -0.375,
      0.153,
      0.4 + (i % 2) * 0.11,
      ['#696d77', '#a46c5d', '#6b857a'][i],
    )
  pendant(m, w * 0.28, 0.11, 1.24, '#94745a', true)
  m.disk(w * 0.16, 0.501, 0.043, 0.4, 0.075, walnut, 'wood', 16)
  teapot(m, w * 0.14, 0.539, 0.04, 0.255)
  cup(m, -w * 0.21, sill, 0.18, 1.34)
  cup(m, -w * 0.33, sill, 0.053, 1.13)
}

function coffeeHouse(m, w) {
  backPanel(m, w * 0.17, 0.97, w * 0.49, 0.83, '#827b69')
  shelf(m, -w * 0.26, 0.97, -0.39, w * 0.39, 0.43)
  for (let i = 0; i < 3; i++) cup(m, w * (-0.39 + i * 0.13), 0.97, -0.36, 1.16)
  const x = -w * 0.26
  turned(
    m,
    x,
    sill,
    0.02,
    0.207,
    0.63,
    [
      [0, 0.72],
      [0.11, 0.91],
      [0.21, 0.65],
      [0.32, 0.71],
      [0.38, 0.98],
      [0.82, 1],
      [0.92, 0.77],
      [0.98, 0.33],
      [1, 0.15],
    ],
    '#ae8266',
    'brass',
  )
  m.rod([x, 0.72, 0.17], [x, 0.72, 0.32], 0.027, brass, 'brass', 7)
  m.rod([x, 0.72, 0.32], [x, 0.666, 0.32], 0.025, brass, 'brass', 7)
  cup(m, x, sill, 0.28, 1.18)
  pendant(m, w * 0.26, -0.12, 1.37, '#8b7559', true)
  teapot(m, w * 0.21, sill, 0.03, 0.19)
}

function parcel(m, x, y, z, w, h, d, kraft) {
  m.box(x, y + h / 2, z, w, h, d, kraft, 'paper')
  m.box(x - w * 0.13, y + h / 2, z, 0.025, h + 0.007, d + 0.008, '#cdb994', 'cloth')
  m.box(x, y + h + 0.005, z + d * 0.1, w + 0.005, 0.008, 0.023, '#cdb994', 'cloth')
  m.box(x + w * 0.21, y + h + 0.006, z - d * 0.15, w * 0.23, 0.006, d * 0.25, ivory, 'paper')
}

function postOffice(m, w) {
  const x = -w * 0.19,
    cw = w * 0.54
  m.box(x, 1.09, -0.51, cw, 0.92, 0.16, '#665647', 'wood')
  for (let i = 0; i <= 4; i++) m.box(x + (i / 4 - 0.5) * cw, 1.09, -0.38, 0.045, 0.94, 0.23, oak, 'wood')
  for (let j = 0; j <= 3; j++) {
    const y = 0.62 + 0.305 * j
    m.box(x, y, -0.38, cw, 0.044, 0.25, oak, 'wood')
    if (j < 3)
      for (let i = 0; i < 4; i++) {
        if ((i + 2 * j) % 3 === 0) continue
        m.at(
          x + ((i - 1.5) * cw) / 4,
          y + 0.119,
          -0.38,
          0.08,
          (a) => a.box(0, 0, 0, cw * 0.188, 0.198, 0.021, ivory, 'paper'),
          -0.25,
          0.085 * (j - 1),
        )
      }
  }
  backPanel(m, w * 0.27, 0.99, w * 0.32, 0.85)
  pictureLight(m, x, 1.57, -0.2, cw * 0.72)
  parcel(m, -0.22 * w, sill, 0.08, 0.7, 0.223, 0.41, '#b78c65')
  parcel(m, -0.218 * w, sill + 0.223, 0.058, 0.52, 0.154, 0.35, '#bd9d73')
  ironScale(m, w * 0.24, sill, 0.1)
}

function dyer(m, w) {
  const colors = ['#505f69', '#8b5d4e', '#9b855b']
  backPanel(m, 0, 1.01, w * 0.79, 0.91, '#827b69')
  const rail = 1.43
  m.rod([-w * 0.425, rail, -0.23], [w * 0.425, rail, -0.23], 0.033, brass, 'brass', 8)
  for (const s of [-1, 1])
    m.rod([s * w * 0.415, rail, back], [s * w * 0.415, rail, -0.21], 0.03, brass, 'brass', 7)
  for (let i = 0; i < 3; i++) {
    const x = (i - 1) * w * 0.247,
      width = w * 0.185,
      hem = 0.71 + [0, 0.11, 0.052][i]
    for (let j = 0; j < 5; j++) {
      const corner = (u, top) => [
        x + width * (u / 5 - 0.5),
        top ? rail + 0.032 : hem + 0.026 * (u % 2),
        top ? -0.235 : -0.08 + (u % 2) * 0.064,
      ]
      m.quad(corner(j, false), corner(j + 1, false), corner(j + 1, true), corner(j, true), colors[i], 'cloth')
    }
  }
  shelf(m, -w * 0.2, 0.585, 0.24, w * 0.48, 0.46)
  for (let i = 0; i < 4; i++)
    m.at(-w * 0.2 + (i % 2) * 0.035, 0.625 + i * 0.077, 0.24, (i - 1) * 0.052, (a) => {
      a.box(0, 0, 0, 0.81 - i * 0.07, 0.073, 0.3, colors[(i + 1) % 3], 'cloth')
      a.box(0.217 - i * 0.028, 0.038, 0, 0.039, 0.007, 0.302, ivory, 'cloth')
    })
  pendant(m, w * 0.3, 0.008, 1.51, '#736b57')
}

function copperKettle(m, x, y, z) {
  const r = 0.231,
    h = 0.37,
    metal = '#9d6747'
  curvedBody(
    m,
    x,
    y,
    z,
    r,
    h,
    [
      [0, 0.69],
      [0.1, 0.79],
      [0.24, 0.93],
      [0.43, 1],
      [0.61, 0.99],
      [0.8, 0.87],
      [1, 0.55],
    ],
    metal,
    'brass',
    22,
  )
  turned(
    m,
    x,
    y,
    z,
    r,
    h,
    [
      [1, 0.58],
      [1.04, 0.61],
      [1.11, 0.46],
      [1.14, 0.16],
      [1.14, 0],
    ],
    '#79684a',
    'brass',
    18,
  )
  m.disk(x, y + h * 1.18, z, 0.033, 0.03, walnut, 'wood', 10)
  const bend = [x - r * 1.13, y + h * 0.54, z + 0.015]
  m.rod([x - r * 0.78, y + h * 0.29, z], bend, 0.068, metal, 'brass', 10, 0.047)
  m.rod(bend, [x - r * 1.43, y + h * 0.96, z + 0.026], 0.047, '#ac7d53', 'brass', 10, 0.033)
  const bail = (t) => [x + r * 0.89 * Math.cos(t), y + h * 0.71 + r * 1.46 * Math.sin(t), z - 0.016]
  for (let i = 0; i < 8; i++)
    m.rod(
      bail((i * Math.PI) / 8),
      bail(((i + 1) * Math.PI) / 8),
      i === 3 || i === 4 ? 0.027 : 0.015,
      iron,
      'iron',
      7,
    )
  for (const s of [-1, 1]) m.disk(x + s * r * 0.83, y + h * 0.77, z, 0.034, 0.015, '#a48254', 'brass', 8)
}

function coppersmith(m, w) {
  const copper = '#996849'
  backPanel(m, -w * 0.19, 1.04, w * 0.51, 0.87)
  m.rod([-w * 0.43, 1.48, -0.38], [w * 0.072, 1.48, -0.38], 0.026, brass, 'brass', 7)
  for (let j = 0; j < 3; j++) {
    const x = w * (-0.36 + 0.159 * j),
      r = j === 1 ? 0.221 : 0.164
    m.beam([x, 1.49, -0.39], [x + 0.022, 1.14, -0.34], 0.039, 0.03, walnut, 'wood')
    m.at(
      x + 0.023,
      1.135 - r,
      -0.341,
      0.17,
      (a) =>
        turned(
          a,
          0,
          0,
          0,
          r,
          r,
          [
            [0, 0.76],
            [0.2, 0.95],
            [0.48, 1],
            [0.49, 0.89],
            [0.13, 0.75],
            [0.1, 0],
          ],
          copper,
          'brass',
        ),
      1.39,
    )
  }
  pendant(m, w * 0.28, -0.09, 1.36, '#62594c')
  const potX = -w * 0.3,
    panX = -w * 0.052
  curvedBody(
    m,
    potX,
    sill,
    0.014,
    0.213,
    0.34,
    [
      [0, 0.7],
      [0.1, 0.92],
      [0.24, 0.98],
      [0.87, 1],
      [1, 1.02],
    ],
    copper,
    'brass',
  )
  turned(
    m,
    potX,
    sill,
    0.014,
    0.213,
    0.34,
    [
      [1, 1.02],
      [1.018, 0.96],
      [0.87, 0.92],
      [0.17, 0.85],
      [0.13, 0],
    ],
    '#8b8878',
    'iron',
    20,
  )
  for (const side of [-1, 1]) {
    m.ring(potX + side * 0.209, sill + 0.235, 0.011, 0.075, 0.053, 0.026, '#8b754e', 'brass', 14)
    m.box(potX + side * 0.203, sill + 0.243, 0.039, 0.046, 0.076, 0.018, copper, 'brass')
  }
  turned(
    m,
    panX,
    sill,
    -0.095,
    0.198,
    0.113,
    [
      [0, 0.67],
      [0.12, 0.76],
      [0.9, 1],
      [1, 0.98],
      [0.26, 0.74],
      [0.22, 0],
    ],
    '#957f66',
    'brass',
    20,
  )
  m.rod(
    [panX + 0.157, sill + 0.077, -0.095],
    [panX + 0.46, sill + 0.131, -0.19],
    0.022,
    iron,
    'iron',
    8,
    0.031,
  )
  copperKettle(m, w * 0.235, sill, 0.025)
  m.beam([-w * 0.13, sill + 0.022, 0.12], [w * 0.015, sill + 0.036, 0.19], 0.037, 0.039, oak, 'wood')
  m.box(w * 0.016, sill + 0.04, 0.188, 0.072, 0.079, 0.162, '#62615a', 'iron')
}

// Each opening follows the way the shop is worked: a folding market shutter,
// a jeweller's sash, or a long industrial light above a standing bench.
const windows = {
  0: {
    display: bindery,
    sill: 0.49,
    head: 2.03,
    projection: 0.38,
    split: 0.035,
    transom: 1.69,
    lights: 3,
    glazed: true,
    leftPier: 0.31,
    doorPier: 0.15,
    sidelight: 0.25,
    recess: 0.22,
    frame: '#494b3f',
    lining: '#665a49',
    canvas: { at: -0.18, span: 0.6, height: 2.12, reach: 0.34, drop: 0.11, color: '#797966' },
  },
  1: {
    display: bakery,
    sill: 0.62,
    head: 2.025,
    projection: 0.22,
    split: -0.075,
    leftPier: 0.4,
    doorPier: 0.16,
    recess: 0.12,
    frame: '#5b5040',
    lining: '#716451',
    canvas: { at: 0.16, span: 0.63, height: 2.13, reach: 0.49, drop: 0.145, color: '#a19072' },
  },
  3: {
    display: coffeeHouse,
    sill: 0.58,
    head: 1.94,
    projection: 0.3,
    split: 0.055,
    transom: 1.68,
    lights: 2,
    leftPier: 0.32,
    doorPier: 0.15,
    recess: 0.16,
    frame: '#53483b',
    lining: '#746453',
    canvas: { at: 0, span: 0.88, height: 2.02, reach: 0.48, drop: 0.17, color: '#736c5d' },
  },
  4: {
    display: mill,
    sill: 0.69,
    head: 2.02,
    projection: 0.15,
    leftPier: 0.48,
    doorPier: 0.28,
    recess: 0.23,
    frame: '#615748',
    lining: '#68614f',
  },
  5: {
    display: postOffice,
    sill: 0.61,
    head: 1.98,
    projection: 0.2,
    split: 0.072,
    transom: 1.7,
    lights: 4,
    leftPier: 0.29,
    doorPier: 0.18,
    sidelight: 0.2,
    recess: 0.16,
    frame: '#505447',
    lining: '#625e52',
  },
  6: {
    display: dyer,
    sill: 0.52,
    head: 1.98,
    projection: 0.24,
    split: 0.123,
    leftPier: 0.49,
    doorPier: 0.16,
    recess: 0.12,
    frame: '#605848',
    lining: '#726a56',
    canvas: { at: -0.11, span: 0.71, height: 2.05, reach: 0.33, drop: 0.14, color: '#777c75' },
  },
  7: {
    display: coppersmith,
    sill: 0.73,
    head: 1.9,
    projection: 0.15,
    transom: 1.64,
    lights: 5,
    ironwork: true,
    leftPier: 0.23,
    doorPier: 0.11,
    recess: 0.23,
    doorHead: 2.02,
    frame: '#454945',
    lining: '#625c50',
    hood: 0.32,
  },
  9: {
    display: florist,
    sill: 0.41,
    head: 1.74,
    projection: 0.22,
    leftPier: 0.68,
    doorPier: 0.39,
    recess: 0.12,
    doorHead: 1.91,
    frame: '#606553',
    lining: '#696f60',
    shutter: true,
    canvas: { at: 0.17, span: 0.58, height: 1.86, reach: 0.58, drop: 0.17, color: '#777d67' },
  },
  10: {
    display: grocer,
    sill: 0.51,
    head: 1.84,
    projection: 0.23,
    leftPier: 0.52,
    doorPier: 0.24,
    recess: 0.14,
    frame: '#64604d',
    lining: '#706b55',
    shutter: true,
    canvas: { at: -0.095, span: 0.78, height: 1.95, reach: 0.59, drop: 0.15, color: '#948364' },
  },
  11: {
    display: teaRoom,
    sill: 0.64,
    head: 2.0,
    projection: 0.34,
    split: 0.005,
    transom: 1.69,
    lights: 3,
    glazed: true,
    leftPier: 0.29,
    doorPier: 0.13,
    sidelight: 0.19,
    recess: 0.18,
    frame: '#4d5245',
    lining: '#766955',
    canvas: { at: -0.09, span: 0.7, height: 2.09, reach: 0.42, drop: 0.16, color: '#7b7466' },
  },
  14: {
    display: pharmacy,
    sill: 0.66,
    head: 2.02,
    projection: 0.38,
    split: -0.005,
    transom: 1.79,
    lights: 3,
    glazed: true,
    leftPier: 0.25,
    doorPier: 0.12,
    sidelight: 0.23,
    recess: 0.22,
    frame: '#4a4640',
    lining: '#665f51',
    hood: 0.19,
  },
  15: {
    display: pottery,
    sill: 0.48,
    head: 1.93,
    projection: 0.34,
    split: 0.082,
    glazed: true,
    leftPier: 0.32,
    doorPier: 0.18,
    recess: 0.17,
    frame: '#645746',
    lining: '#766c59',
    canvas: { at: 0.19, span: 0.53, height: 2.0, reach: 0.37, drop: 0.13, color: '#897a67' },
  },
}

function canopy(m, w, shop) {
  const reach = shop.hood || shop.canvas.reach
  const top = shop.hood ? shop.head + 0.098 : shop.canvas.height
  const width = shop.hood ? w + 0.15 : w * shop.canvas.span
  const drop = shop.hood ? 0.065 : shop.canvas.drop
  const x = shop.hood ? 0 : w * shop.canvas.at
  const rear = 0.082,
    tip = rear + reach
  for (const side of [-1, 1]) {
    const xx = x + side * (width / 2 - 0.083)
    m.box(xx, top - 0.082, rear - 0.015, 0.067, 0.19, 0.058, iron, 'iron')
    m.rod(
      [xx, top - (shop.hood ? 0.27 : 0.36), rear],
      [xx, top - drop - 0.012, tip - 0.018],
      0.015,
      iron,
      'iron',
    )
  }
  if (shop.hood) {
    const profile = [
      [rear - 0.03, top + 0.073],
      [rear + 0.012, top + 0.073],
      [rear + 0.012, top + 0.007],
      [tip, top - drop],
      [tip, top - drop - 0.046],
      [tip - 0.033, top - drop - 0.046],
      [tip - 0.033, top - drop - 0.009],
      [rear - 0.03, top - 0.019],
    ]
    m.at(x, 0, 0, Math.PI / 2, (a) =>
      a.extrusion(
        profile.map(([z, y]) => [-z, y]),
        -width / 2,
        width / 2,
        '#6c726a',
        'zinc',
      ),
    )
    return
  }
  const color = shop.canvas.color,
    panels = Math.max(3, Math.round(width / 0.49))
  const point = (u, v) => [
    x + width * (u - 0.5),
    top - drop * v - 0.047 * Math.sin(Math.PI * v) - 0.04 * Math.sin(Math.PI * u) * v,
    rear + reach * v,
  ]
  for (let i = 0; i < panels; i++) {
    const a = i / panels,
      b = (i + 1) / panels,
      swatch = tint(color, [1, 0.95, 1.035][i % 3])
    for (const [v, t] of [
      [0, 0.4],
      [0.4, 0.76],
      [0.76, 1],
    ])
      m.quad(point(a, t), point(b, t), point(b, v), point(a, v), swatch, 'cloth')
    const l = point(a, 1),
      r = point(b, 1)
    m.quad([l[0], l[1] - 0.065, l[2]], [r[0], r[1] - 0.065, r[2]], r, l, tint(swatch, 0.84), 'cloth')
    if (i > 0) m.beam(point(a, 0.4), point(a, 0.76), 0.011, 0.009, tint(color, 1.13), 'cloth')
  }
  m.rod(
    [x - width / 2 - 0.06, top + 0.004, rear],
    [x + width / 2 + 0.06, top + 0.004, rear],
    0.046,
    color,
    'cloth',
    12,
  )
  for (const side of [-1, 1]) {
    const xx = x + side * (width / 2 + 0.049)
    m.box(xx, top - 0.018, rear - 0.012, 0.034, 0.117, 0.105, iron, 'iron')
  }
}

function foldedShutter(m, left, shop, frame) {
  const y = shop.sill + 0.07,
    h = shop.head - y - 0.045
  m.at(left - 0.046, y, 0.088, 0.24, (a) => {
    for (let j = 0; j < 3; j++)
      a.box(-0.063 - 0.098 * j, h / 2, 0, 0.097, h, 0.046, tint(frame, 0.86 + j * 0.05), 'wood')
    for (const yy of [0.24, h - 0.22]) {
      a.box(-0.155, yy, 0.029, 0.245, 0.034, 0.012, iron, 'iron')
      a.rod([-0.022, yy - 0.039, 0.031], [-0.022, yy + 0.039, 0.031], 0.016, iron, 'iron')
    }
  })
}

export function hasQuayWindow(lot) {
  return lot.zone === 'quay' && Object.hasOwn(windows, lot.sign)
}

export function buildQuayWindow(m, lot, height, trim) {
  const shop = windows[lot.sign],
    door = lot.w * 0.275
  const entry = {
    x: door,
    left: door - 0.49 - (shop.sidelight || 0),
    right: door + 0.49,
    head: shop.doorHead || 1.96,
  }
  const left = -lot.w / 2 + shop.leftPier,
    right = entry.left - shop.doorPier
  const width = right - left,
    centre = (left + right) / 2,
    z = lot.d / 2
  const frame = blend(shop.frame, trim, 0.12)
  openWall(m, lot, height, left, right, shop, entry)
  const receiver = new DisplayModel(m, lot)
  receiver.at(0, 0, z, 0, (a) => {
    doorway(a, entry, shop, frame)
    a.at(centre, 0, 0, 0, (b) => {
      cabinet(b, width, shop, frame)
      const offset = shop.sill - sill
      b.ceiling = shop.head - offset
      b.at(0, offset, 0, 0, (c) => shop.display(c, width))
    })
  })
  m.at(0, 0, z, 0, (a) => {
    if (lot.style === 'bay' || lot.style === 'mill') {
      const mill = lot.style === 'mill',
        sx = mill ? lot.w * 0.13 : 0,
        sw = lot.w * (mill ? 0.56 : 0.69)
      for (const side of [-1, 1]) a.box(sx + side * sw * 0.39, 2.18, 0.69, 0.044, 0.21, 0.082, iron, 'iron')
      signFace(a, sx, 2.275, 0.742, sw, 0.3, lot.sign)
    } else if (lot.style === 'mansard' || lot.style === 'inn') {
      const sw = lot.w * (lot.style === 'inn' ? 0.68 : 0.55)
      for (const side of [-1, 1]) a.box(side * sw * 0.39, 2.52, 0.532, 0.036, 0.18, 0.04, iron, 'iron')
      signFace(a, 0, 2.375, 0.558, sw, 0.28, lot.sign)
    } else {
      const compact = shop.shutter || shop.ironwork
      signFace(
        a,
        compact ? centre : 0,
        compact ? 2.235 : 2.3,
        0.094,
        compact ? width + 0.13 : lot.w - 0.43,
        compact ? 0.32 : 0.37,
        lot.sign,
      )
    }
    if (shop.shutter) foldedShutter(a, left, shop, frame)
    if ((shop.canvas && lot.style !== 'inn') || shop.hood)
      a.at(centre, 0, 0, 0, (b) => canopy(b, width, shop))
  })
}

export function quayStall(m, lot) {
  const floristStall = lot.sign === 9,
    ceramicStall = lot.sign === 15
  if (!floristStall && !ceramicStall) return
  const x = lot.w * (floristStall ? -0.044 : -0.306),
    z = lot.d / 2 + 0.81
  const c = Math.cos(lot.angle),
    s = Math.sin(lot.angle)
  const y = ground(lot.x + c * x + s * z, lot.z - s * x + c * z) + 0.089 - lot.y
  new DisplayModel(m, lot).at(x, y, z, floristStall ? -0.08 : 0.06, (a) =>
    floristStall ? streetBouquets(a) : streetPottery(a),
  )
}

// The sorting room looks out over the water. Its writing ledge, glass returns and
// angled lead cap project from the old wall, leaving the public counter below intact.
export function postalOriel(parent, lot, floorY, trim) {
  const room = new DisplayModel(parent, lot)
  room.windowShift = new Vector4(0, 0.63, 0.21, 0.16)
  room.at(lot.w * 0.16, floorY, lot.d / 2, 0, (m) => {
    const half = lot.w * 0.218
    const outline = [
      [-half, 0.016],
      [-half + 0.29, 0.69],
      [half - 0.29, 0.69],
      [half, 0.016],
    ]
    const point = ([x, z], y) => [x, y, z]
    const ledge = (y, thickness, finish, surface, extra = 0) => {
      const edge = outline.map(([x, z]) => [x * (1 + extra / half), z + (z > 0.1 ? extra : 0)])
      m.quad(...edge.map((p) => point(p, y + thickness)), finish, surface)
      m.quad(
        ...edge
          .slice()
          .reverse()
          .map((p) => point(p, y)),
        finish,
        surface,
      )
      for (let i = 0; i < 3; i++) {
        const a = edge[i],
          b = edge[i + 1]
        m.quad(point(a, y), point(b, y), point(b, y + thickness), point(a, y + thickness), finish, surface)
      }
    }
    // Canted spandrel and its two corbels are visible from the quay.
    ledge(0.055, 0.27, '#718077', 'outsidewood')
    ledge(0.3, 0.071, '#8b9388', 'wood', 0.036)
    for (const x of [-half * 0.63, half * 0.63]) {
      m.beam([x, -0.28, 0.07], [x, 0.07, 0.54], 0.082, 0.1, '#625f54', 'wood')
      m.box(x, -0.14, 0.075, 0.12, 0.34, 0.08, '#797a6c', 'wood')
    }
    m.box(0, 0.89, 0.037, half * 1.95, 1.18, 0.055, '#c4b69b', 'plaster')
    m.box(0, 0.59, 0.21, half * 1.68, 0.063, 0.3, '#967a58', 'wood')
    for (let i = 0; i < 5; i++) {
      const x = -0.63 + i * 0.065
      m.box(
        x,
        0.713 + (i % 2) * 0.016,
        0.157,
        0.046,
        0.184 + (i % 2) * 0.035,
        0.145,
        i % 2 ? '#736a56' : '#6c5143',
        'paper',
      )
    }
    m.at(-0.108, 0.629, 0.276, -0.22, (a) => {
      a.box(0, 0, 0, 0.32, 0.013, 0.18, '#e0d3b8', 'paper')
      a.beam([-0.15, 0.009, -0.087], [0, 0.009, 0.019], 0.006, 0.004, '#9e927c', 'paint')
      a.beam([0, 0.009, 0.019], [0.15, 0.009, -0.087], 0.006, 0.004, '#9e927c', 'paint')
      a.box(0.114, 0.009, 0.058, 0.035, 0.004, 0.041, '#a17467', 'paper')
    })
    m.lathe(
      0.49,
      0.623,
      0.235,
      [
        [0, 0.077],
        [0.022, 0.077],
        [0.038, 0.043],
        [0.055, 0.025],
      ],
      brass,
      'brass',
      14,
    )
    m.rod([0.49, 0.663, 0.235], [0.49, 0.943, 0.235], 0.017, brass, 'brass', 9)
    m.beam([0.49, 0.943, 0.235], [0.41, 1.032, 0.26], 0.027, 0.027, brass, 'brass')
    m.lathe(
      0.41,
      0.899,
      0.26,
      [
        [0, 0.138],
        [0.019, 0.145],
        [0.075, 0.1],
        [0.12, 0.036],
      ],
      '#65736a',
      'paint',
      18,
    )
    m.disk(0.41, 0.897, 0.26, 0.108, 0.014, '#f2d9ae', 'lamp', 16)
    m.bulb(0.41, 0.884, 0.26, 0.24)
    cup(m, 0.145, 0.625, 0.22, 0.63)
    // An unlined linen curtain is gathered at the back of the left light.
    for (let i = 0; i < 6; i++) {
      const a = -half + 0.09 + i * 0.056,
        b = a + 0.056
      const low = (x) => [x, 0.56 + Math.sin(x * 31) * 0.019, 0.205 + Math.cos(x * 42) * 0.028]
      const high = (x) => [x, 1.43, 0.185 + Math.cos(x * 42) * 0.022]
      m.quad(low(a), low(b), high(b), high(a), '#c3b898', 'cloth')
    }
    for (let i = 0; i < 3; i++) {
      const a = outline[i],
        b = outline[i + 1]
      m.quad(point(a, 0.372), point(b, 0.372), point(b, 1.43), point(a, 1.43), '#afbcb4', 'clearPane')
      m.beam(point(a, 1.31), point(b, 1.31), 0.031, 0.039, trim, 'wood')
      m.beam(point(a, 1.425), point(b, 1.425), 0.07, 0.067, trim, 'wood')
    }
    for (const p of outline) m.beam(point(p, 0.34), point(p, 1.46), 0.057, 0.065, trim, 'wood')
    m.box(-0.12, 0.9, 0.694, 0.036, 1.08, 0.042, trim, 'wood')
    const cap = outline.map(([x, z]) => [x * (1 + 0.036 / half), 1.66 - z * 0.135, z + (z > 0.1 ? 0.033 : 0)])
    m.quad(...cap, '#818882', 'zinc')
    for (let i = 0; i < 3; i++) {
      const a = cap[i],
        b = cap[i + 1],
        low = (p) => [p[0], p[1] - 0.105, p[2]]
      m.quad(low(a), low(b), b, a, '#68736c', 'zinc')
    }
    for (const x of [-0.52, 0.37])
      m.beam([x, 1.66, 0.027], [x, 1.568, 0.712], 0.024, 0.025, '#91958a', 'zinc')
  })
}
