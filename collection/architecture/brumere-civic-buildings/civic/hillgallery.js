import { bench, chair } from '../../../objects/brumere-everyday-objects/objects.js'
import { civicAnchors } from './fixtures.js'
import { ceramic, dryingLine, etchingPress, piercedClay, printRack, proofCase } from './gallery-exhibits.js'
import { galleryPlan } from './gallery-plan.js'
import {
  colonnade,
  edgeDepth,
  lanternRoof,
  rail,
  studioEnd,
  studioFace,
  upperEnd,
  upperFace,
} from './gallery-shell.js'
import { counterGlow, lantern, shadeLamp } from './lamplight.js'
import { rectangle, slab, worktable } from './parts.js'

const stone = '#c6b89b',
  tile = '#b48b70',
  oak = '#997956',
  metal = '#60756a'

function levels(m, p) {
  const { w, d, end, entry, floor, upper, court, backWall, west, stairTop, well } = p
  const apron = [
    [-end, d * 0.36],
    [-w * 0.36, d / 2 - 0.054],
    [w * 0.31, d / 2 - 0.054],
    [end, d * 0.36],
    [end, d * 0.12],
    [-end, d * 0.12],
  ]
  slab(m, apron, -0.15, court, '#bfb79d', 'pave')
  const front = [
    [-end, d * 0.255],
    [-w * 0.34, d * 0.37],
    [entry - 0.94, d * 0.345],
    [entry + 0.94, d * 0.345],
    [w * 0.32, d * 0.335],
    [end, d * 0.24],
  ]
  const footprint = [...front, [end, backWall - 0.075], [-end, backWall - 0.075]]
  slab(m, footprint, -0.83, floor - 0.095, '#a29881', 'stone')
  slab(m, footprint, floor - 0.095, floor, stone, 'pave')
  // Two low treads at the rear studio also meet the existing podium inside the parcel.
  for (let i = 0; i < 2; i++) {
    const h = floor - (i + 1) * 0.155
    m.box(
      p.rearEntry,
      (h - 0.09) / 2,
      backWall - 0.075 - (i + 0.5) * 0.195,
      1.29 + i * 0.1,
      h + 0.09,
      0.195,
      stone,
      'stone',
    )
  }
  function deckSlice(a, b, back, frontEdge) {
    const path = [
      [a, edgeDepth(frontEdge, a)],
      ...frontEdge.filter(([x]) => x > a && x < b),
      [b, edgeDepth(frontEdge, b)],
      [b, back],
      [a, back],
    ]
    slab(m, path, upper - 0.16, upper, '#bdab8c', 'stone')
  }
  const back = -d * 0.468
  deckSlice(west, well.left, back, p.lip)
  deckSlice(well.right, end, back, p.lip)
  slab(m, rectangle(well.left, well.right, back, well.back), upper - 0.16, upper, '#b9a98b', 'stone')
  slab(m, rectangle(-end, west, backWall - 0.06, stairTop), upper - 0.16, upper, stone, 'stone')
  for (const x of [well.left, well.right]) rail(m, [x, upper, well.back], [x, upper, well.front])
  rail(m, [well.left, upper, well.back], [well.right, upper, well.back])
  rail(m, [-end + 0.03, upper, backWall - 0.06], [west, upper, backWall - 0.06])
  rail(m, [west, upper, backWall - 0.06], [west, upper, back])
  rail(m, [west, upper, back], [end, upper, back])
  rail(m, [end, upper, back], [end, upper, p.stations.at(-1).back])
}

function frontBridge(m, { well, upper, lip }) {
  const { left, right, front } = well
  const edge = [
    [left, edgeDepth(lip, left)],
    ...lip.filter(([x]) => x > left && x < right),
    [right, edgeDepth(lip, right)],
  ]
  slab(m, [...edge, [right, front], [left, front]], upper - 0.16, upper, '#bdab8c', 'stone')
  rail(m, [left, upper, front], [right, upper, front])
}

function publicStair(m, { west, end, floor, upper, stairTop, stairFoot }) {
  const width = west + end - 0.07,
    x = (west - end) / 2,
    count = 15
  const tread = (stairFoot - stairTop) / count,
    rise = (upper - floor) / count
  for (let i = 0; i < count; i++) {
    const y = upper - (i + 1) * rise,
      z = stairTop + (i + 0.5) * tread
    m.box(x, y - 0.045, z, width, 0.09, tread + 0.012, '#ac9372', 'outsidewood')
    m.box(x, y + rise / 2 - 0.042, z - tread / 2, width - 0.026, rise - 0.05, 0.044, '#8c775e', 'wood')
  }
  for (const side of [-1, 1]) {
    const u = x + side * (width / 2 - 0.06)
    m.beam([u, upper - 0.18, stairTop], [u, floor - 0.13, stairFoot], 0.1, 0.15, oak, 'wood')
    rail(m, [u, upper, stairTop], [u, floor, stairFoot])
  }
  m.box(x, upper - 0.2, stairTop - 0.025, width, 0.24, 0.14, oak, 'wood')
  for (const u of [x - width * 0.39, x + width * 0.39])
    m.beam([u, floor, stairTop - 0.2], [u, upper - 0.18, stairTop - 0.2], 0.13, 0.15, oak, 'wood')
}

