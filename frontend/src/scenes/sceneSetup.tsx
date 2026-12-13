import { Environment, Lightformer } from '@react-three/drei'
import type { SceneLook } from './themeLook'

/*
 * Shared 3D setup for the organ viewer (OrganScene) and the dev thumbnail capture (CaptureScene).
 * Components only (fast refresh); camera / color defaults live in sceneDefaults.ts.
 */

/**
 * Studio reflections for the gold metal, built from light panels (no HDR file, no network).
 * No tone mapping: keep intensities near 1 or the gold clips to white and blooms.
 */
export function GoldStudio() {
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

/** Neutral studio reflections + soft lights for cyberware PBR metal (same in every theme). */
export function CyberLights() {
  return (
    <>
      <hemisphereLight args={['#ffffff', '#6b6f78', 0.5]} />
      <directionalLight position={[2, 3, 2]} intensity={0.8} />
      <directionalLight position={[-2, 1, -2]} intensity={0.3} />
      <Environment resolution={256} frames={1}>
        <color attach="background" args={['#9a9ea6']} />
        <Lightformer form="rect" color="#ffffff" intensity={1.2} position={[0, 4, 0]} rotation-x={Math.PI / 2} scale={[6, 6, 1]} />
        <Lightformer form="rect" color="#ffffff" intensity={1} position={[-4, 0.5, 0]} rotation-y={Math.PI / 2} scale={[1.2, 6, 1]} />
        <Lightformer form="rect" color="#ffffff" intensity={1} position={[4, 0.5, 0]} rotation-y={-Math.PI / 2} scale={[1.2, 6, 1]} />
      </Environment>
    </>
  )
}

/** Light rig of a look: hemisphere + key + fill + colored rims, plus the gold studio when enabled. */
export function SceneLights({ look }: { look: SceneLook }) {
  return (
    <>
      {/* Light values live in themeLook.ts (no tone mapping, so keep them low). */}
      <hemisphereLight args={[look.hemisphere.sky, look.hemisphere.ground, look.hemisphere.intensity]} />
      <directionalLight position={[2, 3, 2]} intensity={look.key} />
      <directionalLight position={[-2, 1, -2]} intensity={look.fill} />
      {look.rims.map((rim) => (
        <directionalLight key={rim.color} color={rim.color} position={rim.position} intensity={rim.intensity} />
      ))}
      {look.environment && <GoldStudio />}
    </>
  )
}
