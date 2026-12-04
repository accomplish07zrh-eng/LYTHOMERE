import * as T from 'three'
import { TAU, random } from '../../objects/brumere-everyday-objects/model.js'

// Two broadleaf shoots above, a needled twig and a trailing willow switch below.
// The base of every painted stem is at the bottom of its tile.
export function leafTexture(blossom = false, atlas = false) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = atlas ? 256 : 128
  const g = canvas.getContext('2d'), r = random(blossom ? 2194 : 6782)
  function stem(x, y, a, length, width) {
    g.beginPath()
    g.moveTo(x, y)
    g.lineTo(x + Math.sin(a) * length, y - Math.cos(a) * length)
    g.lineWidth = width
    g.strokeStyle = blossom ? '#66584c' : '#8c8c77'
    g.stroke()
  }
  function blade(x, y, a, length, width, tone) {
    g.save()
    g.translate(x, y)
    g.rotate(a)
    g.fillStyle = tone
    g.beginPath()
    g.moveTo(0, 0)
    g.quadraticCurveTo(-width, -length * 0.37, 1, -length)
    g.quadraticCurveTo(width * 1.15, -length * 0.53, 0, 0)
    g.fill()
    g.restore()
  }
  function flower(x, y, scale) {
    const turn = r() * TAU
    for (let k = 0; k < 5; k++) {
      const a = turn + k * TAU / 5
      g.fillStyle = k % 2 ? '#e1beb4' : '#ebd8c5'
      g.beginPath()
      g.ellipse(x + Math.sin(a) * scale, y - Math.cos(a) * scale, scale * 0.86, scale * 1.16, a, 0, TAU)
      g.fill()
    }
    g.fillStyle = '#b5a77d'
    g.fillRect(x - 1, y - 1, 2.2, 2.2)
  }
  for (let tile = 0; tile < (atlas ? 4 : 1); tile++) {
    g.save()
    g.translate((tile % 2) * 128, Math.floor(tile / 2) * 128)
    g.beginPath()
    g.rect(2, 2, 124, 124)
    g.clip()
    g.translate(62, 124)
    const lean = tile % 2 ? -0.11 : 0.09
    if (tile === 3) {
      stem(0, 0, lean, 110, 2)
      for (let j = 0; j < 17; j++) {
        const t = (j + 0.4) / 17, side = j % 2 ? 1 : -1, y = -107 * t,
          a = lean + side * (0.44 + r() * 0.80), length = (22 + r() * 15) * (1 - 0.53 * t),
          gray = 156 + Math.round(r() * 94)
        blade(-y * Math.sin(lean), y, a, length, 6.1, `rgb(${gray * 0.97},${gray},${gray * 0.88})`)
      }
      g.restore()
      continue
    }
    const pine = tile === 2, fine = tile === 1
    function shoot(x, y, a, len) {
      stem(x, y, a, len, pine ? 2 : 1.8)
      const count = pine ? 20 : 9
      for (let j = 0; j < count; j++) {
        const t = (j + 0.4) / count,
          xx = x + Math.sin(a) * len * t, yy = y - Math.cos(a) * len * t
        const side = j % 2 ? 1 : -1,
          angle = a + side * (0.48 + r() * (pine ? 0.42 : 0.75)),
          length = (pine ? 11 : fine ? 20 : 17) * (1.15 - 0.35 * t) * (0.83 + r() * 0.56),
          width = (pine ? 3.9 : fine ? 8.4 : 11.5) * (0.81 + r() * 0.42),
          gray = Math.round(150 + r() * 100)
        const tone = blossom
          ? `rgb(${gray * 0.37},${gray * 0.46},${gray * 0.32})`
          : `rgb(${gray * 0.96},${gray},${gray * (fine ? 0.90 : 0.94)})`
        blade(xx, yy, angle, length, width, tone)
        if (blossom && tile < 2 && j % (tile === 0 ? 2 : 5) === 1)
          flower(xx + Math.sin(angle) * length * 0.76, yy - Math.cos(angle) * length * 0.76, (tile === 0 ? 4.4 : 2.3) + r() * 1.6)
      }
    }
    stem(0, 0, lean, 106, 2)
    const count = pine ? 12 : 8
    for (let j = 0; j < count; j++) {
      const t = (j + 0.35) / count, side = j % 2 ? 1 : -1,
        angle = lean + side * (0.62 + 0.5 * Math.sin(t * Math.PI) + (r() - 0.5) * 0.24),
        len = (22 + 31 * Math.sin((0.14 + 0.78 * t) * Math.PI)) * (1 - 0.31 * t)
      shoot(Math.sin(lean) * 96 * t, -96 * t, angle, len)
    }
    shoot(Math.sin(lean) * 77, -77, lean, 32)
    g.restore()
  }
  // Unfiltered needles occupy only part of a texel. Preserve their coverage
  // in the small mip levels so alpha testing still leaves a wooded silhouette.
  const map = new T.CanvasTexture(canvas)
  map.mipmaps = [canvas]
  let source = g.getImageData(0, 0, canvas.width, canvas.height).data
  for (let side = canvas.width / 2; side >= 1; side /= 2) {
    const level = document.createElement('canvas')
    level.width = level.height = side
    const ctx = level.getContext('2d'), image = ctx.createImageData(side, side), pixels = image.data,
      rowStride = side * 8, gain = side < 64 ? 1.09 : 1
    for (let y = 0; y < side; y++) {
      for (let x = 0; x < side; x++) {
        const i = (y * side + x) * 4, a = 2 * y * rowStride + x * 8, b = a + 4,
          c = a + rowStride, d = c + 4,
          wa = source[a + 3], wb = source[b + 3], wc = source[c + 3], wd = source[d + 3],
          alpha = wa + wb + wc + wd
        if (alpha === 0) continue
        for (let channel = 0; channel < 3; channel++)
          pixels[i + channel] = (source[a + channel] * wa + source[b + channel] * wb +
            source[c + channel] * wc + source[d + channel] * wd) / alpha
        pixels[i + 3] = alpha * gain / 4
      }
    }
    ctx.putImageData(image, 0, 0)
    source = pixels
    map.mipmaps.push(level)
  }
  map.generateMipmaps = false
  map.anisotropy = 4
  return map
}

