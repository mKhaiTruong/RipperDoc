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
  test: (p: NormPoint) => boolean
}

const ALWAYS = () => true

/* ---- Brain (long axis Z) ------------------------------------------------ */
/** Which Z direction is the forehead: 1 = +Z, -1 = -Z. Flip if front/back look swapped. */
export const BRAIN_FRONT_Z = 1

const front = (p: NormPoint) => p.z * BRAIN_FRONT_Z // > 0 toward the forehead

const BRAIN: RegionRule[] = [
  // Stem: narrow column under the middle of the brain.
  { id: 'stem', name: 'Brainstem', test: (p) => p.y < -0.25 && Math.abs(p.x) < 0.12 && front(p) > -0.3 && front(p) < 0.15 },
  // Cerebellum: back and low.
  { id: 'cerebellum', name: 'Cerebellum', test: (p) => front(p) < -0.22 && p.y < -0.12 },
  { id: 'frontal', name: 'Frontal lobe', test: (p) => front(p) > 0.15 },
  { id: 'occipital', name: 'Occipital lobe', test: (p) => front(p) < -0.25 },
  // Temporal: the sides, lower half.
  { id: 'temporal', name: 'Temporal lobe', test: (p) => Math.abs(p.x) > 0.25 && p.y < 0 },
  { id: 'parietal', name: 'Parietal lobe', test: ALWAYS }, // top middle = everything left
]

/* ---- Heart (apex down, vessels up) -------------------------------------- */
/** X sign of the patient's RIGHT side. Front is assumed +Z, so patient's right = -X. Flip if wrong. */
export const HEART_RIGHT_X = -1

const heartRight = (p: NormPoint) => p.x * HEART_RIGHT_X > 0

const HEART: RegionRule[] = [
  { id: 'vessels', name: 'Great vessels', test: (p) => p.y > 0.22 },
  { id: 'right-atrium', name: 'Right atrium', test: (p) => p.y > 0 && heartRight(p) },
  { id: 'left-atrium', name: 'Left atrium', test: (p) => p.y > 0 },
  { id: 'right-ventricle', name: 'Right ventricle', test: (p) => heartRight(p) },
  { id: 'left-ventricle', name: 'Left ventricle', test: ALWAYS },
]

/* ---- Lungs (front faces +Z, so patient's right = viewer's left = -X) ---- */
/** Height splitting upper / lower lobes. */
const LUNG_LOBE_Y = 0.05

const LUNGS: RegionRule[] = [
  { id: 'right-upper', name: 'Right lung · upper lobe', test: (p) => p.x < 0 && p.y > LUNG_LOBE_Y },
  { id: 'right-lower', name: 'Right lung · lower lobe', test: (p) => p.x < 0 },
  { id: 'left-upper', name: 'Left lung · upper lobe', test: (p) => p.y > LUNG_LOBE_Y },
  { id: 'left-lower', name: 'Left lung · lower lobe', test: ALWAYS },
]

/* ---- Hand (model axes: lying flat, fingers toward +Z, wrist at -Z) ------ */
const HAND: RegionRule[] = [
  { id: 'wrist', name: 'Wrist', test: (p) => p.z < -0.35 },
  { id: 'fingers', name: 'Fingers', test: (p) => p.z > 0.08 },
  { id: 'palm', name: 'Palm', test: ALWAYS },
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
