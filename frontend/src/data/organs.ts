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

/** One organ shown in the gallery. */
export interface Organ {
  id: string
  /** Vietnamese display name. */
  name: string
  icon: string
  /** One short Vietnamese sentence. */
  blurb: string
  available: boolean
  modelUrl?: string
  /** Base model color (hex). Tweak here. */
  color?: string
  /** Optional model rotation (radians), e.g. to stand the hand up. */
  rotation?: Vec3
  /** Optional camera start position; default is in OrganScene.tsx. */
  cameraPosition?: Vec3
  credit?: ModelCreditInfo
}

const CC_BY_3 = { license: 'CC BY 3.0', licenseUrl: 'https://creativecommons.org/licenses/by/3.0/' }

export const ORGANS: Organ[] = [
  {
    id: 'brain',
    name: 'Não bộ',
    icon: '🧠',
    blurb: 'Trung tâm điều khiển suy nghĩ, cảm xúc và chuyển động.',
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
    name: 'Tim',
    icon: '🫀',
    blurb: 'Máy bơm đưa máu đi khắp cơ thể.',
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
    name: 'Phổi',
    icon: '🫁',
    blurb: 'Nơi trao đổi khí oxy và CO₂.',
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
  { id: 'bones', name: 'Xương', icon: '🦴', blurb: 'Khung nâng đỡ và bảo vệ cơ thể.', available: false },
  {
    id: 'hand',
    name: 'Bàn tay',
    icon: '✋',
    blurb: 'Công cụ khéo léo nhất của con người.',
    available: true,
    modelUrl: '/models/hand.glb',
    color: '#f5b88f', // warm skin
    rotation: [-Math.PI / 2, 0, 0], // model lies flat (fingers +Z) → stand it up, fingers pointing up
    credit: {
      title: 'Hand',
      author: 'Poly by Google',
      source: 'Poly Pizza',
      sourceUrl: 'https://poly.pizza/m/btWmPNVSKUc',
      ...CC_BY_3,
    },
  },
  { id: 'leg', name: 'Chân', icon: '🦵', blurb: 'Giúp đứng vững, đi lại và chạy nhảy.', available: false },
]

/** Find an organ by id, or undefined if it does not exist. */
export function findOrgan(id: string | undefined): Organ | undefined {
  return ORGANS.find((organ) => organ.id === id)
}
