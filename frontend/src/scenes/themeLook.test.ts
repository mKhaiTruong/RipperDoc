import type { Color } from 'three'
import { describe, expect, it } from 'vitest'
import { THEMES } from '../theme/themeContext'
import { LOOKS } from './themeLook'

/** Rec. 709 luminance of a linear color, the same weights the bloom pass uses. */
function luminance(c: Color): number {
  return 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b
}

describe('LOOKS', () => {
  it.each([...THEMES])('has a look for theme %s', (theme) => {
    expect(LOOKS[theme]).toBeDefined()
  })

  const withBloom = THEMES.filter((t) => LOOKS[t].bloom !== null)

  it.each(withBloom)('%s: hover glow is bright enough to bloom', (theme) => {
    // Arrange
    const { glow, bloom } = LOOKS[theme]

    // Act
    const lum = luminance(glow)

    // Assert
    expect(lum).toBeGreaterThan(bloom?.luminanceThreshold ?? Infinity)
  })
})
