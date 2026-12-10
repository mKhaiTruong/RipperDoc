import { Suspense, useRef } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import type { Organ } from '../data/organs'
import { REGIONS, type RegionRule } from '../data/regions'
import type { Theme } from '../theme/themeContext'
import OrganModel from '../scenes/OrganModel'
import { DEFAULT_CAMERA, DEFAULT_COLOR } from '../scenes/sceneDefaults'
import { SceneLights } from '../scenes/sceneSetup'
import { getLook } from '../scenes/themeLook'

/*
 * DEV ONLY. Same camera, lights and gold studio as the viewer (shared via sceneSetup.tsx),
 * without bloom, hover or orbit controls.
 */
/** Frames to render before the snapshot (env map + materials settle). */
const SETTLE_FRAMES = 3
/** Thumbnail size in px (square). */
const THUMB_SIZE = 512
const noop = () => {}

/** After a few frames, grab the canvas as WebP and hand it over (once). */
function Snapshot({ onShot }: { onShot: (dataUrl: string) => void }) {
  const gl = useThree((s) => s.gl)
  const frames = useRef(0)
  useFrame(() => {
    frames.current += 1
    if (frames.current === SETTLE_FRAMES) onShot(gl.domElement.toDataURL('image/webp', 0.85))
  })
  return null
}

interface CaptureSceneProps {
  organ: Organ & { modelUrl: string }
  theme: Theme
  onShot: (dataUrl: string) => void
}

/** Render one organ in one theme on a transparent 512x512 canvas and snapshot it. */
function CaptureScene({ organ, theme, onShot }: CaptureSceneProps) {
  const look = getLook(theme, organ.id)
  const rules: RegionRule[] = REGIONS[organ.id] ?? [{ id: 'all', name: organ.name, info: '.', test: () => true }]

  return (
    <div style={{ width: THUMB_SIZE, height: THUMB_SIZE }}>
      <Canvas
        flat
        dpr={1}
        frameloop="always"
        camera={{ position: organ.cameraPosition ?? DEFAULT_CAMERA, fov: 40, near: 0.01, far: 20 }}
        gl={{ alpha: true, antialias: true, preserveDrawingBuffer: true }}
      >
        <SceneLights look={look} />
        {/* Snapshot sits in the same Suspense, so it only starts counting once the model is in. */}
        <Suspense fallback={null}>
          <OrganModel
            url={organ.modelUrl}
            color={organ.color ?? DEFAULT_COLOR}
            rules={rules}
            rotation={organ.rotation}
            look={look}
            onActiveChange={noop}
          />
          <Snapshot onShot={onShot} />
        </Suspense>
      </Canvas>
    </div>
  )
}

export default CaptureScene