// A bough grows along local +X. Each strip carries a whole painted shoot.
export function leafBough(kind = 'broadleaf') {
  const positions = [], normals = [], colors = [], uv = [], indices = [],
    r = random(kind === 'pine' ? 8746 : 3183)
  function strip(base, tip, width, arch, tile, shade) {
    const dx = tip[0] - base[0], dz = tip[2] - base[2],
      horizontal = Math.hypot(dx, dz), alongX = dx / horizontal, alongZ = dz / horizontal,
      roll = (r() - 0.5) * 1.55, across = Math.cos(roll) * width,
      wx = -alongZ * across, wy = Math.sin(roll) * width, wz = alongX * across,
      sky = tile === 3 ? 0.11 + r() * 0.16 : tile === 2 ? 0.38 + r() * 0.31 : 0.33 + r() * 0.33,
      u = (tile % 2) * 0.5, v = tile < 2 ? 0.5 : 0, spans = arch ? 2 : 1
    for (let j = 0; j <= spans; j++) {
      const t = j / spans, row = positions.length / 3, x = base[0] + dx * t,
        y = base[1] + (tip[1] - base[1]) * t + (t === 0.5 ? arch : 0), z = base[2] + dz * t,
        light = shade * (0.82 + 0.23 * t), rise = sky + t * (tile === 3 ? 0.04 : 0.16),
        outward = Math.sqrt(1 - rise * rise), spread = 0.74 + 0.26 * t
      for (const side of [-1, 1]) {
        positions.push(x + side * wx * spread, y + side * wy * spread, z + side * wz * spread)
        normals.push(alongX * outward, rise, alongZ * outward)
        colors.push(light * (0.90 + 0.14 * t), light, light * (1.02 - 0.12 * t))
        uv.push(u + (side < 0 ? 0 : 0.5), v + t * 0.5)
      }
      if (j > 0) indices.push(row - 2, row, row - 1, row - 1, row, row + 1)
    }
  }
  if (kind === 'pine') {
    strip([0, 0, 0], [1.12, 0.33, 0.03], 0.21, -0.086, 2, 0.82)
    for (let j = 0; j < 8; j++) {
      const t = (j + 0.25) / 8, side = j % 2 ? 1 : -1,
        x = t * 0.78, y = 0.24 * t - 0.09 * Math.sin(Math.PI * t),
        spread = side * (0.20 + 0.26 * Math.sin((0.14 + t * 0.74) * Math.PI)),
        tip = [x + 0.32 + r() * 0.12, y + 0.12 + r() * 0.15, spread]
      strip([x, y, 0], tip, 0.20 + r() * 0.055, j < 4 ? -0.058 : 0, 2, 0.77 + r() * 0.25)
      strip([x + 0.14, y + 0.022, spread * 0.33],
        [tip[0] + 0.05, tip[1] - 0.075 + r() * 0.12, spread * 1.19], 0.155, 0, 2, 0.87 + r() * 0.20)
    }
  } else {
    const willow = kind === 'willow'
    strip([0, 0, 0], [0.75, 0.33, 0.04], 0.28, 0.055, 0, 0.79)
    strip([0.34, 0.15, 0.02], [1.12, willow ? 0.60 : 0.71, -0.025], 0.23, 0.06, 1, 0.96)
    for (const side of [-1, 1]) {
      const start = [0.15, 0.11, side * 0.032], tip = [0.77, willow ? 0.41 : 0.59, side * 0.37]
      strip(start, tip, willow ? 0.27 : 0.24, 0.053, 0, 0.77)
    }
    for (let j = 0; j < 8; j++) {
      const t = (j + 0.2) / 8, side = j % 2 ? 1 : -1, x = 0.05 + 0.58 * t,
        y = 0.04 + 0.29 * t, spread = side * (0.27 + 0.25 * Math.sin((0.09 + t * 0.8) * Math.PI)),
        tip = [x + 0.29 + r() * 0.12, y + 0.18 + r() * 0.21, spread * (0.78 + r() * 0.22)],
        elbow = [x + (tip[0] - x) * 0.43, y + (tip[1] - y) * 0.50, tip[2] * 0.45],
        upper = [tip[0] + (0.07 + r() * 0.13), tip[1] + 0.13 + r() * (willow ? 0.13 : 0.24), tip[2] * 0.72],
        outer = [tip[0] - 0.13 + r() * 0.14, tip[1] - 0.05 + r() * 0.11, spread * 1.19]
      strip([x, y, 0], tip, 0.24 + r() * 0.064, j % 2 ? 0 : 0.054, j % 2, 0.76 + r() * 0.18)
      strip(elbow, upper, 0.20 + r() * 0.096, 0, 1, 0.88 + r() * 0.18)
      strip(elbow, outer, 0.20 + r() * 0.069, 0, j % 2, 0.83 + r() * 0.17)
      if (willow) {
        strip(outer, [outer[0] + 0.12, outer[1] - 0.69 - r() * 0.46, outer[2] + side * 0.14],
          0.185 + r() * 0.045, 0.082, 3, 0.84 + r() * 0.15)
        if (j % 3 !== 2)
          strip(tip, [tip[0] + 0.25, tip[1] - 0.43 - r() * 0.36, tip[2] + side * 0.10],
            0.15, 0, 3, 0.91 + r() * 0.12)
      }
    }
  }
  const geometry = new T.BufferGeometry()
  geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3))
  geometry.setAttribute('normal', new T.Float32BufferAttribute(normals, 3))
  geometry.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  geometry.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  geometry.setIndex(indices)
  return geometry
}

