import { galleryPlan } from './gallery-plan.js'

// Building-local metres. Door directions face out, passage directions lead into the named room.
// A light's position is the visible bulb centre. Its target is on the surface it serves.
const street = [0, 0, 1],
  across = [1, 0, 0]
const opening = (name, position, direction = street) => ({ name, position, direction })
function light(name, position, target) {
  const ray = target.map((v, i) => v - position[i]),
    length = Math.hypot(...ray)
  return { name, position, target, direction: ray.map((v) => v / length) }
}

export function civicAnchors(l) {
  switch (l.style) {
    case 'wheelshop':
      return { doors:[opening('alley-door',[-1.02,.043,.81])], lights:[light('bench-shade',[.94,1.88,.53],[.90,1.08,-.12]),light('entry-shade',[-1.12,1.96,.27],[-1.14,.16,1.70])] }
    case 'gaugehouse':
      return { doors:[opening('garden-door',[-1.56,.123,.98])], lights:[light('chart-desk',[1.12,1.80,.55],[.55,1.06,.70])] }
    case 'markethall': {
      const { w = 9.2, d = 5 } = l,
        pitch = (w - 0.66) / 3,
        post = d / 2 - 0.4,
        curb = d / 2 - 0.15
      return {
        doors: [
          opening('left-arch', [-pitch, 0.12, curb]),
          opening('main-steps', [0, 0.12, curb - 0.59]),
          opening('right-arch', [pitch, 0.12, curb]),
          opening('uphill-arch', [0, 0.12, -curb], [0, 0, -1]),
        ],
        lights: [
          light('produce', [-pitch * 1.04, 2.0, post - 0.19], [-pitch, 1.06, d * 0.13]),
          light('pottery', [pitch * 0.98, 2.09, post - 0.31], [pitch, 1.13, d * 0.055]),
          light('cheese', [-pitch * 0.66, 1.91, -post + 0.94], [-pitch * 0.69, 1.13, -post + 0.49]),
          light('entry', [pitch / 2 - 0.32, 2.16, post + 0.16], [0, -0.33, curb + 0.01]),
        ],
      }
    }
    case 'cornerinn': {
      const { w = 6.5, d = 5 } = l,
        x = w / 2 - 0.1,
        z = d / 2 - 0.1,
        cut = Math.min(w * 0.34, d * 0.45)
      const q = Math.SQRT1_2,
        diagonal = [q, 0, q]
      const corner = (u, y, v) => [x - cut / 2 + q * (u + v), y, z - cut / 2 + q * (v - u)]
      return {
        doors: [
          opening('reception', corner(0, 0.12, -0.32), diagonal),
          opening('balcony', corner(0, 2.45, -0.045), diagonal),
        ],
        lights: [
          light('desk', [-cut / 2, 1.92, z - 0.55], [-cut / 2, 0.94, z - 0.65]),
          light('door-lantern', corner(-0.86, 1.85, 0.17), corner(-0.18, -0.03, 0.12)),
          light('corner-bedroom', corner(-0.22, 5.37, -0.33), corner(0.02, 4.99, -0.4)),
        ],
      }
    }
    case 'tearoom': {
      const { w = 6.5, d = 4.5 } = l,
        left = -w / 2 + 0.08,
        joint = left + 0.35 * w,
        length = -left - joint
      const low = d * 0.19,
        edge = d / 2 - 0.06,
        galleryDoor = Math.min(0.91, length * 0.31)
      return {
        doors: [
          opening('tea-shop', [(left + joint) / 2, 0.61, d * 0.13 - 0.085]),
          opening('veranda', [joint + 0.1 + galleryDoor / 2, 0.27, low - 0.035]),
        ],
        lights: [
          light('service', [joint + length * 0.54, 1.91, low - 0.4], [joint + length * 0.54, 0.91, low - 0.72]),
          light(
            'tea-table',
            [joint + length * 0.73, 1.91, (low + edge) / 2 + 0.12],
            [joint + length * 0.73, 0.98, (low + edge) / 2 - 0.06],
          ),
        ],
      }
    }
    case 'sailworks': {
      const { w = 8, d = 5 } = l,
        pitch = (w - 0.24) / 3,
        front = d / 2 - 0.13
      return {
        doors: [opening('loading-doors', [0, 0.12, front + 0.11])],
        lights: [
          light('cutting-bench', [-pitch * 0.91, 1.99, front * 0.3 + 0.19], [-pitch, 0.98, front * 0.3]),
          light(
            'sewing-machine',
            [-pitch * 0.12 + 0.42, 1.59, -front * 0.49 - 0.12],
            [-pitch * 0.12 - 0.12, 1.04, -front * 0.49],
          ),
          light('loading-lantern', [pitch * 0.47, 2.05, front + 0.34], [pitch * 0.17, -0.03, front + 0.12]),
        ],
      }
    }
    case 'florist': {
      const { w = 5.8, d = 4.4 } = l,
        shop = w / 2 - 0.09,
        back = -d / 2 + 0.13,
        front = d * 0.29
      const rack = back + 0.09 * d + (d * 0.45 - back - 0.09 * d) * 0.33
      return {
        doors: [
          opening('flower-shop', [-shop * 0.28, 0.12, front - 0.1]),
          opening('glasshouse-passage', [0, 0.12, (front + back) / 2], across),
        ],
        lights: [
          light('bouquets', [-shop * 0.54, 2.27, front - 0.58], [-shop * 0.69, 1.01, front - 0.42]),
          light('potting-bench', [shop * 0.5, 1.71, rack + 0.14], [shop * 0.53, 0.92, rack]),
        ],
      }
    }
    case 'hillgallery': {
      const p = galleryPlan(l),
        { floor, upper, clayX, clayZ, pressX, pressZ, printX, printZ } = p
      const westDoor = p.stations[0]
      return {
        doors: [
          opening('court-colonnade', [p.entry, p.court, p.d / 2 - 0.054]),
          opening('studio', [p.entry, floor, p.frontWall - 0.09]),
          opening('uphill-studio', [p.rearEntry, floor, p.backWall + 0.08], [0, 0, -1]),
          opening('upper-terrace', p.balconyPoint(0, upper, -0.07), p.normal),
          opening('stair-gallery', [westDoor.x + 0.06, upper, (westDoor.front + westDoor.back) / 2], [-1, 0, 0]),
          opening('uphill-balcony', [(westDoor.x + p.stations[1].x) / 2, upper, westDoor.back + 0.07], [0, 0, -1]),
        ],
        lights: [
          light('clay-plinth', [clayX - 0.21, floor + 1.99, clayZ + 0.19], [clayX - 0.12, floor + 1.03, clayZ]),
          light(
            'press',
            [pressX + 0.41, floor + 1.96, pressZ + 0.27],
            [pressX - 0.36, floor + 0.97, pressZ + 0.04],
          ),
          light(
            'terrace-door',
            p.balconyPoint(-0.54, upper + 1.72, 0.18),
            p.balconyPoint(-0.06, upper + 0.015, 0.39),
          ),
          light(
            'uphill-prints',
            [printX + 0.43, upper + 1.41, printZ + 0.1],
            [printX - 0.1, upper + 0.87, printZ],
          ),
          light(
            'studio-entry',
            [p.entry - 0.78, floor + 1.81, p.frontWall + 0.23],
            [p.entry - 0.13, floor + 0.005, p.frontWall + 0.46],
          ),
        ],
      }
    }
    case 'readingroom': {
      const { w = 7, d = 5 } = l,
        left = -w / 2 + 0.1,
        right = -left,
        wing = (right - left) * 0.47
      const elbow = left + wing,
        hall = right - elbow,
        centre = (right + elbow) / 2,
        wingFront = -d * 0.035
      const front = d / 2 - 0.12,
        desk = front - Math.min(0.81, d * 0.17),
        porchZ = wingFront + Math.min(0.78, d * 0.18) + 0.25
      return {
        doors: [
          opening('library', [left + wing / 2, 0.24, wingFront - 0.11]),
          opening('hall-passage', [elbow, 0.24, (-d / 2 + 0.13 + wingFront) / 2], across),
        ],
        lights: [
          light('hall-pendant', [centre, 2.74, desk - 0.31], [centre, 1.02, desk - 0.07]),
          light(
            'desk-shade',
            [centre - hall * 0.03, 1.55, desk - 0.07],
            [centre - hall * 0.15, 1.06, desk + 0.03],
          ),
          light('porch-post', [left + 0.2, 2.31, porchZ], [left + wing * 0.25, 0.24, wingFront + 0.48]),
        ],
      }
    }
  }
  return { doors: [], lights: [] }
}
