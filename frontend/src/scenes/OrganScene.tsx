import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { Environment, Html, Lightformer, OrbitControls } from '@react-three/drei'
import type { Organ, Vec3 } from '../data/organs'
import { REGIONS, type RegionRule } from '../data/regions'
import { useTheme } from '../theme/themeContext'
import OrganModel from './OrganModel'
import { getLook } from './themeLook'

/** Bloom (postprocessing lib) is only downloaded the first time a look with bloom is shown. */
const NeonBloom = lazy(() => import('./NeonBloom'))

/**
 * Studio reflections for the gold metal, built from light panels (no HDR file, no network).
 * No tone mapping: keep intensities near 1 or the gold clips to white and blooms.
 */
function GoldStudio() {
  return (
    <Environment resolution={256} frames={1}>
      {/* Warm grey fill so no face reflects black (black reflections read as brown). */}
      <color attach="background" args={['#b8b0a4']} />
      <Lightformer form="rect" color="#fff6e6" intensity={1.3} position={[0, 4, 0]} rotation-x={Math.PI / 2} scale={[6, 6, 1]} />
      <Lightformer form="rect" color="#fff1d6" intensity={1.1} position={[-4, 0.5, 0]} rotation-y={Math.PI / 2} scale={[1.2, 6, 1]} />
      <Lightformer form="rect" color="#fff1d6" intensity={1.1} position={[4, 0.5, 0]} rotation-y={-Math.PI / 2} scale={[1.2, 6, 1]} />
      <Lightformer form="rect" color="#d9b98a" intensity={0.5} position={[0, -4, 0]} rotation-x={-Math.PI / 2} scale={[6, 6, 1]} />
    </Environment>
  )
}

/* ---- Tweak here (per-organ overrides live in organs.ts) ------------- */
/** Default camera start position (x, y, z): 3/4 side view, slightly above. */
const DEFAULT_CAMERA: Vec3 = [0.7, 0.35, 0.7]
const DEFAULT_COLOR = '#ff9a8a'
/* -------------------------------------------------------------------- */

interface OrganSceneProps {
  organ: Organ & { modelUrl: string }
  /** Called with each newly hovered region (never with "none", so the page can keep the last one). */
  onRegionHover?: (rule: RegionRule) => void
}

function Loading() {
  return (
    <Html center>
      <span className="viewer__loading">Đang tải mô hình…</span>
    </Html>
  )
}

/** Render one organ model with orbit controls, auto-rotate and hover regions. */
function OrganScene({ organ, onRegionHover }: OrganSceneProps) {
  const [active, setActive] = useState(-1)
  const { theme } = useTheme()
  const look = useMemo(() => getLook(theme, organ.id), [theme, organ.id])
  const rules = useMemo<RegionRule[]>(
    () =>
      REGIONS[organ.id] ?? [
        { id: 'all', name: organ.name, info: 'Detailed regions for this organ are coming soon.', test: () => true },
      ],
    [organ.id, organ.name],
  )

  // Report only real regions: leaving the model keeps the page's last region ("sticky").
  useEffect(() => {
    if (active >= 0) onRegionHover?.(rules[active])
  }, [active, rules, onRegionHover])

  return (
    <Canvas
      flat // NoToneMapping: colors render exactly as specified (ACES washed them out)
      className="viewer__canvas"
      camera={{ position: organ.cameraPosition ?? DEFAULT_CAMERA, fov: 40, near: 0.01, far: 20 }}
      gl={{ alpha: true, antialias: true }}
      dpr={[1, 2]}
    >
      {/* Light values live in themeLook.ts (no tone mapping, so keep them low). */}
      <hemisphereLight args={[look.hemisphere.sky, look.hemisphere.ground, look.hemisphere.intensity]} />
      <directionalLight position={[2, 3, 2]} intensity={look.key} />
      <directionalLight position={[-2, 1, -2]} intensity={look.fill} />
      {look.rims.map((rim) => (
        <directionalLight key={rim.color} color={rim.color} position={rim.position} intensity={rim.intensity} />
      ))}
      {look.environment && <GoldStudio />}
      <Suspense fallback={<Loading />}>
        <OrganModel
          url={organ.modelUrl}
          color={organ.color ?? DEFAULT_COLOR}
          rules={rules}
          rotation={organ.rotation}
          look={look}
          onActiveChange={setActive}
        />
      </Suspense>
      {look.bloom && (
        <Suspense fallback={null}>
          <NeonBloom {...look.bloom} />
        </Suspense>
      )}
      <OrbitControls
        autoRotate={active < 0}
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
