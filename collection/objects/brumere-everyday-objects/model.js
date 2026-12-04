import * as THREE from 'three'

export const TAU = Math.PI * 2
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v))
export const mix = (a, b, t) => a + (b - a) * t
export function smooth(a, b, v) {
  const t = clamp((v - a) / (b - a), 0, 1)
  return t * t * (3 - 2 * t)
}
export function random(seed) {
  let n = seed >>> 0
  return () => {
    n = (Math.imul(n, 1664525) + 1013904223) >>> 0
    return n / 4294967296
  }
}
export function hash(x, z) {
  const v = Math.sin(x * 127.1 + z * 311.7) * 43758.5453
  return v - Math.floor(v)
}
export function noise(x, z) {
  const a = Math.floor(x),
    b = Math.floor(z),
    u = smooth(0, 1, x - a),
    v = smooth(0, 1, z - b)
  return mix(mix(hash(a, b), hash(a + 1, b), u), mix(hash(a, b + 1), hash(a + 1, b + 1), u), v)
}
const colors = new Map(),
  tmpColor = new THREE.Color()
export function rgb(c) {
  if (typeof c !== 'string') return c
  if (!colors.has(c)) {
    tmpColor.set(c)
    colors.set(c, [tmpColor.r, tmpColor.g, tmpColor.b])
  }
  return colors.get(c)
}
export function tint(c, k) {
  const a = rgb(c)
  return [a[0] * k, a[1] * k, a[2] * k]
}
export function blend(c, d, t) {
  const a = rgb(c),
    b = rgb(d)
  return a.map((e, i) => mix(e, b[i], t))
}
const identity = new THREE.Matrix4(),
  va = new THREE.Vector3(),
  vb = new THREE.Vector3(),
  vc = new THREE.Vector3(),
  rot = new THREE.Euler(0, 0, 0, 'YXZ'),
  qt = new THREE.Quaternion(),
  unit = new THREE.Vector3(1, 1, 1)
const upward = new THREE.Vector3(0, 1, 0)
function faceNormal(a, b, c) {
  va.set(b[0] - a[0], b[1] - a[1], b[2] - a[2])
  vb.set(c[0] - a[0], c[1] - a[1], c[2] - a[2])
  va.cross(vb).normalize()
  return [va.x, va.y, va.z]
}
const len = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])

