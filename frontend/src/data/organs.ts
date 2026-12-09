/** Attribution data for a 3D model (rendered by ModelCredit). */
export interface ModelCreditInfo {
  title: string
  author: string
  source: string
  sourceUrl: string
  license: string
  licenseUrl: string
}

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
  credit?: ModelCreditInfo
}

export const ORGANS: Organ[] = [
  {
    id: 'brain',
    name: 'Não bộ',
    icon: '🧠',
    blurb: 'Trung tâm điều khiển suy nghĩ, cảm xúc và chuyển động.',
    available: true,
    modelUrl: '/models/brain.glb',
    credit: {
      title: 'Brain',
      author: 'J-Toastie',
      source: 'Poly Pizza',
      sourceUrl: 'https://poly.pizza/m/YihDCHsOPO',
      license: 'CC BY 3.0',
      licenseUrl: 'https://creativecommons.org/licenses/by/3.0/',
    },
  },
  { id: 'heart', name: 'Tim', icon: '🫀', blurb: 'Máy bơm đưa máu đi khắp cơ thể.', available: false },
  { id: 'lungs', name: 'Phổi', icon: '🫁', blurb: 'Nơi trao đổi khí oxy và CO₂.', available: false },
  { id: 'bones', name: 'Xương', icon: '🦴', blurb: 'Khung nâng đỡ và bảo vệ cơ thể.', available: false },
  { id: 'hand', name: 'Bàn tay', icon: '✋', blurb: 'Công cụ khéo léo nhất của con người.', available: false },
  { id: 'leg', name: 'Chân', icon: '🦵', blurb: 'Giúp đứng vững, đi lại và chạy nhảy.', available: false },
]

/** Find an organ by id, or undefined if it does not exist. */
export function findOrgan(id: string | undefined): Organ | undefined {
  return ORGANS.find((organ) => organ.id === id)
}
