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
  /** Studio reflections from light panels (needed for metalness 1); absent = off. */
  environment?: boolean
  /** Bloom post-processing; null = off (costs nothing extra). */
  bloom: { luminanceThreshold: number; intensity: number } | null
}

/* ---- Light: royal golden blood (gold organs, black ink, red glow) --- */
/**
 * Boost only the red channel: red has low luminance, so a plain multiplyScalar
 * would need a huge factor to pass the bloom threshold and G/B would clip to pink.
 * Glow luminance ~1.7, pulse ~3.0 (threshold 1.2 below).
 */
const RED_BOOST = new Color(14, 1, 1)

export const LIGHT_LOOK: SceneLook = {
  baseColor: '#ffc84a', // polished yellow gold (real gold F0 ~ #ffc356)
  roughness: 0.28,
  metalness: 1, // pure metal: color comes from the studio reflections, not the lights
  glow: new Color('#c8102e').multiply(RED_BOOST), // blood red, boosted to bloom
  pulse: new Color('#ff3b4a').multiply(RED_BOOST), // brighter red at the pulse peak
  // Metal has no diffuse, so these barely matter; keep the key low or its tight
  // highlight on low-poly faces crosses the bloom threshold and flickers.
  hemisphere: { sky: '#fff4e0', ground: '#b08a5a', intensity: 0.3 },
  key: 0.1,
  fill: 0,
  environment: true,
  rims: [],
  // Black ink outline like an engraving. Set enabled: false to turn off.
  edges: { enabled: true, color: new Color('#000000'), thresholdAngle: 25, opacity: 0.9 },
  glowByOrgan: {
    // Uncomment if red-on-red is hard to read on the heart:
    // heart: { glow: new Color('#ffd84d'), pulse: new Color('#fff1a8') },
  },
  // High threshold: only the boosted red glow blooms, not the gold (max ~0.85) or pearl bg.
  bloom: { luminanceThreshold: 1.2, intensity: 0.6 },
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

/* ---- Vaporwave: pastel sunset pink, ocean-blue rim + glow ----------- */
const OCEAN_BLUE = '#2e76cb'
/** Boost only blue (same trick as RED_BOOST): glow luminance ~1.17, pulse ~2.1. */
const BLUE_BOOST = new Color(1, 1, 24)

export const VAPORWAVE_LOOK: SceneLook = {
  baseColor: '#fe88c5', // sunset pink; try '#ff9fd0' if it looks heavy
  roughness: 0.45, // satin plastic
  metalness: 0,
  glow: new Color(OCEAN_BLUE).multiply(BLUE_BOOST),
  pulse: new Color('#6fb3ff').multiply(BLUE_BOOST), // lighter sky blue at the pulse peak
  // Lambert divides by pi, so hemi + key ~ 3 keeps the pink at its own pastel value.
  hemisphere: { sky: '#fff0f6', ground: '#cfe0f5', intensity: 2 }, // pink-white / pale blue
  key: 1.4,
  fill: 0.5,
  rims: [{ color: OCEAN_BLUE, position: [0, 1, -2.5], intensity: 1.5 }],
  // Navy, not ocean blue: darker line reads clearly on pink and differs from the blue glow.
  edges: { enabled: true, color: new Color('#1b2a4a'), thresholdAngle: 25, opacity: 0.8 },
  // Pink surface max luminance ~0.46, so 1.0 only catches the boosted blue glow.
  bloom: { luminanceThreshold: 1.0, intensity: 0.6 },
}

/* ---- Toxic: dark metal, lime + violet -------------------------------- */
/** Swap these 2 to swap roles (then re-pick the boost: GREEN_BOOST only suits lime). */
const TOXIC_LIME = '#b6ff00'
const TOXIC_VIOLET = '#a855f7'
/**
 * Boost only green (same trick as RED_BOOST). Lime's red (0.47 linear) stays put,
 * so it still shows as #b6ff00 instead of washing to yellow-white.
 */
const GREEN_BOOST = new Color(1, 3, 1)

export const TOXIC_LOOK: SceneLook = {
  baseColor: '#22202a', // dark metal, faint violet tint (matches the violet-black page)
  roughness: 0.35,
  metalness: 0.8,
  glow: new Color(TOXIC_LIME).multiply(GREEN_BOOST), // luminance ~2.25, shows #b6ff00
  pulse: new Color('#e2ff8a').multiply(GREEN_BOOST), // lighter lime at the pulse peak, ~2.33
  hemisphere: { sky: '#3a3450', ground: '#0c0a12', intensity: 0.35 },
  key: 0.5,
  fill: 0.15,
  rims: [
    { color: TOXIC_LIME, position: [-2, 1, -2], intensity: 2.2 },
    { color: TOXIC_VIOLET, position: [2, 0.5, -2], intensity: 1.6 }, // violet is darker, so a bit stronger
  ],
  // Lime x (1, 1.6, 1): luminance ~1.24, blooms at 0.6.
  edges: { enabled: true, color: new Color(TOXIC_LIME).multiply(new Color(1, 1.6, 1)), thresholdAngle: 25, opacity: 1 },
  bloom: { luminanceThreshold: 0.6, intensity: 0.8 },
}

/** Look per theme (exported for tests). */
export const LOOKS: Record<Theme, SceneLook> = {
  light: LIGHT_LOOK,
  vaporwave: VAPORWAVE_LOOK,
  dark: DARK_LOOK,
  toxic: TOXIC_LOOK,
}

/** Apply a look's surface values to the organ material and its glow color. */
export function applyLook(organ: MeshStandardMaterial, glow: MeshBasicMaterial, look: SceneLook): void {
  organ.roughness = look.roughness
  organ.metalness = look.metalness
  glow.color.copy(look.glow)
}

/** Pick the 3D look for a theme, applying the organ's glow override if any. */
export function getLook(theme: Theme, organId: string): SceneLook {
  const look = LOOKS[theme]
  const override = look.glowByOrgan?.[organId]
  return override ? { ...look, ...override } : look
}
