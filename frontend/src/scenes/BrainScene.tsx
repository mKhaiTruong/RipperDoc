import { Suspense, useMemo } from 'react'
import { Canvas } from '@react-three/fiber'
import { Html, OrbitControls, useGLTF } from '@react-three/drei'
import { MeshStandardMaterial, type Mesh } from 'three'

/* ---- Tweak here ---------------------------------------------------- */
/** Brain color: fresh peach / coral-pink. */
const BRAIN_COLOR = '#f4a08c'
/** Camera start position (x, y, z): 3/4 side view, slightly above. */
const CAMERA_POSITION: [number, number, number] = [0.7, 0.35, 0.7]
/* -------------------------------------------------------------------- */

const MODEL_URL = '/models/brain.glb'

function BrainModel() {
  const { scene } = useGLTF(MODEL_URL)
  const material = useMemo(
    () =>
      new MeshStandardMaterial({
        color: BRAIN_COLOR,
        flatShading: true,
        roughness: 0.55,
        metalness: 0,
      }),
    [],
  )
  // Clone the whole scene graph so node transforms (scale, rotation, centering) are kept.
  const brain = useMemo(() => {
    const cloned = scene.clone(true)
    cloned.traverse((obj) => {
      if ((obj as Mesh).isMesh) (obj as Mesh).material = material
    })
    return cloned
  }, [scene, material])

  return <primitive object={brain} />
}

function Loading() {
  return (
    <Html center>
      <span className="viewer__loading">Đang tải mô hình…</span>
    </Html>
  )
}

/** Render the rotating 3D brain with orbit (rotate / zoom) controls. */
function BrainScene() {
  return (
    <Canvas
      className="viewer__canvas"
      camera={{ position: CAMERA_POSITION, fov: 40, near: 0.01, far: 20 }}
      gl={{ alpha: true, antialias: true }}
      dpr={[1, 2]}
    >
      <hemisphereLight args={['#fffaf2', '#e8d6cc', 1.1]} />
      <directionalLight position={[2, 3, 2]} intensity={1.4} />
      <directionalLight position={[-2, 1, -2]} intensity={0.5} />
      <Suspense fallback={<Loading />}>
        <BrainModel />
      </Suspense>
      <OrbitControls
        autoRotate
        autoRotateSpeed={1}
        enablePan={false}
        enableDamping
        minDistance={0.5}
        maxDistance={2.5}
      />
    </Canvas>
  )
}

useGLTF.preload(MODEL_URL)

export default BrainScene
