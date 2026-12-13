import type { Theme } from '../theme/themeContext'

/** Attribution data for a 3D model (rendered by ModelCredit). */
export interface ModelCreditInfo {
  title: string
  author: string
  source: string
  sourceUrl: string
  license: string
  licenseUrl: string
}

/** (x, y, z) tuple: position or Euler rotation in radians. */
export type Vec3 = [number, number, number]

/** A selectable model version of an organ (e.g. organic vs cyberware). */
export interface OrganVariant {
  id: string
  label: string
  modelUrl: string
  /** Cyberware: own PBR materials, no hover regions / organic look overrides. */
  cyber?: boolean
}

/** One organ shown in the gallery. */
export interface Organ {
  id: string
  /** English display name. */
  name: string
  icon: string
  available: boolean
  modelUrl?: string
  /** Base model color (hex). Tweak here. */
  color?: string
  /** Optional model rotation (radians), e.g. to stand the hand up. */
  rotation?: Vec3
  /** Optional camera start position; default is in OrganScene.tsx. */
  cameraPosition?: Vec3
  credit?: ModelCreditInfo
  /** Optional model versions; the first is the default. Absent = single model. */
  variants?: OrganVariant[]
}

const CC_BY_3 = { license: 'CC BY 3.0', licenseUrl: 'https://creativecommons.org/licenses/by/3.0/' }

export const ORGANS: Organ[] = [
  {
    id: 'brain',
    name: 'Brain',
    icon: '🧠',
    available: true,
    modelUrl: '/models/brain.glb',
    color: '#ff9a8a', // bright peach-pink
    credit: {
      title: 'Brain',
      author: 'J-Toastie',
      source: 'Poly Pizza',
      sourceUrl: 'https://poly.pizza/m/YihDCHsOPO',
      ...CC_BY_3,
    },
  },
  {
    id: 'heart',
    name: 'Heart',
    icon: '🫀',
    available: true,
    modelUrl: '/models/heart.glb',
    color: '#f2554d', // vivid coral red
    credit: {
      title: 'Heart',
      author: 'Poly by Google',
      source: 'Poly Pizza',
      sourceUrl: 'https://poly.pizza/m/5POtMKIT_Ze',
      ...CC_BY_3,
    },
  },
  {
    id: 'lungs',
    name: 'Lungs',
    icon: '🫁',
    available: true,
    modelUrl: '/models/lungs.glb',
    color: '#ff9ec0', // bubblegum pink
    credit: {
      title: 'Vh-m-lung',
      author: 'HuBMAP Human Reference Atlas',
      source: 'Wikimedia Commons',
      sourceUrl: 'https://commons.wikimedia.org/wiki/File:Vh-m-lung.stl',
      license: 'CC BY 4.0',
      licenseUrl: 'https://creativecommons.org/licenses/by/4.0/',
    },
  },
  { id: 'bones', name: 'Skeleton', icon: '🦴', available: false },
  {
    id: 'hand',
    name: 'Hand',
    icon: '✋',
    available: true,
    modelUrl: '/models/hand.glb',
    color: '#f5b88f', // warm skin
    rotation: [-Math.PI / 2, 0, 0], // model lies flat (fingers +Z) → stand it up, fingers pointing up
    variants: [
      { id: 'organic', label: 'Organic', modelUrl: '/models/hand.glb' },
      { id: 'hexline', label: 'RD-H3 Hexline Grip', modelUrl: '/models/cyber-hand-mk3.glb', cyber: true },
      { id: 'hexline-b', label: 'RD-H3b Panel', modelUrl: '/models/cyber-hand-mk3b.glb', cyber: true },
    ],
    credit: {
      title: 'Hand',
      author: 'Poly by Google',
      source: 'Poly Pizza',
      sourceUrl: 'https://poly.pizza/m/btWmPNVSKUc',
      ...CC_BY_3,
    },
  },
  { id: 'leg', name: 'Leg', icon: '🦵', available: false },
]

/**
 * Build the public URL of an organ's gallery thumbnail for one theme.
 *
 * Files are captured once with the dev page /dev/thumbs (see src/dev/ThumbCapture.tsx).
 *
 * Returns:
 *     e.g. thumbUrl('brain', 'toxic') → '/thumbs/brain-toxic.webp'.
 */
export function thumbUrl(id: string, theme: Theme): string {
  return `/thumbs/${id}-${theme}.webp`
}

/** Find an organ by id, or undefined if it does not exist. */
export function findOrgan(id: string | undefined): Organ | undefined {
  return ORGANS.find((organ) => organ.id === id)
}

/** Pick a variant by id (e.g. from ?variant=); unknown / missing id falls back to the first. */
export function pickVariant(organ: Organ, variantId: string | null | undefined): OrganVariant | undefined {
  const list = organ.variants
  if (!list?.length) return undefined
  return list.find((v) => v.id === variantId) ?? list[0]
}
