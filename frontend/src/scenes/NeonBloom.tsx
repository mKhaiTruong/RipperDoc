import { Bloom, EffectComposer } from '@react-three/postprocessing'

interface NeonBloomProps {
  luminanceThreshold: number
  intensity: number
}

/** Bloom glow for dark mode only (lazy-loaded, so light mode never downloads it). */
function NeonBloom({ luminanceThreshold, intensity }: NeonBloomProps) {
  return (
    <EffectComposer>
      <Bloom luminanceThreshold={luminanceThreshold} intensity={intensity} mipmapBlur />
    </EffectComposer>
  )
}

export default NeonBloom
