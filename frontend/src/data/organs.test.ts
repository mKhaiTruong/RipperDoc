/// <reference types="node" />
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { findOrgan, ORGANS } from './organs'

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

describe('findOrgan', () => {
  it('returns undefined for an unknown or missing id', () => {
    expect(findOrgan('spleen')).toBeUndefined()
    expect(findOrgan(undefined)).toBeUndefined()
  })
})
