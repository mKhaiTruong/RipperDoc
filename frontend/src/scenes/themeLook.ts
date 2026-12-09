import { Color, type MeshBasicMaterial, type MeshStandardMaterial } from 'three'
import type { Vec3 } from '../data/organs'
import type { Theme } from '../theme/themeContext'

/** All 3D values that change with the light switch. Tweak by hand. */
export interface SceneLook {
  /** Organ color override; null = use each organ's own color from organs.ts. */
  baseColor: string | null
  roughness: number
  metalness: number
  /** Hover glow color and the color it pulses toward (values > 1 bloom brighter). */
  glow: Color
  pulse: Color
  hemisphere: { sky: string; ground: string; intensity: number }
  key: number
  fill: number
  /** Colored rim lights from behind (empty in light mode). */
  rims: { color: string; position: Vec3; intensity: number }[]
  /** Crease edges (neon in dark, ink in light). Color can be > 1 to bloom. */
  edges: { enabled: boolean; color: Color; thresholdAngle: number; opacity: number }
  /** Optional per-organ glow override by organ id, e.g. a yellow glow on the red heart. */
  glowByOrgan?: Record<string, { glow: Color; pulse: Color }>
  /** Bloom post-processing; null = off (light mode costs nothing extra). */
  bloom: { luminanceThreshold: number; intensity: number } | null
}

/* ---- Light: ivory anatomy-book look, ink edges, blood-red hover ----- */
export const LIGHT_LOOK: SceneLook = {
  baseColor: null,
  roughness: 0.55,
  metalness: 0,
  glow: new Color('#c8102e'), // blood red
  pulse: new Color('#ff3b4a'), // bright, almost luminous red at the pulse peak
  hemisphere: { sky: '#fffaf2', ground: '#e8d6cc', intensity: 0.6 },
  key: 0.85,
  fill: 0.3,
  rims: [],
  // Thin ink outline like a comic / anatomy-book drawing. Set enabled: false to turn off.
  edges: { enabled: true, color: new Color('#1a1414'), thresholdAngle: 25, opacity: 0.65 },
  glowByOrgan: {
    // Uncomment if red-on-red is hard to read on the heart:
    // heart: { glow: new Color('#ffd84d'), pulse: new Color('#fff1a8') },
  },
  bloom: null,
}

/* ---- Dark: neon city at night --------------------------------------- */
const NEON_CYAN = '#22e6ff'
const NEON_MAGENTA = '#ff2bd6'

export const DARK_LOOK: SceneLook = {
  baseColor: '#2a2f3a', // dark metal
  roughness: 0.35,
  metalness: 0.8,
  // Boosted above 1 so the bloom picks them up (threshold below).
  glow: new Color(NEON_MAGENTA).multiplyScalar(3),
  pulse: new Color('#ff8af0').multiplyScalar(3),
  hemisphere: { sky: '#3a4a7a', ground: '#120a1e', intensity: 0.35 },
  key: 0.5,
  fill: 0.15,
  rims: [
    { color: NEON_CYAN, position: [-2, 1, -2], intensity: 2.2 },
    { color: NEON_MAGENTA, position: [2, 0.5, -2], intensity: 1.8 },
  ],
  edges: { enabled: true, color: new Color(NEON_CYAN).multiplyScalar(1.6), thresholdAngle: 25, opacity: 1 },
  bloom: { luminanceThreshold: 0.6, intensity: 0.8 },
}

/** Apply a look's surface values to the organ material and its glow color. */
export function applyLook(organ: MeshStandardMaterial, glow: MeshBasicMaterial, look: SceneLook): void {
  organ.roughness = look.roughness
  organ.metalness = look.metalness
  glow.color.copy(look.glow)
}

/** Pick the 3D look for a theme, applying the organ's glow override if any. */
export function getLook(theme: Theme, organId: string): SceneLook {
  const look = theme === 'dark' ? DARK_LOOK : LIGHT_LOOK
  const override = look.glowByOrgan?.[organId]
  return override ? { ...look, ...override } : look
}
