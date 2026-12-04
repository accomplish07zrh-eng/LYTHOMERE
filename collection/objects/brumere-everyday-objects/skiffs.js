import * as T from 'three'
import { Model, mix } from './model.js'

export function skiff(mats, col, covered = false) {
  const m = new Model(mats),
    stations = [
      [-1.53, 0.024, 0.45],
      [-1.16, 0.37, 0.31],
      [-0.46, 0.52, 0.26],
      [0.5, 0.54, 0.27],
      [1.14, 0.36, 0.34],
      [1.53, 0.025, 0.49],
    ]
  for (let i = 0; i < stations.length - 1; i++) {
    const p = stations[i],
      q = stations[i + 1]
    for (const s of [-1, 1]) {
      const rib = (v) => [
        [v[0], -0.13, 0.015 * s],
        [v[0], -0.04, v[1] * 0.62 * s],
        [v[0], v[2] * 0.57, v[1] * 0.9 * s],
        [v[0], v[2], v[1] * s],
      ]
      const a = rib(p),
        b = rib(q)
      for (let k = 1; k < 4; k++) {
        let v = [a[k - 1], b[k - 1], b[k], a[k]]
        if (s < 0) v.reverse()
        m.quad(...v, k === 3 ? col : '#8a7962', 'outsidewood')
        m.quad(...v.reverse(), '#a58b67', 'wood')
      }
      m.beam(a[3], b[3], 0.063, 0.066, '#c9ac7e', 'wood')
    }
  }
  for (const xx of [-0.89, 0, 0.78])
    m.box(xx, 0.18, 0, 0.22, 0.063, Math.abs(xx) < 0.1 ? 0.88 : 0.66, '#b59b72', 'wood')
  m.rod([-0.8, 0.25, -0.32], [0.85, 0.44, 0.36], 0.026, '#9d7955', 'wood', 7)
  m.beam([0.72, 0.43, 0.3], [1.04, 0.47, 0.44], 0.09, 0.048, '#c4a278', 'wood')
  // Frames are bent to the shape of the clinker hull. Its ends carry the painter rings.
  for (const [xx, width, top] of stations.slice(1, -1)) {
    for (const side of [-1, 1]) {
      const heel = [xx, -0.05, side * width * 0.35], turn = [xx, 0.06, side * width * 0.74]
      m.beam(heel, turn, 0.03, 0.035, '#977a59', 'wood')
      m.beam(turn, [xx, top - 0.03, side * width * 0.93], 0.03, 0.035, '#ac926b', 'wood')
    }
  }
  for (const side of [-1, 1]) {
    m.box(side * 1.37, 0.352, 0, 0.14, 0.088, 0.13, '#ac8f68', 'wood')
    m.ring(side * 1.40, 0.418, 0, 0.046, 0.027, 0.025, '#7e7963', 'brass', 12)
  }
  if (covered) {
    const shape = (t, u) => {
      const x = -1.18 + t * 1.49, width = 0.34 + Math.sin(t * 2.52) * 0.17
      const fold = 0.025 * Math.sin(t * 24.2 + u * 2.8) * Math.abs(u)
      return [x, 0.27 + (1 - Math.abs(u)) * (0.20 + 0.045 * Math.sin(t * Math.PI)) + fold, u * width]
    }
    for (let j = 0; j < 14; j++) {
      const t = j / 14, q = (j + 1) / 14
      for (let k = 0; k < 6; k++) {
        const u = -1 + k / 3, v = -1 + (k + 1) / 3
        m.quad(shape(t, v), shape(q, v), shape(q, u), shape(t, u), k % 3 ? '#9eaea1' : '#aabba9', 'cloth')
      }
      if (j % 4 === 1) for (const side of [-1, 1]) {
        const a = shape(t, side), h = [a[0] + 0.10, 0.25, a[2] * 1.045]
        m.rod(a, h, 0.013, '#baa982', 'wood', 5)
      }
    }
  }
  return m.finish('Moored skiff')
}

export function moorBoats(scene, materials, berths) {
  const finishes = ['#6d8e82', '#a36d5b', '#728a93', '#9d8965', '#7c8474']
  const boats = berths.map((berth, i) => {
    const boat = skiff(materials, finishes[i % finishes.length], i === 2)
    boat.position.set(berth.x, 0.103, berth.z)
    scene.add(boat)
    return boat
  })
  const segments = 7, geometry = new T.CylinderGeometry(0.021, 0.021, 1, 6, 1, true)
  const colour = new T.Color('#b29e79'), shades = []
  for (let i = 0; i < geometry.attributes.position.count; i++) shades.push(colour.r, colour.g, colour.b)
  geometry.setAttribute('color', new T.Float32BufferAttribute(shades, 3))
  const painters = new T.InstancedMesh(geometry, materials.wood, segments * boats.length)
  painters.name = 'Hemp painters · jetty cleats to bow rings'
  painters.instanceMatrix.setUsage(T.DynamicDrawUsage)
  painters.frustumCulled = false
  scene.add(painters)
  const dummy = new T.Object3D(), axis = new T.Vector3(), up = new T.Vector3(0, 1, 0)
  const bow = new T.Vector3(), previous = new T.Vector3(), next = new T.Vector3()
  function update(t) {
    for (let i = 0; i < boats.length; i++) {
      const b = boats[i], { yaw, post, side } = berths[i]
      b.position.y = 0.103 + Math.sin(t * 0.86 + i * 1.8) * 0.036
      b.rotation.set(Math.sin(t * 0.7 + i) * 0.023, yaw + 0.021 * Math.sin(t * 0.28 + i),
        Math.sin(t * 0.51 + i * 0.9) * 0.013, 'YXZ')
      b.updateMatrix()
      bow.set(-side * 1.40, 0.418, 0).applyMatrix4(b.matrix)
      previous.fromArray(post)
      for (let k = 0; k < segments; k++) {
        const u = (k + 1) / segments
        next.set(mix(post[0], bow.x, u), mix(post[1], bow.y, u) - 0.11 * Math.sin(Math.PI * u), mix(post[2], bow.z, u))
        axis.subVectors(next, previous)
        dummy.position.addVectors(previous, next).multiplyScalar(0.5)
        dummy.scale.set(1, axis.length() + 0.002, 1)
        dummy.quaternion.setFromUnitVectors(up, axis.normalize())
        dummy.updateMatrix()
        painters.setMatrixAt(i * segments + k, dummy.matrix)
        previous.copy(next)
      }
    }
    painters.instanceMatrix.needsUpdate = true
  }
  return { boats, update }
}