function pottersStudio(m, p) {
  const { w, d, floor, clayX, clayZ, frontWall, backWall } = p
  const y = floor + 0.61
  m.at(clayX, floor, clayZ, -0.12, (a) => {
    slab(
      a,
      [
        [-0.74, 0.17],
        [-0.55, 0.38],
        [0.68, 0.3],
        [0.76, -0.25],
        [-0.68, -0.31],
      ],
      0,
      0.53,
      '#aa8266',
      'brick',
    )
    slab(
      a,
      [
        [-0.78, 0.18],
        [-0.57, 0.41],
        [0.71, 0.33],
        [0.8, -0.28],
        [-0.7, -0.34],
      ],
      0.53,
      0.61,
      stone,
    )
    ceramic(a, -0.26, 0.61, 0.05, 0.25, 0.66, '#668e84')
    ceramic(a, 0.34, 0.61, 0.01, 0.23, 0.33, '#b87855', true)
    a.box(0.34, 0.625, 0.246, 0.2, 0.025, 0.077, '#ebe0c2', 'paper')
  })
  counterGlow(m, clayX, y, clayZ, 1.15, 0.52)
  const wheelX = -w * 0.241,
    wheelZ = -d * 0.172
  m.lathe(
    wheelX,
    floor,
    wheelZ,
    [
      [0, 0.39],
      [0.1, 0.39],
      [0.18, 0.21],
      [0.52, 0.13],
      [0.55, 0.33],
      [0.61, 0.35],
      [0.64, 0.28],
    ],
    '#997755',
    'wood',
    16,
  )
  m.disk(wheelX, floor + 0.653, wheelZ, 0.29, 0.045, '#959b8c', 'iron', 16)
  ceramic(m, wheelX, floor + 0.677, wheelZ, 0.18, 0.32, '#bb8a69')
  chair(m, wheelX + 0.46, floor, wheelZ + 0.1, 1.08)
  const shelfX = -w * 0.237,
    shelfZ = backWall + 0.39,
    shelfW = w * 0.18
  worktable(m, shelfX, floor, shelfZ, shelfW, 0.49, 0.79, oak)
  m.box(shelfX, floor + 1.26, shelfZ - 0.12, shelfW, 0.065, 0.28, oak, 'wood')
  for (const s of [-1, 1])
    m.box(shelfX + s * (shelfW / 2 - 0.08), floor + 1.08, shelfZ - 0.19, 0.065, 0.59, 0.07, metal, 'iron')
  for (let i = 0; i < 4; i++)
    ceramic(
      m,
      shelfX + (i - 1.5) * shelfW * 0.23,
      floor + 1.293,
      shelfZ - 0.11,
      0.097,
      0.17 + 0.055 * (i % 2),
      ['#6c8e83', '#b87e61', '#c8ac7d', '#9b7770'][i],
    )
  m.lathe(
    shelfX - 0.17,
    floor + 0.79,
    shelfZ + 0.04,
    [
      [0, 0.14],
      [0.13, 0.24],
      [0.16, 0.24],
      [0.16, 0.2],
      [0.035, 0.12],
    ],
    '#9da596',
    'zinc',
    14,
  )
  m.beam(
    [shelfX - 0.17, floor + 0.79, shelfZ - 0.16],
    [shelfX - 0.17, floor + 1.04, shelfZ - 0.16],
    0.042,
    0.045,
    metal,
    'brass',
  )
  m.beam(
    [shelfX - 0.17, floor + 1.04, shelfZ - 0.16],
    [shelfX - 0.17, floor + 1.04, shelfZ],
    0.047,
    0.041,
    metal,
    'brass',
  )
  // A narrow tile screen marks the wet workshop and leaves a passage at both ends.
  const screenX = w * 0.007,
    screenZ = (backWall + frontWall) * 0.54
  m.at(screenX, floor, screenZ, -Math.PI / 2, (a) => {
    a.box(0, 0.91, 0, d * 0.206, 1.82, 0.105, '#aa846a', 'brick')
    for (let row = 0; row < 3; row++)
      for (let col = 0; col < 4; col++)
        a.box(
          (col - 1.5) * 0.215,
          0.89 + row * 0.235,
          0.062,
          0.187,
          0.194,
          0.031,
          ['#668c83', '#bb8a62', '#d1b58c', '#879787'][(row + col * 3) % 4],
          'ceramic',
        )
    a.box(0, 1.83, 0, d * 0.212, 0.055, 0.16, oak, 'wood')
  })
}

