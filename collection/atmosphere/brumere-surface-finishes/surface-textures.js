import * as T from 'three'
import { clamp, mix, random, smooth, TAU } from '../../objects/brumere-everyday-objects/model.js'

// Each finish covers a measured area in metres. The three maps describe light reflected by the
// pigment, relief in millimetres, and the spread of a reflection on that same surface.
const finishes = {
  plaster: 2.8,
  stone: 3.2,
  brick: 2.72,
  roof: 2.48,
  clayTile: 2.58,
  wood: 1.66,
  pave: 3.42,
  setts: 2.36,
  ground: 3.36,
  macadam: 2.94,
  zinc: 2.16,
  cloth: 0.32,
  bark: 1.21,
}
const wrap = (x, n) => ((x % n) + n) % n
function grainField(n, rand) {
  const v = Float32Array.from({ length: n * n }, () => rand())
  const at = (x, y) => v[wrap(y, n) * n + wrap(x, n)]
  return (u, w) => {
    const x = u * n,
      y = w * n,
      i = Math.floor(x),
      j = Math.floor(y)
    const a = x - i,
      b = y - j,
      sx = a * a * (3 - 2 * a),
      sy = b * b * (3 - 2 * b)
    return mix(mix(at(i, j), at(i + 1, j), sx), mix(at(i, j + 1), at(i + 1, j + 1), sx), sy)
  }
}
function courses(rows, columns, variance, rand) {
  return Array.from({ length: rows }, (_, row) => {
    const joints = Array.from(
      { length: columns + 1 },
      (_, i) => (i + (i === 0 || i === columns ? 0 : (rand() - 0.5) * variance)) / columns,
    )
    return {
      joints,
      offset: ((row % 2) * 0.49 + rand() * variance * 0.27) / columns,
      shades: Array.from({ length: columns }, () => rand()),
      rows,
    }
  })
}
function stoneFace(u, v, courses, mid) {
  const n = courses.length,
    t = wrap(v * n, n),
    row = courses[Math.floor(t)]
  const x = wrap(u + row.offset, 1),
    y = t % 1
  let i = 0
  while (i < row.shades.length - 1 && row.joints[i + 1] <= x) i++
  const l = x - row.joints[i],
    r = row.joints[i + 1] - x
  const joint = Math.min(l, r, Math.min(y, 1 - y) / n) - 0.0017 * mid
  return {
    face: smooth(0.0005, 0.008, joint),
    bevel: smooth(0.001, 0.019, joint),
    shade: row.shades[i] - 0.5,
    x: l / (l + r),
    y,
  }
}
function texture(bytes, n, span, srgb) {
  const map = new T.DataTexture(bytes, n, n, T.RGBAFormat)
  map.wrapS = map.wrapT = T.RepeatWrapping
  map.repeat.setScalar(1 / span)
  map.minFilter = T.LinearMipmapLinearFilter
  map.magFilter = T.LinearFilter
  map.generateMipmaps = true
  map.anisotropy = 4
  if (srgb) map.colorSpace = T.SRGBColorSpace
  map.needsUpdate = true
  return map
}
function makeFinish(kind, span, seed) {
  const n = 256,
    size = n * n,
    rand = random(seed),
    macro = grainField(4, rand),
    grit = grainField(19, rand),
    pores = grainField(63, rand)
  const bonds = {
    stone: [9, 5, 0.96],
    brick: [23, 12, 0.13],
    roof: [10, 11, 0.18],
    clayTile: [9, 12, 0.16],
    pave: [7, 5, 0.76],
    setts: [15, 11, 0.76],
  }
  const bond = bonds[kind] ? courses(...bonds[kind], rand) : null
  const planks = Array.from({ length: 8 }, () => ({ centre: rand(), y: rand() * 0.11, stain: rand() }))
  const rgb = new Uint8Array(size * 4),
    rough = new Uint8Array(size * 4),
    normal = new Uint8Array(size * 4),
    elevation = new Float32Array(size)
  for (let y = 0; y < n; y++)
    for (let x = 0; x < n; x++) {
      const i = y * n + x,
        u = (x + 0.5) / n,
        v = (y + 0.5) / n,
        a = macro(u, v) - 0.5,
        b = grit(u, v) - 0.5,
        c = pores(u, v) - 0.5,
        grain = rand() - 0.5
      let value = 0.94,
        warmth = 0,
        mm = 0,
        gloss = 0.85
      if (bond) {
        const warp = kind === 'stone' || kind === 'setts' ? 0.008 : kind === 'pave' ? 0.005 : 0.0014
        const s = stoneFace(u + warp * b, v + warp * (a + c * 0.35), bond, b)
        const edge = 1 - s.face
        if (kind === 'clayTile' || kind === 'roof') {
          const curved = kind === 'clayTile',
            nose = smooth(0.81, 1, s.y)
          const roll = curved ? Math.cos(s.x * TAU) * 0.5 + 0.5 : 0
          mm = s.bevel * (curved ? 6 + 19 * roll : 1.6) + s.face * (4.7 * (1 - s.y) + nose * 0.9) + 0.75 * c
          value = 0.92 + s.shade * 0.14 + a * 0.056 + grain * 0.047 - edge * 0.19 - nose * 0.028 + b * 0.033
          gloss = 0.67 + c * 0.15 + edge * 0.16 + s.shade * 0.07
          warmth = s.shade * (curved ? 0.035 : 0.017) + a * 0.018
        } else {
          const clinker = kind === 'brick',
            paving = kind === 'setts' || kind === 'pave'
          const crown = s.bevel * (clinker ? 3.6 : kind === 'setts' ? 8.6 : 5.1)
          mm = crown + s.face * (1.8 * b + c * 0.85 + grain * 0.62) - edge * 0.72
          value =
            0.925 +
            s.face * s.shade * (clinker ? 0.18 : 0.13) +
            a * 0.067 +
            b * 0.052 +
            c * 0.048 +
            grain * 0.05 +
            edge * (clinker ? 0.035 : -0.12)
          warmth = (s.shade * 0.038 + 0.031 * a) * (clinker ? 1.2 : 1)
          gloss = (paving ? 0.69 : 0.82) + edge * 0.12 - s.bevel * 0.022 + c * 0.16
        }
      } else if (kind === 'wood') {
        const course = Math.min(7, Math.floor(v * 8)),
          board = planks[course],
          along = wrap(u - board.centre + 0.5, 1) - 0.5,
          cross = (v * 8) % 1
        const knot = Math.exp(-((along * 7.6) ** 2 + ((cross - 0.5 - board.y) * 4) ** 2))
        const growth = Math.sin(
          TAU * (v * 65 + grit(u * 0.22, v) * 0.8 + Math.sin(u * TAU) * 0.32 + knot * 1.23),
        )
        const seam = smooth(0.011, 0.047, Math.min(cross, 1 - cross))
        mm = seam * 2.4 + 0.27 * growth + 0.31 * b + 0.25 * c
        value =
          0.91 +
          board.stain * 0.07 +
          0.023 * growth +
          0.054 * b +
          0.045 * grain -
          (1 - seam) * 0.19 -
          0.1 * knot
        warmth = 0.014 * growth + 0.014 * board.stain
        gloss = 0.73 + 0.07 * b + 0.16 * (1 - seam)
      } else if (kind === 'bark') {
        // Ridged cambium and interrupted slits run up the trunk, independent of its timber joints.
        const course = grit(u + .038 * a, v + .075 * b)
        const fissure = Math.abs(Math.sin(TAU * (10 * u + .36 * course + .23 * a)))
        const rind = smooth(.035, .36, fissure + b * .26)
        const lenticel = smooth(.28, .47, c) * (1 - smooth(.018, .11, Math.abs(Math.sin(TAU * (9 * v + .68 * course)))))
        value = .88 + .08 * rind + .060 * a + .065 * b + .067 * lenticel + .030 * grain
        warmth = .012 * (rind - .5) + .017 * a
        mm = 1.7 * rind + 1.4 * b + .65 * c + .42 * lenticel
        gloss = .83 + .08 * a + .045 * rind
      } else if (kind === 'ground' || kind === 'macadam') {
        const soil = kind === 'ground',
          chips = smooth(0.09, 0.39, c) * smooth(-0.12, 0.22, grain)
        value = 0.91 + 0.16 * a + 0.1 * b + 0.105 * c + 0.08 * grain + chips * 0.04
        warmth = 0.032 * (b + a) + chips * 0.025
        mm = (soil ? 4.2 : 1.4) * b + (soil ? 2.5 : 1.8) * c + 1.05 * grain + chips * 1.1
        gloss = (soil ? 0.9 : 0.77) + 0.07 * c - chips * 0.1
      } else if (kind === 'plaster') {
        const lime = smooth(0.14, 0.36, c) * smooth(-0.18, 0.16, grain)
        value = 0.956 + 0.068 * a + 0.043 * b + 0.032 * c + 0.028 * grain + lime * 0.012
        warmth = 0.014 * (a + b)
        mm = 0.83 * b + 0.52 * c + 0.27 * grain
        gloss = 0.87 + 0.074 * a + 0.055 * grain
      } else if (kind === 'zinc') {
        const patina = grit(u + macro(u, v) * 0.18, v) - 0.5
        value = 0.947 + 0.064 * a + 0.051 * patina + 0.018 * grain
        warmth = -0.018 * patina
        mm = 0.36 * b + 0.17 * c
        gloss = 0.53 + 0.19 * patina + 0.09 * a + 0.029 * grain
      } else {
        const warp = Math.cos(16 * TAU * u),
          weft = Math.cos(16 * TAU * v)
        const yarn = warp * (0.55 + 0.25 * weft) + weft * 0.43
        mm = yarn * 0.17 + 0.09 * grain
        value = 0.955 + 0.031 * yarn + 0.023 * grain
        gloss = 0.85 + 0.044 * yarn
      }
      elevation[i] = mm * 0.001
      rgb.set(
        [clamp(value + warmth, 0, 1) * 255, clamp(value, 0, 1) * 255, clamp(value - warmth, 0, 1) * 255, 255],
        i * 4,
      )
      const level = clamp(gloss, 0.2, 0.98) * 255
      rough.set([level, level, level, 255], i * 4)
    }
  for (let y = 0; y < n; y++)
    for (let x = 0; x < n; x++) {
      const sx = ((elevation[y * n + wrap(x - 1, n)] - elevation[y * n + wrap(x + 1, n)]) * n) / (2 * span)
      const sy = ((elevation[wrap(y - 1, n) * n + x] - elevation[wrap(y + 1, n) * n + x]) * n) / (2 * span),
        len = Math.hypot(sx, sy, 1)
      normal.set(
        [((sx / len) * 0.5 + 0.5) * 255, ((sy / len) * 0.5 + 0.5) * 255, (0.5 + 0.5 / len) * 255, 255],
        (y * n + x) * 4,
      )
    }
  return {
    map: texture(rgb, n, span, true),
    normalMap: texture(normal, n, span, false),
    roughnessMap: texture(rough, n, span, false),
    roughness: 1,
  }
}
export function surfaceFinishes(site) {
  if (site) return Object.fromEntries(Object.entries(finishes).map(([kind, span]) => {
    const maps = { roughness: 1 }
    for (const name of ['map', 'normalMap', 'roughnessMap'])
      maps[name] = texture(site.array(`${kind}/${name}`), 256, span, name === 'map')
    return [kind, maps]
  }))
  return Object.fromEntries(
    Object.entries(finishes).map(([kind, span], i) => [kind, makeFinish(kind, span, 53846 + i * 661)]),
  )
}