export function meadowTuft() {
  const p = [], n = [], c = [], indices = [], r = random(664)
  for (let j = 0; j < 12; j++) {
    const a = r() * TAU, dx = Math.cos(a), dz = Math.sin(a), w = 0.028 + r() * 0.029,
      x = (r() - 0.5) * 0.32, z = (r() - 0.5) * 0.32, height = 0.15 + r() * 0.47,
      lean = 0.22 + r() * 0.33, first = p.length / 3
    for (const [reach, y, side] of [[0, 0, -1], [0, 0, 1], [lean * 0.44, height * 0.64, -0.85],
      [lean * 0.44, height * 0.64, 0.85], [lean, height, 0]]) {
      p.push(x + dx * reach - dz * side * w, y, z + dz * reach + dx * side * w)
      n.push(dx * 0.42, 0.91, dz * 0.42)
      const t = y / height, light = 0.57 + 0.48 * t
      c.push(light * (0.90 + t * 0.19), light, light * (0.87 - t * 0.12))
    }
    indices.push(first, first + 2, first + 1, first + 1, first + 2, first + 3, first + 2, first + 4, first + 3)
  }
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(p, 3))
  g.setAttribute('normal', new T.Float32BufferAttribute(n, 3))
  g.setAttribute('color', new T.Float32BufferAttribute(c, 3))
  g.setIndex(indices)
  return g
}
