/// <reference types="node" />
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { THEMES } from '../theme/themeContext'
import { findOrgan, ORGANS, pickVariant, thumbUrl } from './organs'

/** Absolute path of a public URL like '/models/brain.glb' (frontend/public is the web root). */
function publicPath(url: string): string {
  return fileURLToPath(new URL(`../../public${url}`, import.meta.url))
}

const available = ORGANS.filter((o) => o.available)
const locked = ORGANS.filter((o) => !o.available)

describe('ORGANS', () => {
  it('has unique ids', () => {
    const ids = ORGANS.map((o) => o.id)

    expect(new Set(ids).size).toBe(ids.length)
  })

  it.each(ORGANS.map((o) => o.id))('has a URL-safe id: %s', (id) => {
    expect(id).toMatch(/^[a-z]+(-[a-z]+)*$/)
  })

  it.each(ORGANS.map((o) => o.name))('has a non-empty English name: %s', (name) => {
    expect(name).toMatch(/^[A-Z][A-Za-z ]*$/)
  })

  it.each(available.map((o) => [o.id, o.modelUrl] as const))(
    'available organ %s has a .glb model that exists in public/',
    (_id, modelUrl) => {
      expect(modelUrl).toMatch(/\.glb$/)
      expect(existsSync(publicPath(modelUrl ?? ''))).toBe(true)
    },
  )

  it.each(locked.map((o) => o.id))('locked organ %s has no model to load', (id) => {
    expect(findOrgan(id)?.modelUrl).toBeUndefined()
  })
})

describe('thumbUrl', () => {
  it('builds /thumbs/<id>-<theme>.webp', () => {
    expect(thumbUrl('brain', 'toxic')).toBe('/thumbs/brain-toxic.webp')
  })

  it.each([...THEMES])('matches the name rule the dev save endpoint accepts (%s)', (theme) => {
    // Same regex as the thumb-saver plugin in vite.config.ts.
    const name = thumbUrl('lungs', theme).replace('/thumbs/', '')

    expect(name).toMatch(/^[a-z-]+-(light|vaporwave|dark|toxic)\.webp$/)
  })
})

/** Every available organ needs a thumbnail per theme (re-capture with /dev/thumbs in dev). */
describe('gallery thumbnails', () => {
  const cases = available.flatMap((o) => THEMES.map((theme) => thumbUrl(o.id, theme)))

  it.each(cases)('%s exists in public/', (url) => {
    expect(existsSync(publicPath(url))).toBe(true)
  })
})

describe('findOrgan', () => {
  it('returns undefined for an unknown or missing id', () => {
    expect(findOrgan('spleen')).toBeUndefined()
    expect(findOrgan(undefined)).toBeUndefined()
  })
})

describe('organ variants', () => {
  const hand = findOrgan('hand')!

  it('hand has organic (default) and hexline + hexline-b cyber variants whose models exist', () => {
    expect(hand.variants?.map((v) => v.id)).toEqual(['organic', 'hexline', 'hexline-b'])
    for (const v of hand.variants!) expect(existsSync(publicPath(v.modelUrl))).toBe(true)
    expect(hand.variants![1].cyber).toBe(true)
    expect(hand.variants![2].cyber).toBe(true)
  })

  it('pickVariant falls back to the first variant', () => {
    expect(pickVariant(hand, 'hexline')?.id).toBe('hexline')
    expect(pickVariant(hand, 'nope')?.id).toBe('organic')
    expect(pickVariant(hand, null)?.id).toBe('organic')
  })

  it('other organs have no variants', () => {
    expect(pickVariant(findOrgan('brain')!, 'hexline')).toBeUndefined()
  })
})
