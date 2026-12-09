import { Bloom, EffectComposer } from '@react-three/postprocessing'

interface NeonBloomProps {
  luminanceThreshold: number
  intensity: number
}

/** Bloom glow for any look with bloom set (lazy-loaded on first use). */
function NeonBloom({ luminanceThreshold, intensity }: NeonBloomProps) {
  return (
    <EffectComposer>
      <Bloom luminanceThreshold={luminanceThreshold} intensity={intensity} mipmapBlur />
    </EffectComposer>
  )
}

export default NeonBloom
