import { lazy, type ComponentType, type LazyExoticComponent } from 'react'

/** Lazy 3D scene per organ id; three.js is only downloaded when a scene renders. */
export const ORGAN_SCENES: Record<string, LazyExoticComponent<ComponentType>> = {
  brain: lazy(() => import('./BrainScene')),
}
