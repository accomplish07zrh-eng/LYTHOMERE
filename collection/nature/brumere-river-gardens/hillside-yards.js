import { ground } from '#brumere/scene/geography.js'
import { blend, clamp, mix, random, smooth, TAU, tint } from '../../objects/brumere-everyday-objects/model.js'

export const nurseryWall = [[-23, -42.8], [-21.7, -47.2], [-17.8, -48.2], [-13.7, -48.4]]

// Widths follow the work: a boot track at the entry opens out where people stand or turn a load.
const wear = [
  { color: '#a69576', run: [[-27.0, -39.55, 0.30], [-26.46, -40.71, 0.47], [-26.09, -42.16, 0.59],
    [-25.33, -42.88, 0.87], [-23.92, -42.96, 0.83], [-22.58, -42.14, 0.36]] },
  { color: '#aa9270', run: [[-4.14, -33.30, 0.33], [-3.02, -33.49, 0.56], [-0.85, -32.62, 0.91],
    [1.23, -32.05, 1.48], [3.13, -31.17, 1.44], [5.76, -31.41, 1.03], [7.24, -30.96, 0.38]] },
  { color: '#ad987a', run: [[-1.75, -32.38, 0.40], [-1.29, -31.60, 0.48], [-0.26, -30.86, 0.62],
    [1.26, -30.07, 0.77], [2.58, -29.78, 0.67], [4.32, -30.38, 0.58], [6.02, -31.36, 0.82]] },
  { color: '#a3987e', run: [[9.48, -42.25, 0.31], [10.17, -42.21, 0.44], [10.85, -42.10, 0.54],
    [11.59, -42.14, 0.66], [12.58, -42.27, 0.91], [13.71, -42.98, 0.38]] },
].map(({ color, run }) => ({ color, run,
  left: Math.min(...run.map(([x, , r]) => x - r - 1)), right: Math.max(...run.map(([x, , r]) => x + r + 1)),
  back: Math.min(...run.map(([, z, r]) => z - r - 1)), front: Math.max(...run.map(([, z, r]) => z + r + 1)),
}))

export function hillsideSoil(x, z, turf, grain) {
  if (z < -46 || z > -27 || x < -29 || x > 16) return turf
  let intensity = 0, soil
  for (const { color, run, left, right, back, front } of wear) {
    if (x < left || x > right || z < back || z > front) continue
    let edge = Infinity
    for (let i = 1; i < run.length; i++) {
      const [ax, az, r] = run[i - 1], [bx, bz, s] = run[i], dx = bx - ax, dz = bz - az
      const t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
      edge = Math.min(edge, Math.hypot(x - ax - t * dx, z - az - t * dz) - mix(r, s, t))
    }
    const compacted = 1 - smooth(-0.26, 0.72, edge + (grain - 0.5) * 0.55)
    if (compacted > intensity) {
      intensity = compacted
      soil = color
    }
  }
  return intensity ? blend(turf, soil, intensity * (0.78 + grain * 0.17)) : turf
}

// Local +Z points out of the work bay. Each footing samples the original hillside in world space.
function onSlope(model, x, z, yaw, build) {
  const y = ground(x, z), c = Math.cos(yaw), s = Math.sin(yaw)
  const grade = (u, v) => ground(x + c * u + s * v, z - s * u + c * v) - y
  model.at(x, y, z, yaw, m => build(m, grade))
}

function footing(m, grade, x, z, w, d, top, color, kind = 'stone') {
  const bottom = Math.min(...[-w / 2, w / 2].flatMap(u => [-d / 2, d / 2].map(v => grade(x + u, z + v)))) - 0.08
  m.box(x, (top + bottom) / 2, z, w, top - bottom, d, color, kind)
}

function flag(m, grade, x, z, w, d, skew, color) {
  const outline = [[-0.45, 0.5], [0.37, 0.5], [0.50, 0.31], [0.46, -0.49], [-0.34, -0.5], [-0.51, -0.30]]
    .map(([u, v]) => [x + u * w + v * skew, z + v * d])
  const h = Math.max(...outline.map(p => grade(...p))) + 0.055
  const top = outline.map(([u, v]) => [u, h, v]), foot = outline.map(([u, v]) => [u, grade(u, v) - 0.08, v])
  for (let i = 0; i < outline.length; i++) {
    const j = (i + 1) % outline.length
    m.quad(foot[i], foot[j], top[j], top[i], tint(color, 0.81), 'stone')
    if (i > 0 && j > 0) m.tri(top[0], top[i], top[j], color, 'stone', [outline[0], outline[i], outline[j]])
  }
}