function printStudio(m, p) {
  const { w, d, floor, upper, pressX, pressZ, printX, printZ } = p
  etchingPress(m, pressX, floor, pressZ, Math.min(1.77, w * 0.208))
  printRack(m, w * 0.352, floor, d * 0.166, 0.91, 0.23)
  // The paper chest opens under the rear windows; its brass pulls face the uphill viewer.
  const chestW = w * 0.2,
    chestZ = printZ
  worktable(m, printX, upper, chestZ, chestW, 0.66, 0.84, oak)
  for (let i = 0; i < 4; i++) {
    const y = upper + 0.21 + i * 0.145
    m.box(printX, y, chestZ, chestW - 0.17, 0.128, 0.57, i % 2 ? '#ad8965' : '#b89672', 'wood')
    for (const s of [-1, 1])
      m.beam(
        [printX + s * chestW * 0.26 - 0.065, y, chestZ - 0.31],
        [printX + s * chestW * 0.26 + 0.065, y, chestZ - 0.31],
        0.027,
        0.033,
        '#aa956e',
        'brass',
      )
  }
  m.box(printX - 0.18, upper + 0.855, chestZ, chestW * 0.44, 0.03, 0.41, '#d6c39e', 'paper')
  m.box(printX - 0.23, upper + 0.884, chestZ - 0.025, chestW * 0.35, 0.033, 0.31, '#89705a', 'wood')
  const lineZ = -d * 0.369,
    lineY = upper + 1.7,
    span = Math.min(1.96, w * 0.23)
  for (const s of [-1, 1]) m.box(printX + (s * span) / 2, upper + 0.87, lineZ, 0.051, 1.74, 0.056, metal, 'iron')
  dryingLine(m, printX, lineY, lineZ, span)
  printRack(m, -w * 0.056, upper, -d * 0.098, 0.83, -0.44)
  proofCase(m, -w * 0.177, upper, d * 0.016)
  bench(m, -w * 0.075, upper, -d * 0.269, 0, 1.24)
  const x = -w * 0.209,
    z = d * 0.256
  m.disk(x, upper + 0.194, z, 0.36, 0.388, '#bbab8e', 'stone', 12)
  piercedClay(m, x, upper + 0.388, z, 1.01, -0.25)
  const exhibitX = w * 0.381,
    exhibitZ = -d * 0.182
  m.disk(exhibitX, upper + 0.3, exhibitZ, 0.337, 0.6, '#b7a383', 'stone', 12)
  ceramic(m, exhibitX, upper + 0.6, exhibitZ, 0.272, 0.69, '#7a9a8d')
  worktable(m, w * 0.24, floor, -d * 0.216, w * 0.207, 0.68, 0.8, oak)
  printRack(m, w * 0.339, floor, -d * 0.285, 0.7, Math.PI - 0.22)
  const benchX = w * 0.203,
    benchZ = -d * 0.217
  m.box(benchX, floor + 0.824, benchZ, 0.67, 0.048, 0.46, '#987d60', 'wood')
  for (let i = 0; i < 3; i++)
    m.beam(
      [benchX - 0.16 + i * 0.13, floor + 0.85, benchZ - 0.12],
      [benchX - 0.06 + i * 0.13, floor + 0.85, benchZ + 0.1],
      0.026,
      0.025,
      i % 2 ? '#7e897f' : '#ad956e',
      'iron',
    )
}

// The detachable layers take the live lot transform from the permanent Model once.
// Wall lanterns go with their brackets. Work lights and exhibits belong to the rooms.
export function hillGallery(m, l, ledger, cut = {}) {
  const { lights = civicAnchors(l).lights } = cut
  const p = galleryPlan(l),
    { floor, upper, well } = p
  const piece = (model, draw) => {
    if (model && model !== m) model.withMatrix(m.matrix, draw)
    else draw(m)
  }
  levels(m, p)
  publicStair(m, p)
  studioFace(m, p, true)
  studioEnd(m, p, false)
  upperFace(m, p, true)
  upperEnd(m, p, false)
  pottersStudio(m, p)
  printStudio(m, p)
  const [clay, press, entry, printing, studioEntry] = lights
  const [cx, , cz] = clay.position,
    [px, , pz] = press.position
  m.box(cx, upper - 0.19, cz, 1.36, 0.1, 0.13, oak, 'wood')
  m.beam([well.left, upper - 0.19, pz], [well.right, upper - 0.19, pz], 0.075, 0.085, metal, 'iron')
  lantern(m, clay, upper - 0.22, '#768879', 0.86)
  lantern(m, press, upper - 0.22, '#8a7e67', 0.81)
  shadeLamp(m, printing, upper + 0.84, '#728c78')
  counterGlow(m, px - 0.36, floor + 0.78, pz - 0.23, 1.25, 0.6)
  counterGlow(m, p.printX, upper + 0.84, p.printZ, 1.39, 0.61)
  piece(cut.near, (a) => {
    colonnade(a, p)
    frontBridge(a, p)
    studioFace(a, p, false)
    studioEnd(a, p, true)
    upperFace(a, p, false)
    upperEnd(a, p, true)
    lantern(a, entry, upper + 2.025, metal, 0.84)
    lantern(a, studioEntry, floor + 2.1, metal, 0.76)
  })
  piece(cut.roof, (a) => lanternRoof(a, p))
}
