import { Suspense, useMemo, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { Html, OrbitControls } from '@react-three/drei'
import type { Organ, Vec3 } from '../data/organs'
import { REGIONS, type RegionRule } from '../data/regions'
import OrganModel from './OrganModel'

/* ---- Tweak here (per-organ overrides live in organs.ts) ------------- */
/** Default camera start position (x, y, z): 3/4 side view, slightly above. */
const DEFAULT_CAMERA: Vec3 = [0.7, 0.35, 0.7]
const DEFAULT_COLOR = '#ff9a8a'
/* -------------------------------------------------------------------- */

interface OrganSceneProps {
  organ: Organ & { modelUrl: string }
}

function Loading() {
  return (
    <Html center>
      <span className="viewer__loading">Đang tải mô hình…</span>
    </Html>
  )
}

/** Render one organ model with orbit controls, auto-rotate and hover regions. */
function OrganScene({ organ }: OrganSceneProps) {
  const [hovering, setHovering] = useState(false)
  const rules = useMemo<RegionRule[]>(
    () => REGIONS[organ.id] ?? [{ id: 'all', name: organ.name, test: () => true }],
    [organ.id, organ.name],
  )

  return (
    <Canvas
      flat // NoToneMapping: colors render exactly as specified (ACES washed them out)
      className="viewer__canvas"
      camera={{ position: organ.cameraPosition ?? DEFAULT_CAMERA, fov: 40, near: 0.01, far: 20 }}
      gl={{ alpha: true, antialias: true }}
      dpr={[1, 2]}
    >
      {/* Lower than before: without tone mapping, bright faces clip to white. */}
      <hemisphereLight args={['#fffaf2', '#e8d6cc', 0.6]} />
      <directionalLight position={[2, 3, 2]} intensity={0.85} />
      <directionalLight position={[-2, 1, -2]} intensity={0.3} />
      <Suspense fallback={<Loading />}>
        <OrganModel
          url={organ.modelUrl}
          color={organ.color ?? DEFAULT_COLOR}
          rules={rules}
          rotation={organ.rotation}
          onHoverChange={setHovering}
        />
      </Suspense>
      <OrbitControls
        autoRotate={!hovering}
        autoRotateSpeed={1}
        enablePan={false}
        enableDamping
        minDistance={0.5}
        maxDistance={2.5}
      />
    </Canvas>
  )
}

export default OrganScene