function seedling(m, x, y, z, size, rand) {
  const phase = rand() * TAU, color = rand() < 0.4 ? '#86936b' : '#718768'
  for (let i = 0; i < 5; i++) {
    const a = phase + 2.4 * i, dx = Math.cos(a), dz = Math.sin(a), length = size * (0.68 + 0.43 * rand())
    const p = (t, wing, lift) => [x + length * (dx * t - dz * wing), y + length * lift, z + length * (dz * t + dx * wing)]
    const root = p(0, 0, -0.014), mid = p(0.56, 0, 0.47), tip = p(1, 0, 0.51 + rand() * 0.2)
    for (const s of [-1, 1]) {
      const lobe = p(0.62, s * 0.27, 0.41), c = s === 1 ? color : tint(color, 0.88)
      m.tri(root, mid, lobe, c, 'leaf')
      m.tri(lobe, mid, tip, c, 'leaf')
    }
  }
}

function nursery(m, grade) {
  // Salvaged two-light hotbed. The two sashes share a high hinge. The narrow one stays propped for air.
  const w = 2.60, d = 1.12, pitch = 0.25, sashLength = d / Math.cos(pitch)
  const sill = Math.max(grade(-w / 2, -d / 2), grade(w / 2, -d / 2)) + 0.10
  const front = sill + 0.12, hinge = front + d * Math.tan(pitch), timber = '#8e795b', putty = '#b5b096'
  footing(m, grade, 0, 0, w, d, sill, '#9c7c62', 'brick')
  m.box(0, sill + 0.012, 0, w - 0.12, 0.025, d - 0.11, '#685a48', 'ground')
  for (const [v, h] of [[d / 2, front], [-d / 2, hinge]])
    m.box(0, (sill + h) / 2, v, w + 0.07, h - sill, 0.065, timber, 'outsidewood')
  for (const u of [-w / 2, w / 2]) {
    const side = [[u, sill, d / 2], [u, sill, -d / 2], [u, hinge, -d / 2], [u, front, d / 2]]
    if (u < 0) side.reverse()
    m.quad(...side, timber, 'outsidewood')
    m.beam([u, front, d / 2], [u, hinge, -d / 2], 0.086, 0.055, '#a38c69', 'wood')
  }
  const rand = random(8316)
  for (const v of [-0.21, 0.13, 0.38]) for (let i = 0; i < 7; i++) {
    if (v > 0.3 && i > 3) continue
    seedling(m, -1.06 + i * 0.34 + 0.035 * rand(), sill + 0.026, v, 0.075 + rand() * 0.071, rand)
  }
  for (const [lo, hi, angle] of [[-1.33, 0.16, pitch], [0.19, 1.33, -0.40]]) {
    m.at((lo + hi) / 2, hinge + 0.035, -d / 2, 0, sash => {
      const half = (hi - lo) / 2
      for (const u of [-half + 0.03, 0, half - 0.03])
        sash.box(u, 0, sashLength / 2, u ? 0.058 : 0.035, 0.055, sashLength, putty, 'outsidewood')
      for (const v of [0.032, sashLength - 0.032]) sash.box(0, 0, v, half * 2, 0.061, 0.064, putty, 'outsidewood')
      for (const [l, r] of [[-half + 0.054, -0.012], [0.012, half - 0.054]])
        sash.quad([l, 0.006, sashLength - 0.05], [r, 0.006, sashLength - 0.05], [r, 0.006, 0.05], [l, 0.006, 0.05],
          angle < 0 ? '#b1c6b5' : '#91ac9c', 'greenGlass')
      for (const u of [-half * 0.65, half * 0.65]) sash.box(u, 0.034, 0.046, 0.075, 0.018, 0.094, '#686d60', 'iron')
    }, angle)
  }
  m.beam([1.27, front, 0.46], [1.29, hinge + 0.033 + Math.sin(0.40) * (sashLength - 0.12),
    -d / 2 + Math.cos(0.40) * (sashLength - 0.12)], 0.036, 0.045, timber, 'wood')

  // The open seed drill below the frame widens at the working end. The downhill lip holds the soil.
  const bed = (t, v) => {
    const x = -1.02 + t * 3.34, back = 1.60 - 0.10 * Math.sin(4.2 * t), depth = 0.80 + 0.39 * Math.sin(2.84 * t)
    const z = back + v * depth, ridge = Math.sin(v * 3 * Math.PI) ** 2
    return [x, grade(x, back) + 0.060 - v * 0.034 + ridge * 0.072 * Math.sin(Math.PI * t), z]
  }
  const buried = p => [p[0], grade(p[0], p[2]) - 0.08, p[2]]
  const face = (a, b) => m.quad(buried(a), buried(b), b, a, '#806b50', 'ground')
  for (let i = 0; i < 12; i++) {
    const t = i / 12, u = (i + 1) / 12
    for (let j = 0; j < 12; j++) {
      const a = bed(t, (j + 1) / 12), b = bed(u, (j + 1) / 12), c = bed(u, j / 12), e = bed(t, j / 12)
      m.quad(a, b, c, e, tint('#8f7656', 0.79 + 0.18 * (j % 4 !== 0) + 0.08 * rand()), 'ground', [a, b, c, e].map(p => [p[0], p[2]]))
      if (i === 0) face(e, a)
      if (i === 11) face(b, c)
    }
    const a = bed(t, 1), b = bed(u, 1)
    face(a, b)
    face(bed(u, 0), bed(t, 0))
  }
  for (const [lo, hi] of [[0.06, 0.42], [0.43, 0.95]]) {
    const a = bed(lo, 1), b = bed(hi, 1)
    m.beam([a[0], a[1] - 0.07, a[2]], [b[0], b[1] - 0.07, b[2]], 0.19, 0.085, '#8b795b', 'outsidewood')
    for (const t of [lo + 0.024, hi - 0.024]) {
      const [x, h, z] = bed(t, 1), v = z + 0.062
      m.rod([x, grade(x, v) - 0.065, v], [x + 0.015, h + 0.061, v], 0.040, '#887452', 'wood', 6, 0.033)
    }
  }
  for (const [row, count, start] of [[0.17, 9, 0.08], [0.50, 5, 0.13]]) for (let i = 0; i < count; i++) {
    const p = bed(start + i * 0.096, row + (rand() - 0.5) * 0.046)
    seedling(m, ...p, 0.10 + 0.068 * rand(), rand)
  }
  flag(m, grade, -0.99, 1.22, 0.56, 0.35, -0.07, '#a89d83')
  flag(m, grade, -0.30, 1.05, 0.66, 0.39, 0.06, '#b3a58a')
}