// Geometry is authored in metres. Local +Z is the street-facing side, +Y is up.
export class Model {
  constructor(materials) {
    this.materials = materials
    this.batches = new Map()
    this.matrix = identity
  }
  withMatrix(m, fn) {
    const old = this.matrix
    this.matrix = new THREE.Matrix4().multiplyMatrices(old, m)
    fn(this)
    this.matrix = old
  }
  at(x, y, z, ry, fn, rx = 0, rz = 0) {
    const m = new THREE.Matrix4().compose(vc.set(x, y, z), qt.setFromEuler(rot.set(rx, ry, rz, 'YXZ')), unit)
    this.withMatrix(m, fn)
  }
  batch(key) {
    let b = this.batches.get(key)
    if (!b) {
      b = { p: [], n: [], c: [], uv: [], i: [] }
      this.batches.set(key, b)
    }
    return b
  }
  vertex(b, p, n, uv, c) {
    const m = this.matrix.elements,
      [x, y, z] = p,
      [nx, ny, nz] = n
    b.p.push(
      m[0] * x + m[4] * y + m[8] * z + m[12],
      m[1] * x + m[5] * y + m[9] * z + m[13],
      m[2] * x + m[6] * y + m[10] * z + m[14],
    )
    b.n.push(
      m[0] * nx + m[4] * ny + m[8] * nz,
      m[1] * nx + m[5] * ny + m[9] * nz,
      m[2] * nx + m[6] * ny + m[10] * nz,
    )
    b.uv.push(uv[0], uv[1])
    const color = rgb(c)
    b.c.push(...color)
  }
  quad(a, b, c, d, col, kind = 'paint', uv, shades, norms) {
    const batch = this.batch(kind),
      i = batch.p.length / 3,
      n = norms ? null : faceNormal(a, b, d)
    uv ??= [
      [0, 0],
      [len(a, b), 0],
      [len(a, b), len(b, c)],
      [0, len(a, d)],
    ]
    const vs = [a, b, c, d]
    for (let j = 0; j < 4; j++)
      this.vertex(batch, vs[j], norms ? norms[j] : n, uv[j], shades ? shades[j] : col)
    batch.i.push(i, i + 1, i + 2, i, i + 2, i + 3)
  }
  tri(
    a,
    b,
    c,
    col,
    kind = 'paint',
    uv = [
      [0, 0],
      [1, 0],
      [0, 1],
    ],
    shades,
  ) {
    const q = this.batch(kind),
      i = q.p.length / 3,
      n = faceNormal(a, b, c)
    ;[a, b, c].forEach((p, j) => this.vertex(q, p, n, uv[j], shades ? shades[j] : col))
    q.i.push(i, i + 1, i + 2)
  }
  box(x, y, z, w, h, d, col, kind = 'paint') {
    const l = x - w / 2,
      r = x + w / 2,
      f = z + d / 2,
      b = z - d / 2,
      t = y + h / 2,
      s = y - h / 2
    this.quad([l, s, f], [r, s, f], [r, t, f], [l, t, f], col, kind)
    this.quad([r, s, b], [l, s, b], [l, t, b], [r, t, b], col, kind)
    this.quad([r, s, f], [r, s, b], [r, t, b], [r, t, f], col, kind)
    this.quad([l, s, b], [l, s, f], [l, t, f], [l, t, b], col, kind)
    this.quad([l, t, f], [r, t, f], [r, t, b], [l, t, b], col, kind)
    this.quad([l, s, b], [r, s, b], [r, s, f], [l, s, f], col, kind)
  }
  beam(a, b, w, d, col, kind = 'paint') {
    const axis = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]),
      h = axis.length()
    if (h < 0.0001) return
    const m = new THREE.Matrix4().compose(
      new THREE.Vector3((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2),
      new THREE.Quaternion().setFromUnitVectors(upward, axis.normalize()),
      unit,
    )
    this.withMatrix(m, (s) => s.box(0, 0, 0, w, h, d, col, kind))
  }
  rod(a, b, r, col, kind = 'iron', sides = 7, r2 = r) {
    const axis = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]),
      h = axis.length()
    if (h < 0.001) return
    const m = new THREE.Matrix4().compose(
      new THREE.Vector3(...a),
      new THREE.Quaternion().setFromUnitVectors(upward, axis.normalize()),
      unit,
    )
    this.withMatrix(m, (s) =>
      s.lathe(
        0,
        0,
        0,
        [
          [0, r],
          [h, r2],
        ],
        col,
        kind,
        sides,
      ),
    )
  }
  lathe(x, y, z, profile, col, kind = 'paint', sides = 12) {
    for (let j = 1; j < profile.length; j++) {
      const [h0, r0] = profile[j - 1],
        [h1, r1] = profile[j]
      for (let k = 0; k < sides; k++) {
        const a = (k * TAU) / sides,
          b = ((k + 1) * TAU) / sides,
          P = (ang, h, r) => [x + Math.sin(ang) * r, y + h, z + Math.cos(ang) * r]
        const dy = h1 - h0,
          dr = r1 - r0,
          L = Math.hypot(dy, dr) || 1,
          N = (ang) => [(Math.sin(ang) * dy) / L, -dr / L, (Math.cos(ang) * dy) / L]
        this.quad(
          P(a, h0, r0),
          P(b, h0, r0),
          P(b, h1, r1),
          P(a, h1, r1),
          col,
          kind,
          [
            [(k * r0 * TAU) / sides, h0],
            [((k + 1) * r0 * TAU) / sides, h0],
            [((k + 1) * r1 * TAU) / sides, h1],
            [(k * r1 * TAU) / sides, h1],
          ],
          null,
          [N(a), N(b), N(b), N(a)],
        )
      }
    }
  }
  disk(x, y, z, r, h, col, kind = 'paint', n = 14) {
    this.lathe(
      x,
      y - h / 2,
      z,
      [
        [0, 0],
        [0, r],
        [h, r],
        [h, 0],
      ],
      col,
      kind,
      n,
    )
  }
  extrusion(points, back, front, col, kind = 'paint') {
    let pts = points.map((p) => new THREE.Vector2(...p))
    if (THREE.ShapeUtils.area(pts) < 0) pts.reverse()
    const f = pts.map((p) => [p.x, p.y, front]),
      b = pts.map((p) => [p.x, p.y, back])
    for (const [i, j, k] of THREE.ShapeUtils.triangulateShape(pts, [])) {
      const uv = [i, j, k].map((a) => [pts[a].x, pts[a].y])
      this.tri(f[i], f[j], f[k], col, kind, uv)
      this.tri(b[k], b[j], b[i], col, kind, [uv[2], uv[1], uv[0]])
    }
    for (let i = 0; i < pts.length; i++) {
      const j = (i + 1) % pts.length
      this.quad(b[i], b[j], f[j], f[i], col, kind)
    }
  }
  // Vertical ring, centred in the XY plane.
  ring(x, y, z, outer, inner, depth, col, kind = 'iron', n = 24) {
    for (let i = 0; i < n; i++) {
      const a = (i * TAU) / n,
        b = ((i + 1) * TAU) / n,
        p = (ang, r, z0) => [x + Math.cos(ang) * r, y + Math.sin(ang) * r, z + z0]
      this.quad(
        p(a, inner, depth / 2),
        p(a, outer, depth / 2),
        p(b, outer, depth / 2),
        p(b, inner, depth / 2),
        col,
        kind,
      )
      this.quad(
        p(a, outer, -depth / 2),
        p(b, outer, -depth / 2),
        p(b, outer, depth / 2),
        p(a, outer, depth / 2),
        col,
        kind,
      )
      this.quad(
        p(b, inner, -depth / 2),
        p(b, outer, -depth / 2),
        p(a, outer, -depth / 2),
        p(a, inner, -depth / 2),
        col,
        kind,
      )
      this.quad(
        p(b, inner, -depth / 2),
        p(a, inner, -depth / 2),
        p(a, inner, depth / 2),
        p(b, inner, depth / 2),
        col,
        kind,
      )
    }
  }
  finish(name) {
    const group = new THREE.Group()
    group.name = name
    for (const [key, b] of this.batches) {
      const g = new THREE.BufferGeometry()
      g.setAttribute('position', new THREE.Float32BufferAttribute(b.p, 3))
      g.setAttribute('normal', new THREE.Float32BufferAttribute(b.n, 3))
      g.setAttribute('color', new THREE.Float32BufferAttribute(b.c, 3))
      g.setAttribute('uv', new THREE.Float32BufferAttribute(b.uv, 2))
      g.setIndex(b.i)
      g.computeBoundingSphere()
      const mesh = new THREE.Mesh(g, this.materials[key])
      mesh.castShadow =
        !['ground', 'halo', 'glass', 'greenGlass', 'ripple', 'grass', 'pave', 'setts', 'macadam'].includes(key) &&
        !key.startsWith('lit')
      mesh.receiveShadow = key !== 'halo'
      mesh.name = key
      group.add(mesh)
    }
    this.batches.clear()
    return group
  }
}
