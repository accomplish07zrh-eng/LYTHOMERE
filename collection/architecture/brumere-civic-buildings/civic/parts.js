// Perimeter points run left to right across the street face, then around the back.
export function rectangle(left, right, back, front) {
  return [[left, front], [right, front], [right, back], [left, back]]
}

export function slab(m, outline, bottom, top, colour, kind = 'stone') {
  m.at(0, 0, 0, 0, a => a.extrusion(outline.map(([x, z]) => [x, -z]), bottom, top, colour, kind), -Math.PI / 2)
}

export function foundation(m, outline, floor = 0.12) {
  slab(m, outline, -1.06, floor - 0.13, '#988e79')
  slab(m, outline, floor - 0.13, floor, '#c5b89d')
}

// A wall written in this frame faces outwards, including on a clipped corner.
export function onEdge(m, [x, z], [xx, zz], draw) {
  const length = Math.hypot(xx - x, zz - z)
  m.at((x + xx) / 2, 0, (z + zz) / 2, Math.atan2(z - zz, xx - x), a => draw(a, length))
}

export function wall(m, left, right, bottom, top, front, colour, kind = 'plaster', depth = 0.16) {
  m.box((left + right) / 2, (bottom + top) / 2, front - depth / 2, right - left, top - bottom, depth, colour, kind)
}

export function steps(m, x, z, width, landing, count) {
  const base = -1.16
  for (let i = 0; i < count; i++) {
    const top = landing - (i + 1) * 0.15
    m.box(x, (top + base) / 2, z + (i + 0.5) * 0.24, width + i * 0.052, top - base, 0.24, '#bdb097', 'stone')
  }
}

const paneUV = [[0, 0], [1, 0], [1, 1], [0, 1]]
function pane(m, left, right, bottom, top, z, glass) {
  const points = [[left, bottom, z], [right, bottom, z], [right, top, z], [left, top, z]]
  const colour = glass === 'greenGlass' ? '#b1c5bc' : '#b3b8ad'
  m.quad(...points, colour, glass, paneUV)
  // The clear glass is already double-sided. Lit panes also face the room.
  if (glass !== 'greenGlass') m.quad(...points.reverse(), colour, glass, [...paneUV].reverse())
}

export function glazing(m, left, right, sill, head, z, bays, frame, glass = 'greenGlass', transomGlass = glass) {
  const width = right - left, pitch = width / bays, mid = (left + right) / 2
  const transom = sill + 0.72 * (head - sill)
  for (let i = 0; i < bays; i++) {
    const x = left + i * pitch
    if (transomGlass === glass) pane(m, x, x + pitch, sill, head, z, glass)
    else {
      pane(m, x, x + pitch, sill, transom, z, glass)
      pane(m, x, x + pitch, transom, head, z, transomGlass)
    }
  }
  for (let i = 0; i <= bays; i++)
    m.box(left + i * pitch, (sill + head) / 2, z, 0.052, head - sill, 0.078, frame, 'wood')
  for (const y of [sill, transom, head])
    m.box(mid, y, z + 0.014, width, 0.049, 0.078, frame, 'wood')
}

// Each bay has two masonry jambs, a sill and a lintel around an actual opening.
export function windowWall(m, width, bottom, top, z, { bays = 1, sill, head, fill = 0.72, lights = 2, colour, kind = 'plaster', frame, glass, transomGlass }) {
  const pitch = width / bays, jamb = pitch * (1 - fill) / 2
  for (let i = 0; i < bays; i++) {
    const left = -width / 2 + i * pitch, right = left + pitch
    const a = left + jamb, b = right - jamb
    wall(m, left, a, bottom, top, z, colour, kind)
    wall(m, b, right, bottom, top, z, colour, kind)
    wall(m, a, b, bottom, sill, z, colour, kind)
    wall(m, a, b, head, top, z, colour, kind)
    glazing(m, a, b, sill, head, z - 0.08, lights, frame, glass, transomGlass)
    m.box((a + b) / 2, sill - 0.045, z, b - a + 0.12, 0.09, 0.27, '#c9bba0', 'stone')
  }
}