// The old wall catches soil and stones cleaned out of the seed drill. Its toes disappear into the grass.
function nurseryBank(m, grade) {
  const rand = random(5936)
  const sections = [[0.12, 0.15, 0.03], [0.61, 0.32, 0.09], [1.19, 0.37, 0.13], [1.74, 0.42, 0.15],
    [2.20, 0.69, 0.21], [2.72, 0.83, 0.24], [3.29, 0.67, 0.20], [3.78, 0.52, 0.16], [4.22, 0.14, 0.04]]
  const surface = (i, t, f) => {
    const a = sections[i], b = sections[i + 1], u = mix(a[0], b[0], t), reach = mix(a[1], b[1], t)
    const v = -0.184 - reach * f, h = mix(a[2], b[2], t) * (1 - f * f)
    return [u, grade(u, v) + h - 0.044 * f * f, v]
  }
  for (let i = 0; i + 1 < sections.length; i++) {
    for (let j = 0; j < 3; j++) {
      const f = j / 3, g = (j + 1) / 3, corners = [surface(i, 0, f), surface(i, 1, f), surface(i, 1, g), surface(i, 0, g)]
      const tone = t => blend('#796b50', '#929166', t * 0.83 + 0.10 * rand())
      m.quad(...corners, '#fff', 'ground', corners.map(p => [p[0], p[2]]), [tone(f), tone(f), tone(g), tone(g)])
    }
    const root = surface(i, 0.54, 0.36 + rand() * 0.32)
    if (i % 3 !== 1) {
      const n = 7, radius = 0.10 + 0.083 * rand(), h = 0.075 + 0.062 * rand(), turn = rand() * TAU
      const width = Math.min(radius * 0.75, -0.19 - root[2])
      const rim = Array.from({ length: n }, (_, k) => {
        const a = turn - k * TAU / n, r = radius * (0.76 + 0.30 * rand())
        return [root[0] + r * Math.cos(a), root[1] + h * (0.22 + rand() * 0.33), root[2] + width * (r / radius) * Math.sin(a)]
      })
      const tip = [root[0] - radius * 0.19, root[1] + h, root[2] + radius * 0.21]
      for (let k = 0; k < n; k++) {
        const a = rim[k], b = rim[(k + 1) % n], low = p => [p[0], grade(p[0], p[2]) - 0.035, p[2]]
        m.quad(low(a), low(b), b, a, '#8c866e', 'stone')
        m.tri(a, b, tip, k % 3 ? '#a49b80' : '#999a79', 'stone')
      }
    }
    if (i < 2 || i === 4) continue
    const [x, y, z] = surface(i, 0.78, 0.32), turn = rand() * TAU
    for (let k = 0; k < 8; k++) {
      const a = turn + 2.40 * k, dx = Math.cos(a), dz = Math.sin(a), spread = 0.19 + 0.29 * rand()
      const len = dz > 0 ? Math.min(spread, (-0.24 - z) / dz) : spread, lift = 0.20 + 0.15 * rand()
      const p = (t, wing) => [x + dx * len * t - dz * wing, y + lift * (Math.sin(t * 2.4) + t * 0.22) - Math.abs(wing) * 0.4,
        z + dz * len * t + dx * wing]
      const mid = p(0.58, 0), tip = p(1, 0)
      for (const s of [-1, 1]) {
        const l = p(0.27, s * 0.034), r = p(0.67, s * 0.047), color = s < 0 ? '#778b61' : '#657d58'
        m.quad(p(0, 0), l, r, mid, color, 'leaf')
        m.tri(mid, r, tip, color, 'leaf')
      }
    }
  }
}

