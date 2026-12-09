/**
 * Hover regions per organ, defined by simple coordinate rules (no separate meshes).
 *
 * Each vertex position is normalized to the model's bounding box, so every axis
 * runs from -0.5 to 0.5 (0 = center). Axes are the model's OWN axes, before the
 * per-organ `rotation` in organs.ts: Y = up, X = left/right, Z = front/back.
 * Rules are checked top to bottom; the first match wins; the last rule is a catch-all.
 * Regions are approximate: tweak the thresholds below by hand.
 */

/** Vertex position normalized to the bounding box (each axis -0.5..0.5). */
export interface NormPoint {
  x: number
  y: number
  z: number
}

/** One named region: a vertex belongs to it when `test` returns true. */
export interface RegionRule {
  id: string
  /** English anatomical name shown in the hover popup. */
  name: string
  /** One short English sentence (<= 90 chars) on what the real structure does; shown in the side info column on hover. */
  info: string
  test: (p: NormPoint) => boolean
}

const ALWAYS = () => true

/* ---- Brain (long axis Z) ------------------------------------------------ */
/** Which Z direction is the forehead: 1 = +Z, -1 = -Z. Flip if front/back look swapped. */
export const BRAIN_FRONT_Z = 1

const front = (p: NormPoint) => p.z * BRAIN_FRONT_Z // > 0 toward the forehead

const BRAIN: RegionRule[] = [
  // Stem: narrow column under the middle of the brain.
  {
    id: 'stem',
    name: 'Brainstem',
    info: 'Links brain and spinal cord; runs breathing, heart rate and other automatic functions.',
    test: (p) => p.y < -0.25 && Math.abs(p.x) < 0.12 && front(p) > -0.3 && front(p) < 0.15,
  },
  // Cerebellum: back and low.
  {
    id: 'cerebellum',
    name: 'Cerebellum',
    info: 'Coordinates movement, balance and posture, and fine-tunes motor skills.',
    test: (p) => front(p) < -0.22 && p.y < -0.12,
  },
  {
    id: 'frontal',
    name: 'Frontal lobe',
    info: 'Plans, decides and controls voluntary movement and speech.',
    test: (p) => front(p) > 0.15,
  },
  {
    id: 'occipital',
    name: 'Occipital lobe',
    info: 'Processes vision: the shape, color and motion of what the eyes see.',
    test: (p) => front(p) < -0.25,
  },
  // Temporal: the sides, lower half.
  {
    id: 'temporal',
    name: 'Temporal lobe',
    info: 'Processes hearing and language, and helps form new memories.',
    test: (p) => Math.abs(p.x) > 0.25 && p.y < 0,
  },
  {
    id: 'parietal',
    name: 'Parietal lobe',
    info: 'Processes touch, pain and temperature, and tracks where the body is in space.',
    test: ALWAYS, // top middle = everything left
  },
]

/* ---- Heart (apex down, vessels up) -------------------------------------- */
/** X sign of the patient's RIGHT side. Front is assumed +Z, so patient's right = -X. Flip if wrong. */
export const HEART_RIGHT_X = -1

const heartRight = (p: NormPoint) => p.x * HEART_RIGHT_X > 0

const HEART: RegionRule[] = [
  {
    id: 'vessels',
    name: 'Great vessels',
    info: 'Aorta and pulmonary artery carry blood out; venae cavae and pulmonary veins return it.',
    test: (p) => p.y > 0.22,
  },
  {
    id: 'right-atrium',
    name: 'Right atrium',
    info: 'Receives oxygen-poor blood from the body and passes it to the right ventricle.',
    test: (p) => p.y > 0 && heartRight(p),
  },
  {
    id: 'left-atrium',
    name: 'Left atrium',
    info: 'Receives oxygen-rich blood from the lungs and passes it to the left ventricle.',
    test: (p) => p.y > 0,
  },
  {
    id: 'right-ventricle',
    name: 'Right ventricle',
    info: 'Pumps oxygen-poor blood through the pulmonary artery to the lungs.',
    test: (p) => heartRight(p),
  },
  {
    id: 'left-ventricle',
    name: 'Left ventricle',
    info: 'Pumps oxygen-rich blood out through the aorta to the whole body.',
    test: ALWAYS,
  },
]

/* ---- Lungs (front faces +Z, so patient's right = viewer's left = -X) ---- */
/** Height splitting upper / lower lobes. */
const LUNG_LOBE_Y = 0.05

// The real right lung also has a middle lobe; this low-poly split only has upper / lower.
const LUNGS: RegionRule[] = [
  {
    id: 'right-upper',
    name: 'Right lung · upper lobe',
    info: 'Top lobe of the right lung; takes in oxygen and gives off carbon dioxide.',
    test: (p) => p.x < 0 && p.y > LUNG_LOBE_Y,
  },
  {
    id: 'right-lower',
    name: 'Right lung · lower lobe',
    info: 'Bottom lobe of the right lung; gets the most air and blood for gas exchange.',
    test: (p) => p.x < 0,
  },
  {
    id: 'left-upper',
    name: 'Left lung · upper lobe',
    info: 'Top lobe of the left lung, with the lingula; swaps oxygen for carbon dioxide.',
    test: (p) => p.y > LUNG_LOBE_Y,
  },
  {
    id: 'left-lower',
    name: 'Left lung · lower lobe',
    info: 'Bottom lobe of the left lung; a main site of gas exchange with the blood.',
    test: ALWAYS,
  },
]

/* ---- Hand (model axes: lying flat, fingers toward +Z, wrist at -Z) ------ */
const HAND: RegionRule[] = [
  {
    id: 'wrist',
    name: 'Wrist',
    info: 'Eight small carpal bones join hand to forearm and let the hand bend and tilt.',
    test: (p) => p.z < -0.35,
  },
  {
    id: 'fingers',
    name: 'Fingers',
    info: 'Finger bones (phalanges) moved by tendons give grip and fine, precise movement.',
    test: (p) => p.z > 0.08,
  },
  {
    id: 'palm',
    name: 'Palm',
    info: 'Five metacarpal bones and padded muscles form the base for grasping.',
    test: ALWAYS,
  },
]

/**
 * Find the region a normalized point belongs to.
 *
 * Args:
 *     rules: Ordered rules; first match wins.
 *     p: Point normalized to the model's bounding box.
 *
 * Returns:
 *     Index of the first matching rule; the last rule (fallback) if none match.
 */
export function findRegionIndex(rules: RegionRule[], p: NormPoint): number {
  const index = rules.findIndex((rule) => rule.test(p))
  return index < 0 ? rules.length - 1 : index
}

/** Region rules by organ id. */
export const REGIONS: Record<string, RegionRule[]> = {
  brain: BRAIN,
  heart: HEART,
  lungs: LUNGS,
  hand: HAND,
}
