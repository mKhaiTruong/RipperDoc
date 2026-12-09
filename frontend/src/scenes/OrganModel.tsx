import { useEffect, useMemo, useRef, useState } from 'react'
import { useFrame, type ThreeEvent } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import { Color, MeshStandardMaterial, Vector3, type Mesh } from 'three'
import type { Vec3 } from '../data/organs'
import type { RegionRule } from '../data/regions'
import { assignRegions, paintBase } from './assignRegions'
import { buildRegionGlow } from './regionGlow'
import RegionLabel from './RegionLabel'

/** Glow color of the hovered region (unlit sun yellow, like an LED). */
const HIGHLIGHT_COLOR = '#ffd84d'
/** Lighter warm yellow the glow pulses toward. */
const PULSE_COLOR = '#fff1a8'
/** Pulse period in seconds. */
const PULSE_PERIOD = 1.5

const highlightColor = new Color(HIGHLIGHT_COLOR)
const pulseColor = new Color(PULSE_COLOR)
const reducedMotion = typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

interface OrganModelProps {
  url: string
  color: string
  rules: RegionRule[]
  rotation?: Vec3
  /** Called with true while a region is hovered / tapped (used to pause auto-rotate). */
  onHoverChange: (hovering: boolean) => void
}

/** Load a .glb, split it into hover regions, highlight + label the hovered one. */
function OrganModel({ url, color, rules, rotation, onHoverChange }: OrganModelProps) {
  const { scene } = useGLTF(url)
  const [active, setActive] = useState(-1)
  const pointRef = useRef(new Vector3())

  // Clone the whole scene graph (keeps node transforms) and give meshes their own geometry.
  const { root, regions, material, glow } = useMemo(() => {
    const mat = new MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.55, metalness: 0 })
    const cloned = scene.clone(true)
    cloned.traverse((obj) => {
      const mesh = obj as Mesh
      if (!mesh.isMesh) return
      mesh.geometry = mesh.geometry.clone()
      mesh.material = mat
    })
    const regionMap = assignRegions(cloned, rules)
    const regionGlow = buildRegionGlow(regionMap, rules.length, HIGHLIGHT_COLOR)
    return { root: cloned, regions: regionMap, material: mat, glow: regionGlow }
  }, [scene, rules])

  useEffect(() => paintBase(regions, new Color(color)), [regions, color])
  // Swap the glow's index buffer only when the hovered region changes.
  useEffect(() => glow.show(active), [glow, active])
  useEffect(() => onHoverChange(active >= 0), [active, onHoverChange])
  useEffect(
    () => () => {
      glow.dispose()
      material.dispose()
      regions.forEach((_, mesh) => mesh.geometry.dispose())
    },
    [glow, material, regions],
  )

  // Gentle pulse between sun yellow and a lighter warm yellow.
  useFrame(({ clock }) => {
    if (active < 0 || reducedMotion) return
    const t = (Math.sin((clock.elapsedTime * 2 * Math.PI) / PULSE_PERIOD) + 1) / 2
    glow.material.color.copy(highlightColor).lerp(pulseColor, t)
  })

  const handleHit = (e: ThreeEvent<PointerEvent>) => {
    e.stopPropagation()
    const region = regions.get(e.object as Mesh)
    if (!region || !e.face) return
    pointRef.current.copy(e.point)
    setActive(region[e.face.a])
  }
  const handleOut = (e: ThreeEvent<PointerEvent>) => {
    // On touch, keep the label after the tap; it clears on a tap outside the model.
    if (e.nativeEvent.pointerType !== 'touch') setActive(-1)
  }

  return (
    <>
      <group rotation={rotation}>
        <primitive
          object={root}
          onPointerMove={handleHit}
          onPointerDown={handleHit}
          onPointerOut={handleOut}
          onPointerMissed={() => setActive(-1)}
        />
      </group>
      {active >= 0 && <RegionLabel name={rules[active].name} pointRef={pointRef} />}
    </>
  )
}

export default OrganModel
