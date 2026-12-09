import { describe, expect, it } from 'vitest'
import { ORGANS } from './organs'
import { BRAIN_FRONT_Z, findRegionIndex, HEART_RIGHT_X, REGIONS, type NormPoint } from './regions'

/** Forehead direction for the brain, patient's right for the heart (follow the config flags). */
const FRONT = 0.4 * BRAIN_FRONT_Z
const BACK = -FRONT
const RIGHT = 0.3 * HEART_RIGHT_X
const LEFT = -RIGHT

/** One representative point (normalized, -0.5..0.5) per region id. */
const SAMPLES: Record<string, Record<string, NormPoint>> = {
  brain: {
    stem: { x: 0, y: -0.4, z: 0 },
    cerebellum: { x: 0.3, y: -0.3, z: BACK },
    frontal: { x: 0, y: 0.3, z: FRONT },
    occipital: { x: 0, y: 0.3, z: BACK },
    temporal: { x: 0.4, y: -0.1, z: 0 },
    parietal: { x: 0, y: 0.4, z: 0 },
  },
  heart: {
    vessels: { x: 0, y: 0.4, z: 0 },
    'right-atrium': { x: RIGHT, y: 0.1, z: 0 },
    'left-atrium': { x: LEFT, y: 0.1, z: 0 },
    'right-ventricle': { x: RIGHT, y: -0.3, z: 0 },
    'left-ventricle': { x: LEFT, y: -0.3, z: 0 },
  },
  lungs: {
    'right-upper': { x: -0.3, y: 0.3, z: 0 },
    'right-lower': { x: -0.3, y: -0.3, z: 0 },
    'left-upper': { x: 0.3, y: 0.3, z: 0 },
    'left-lower': { x: 0.3, y: -0.3, z: 0 },
  },
  hand: {
    wrist: { x: 0, y: 0, z: -0.45 },
    fingers: { x: 0, y: 0, z: 0.3 },
    palm: { x: 0, y: 0, z: 0 },
  },
}

const CASES = Object.entries(SAMPLES).flatMap(([organId, points]) =>
  Object.entries(points).map(([regionId, point]) => ({ organId, regionId, point })),
)

describe('findRegionIndex', () => {
  it.each(CASES)('puts a $organId point in region $regionId', ({ organId, regionId, point }) => {
    // Arrange
    const rules = REGIONS[organId]
    const expected = rules.find((rule) => rule.id === regionId)

    // Act
    const found = rules[findRegionIndex(rules, point)]

    // Assert
    expect(expected).toBeDefined()
    expect(found.name).toBe(expected?.name)
  })

  it('has a sample point for every region of every organ', () => {
    for (const [organId, rules] of Object.entries(REGIONS)) {
      expect(Object.keys(SAMPLES[organId] ?? {}).sort()).toEqual(rules.map((r) => r.id).sort())
    }
  })

  it('falls back to the last rule when nothing matches', () => {
    // Arrange: two rules that never match
    const rules = [
      { id: 'a', name: 'A', info: 'A.', test: () => false },
      { id: 'b', name: 'B', info: 'B.', test: () => false },
    ]

    // Act + Assert
    expect(findRegionIndex(rules, { x: 0, y: 0, z: 0 })).toBe(1)
  })
})

describe('REGIONS', () => {
  it.each(ORGANS.filter((o) => o.modelUrl).map((o) => o.id))('has at least one rule for %s', (id) => {
    expect(REGIONS[id]?.length ?? 0).toBeGreaterThan(0)
  })

  it.each(Object.keys(REGIONS))('has unique, non-empty English region names for %s', (id) => {
    const names = REGIONS[id].map((rule) => rule.name)

    expect(new Set(names).size).toBe(names.length)
    for (const name of names) expect(name).toMatch(/^[A-Za-z][A-Za-z ·]*$/)
  })

  const ALL_RULES = Object.entries(REGIONS).flatMap(([organId, rules]) =>
    rules.map((rule) => ({ label: `${organId}/${rule.id}`, info: rule.info })),
  )

  it.each(ALL_RULES)('$label has a short English info sentence', ({ info }) => {
    expect(info.length).toBeGreaterThan(0)
    expect(info.length).toBeLessThanOrEqual(90)
    expect(info).toMatch(/^[\x20-\x7E]+\.$/) // printable ASCII, ends with a period
  })
})
