import { cup, bookStack } from '../../../objects/brumere-everyday-objects/objects.js'
import { counterGlow, lantern, shadeLamp, wallGlow } from './lamplight.js'
import { signFace } from '../../../atmosphere/brumere-surface-finishes/surfaces.js'
import { door, foundation, glazing, onEdge, pendant, slab, steps, wall, windowWall, worktable } from './parts.js'

const render = '#d3ae91', limestone = '#cbbb9c', trim = '#555f52', iron = '#49564e'

function balcony(m, width, y) {
  slab(m, [[-width / 2, 0.12], [-width / 2 + 0.21, 0.59], [width / 2 - 0.21, 0.59], [width / 2, 0.12], [width / 2 - 0.03, -0.02], [-width / 2 + 0.03, -0.02]], y - 0.13, y, limestone)
  const rail = [[-width / 2 + 0.06, 0.04], [-width / 2 + 0.23, 0.54], [width / 2 - 0.23, 0.54], [width / 2 - 0.06, 0.04]]
  for (let i = 0; i < rail.length - 1; i++) {
    const [x, z] = rail[i], [xx, zz] = rail[i + 1]
    for (const h of [0.19, 0.66]) m.rod([x, y + h, z], [xx, y + h, zz], 0.027, iron, 'iron', 6)
    const count = Math.ceil(Math.hypot(xx - x, zz - z) / 0.18)
    for (let j = 0; j <= count; j++) {
      if (i > 0 && j === 0) continue
      const u = x + (xx - x) * j / count, v = z + (zz - z) * j / count
      m.rod([u, y, v], [u, y + 0.67, v], 0.017, iron, 'iron', 5)
    }
  }
  for (const s of [-1, 1])
    m.beam([s * width * 0.30, y - 0.50, 0], [s * width * 0.30, y - 0.11, 0.46], 0.09, 0.09, trim, 'wood')
}

// Separate rooms behind the clear sash. The hems hang off-centre so the side reveals,
// sill objects and far wall move past one another as the viewer rounds the corner.
function guestRecess(m, width, bottom, sill, head, variant, bedside) {
  const depth = bedside ? 1.52 : 0.66, back = -depth, height = head - sill
  const paper = ['#bda68b', '#a6a29a', '#bfa58e', '#8b9993'][variant]
  wall(m, -width * 0.58, width * 0.58, bottom, head + 0.08, back, paper, 'inner', 0.045)
  for (const s of [-1, 1]) m.box(s * (width / 2 + 0.03), (bottom + head) / 2, (back - 0.13) / 2,
    0.064, head - bottom, depth - 0.13, paper, 'inner')
  const side = bedside || variant % 2 === 0 ? 1 : -1
  const cloth = ['#ba9d85', '#83968b', '#d1bb97', '#9c9a88'][variant]
  const spread = width * (bedside ? 0.24 : [0.34, 0.58, 0.25, 0.68][variant])
  const outer = side * width * 0.51
  for (let i = 0; i < 4; i++) {
    const fold = j => {
      const k = j / 4, z = -0.21 - 0.039 * (j % 2)
      return [[outer - side * spread * k, head - 0.014, z],
        [outer - side * spread * k * 0.81, sill + height * (0.08 + 0.08 * k) + (j % 2) * 0.024, z - 0.036]]
    }
    const [a, b] = fold(i), [c, d] = fold(i + 1)
    m.quad(b, d, c, a, i % 2 ? cloth : paper, 'cloth')
  }
  m.rod([-width / 2, head - 0.01, -0.21], [width / 2, head - 0.01, -0.21], 0.018, trim, 'brass', 6)
  if (bedside) {
    worktable(m, -0.21, bottom, -0.41, 0.65, 0.41, 0.57, '#836850')
    m.box(0.45, bottom + 0.25, -0.87, 0.62, 0.33, 1.23, '#876d55', 'wood')
    m.box(0.45, bottom + 0.47, -0.87, 0.64, 0.15, 1.24, '#c0ac92', 'cloth')
    m.box(0.45, bottom + 0.57, -1.30, 0.50, 0.11, 0.26, '#e6d9bd', 'cloth')
    m.box(0.45, bottom + 0.55, -0.56, 0.65, 0.06, 0.51, '#8d7164', 'cloth')
    wallGlow(m, -0.09, sill + 0.52, back, width * 0.73, height * 0.86, '#ba8660')
  } else if (variant === 0 || variant === 2) {
    // A borrowed strip of light between shutters, well behind the front glass.
    const u = -side * width * 0.18, v = sill + height * 0.52, half = width * 0.11
    m.quad([u - half, v - 0.18, back + 0.015], [u + half, v - 0.18, back + 0.015],
      [u + half, v + 0.20, back + 0.015], [u - half, v + 0.20, back + 0.015], '#c2a280', variant === 2 ? 'lit2' : 'lit1')
    m.box(u + half * 0.32, v, back + 0.032, 0.038, 0.40, 0.034, '#8d7865', 'wood')
    m.box(u, sill - 0.03, -0.24, width * 0.78, 0.075, 0.32, '#92765b', 'wood')
    cup(m, u, sill + 0.008, -0.23, 0.87)
  } else if (variant === 3) {
    for (const h of [0.66, 0.77, 0.88])
      m.box(0, sill + height * h, -0.32, width - 0.025, 0.066, 0.07, '#7e8171', 'wood')
  }
}