function dryingStack(m, grade, x, z, length, tiers, rand) {
  const bearers = [x - length * 0.34, x + length * 0.34]
  const seat = Math.max(...bearers.flatMap(u => [-0.41, 0.41].map(v => grade(u, z + v)))) + 0.11
  for (const u of bearers) {
    for (const v of [-0.33, 0.33]) footing(m, grade, u, z + v, 0.24, 0.22, seat, '#8b8777')
    m.box(u, seat + 0.071, z, 0.16, 0.142, 0.99, '#79705c', 'outsidewood')
  }
  const colors = ['#a38a65', '#ad926b', '#907e62', '#b59b73']
  for (let layer = 0; layer < tiers; layer++) {
    const bottom = seat + 0.142 + layer * 0.108
    for (let i = 0; i < (layer === tiers - 1 ? 2 : 3); i++) {
      const w = length - rand() * 0.15, offset = (rand() - 0.5) * 0.11, v = z + (i - 1) * 0.29
      m.box(x + offset, bottom + 0.034, v, w, 0.068, 0.263, colors[Math.floor(rand() * 4)], 'outsidewood')
      m.box(x + offset + w / 2, bottom + 0.034, v, 0.008, 0.060, 0.248, '#c1a57b', 'wood')
    }
    if (layer < tiers - 1) for (const u of bearers)
      m.box(u, bottom + 0.088, z, 0.064, 0.040, 0.89, '#84765d', 'wood')
  }
}