export function door(m, x, bottom, z, width, height, frame, { double = false, open = 0, otherOpen = 0, glass = 'greenGlass' } = {}) {
  const stile = 0.07, clear = width - 2 * stile, leaf = double ? clear / 2 : clear
  for (const s of [-1, 1])
    m.box(x + s * (width - stile) / 2, bottom + height / 2, z - 0.06, stile, height, 0.18, frame, 'wood')
  m.box(x, bottom + height - 0.04, z - 0.06, width, 0.08, 0.18, frame, 'wood')
  for (let i = 0; i < (double ? 2 : 1); i++) {
    const dir = i === 0 ? 1 : -1
    m.at(x - dir * clear / 2, bottom, z - 0.105, i === 0 ? open : -otherOpen, a => {
      const centre = dir * leaf / 2, low = height * 0.36, head = height - 0.09
      a.box(centre, low / 2, 0, leaf, low, 0.074, frame, 'outsidewood')
      a.box(centre, low / 2 + 0.02, 0.045, leaf * 0.72, low * 0.61, 0.035, frame, 'wood')
      glazing(a, centre - leaf / 2 + 0.026, centre + leaf / 2 - 0.026, low, head, 0, 1, frame, glass)
      a.box(dir * (leaf - 0.083), low + 0.14, 0.059, 0.085, 0.038, 0.07, '#bda16b', 'brass')
    })
  }
}

// The visible soffit matters on open halls and galleries. Corners wind upwards.
export function roofPanel(m, a, b, c, d, colour, kind = 'roof', thickness = 0.10) {
  const top = [a, b, c, d], underside = top.map(([x, y, z]) => [x, y - thickness, z])
  m.quad(a, b, c, d, colour, kind)
  m.quad(...[...underside].reverse(), '#857761', 'wood')
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4
    m.quad(underside[i], underside[j], top[j], top[i], colour, kind)
  }
}

export function gableRoof(m, left, right, back, front, eave, ridge, colour, kind, gable, streetEnd = true) {
  const x = (left + right) / 2
  for (const [a, h, b, k] of [[left, eave, x, ridge], [x, ridge, right, eave]])
    roofPanel(m, [a, h, front], [b, k, front], [b, k, back], [a, h, back], colour, kind)
  const face = z => [[left, eave, z], [right, eave, z], [x, ridge, z]]
  if (streetEnd) m.tri(...face(front - 0.085), gable, 'plaster')
  m.tri(...face(back + 0.085).reverse(), gable, 'plaster')
  m.box(x, ridge, (front + back) / 2, 0.12, 0.095, front - back + 0.025, colour, 'zinc')
}

export function pendant(m, fixture, ceiling, shade, glow) {
  const [x, centre, z] = fixture.position, y = centre + 0.05
  m.rod([x, ceiling, z], [x, y + 0.16, z], 0.014, '#5c594d', 'iron', 5)
  m.lathe(x, y, z, [[0, 0.19], [0.055, 0.19], [0.16, 0.054], [0.19, 0.045]], shade, 'iron', 10)
  m.lathe(x, y, z, [[-0.12, 0.022], [-0.09, 0.085], [-0.035, 0.103], [0.025, 0.076]], '#f7ddb2', glow, 10)
}

export function worktable(m, x, floor, z, width, depth, height, colour = '#947452') {
  for (const side of [-1, 1]) for (const end of [-1, 1])
    m.box(x + side * (width / 2 - 0.10), floor + height / 2, z + end * (depth / 2 - 0.08), 0.09, height, 0.09, colour, 'wood')
  m.box(x, floor + height - 0.055, z, width, 0.11, depth, colour, 'wood')
}

export function lotPoint(l, x, y, z) {
  const c = Math.cos(l.angle), s = Math.sin(l.angle)
  return [l.x + c * x + s * z, l.y + y, l.z - s * x + c * z]
}
