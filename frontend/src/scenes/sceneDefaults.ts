import type { Vec3 } from '../data/organs'

/* Shared viewer defaults (OrganScene + dev CaptureScene). Per-organ overrides live in organs.ts. */

/** Default camera start position (x, y, z): 3/4 side view, slightly above. */
export const DEFAULT_CAMERA: Vec3 = [0.7, 0.35, 0.7]
/** Organ color when organs.ts gives none and the look has no baseColor. */
export const DEFAULT_COLOR = '#ff9a8a'