function timberShed(m, grade) {
  const posts = [-2.05, -0.12, 1.66], back = -0.82, pitch = 0.265, frame = '#816c53'
  const high = Math.max(grade(posts[0], back), grade(posts[2], back)) + 2.50
  const roofY = v => high - (v - back) * pitch
  for (const v of [back, 0.80]) {
    const head = roofY(v) - 0.29
    m.box(0, head + 0.085, v, 4.47, 0.17, 0.15, '#85735a', 'outsidewood')
    for (const u of posts) {
      const foot = grade(u, v) + 0.14
      footing(m, grade, u, v, 0.34, 0.32, foot, '#9f9580')
      m.box(u, (foot + head) / 2, v, 0.15, head - foot, 0.15, frame, 'outsidewood')
    }
    for (const [u, reach] of [[posts[0], 0.43], [posts[2], -0.43]])
      m.beam([u, head - 0.44, v], [u + reach, head, v], 0.095, 0.090, frame, 'wood')
  }
  for (const u of [-2.23, -1.16, -0.12, 0.94, 2.23])
    m.beam([u, roofY(-1.09) - 0.057, -1.09], [u, roofY(1.11) - 0.057, 1.11], 0.102, 0.119, '#7c6e58', 'outsidewood')
  // Only the uphill half-bay is boarded against rain. Air can cross both piles.
  for (const h of [0.62, 1.53]) m.box(-1.085, h, back + 0.07, 2.06, 0.093, 0.077, frame, 'wood')
  for (let i = 0; i < 9; i++) {
    const u = -1.94 + i * 0.212, top = roofY(back) - 0.30 - (i % 3) * 0.021, base = grade(u, back) + 0.18 + (i % 4) * 0.023
    m.box(u, (base + top) / 2, back + 0.133, 0.156 + (i % 3) * 0.012, top - base, 0.051,
      i % 3 === 0 ? '#898672' : '#958671', 'outsidewood')
  }
  m.beam([-0.12, roofY(back) - 0.36, back], [posts[2], grade(posts[2], back) + 0.41, back], 0.084, 0.074, frame, 'wood')

  const roofBack = -1.13, roofLength = 2.28 * Math.hypot(1, pitch)
  m.at(0, roofY(roofBack), roofBack, 0, roof => {
    const seams = [-2.49, -1.62, -0.74, 0.16, 1.01, 1.84, 2.47]
    const zinc = ['#879083', '#8e9586', '#7d877b', '#93988a', '#818b7e', '#909386']
    roof.box(-0.01, 0.019, roofLength / 2, 4.96, 0.038, roofLength, '#776d59', 'outsidewood')
    for (let i = 1; i < seams.length; i++) {
      const left = seams[i - 1], right = seams[i], u = (left + right) / 2
      roof.box(u, 0.047, roofLength / 2, right - left - 0.009, 0.018, roofLength + 0.025, zinc[i - 1], 'zinc')
      if (i < seams.length - 1) roof.box(right, 0.072, roofLength / 2, 0.034, 0.044, roofLength, '#92998a', 'zinc')
    }
    roof.box(2.15, 0.065, roofLength - 0.45, 0.608, 0.014, 0.90, '#a18a72', 'zinc')
    roof.box(-0.01, -0.028, roofLength - 0.015, 5.00, 0.115, 0.075, '#8c7960', 'outsidewood')
  }, Math.atan(pitch))
  const rand = random(4639)
  dryingStack(m, grade, -0.74, 0.11, 2.52, 6, rand)
  dryingStack(m, grade, 1.31, -0.16, 1.36, 9, rand)
}