function travelCase(m, x, y, z) {
  m.at(x, y, z, -0.17, a => {
    a.box(0, 0.18, 0, 0.54, 0.36, 0.23, '#a47650', 'inner')
    for (const s of [-1, 1]) a.box(s * 0.165, 0.185, 0, 0.047, 0.37, 0.245, '#725541', 'cloth')
    a.ring(0, 0.375, 0, 0.073, 0.052, 0.031, '#a48c64', 'brass', 8)
    a.box(0.16, 0.22, 0.13, 0.065, 0.062, 0.018, '#c5ab7d', 'brass')
  })
}

function mansard(m, plan, eave) {
  const shrink = (sx, sz) => plan.map(([x, z]) => [x * sx, z * sz])
  const lower = shrink(1.045, 1.045), knee = shrink(0.78, 0.73), crown = shrink(0.48, 0.40)
  const point = (ring, i, y) => [ring[i][0], y, ring[i][1]]
  for (let i = 0; i < plan.length; i++) {
    const j = (i + 1) % plan.length
    for (const [low, a, high, b, colour, kind] of [
      [lower, eave, knee, eave + 1.20, '#575b61', 'roof'],
      [knee, eave + 1.20, crown, eave + 1.57, '#78827d', 'zinc'],
    ]) m.quad(point(low, i, a), point(low, j, a), point(high, j, b), point(high, i, b), colour, kind)
    m.beam(point(lower, i, eave), point(knee, i, eave + 1.20), 0.068, 0.068, '#797e79', 'zinc')
  }
  slab(m, crown, eave + 1.54, eave + 1.60, '#7b847d', 'zinc')
}

function lookout(m, x, z, base, radius) {
  const roof = '#537c74', foot = base + 0.82
  m.at(x, 0, z, Math.PI / 8, a => {
    const corners = Array.from({ length: 8 }, (_, i) => {
      const t = -i * Math.PI / 4
      return [radius * Math.sin(t), radius * Math.cos(t)]
    }).reverse()
    // The octagon has its own drum; the main mansard dies into it at the corner.
    slab(a, corners, base - 0.09, foot, render, 'plaster')
    corners.forEach((p, i) => onEdge(a, p, corners[(i + 1) % 8], (b, span) => {
      wall(b, -span / 2, span / 2, foot + 0.62, foot + 0.71, 0, trim, 'wood')
      glazing(b, -span / 2 + 0.035, span / 2 - 0.035, foot, foot + 0.62, -0.035, 1, trim)
      if (i % 3 === 1) wall(b, -span * 0.34, span * 0.23, foot + 0.26, foot + 0.61, -0.19, '#bda988', 'cloth', 0.025)
      b.box(-span / 2, foot + 0.31, 0, 0.08, 0.67, 0.10, limestone, 'stone')
    }))
    a.lathe(0, foot + 0.67, 0, [[0, radius * 1.16], [0.12, radius * 1.17], [0.28, radius * 0.93],
      [0.63, radius * 0.63], [1.06, radius * 0.30], [1.31, radius * 0.13], [1.36, 0.06]], roof, 'zinc', 8)
    a.rod([0, foot + 1.99, 0], [0, foot + 2.38, 0], 0.028, '#a88e5f', 'brass', 7)
    a.tri([0, foot + 2.27, 0], [0.31, foot + 2.35, 0], [0, foot + 2.38, 0], '#ac976b', 'linen')
  })
}

