import { useMemo } from 'react'
import { useGLTF } from '@react-three/drei'
import type { Vec3 } from '../data/organs'

/** Cyberware glb rendered as-is: its own PBR materials, no region / glow / edge overrides. */
function CyberModel({ url, rotation }: { url: string; rotation?: Vec3 }) {
  const { scene } = useGLTF(url)
  const root = useMemo(() => scene.clone(true), [scene])
  return (
    <group rotation={rotation}>
      <primitive object={root} />
    </group>
  )
}

export default CyberModel