function sawbuck(m, grade) {
  const saddle = Math.max(grade(-0.57, -0.52), grade(0.57, -0.52)) + 0.61
  for (const u of [-0.57, 0.57]) {
    for (const s of [-1, 1]) {
      const tip = [u + s * 0.042, saddle + 0.32, s * 0.26]
      let v = -s * 0.52
      for (let i = 0; i < 3; i++) v = -s * (saddle - grade(u, v) + 0.05) * 0.26 / 0.32
      m.beam([tip[0], grade(tip[0], v) - 0.05, v], tip, 0.084, 0.094, '#97815e', 'outsidewood')
    }
    m.rod([u - 0.095, saddle, 0], [u + 0.095, saddle, 0], 0.028, '#666c60', 'iron', 7)
  }
  m.box(0, saddle - 0.20, 0.19, 1.27, 0.083, 0.072, '#827156', 'wood')
  const cy = saddle + 0.307, radius = 0.155
  m.rod([-1.11, cy, 0], [0.98, cy, 0], radius, '#776956', 'outsidewood', 10, 0.164)
  for (const [u, r] of [[-1.11, radius], [0.98, 0.164]]) m.at(u, cy, 0, 0, end => {
    end.disk(0, 0, 0, r * 0.98, 0.009, '#bf9d72', 'wood', 10)
    end.disk(0.008, u > 0 ? 0.006 : -0.006, 0.007, r * 0.66, 0.006, '#af8a63', 'wood', 9)
  }, 0, -Math.PI / 2)
  const rand = random(5901)
  // The pale fan below the cut feathers into the packed earth toward the carrier's path.
  const drift = a => 0.91 + 0.16 * Math.sin(3 * a - 0.4) + 0.10 * Math.cos(5 * a) - 0.13 * Math.sin(a)
  const dust = (x, z) => {
    const v = (z - 0.11) / 0.54, u = (x - 0.95) / 0.89 + v * 0.24
    return 0.096 * (1 - Math.min(1.32, Math.hypot(u, v) / drift(Math.atan2(v, u))))
  }
  const sawdust = (angle, reach) => {
    const r = reach * drift(angle), v = Math.sin(angle) * r, z = 0.11 + 0.54 * v, x = 0.95 + (r * Math.cos(angle) - v * 0.24) * 0.89
    return [x, grade(x, z) + dust(x, z), z]
  }
  for (let k = 0; k < 15; k++) {
    const a = -k * TAU / 15, b = -(k + 1) * TAU / 15, radii = t => [0.61 + 0.08 * Math.sin(t * 3), 1.23 + 0.07 * Math.cos(t * 5)]
    const [inA, outA] = radii(a), [inB, outB] = radii(b), left = sawdust(a, inA), right = sawdust(b, inB)
    const inner = [sawdust(0, 0), left, right], outer = [left, sawdust(a, outA), sawdust(b, outB), right]
    const mid = tint('#aa916c', 0.95 + 0.07 * rand()), edge = '#89846a'
    m.tri(...inner, '#fff', 'ground', inner.map(p => [p[0], p[2]]), ['#bca37a', mid, mid])
    m.quad(...outer, '#fff', 'ground', outer.map(p => [p[0], p[2]]), [mid, edge, edge, mid])
  }
  for (let i = 0; i < 30; i++) {
    const x = 0.88 + (rand() - 0.5) * 1.45, z = (rand() - 0.45) * 1.08
    const chip = (u, v) => [u, grade(u, v) + Math.max(0, dust(u, v)) + 0.019, v]
    m.tri(chip(x, z), chip(x + 0.026 + rand() * 0.075, z + 0.014), chip(x + 0.015, z - 0.027 - rand() * 0.032),
      i % 3 === 0 ? '#c1a378' : '#ad9268', 'outsidewood')
  }
}

function grapeLeaf(m, node, angle, length, drop, color) {
  const dx = Math.cos(angle), dz = Math.sin(angle)
  const p = (u, v) => [node[0] + length * (dx * u - dz * v),
    node[1] + length * (0.19 * Math.sin(Math.PI * u) - drop * u - 0.23 * Math.abs(v)),
    node[2] + length * (dz * u + dx * v)]
  const outline = [[0.11, 0], [-0.06, -0.38], [0.25, -0.34], [0.23, -0.63], [0.58, -0.43], [0.72, -0.48],
    [0.79, -0.23], [1, 0], [0.78, 0.23], [0.64, 0.50], [0.56, 0.41], [0.20, 0.59], [0.24, 0.33], [-0.06, 0.36]]
  const mid = p(0.42, 0)
  for (let i = 0; i < outline.length; i++)
    m.tri(mid, p(...outline[(i + 1) % outline.length]), p(...outline[i]), i < 7 ? color : tint(color, 0.85), 'leaf')
}

const between = (a, b, t) => a.map((value, k) => mix(value, b[k], t))

function grapes(m, node, rand) {
  const [x, y, z] = node
  m.rod(node, [x + 0.012, y - 0.13, z], 0.008, '#847954', 'wood', 5, 0.004)
  for (let j = 0; j < 13; j++) {
    const t = j / 13, a = j * 2.40, r = 0.016 + rand() * 0.004, spread = 0.043 * (1 - t)
    m.lathe(x + Math.cos(a) * spread, y - 0.077 - 0.092 * t, z + Math.sin(a) * spread,
      [[-r, 0], [-r * 0.63, r * 0.81], [0, r], [r * 0.66, r * 0.78], [r, 0]],
      j % 3 ? '#665c62' : '#86737a', 'leaf', 6)
  }
}

