import { describe, expect, it } from 'vitest'
import { parseTheme, serializeTheme, THEMES } from './themeContext'

describe('parseTheme', () => {
  it.each(['light', 'vaporwave', 'dark', 'toxic'] as const)('returns the plain theme name %s as is', (name) => {
    // Arrange: a value saved by the current app version
    const raw = name

    // Act
    const theme = parseTheme(raw)

    // Assert
    expect(theme).toBe(name)
  })

  it.each([
    ['{"lampOn":false,"sunset":false}', 'dark'],
    ['{"lampOn":false,"sunset":true}', 'dark'],
    ['{"lampOn":true,"sunset":true}', 'vaporwave'],
    ['{"lampOn":true,"sunset":false}', 'light'],
  ] as const)('migrates the old lamp/sunset JSON %s to %s', (raw, expected) => {
    expect(parseTheme(raw)).toBe(expected)
  })

  it.each([null, '', 'garbage', '{bad json', '{"lampOn":"yes"}', '[]', '42'])(
    'falls back to light for unknown value %j',
    (raw) => {
      expect(parseTheme(raw)).toBe('light')
    },
  )
})

describe('serializeTheme', () => {
  it.each([...THEMES])('round-trips %s through parseTheme', (theme) => {
    // Act
    const restored = parseTheme(serializeTheme(theme))

    // Assert
    expect(restored).toBe(theme)
  })
})

describe('THEMES', () => {
  it('lists exactly 4 unique themes', () => {
    expect(THEMES).toHaveLength(4)
    expect(new Set(THEMES).size).toBe(4)
  })
})