export function cornerInn(m, { w = 6.5, d = 5, id = 0 }, ledger, { lights }) {
  const x = w / 2 - 0.10, z = d / 2 - 0.10, cut = Math.min(w * 0.34, d * 0.45)
  const plan = [[-x, z], [x - cut, z], [x, z - cut], [x, -z], [-x, -z]]
  const levels = [0.12, 2.45, 4.41, 6.37]
  foundation(m, plan)
  for (const y of levels.slice(1)) {
    const ledge = plan.map(([u, v]) => [u * 1.021, v * 1.025])
    slab(m, ledge, y - 0.13, y, limestone)
  }
  plan.forEach((pt, edge) => onEdge(m, pt, plan[(edge + 1) % plan.length], (a, span) => {
    const half = span / 2
    for (let storey = 0; storey < 3; storey++) {
      const bottom = levels[storey], top = levels[storey + 1] - 0.13
      if (edge === 1 && storey < 2) {
        const entry = Math.min(span - 0.32, storey ? 1.14 : 1.34)
        const height = storey ? 1.67 : 1.91, recess = storey ? 0.045 : 0.32
        wall(a, -half, -entry / 2, bottom, top, 0, render, 'plaster', recess + 0.16)
        wall(a, entry / 2, half, bottom, top, 0, render, 'plaster', recess + 0.16)
        wall(a, -entry / 2, entry / 2, bottom + height, top, 0, limestone, 'stone', recess + 0.16)
        door(a, 0, bottom, -recess, entry, height, trim, { double: true, open: storey ? 0.56 : 0.92, otherOpen: storey ? 0 : 0.62 })
        if (storey) {
          balcony(a, span * 0.93, bottom)
          travelCase(a, Math.min(0.83, span * 0.26), bottom, 0.22)
          a.box(-0.63, bottom + 0.52, 0.55, 0.36, 0.33, 0.055, '#a77160', 'cloth')
          a.box(-0.63, bottom + 0.40, 0.58, 0.36, 0.036, 0.014, '#d8c5a1', 'cloth')
        } else {
          a.beam([-0.86, 2.20, -0.015], [-0.86, 2.20, 0.17], 0.051, 0.052, iron, 'iron')
          steps(a, 0, 0, entry + 0.21, bottom, 6)
          signFace(a, 0, top - 0.135, 0.045, Math.min(1.66, span - 0.16), 0.25, 3)
        }
      } else {
        const bays = edge === 1 || span < 3.55 ? 1 : 2
        const sill = bottom + (storey ? 0.46 : 0.53), head = top - 0.19, fill = storey ? 0.57 : 0.78
        windowWall(a, span, bottom, top, 0, { bays, sill, head, lights: 2, fill, colour: render, frame: trim })
        if (storey) for (let i = 0; i < bays; i++) {
          const pitch = span / bays, u = -span / 2 + (i + 0.5) * pitch
          a.at(u, 0, 0, 0, b => guestRecess(b, pitch * fill, bottom, sill, head, (id + edge + storey + i) % 4, edge === 1))
        }
      }
    }
    const capital = 0.16
    for (const side of [-1, 1]) {
      a.box(side * (half - capital / 2), 1.19, 0.024, capital, 2.12, 0.13, limestone, 'stone')
      a.box(side * (half - capital / 2), 2.24, 0.025, capital + 0.07, 0.14, 0.18, limestone, 'stone')
    }
  }))
  const deskX = -cut / 2, deskW = (2 * x - cut) * 0.63, deskZ = z - 0.65
  worktable(m, deskX, levels[0], deskZ, deskW, 0.61, 0.80, '#826650')
  m.box(deskX, 0.51, deskZ + 0.24, deskW - 0.12, 0.61, 0.085, '#926f56', 'outsidewood')
  bookStack(m, deskX - deskW * 0.24, 0.92, deskZ, 2)
  m.lathe(deskX + deskW * 0.26, 0.92, deskZ, [[0, 0.104], [0.028, 0.11], [0.076, 0.082], [0.096, 0.032], [0.13, 0.026]], '#ba9b62', 'brass', 10)
  const keys = Math.min(1.06, deskW * 0.62)
  m.box(deskX, 1.13, deskZ - 0.73, keys + 0.19, 2.02, 0.12, '#af967a', 'wood')
  m.box(deskX, 1.65, deskZ - 0.64, keys, 0.56, 0.08, trim, 'wood')
  for (let i = 0; i < 4; i++) {
    const peg = deskX + (i - 1.5) * keys * 0.22
    m.ring(peg, 1.74, deskZ - 0.584, 0.042, 0.024, 0.022, '#c2a574', 'brass', 8)
    m.box(peg, 1.66, deskZ - 0.584, 0.023, 0.10, 0.024, '#c2a574', 'brass')
  }
  const [deskLamp, doorLamp, roomLamp] = lights
  pendant(m, deskLamp, levels[1] - 0.13, trim, 'lit1')
  lantern(m, doorLamp, 2.20, iron, 0.87)
  shadeLamp(m, roomLamp, levels[2] + 0.57, '#906e54')
  counterGlow(m, deskX, 0.92, deskZ, deskW * 0.80, 0.58)
  wallGlow(m, deskX, 1.64, deskZ - 0.60, keys * 0.90, 0.51)
  mansard(m, plan, levels[3])
  lookout(m, x - cut * 0.79, z - cut * 0.79, levels[3] + 0.36, Math.min(0.81, cut * 0.41))
}