function trainedVine(m, grade) {
  const rand = random(7141), post = '#8e7c60', bark = '#71614c'
  const a = [-1.48, 2.17, -0.92], b = [1.07, 2.35, -1.06], c = [-1.54, 1.98, 0.77]
  for (const [u, v, top] of [[-1.54, -0.88, a], [1.01, -1.00, b], [-1.50, 0.69, c]]) {
    const foot = [u, grade(u, v) - 0.078, v], shoulder = between(foot, top, 0.85)
    m.rod(foot, top, 0.065, post, 'outsidewood', 7, 0.043)
    m.rod(shoulder, [top[0] + 0.095, top[1] + 0.065, top[2] + 0.05], 0.033, post, 'wood', 6, 0.019)
  }
  m.rod(a, b, 0.056, post, 'outsidewood', 7, 0.04)
  m.rod(c, a, 0.046, post, 'outsidewood', 7, 0.035)
  m.rod(c, b, 0.035, '#988569', 'outsidewood', 6, 0.026)
  for (const t of [0.24, 0.53, 0.78]) m.rod(between(a, b, t), between(c, b, t), 0.022, post, 'wood', 6, 0.016)
  const root = [-1.36, grade(-1.36, -1.10) - 0.06, -1.10], knee = [-1.56, 0.94, -0.94], fork = [-1.35, 1.50, -0.80]
  m.rod(root, knee, 0.087, bark, 'outsidewood', 8, 0.072)
  m.rod(knee, fork, 0.075, bark, 'outsidewood', 7, 0.053)
  m.rod(fork, a, 0.057, bark, 'outsidewood', 7, 0.043)
  const elbow = [-1.47, 1.70, -0.04]
  m.rod(fork, elbow, 0.042, bark, 'wood', 6, 0.031)
  m.rod(elbow, c, 0.031, bark, 'wood', 6, 0.019)
  let runner = c
  for (const [i, node] of [[-1.38, 1.83, 0.81], [-1.23, 1.62, 0.87], [-1.27, 1.37, 0.84], [-1.18, 1.23, 0.77]].entries()) {
    m.rod(runner, node, 0.014 - 0.002 * i, '#877854', 'wood', 5, 0.011 - 0.002 * i)
    grapeLeaf(m, node, 0.72 + i * 2.4, 0.21 - i * 0.014, 0.89, i % 2 ? '#879261' : '#75865b')
    runner = node
  }
  const cordon = t => {
    const p = between(a, b, t)
    return [p[0], p[1] + 0.056 + 0.045 * Math.sin(11 * t), p[2] + 0.05 * Math.sin(9 * t)]
  }
  const foliage = ['#77885c', '#879462', '#687f59', '#939b6a']
  let previous = a
  for (const [i, t] of [0.04, 0.15, 0.25, 0.37, 0.50, 0.64, 0.78, 0.93].entries()) {
    const stem = cordon(t), end = between(c, b, t)
    m.rod(previous, stem, 0.038 - 0.021 * t, bark, 'wood', 6, 0.035 - 0.021 * t)
    previous = stem
    end[0] += (rand() - 0.5) * 0.39
    end[1] -= 0.13 + (i % 3) * 0.10
    end[2] += i % 3 ? 0.29 : 0.52
    let joint = stem
    for (let j = 1; j <= 6; j++) {
      const f = j / 6, next = between(stem, end, f), arch = Math.sin(f * Math.PI)
      next[1] += arch * (0.24 + 0.06 * (i % 2))
      next[0] += arch * 0.15 * Math.cos(i * 2.4)
      m.rod(joint, next, 0.016 - 0.009 * f, '#887a54', 'wood', 5, 0.014 - 0.009 * f)
      for (const s of [-1, 1]) {
        const angle = (s < 0 ? Math.PI : 0) + (rand() - 0.5) * 1.35, petiole =
          [next[0] + Math.cos(angle) * 0.046, next[1] + 0.018, next[2] + Math.sin(angle) * 0.046]
        m.rod(next, petiole, 0.005, '#93885c', 'wood', 4)
        grapeLeaf(m, petiole, angle, 0.14 + 0.085 * rand(), 0.23 + 0.42 * f, foliage[Math.floor(rand() * 4)])
      }
      if ((i === 1 || i === 4) && j === 5) grapes(m, next, rand)
      joint = next
    }
  }
}

