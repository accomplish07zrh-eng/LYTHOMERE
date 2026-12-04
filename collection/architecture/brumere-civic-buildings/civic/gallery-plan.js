// Local +Z meets the impression terrace. Its paving is at +0.1865 above the lot datum.
export function galleryPlan({ w = 9, d = 6.2 }) {
  const court = 0.19,
    floor = 0.35,
    upper = 2.95,
    end = w / 2 - 0.14,
    west = -end + 1.12
  const frontWall = d * 0.049,
    backWall = -d * 0.411,
    entry = -w * 0.048,
    rearEntry = -w * 0.147
  // The rib stations describe the actual front, rear and crown of the bending lantern roof.
  const stations = [
    [-0.28, 0.055, -0.32, 5.14],
    [-0.09, 0.142, -0.32, 5.93],
    [0.065, 0.178, -0.425, 6.49],
    [0.18, 0.146, -0.454, 6.64],
    [0.31, 0.075, -0.432, 6.4],
    [0.465, -0.04, -0.331, 5.23],
  ].map(([u, f, b, h]) => ({ x: u * w, front: f * d, back: b * d, height: h }))
  const a = stations[1],
    b = stations[2],
    dx = b.x - a.x,
    dz = b.front - a.front,
    length = Math.hypot(dx, dz)
  const normal = [-dz / length, 0, dx / length],
    along = [dx / length, 0, dz / length]
  const balconyPoint = (u, y, v) => [
    (a.x + b.x) / 2 + u * along[0] + v * normal[0],
    y,
    (a.front + b.front) / 2 + u * along[2] + v * normal[2],
  ]
  const well = { left: w * 0.055, right: w * 0.295, back: -d * 0.17, front: d * 0.105 }
  const lip = [
    [west, d * 0.224],
    [-w * 0.19, d * 0.339],
    [w * 0.12, d * 0.315],
    [w * 0.31, d * 0.243],
    [end, d * 0.125],
  ]
  return {
    w,
    d,
    court,
    floor,
    upper,
    end,
    west,
    frontWall,
    backWall,
    entry,
    rearEntry,
    stations,
    normal,
    balconyPoint,
    well,
    lip,
    clayX: -w * 0.224,
    clayZ: d * 0.217,
    pressX: w * 0.166,
    pressZ: d * 0.115,
    printX: w * 0.145,
    printZ: -d * 0.33,
    stairTop: -d * 0.292,
    stairFoot: d * 0.302,
  }
}
