import { civicAnchors } from './civic/fixtures.js'
import { marketHall } from './civic/market.js'
import { cornerInn } from './civic/inn.js'
import { teaRoom } from './civic/tearoom.js'
import { sailWorks } from './civic/sailworks.js'
import { florist } from './civic/florist.js'
import { readingRoom } from './civic/readingroom.js'
import { wheelShop } from './civic/wheelshop.js'
import { gaugeHouse } from './civic/gaugehouse.js'
import { hillGallery } from './civic/hillgallery.js'

export { civicAnchors }

const builders = new Map([
  ['markethall', marketHall],
  ['cornerinn', cornerInn],
  ['tearoom', teaRoom],
  ['sailworks', sailWorks],
  ['florist', florist],
  ['readingroom', readingRoom],
  ['hillgallery', hillGallery],
  ['gaugehouse', gaugeHouse],
  ['wheelshop', wheelShop],
])

// Optional hillgallery cut layers are untransformed Model instances, { roof, near }.
// Finish and add each to the scene independently; absent layers join the permanent model.
export function buildCivicBuilding(m, l, ledger, cut) {
  const build = builders.get(l.style)
  if (!build) return false
  const fixtures = civicAnchors(l)
  m.at(l.x, l.y, l.z, l.angle, local => build(local, l, ledger, { ...fixtures, near: cut?.near, roof: cut?.roof }))
  return true
}