function dippingTrough(m, grade) {
  const outline = (w, d, chamfer) => [[-w + chamfer, d], [w - chamfer, d], [w, d - chamfer], [w, -d + chamfer],
    [w - chamfer, -d], [-w + chamfer, -d], [-w, -d + chamfer], [-w, d - chamfer]]
  const outside = outline(1.29, 0.54, 0.14), inside = outline(1.13, 0.391, 0.103)
  const rim = Math.max(...outside.map(p => grade(...p))) + 0.48
  const ring = (points, h) => points.map(([u, v]) => [u, h, v])
  const levels = [outside.map(([u, v]) => [u * 0.98, grade(u, v) - 0.095, v * 0.98]), ring(outside, rim - 0.065),
    ring(outline(1.27, 0.52, 0.14), rim), ring(inside, rim), ring(outline(1.09, 0.35, 0.10), rim - 0.32)]
  const stone = ['#a69c83', '#c0b497', '#c9bca1', '#918c78']
  for (let band = 0; band + 1 < levels.length; band++) for (let i = 0; i < outside.length; i++) {
    const j = (i + 1) % outside.length, low = levels[band], high = levels[band + 1]
    m.quad(low[i], low[j], high[j], high[i], tint(stone[band], i % 3 === 1 ? 0.95 : 1), 'stone')
  }
  const water = ring(outline(mix(1.13, 1.09, 0.375), mix(0.391, 0.35, 0.375), 0.102), rim - 0.12)
  for (const [polygon, color, kind] of [[levels[4], '#8f8974', 'stone'], [water, '#78958b', 'springWater']])
    for (let i = 1; i < polygon.length - 1; i++) m.tri(polygon[0], polygon[i], polygon[i + 1], color, kind,
      [polygon[0], polygon[i], polygon[i + 1]].map(p => [p[0], p[2]]))

  footing(m, grade, -0.69, -0.70, 0.77, 0.50, rim + 0.58, '#998e77')
  m.box(-0.69, rim + 0.62, -0.70, 0.84, 0.09, 0.57, '#b4a78c', 'stone')
  m.rod([-0.69, rim + 0.33, -0.48], [-0.69, rim + 0.33, -0.18], 0.032, '#687d71', 'iron', 8)
  m.rod([-0.69, rim + 0.33, -0.18], [-0.69, rim + 0.23, -0.16], 0.030, '#718074', 'iron', 8)
  m.rod([-0.69, rim + 0.33, -0.30], [-0.69, rim + 0.43, -0.30], 0.017, '#7f8268', 'brass', 7)
  m.box(-0.69, rim + 0.44, -0.30, 0.148, 0.026, 0.034, '#9e9472', 'brass')
  // The pail sits on two replaceable slats across the rim, above the waterline.
  for (const u of [0.82, 0.99]) m.box(u, rim + 0.025, 0, 0.13, 0.05, 1.15, '#938469', 'outsidewood')
  m.at(0.906, rim + 0.05, 0.11, -0.28, pail => {
    pail.lathe(0, 0, 0, [[0, 0.105], [0.20, 0.141], [0.24, 0.145], [0.249, 0.153], [0.26, 0.151],
      [0.26, 0.136], [0.238, 0.133], [0.018, 0.094], [0.018, 0]], '#949b8a', 'zinc', 12)
    const bail = t => [0.145 * Math.cos(t), 0.216 + 0.165 * Math.sin(t), 0.023 * Math.sin(t)]
    for (let i = 0; i < 8; i++) pail.rod(bail(i * Math.PI / 8), bail((i + 1) * Math.PI / 8), 0.008, '#6d7365', 'iron', 5)
  })
  for (const [u, v, w, d, skew, color] of [
    [0.73, 3.45, 0.84, 0.40, -0.10, '#aa9e84'], [0.78, 3.05, 0.88, 0.41, -0.07, '#b3a68c'],
    [0.86, 2.65, 0.86, 0.41, -0.05, '#a79c84'], [0.92, 2.24, 0.96, 0.42, 0.07, '#b6a98e'],
    [0.96, 1.83, 0.91, 0.41, 0.04, '#aa9e84'], [0.93, 1.43, 0.97, 0.40, 0.05, '#b3a48a'],
    [0.82, 1.04, 1.13, 0.39, 0.06, '#ada28b'], [0.64, 0.69, 1.30, 0.31, 0.04, '#b8ac92'],
  ]) flag(m, grade, u, v, w, d, skew, color)
  trainedVine(m, grade)
}

export function hillsideYards(m) {
  onSlope(m, -24.78, -43.90, 0.025, nursery)
  const [[ax, az], [bx, bz]] = nurseryWall
  onSlope(m, ax, az, Math.atan2(az - bz, bx - ax), nurseryBank)
  onSlope(m, 1.65, -32.03, -0.36, timberShed)
  onSlope(m, 6.02, -31.48, -0.54, sawbuck)
  onSlope(m, 12.90, -43.20, -1.50, dippingTrough)
}
