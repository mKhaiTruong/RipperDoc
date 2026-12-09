import { useRef, type RefObject } from 'react'
import { useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import type { Group, Vector3 } from 'three'

interface RegionLabelProps {
  name: string
  /** World-space hit point, updated by the model on pointer move (no re-render). */
  pointRef: RefObject<Vector3>
}

/** Show a small popup with the hovered region's name, following the hit point. */
function RegionLabel({ name, pointRef }: RegionLabelProps) {
  const group = useRef<Group>(null)
  useFrame(() => {
    group.current?.position.copy(pointRef.current)
  })

  return (
    <group ref={group}>
      <Html style={{ pointerEvents: 'none' }}>
        <span className="region-label">{name}</span>
      </Html>
    </group>
  )
}

export default RegionLabel
