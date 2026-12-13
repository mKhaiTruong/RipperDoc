import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { Html, OrbitControls } from '@react-three/drei'
import type { Organ } from '../data/organs'
import { REGIONS, type RegionRule } from '../data/regions'
import { useTheme } from '../theme/themeContext'
import CyberModel from './CyberModel'
import OrganModel from './OrganModel'
import { DEFAULT_CAMERA, DEFAULT_COLOR } from './sceneDefaults'
import { CyberLights, SceneLights } from './sceneSetup'
import { getLook } from './themeLook'

/** Bloom (postprocessing lib) is only downloaded the first time a look with bloom is shown. */
const NeonBloom = lazy(() => import('./NeonBloom'))

interface OrganSceneProps {
  organ: Organ & { modelUrl: string }
  /** Called with each newly hovered region (never with "none", so the page can keep the last one). */
  onRegionHover?: (rule: RegionRule) => void
  /** Render the model as cyberware (own materials, no hover regions / look overrides). */
  cyber?: boolean
}

function Loading() {
  return (
    <Html center>
      <span className="viewer__loading">Đang tải mô hình…</span>
    </Html>
  )
}

/** Render one organ model with orbit controls, auto-rotate and hover regions. */
function OrganScene({ organ, onRegionHover, cyber = false }: OrganSceneProps) {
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
      {cyber ? <CyberLights /> : <SceneLights look={look} />}
      <Suspense fallback={<Loading />}>
        {cyber ? (
          <CyberModel url={organ.modelUrl} rotation={organ.rotation} />
        ) : (
          <OrganModel
            url={organ.modelUrl}
            color={organ.color ?? DEFAULT_COLOR}
            rules={rules}
            rotation={organ.rotation}
            look={look}
            onActiveChange={setActive}
          />
        )}
      </Suspense>
      {!cyber && look.bloom && (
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
