import { BufferAttribute, BufferGeometry, Mesh, MeshBasicMaterial } from 'three'
import type { RegionMap } from './assignRegions'

/** Overlay meshes that make one region "light up" (unlit, drawn on top of the organ). */
export interface RegionGlow {
  material: MeshBasicMaterial
  /** Show region `active` (-1 hides the glow). */
  show: (active: number) => void
  dispose: () => void
}

/** Group triangle indices by region (region of the face's first vertex). */
function regionIndices(geometry: BufferGeometry, region: Uint8Array, regionCount: number): Uint32Array[] {
  const index = geometry.index
  const triCount = (index ? index.count : geometry.getAttribute('position').count) / 3
  const lists: number[][] = Array.from({ length: regionCount }, () => [])
  for (let t = 0; t < triCount; t++) {
    const a = index ? index.getX(3 * t) : 3 * t
    const b = index ? index.getX(3 * t + 1) : 3 * t + 1
    const c = index ? index.getX(3 * t + 2) : 3 * t + 2
    lists[region[a]].push(a, b, c)
  }
  return lists.map((list) => new Uint32Array(list))
}

/**
 * Build one hidden overlay mesh per source mesh, with one index buffer per region.
 *
 * Each overlay is a child of its source mesh and shares its position attribute,
 * so it lines up exactly. It never captures pointer events.
 *
 * Args:
 *     map: Result of assignRegions.
 *     regionCount: Number of region rules.
 *     color: Glow color.
 *
 * Returns:
 *     Handle to show a region, animate `material.color`, and dispose everything.
 */
export function buildRegionGlow(map: RegionMap, regionCount: number, color: string): RegionGlow {
  const material = new MeshBasicMaterial({
    color,
    toneMapped: false,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  })
  const overlays: { mesh: Mesh; geometries: BufferGeometry[] }[] = []

  for (const [source, region] of map) {
    const geometries = regionIndices(source.geometry, region, regionCount).map((indices) => {
      const geometry = new BufferGeometry()
      geometry.setAttribute('position', source.geometry.getAttribute('position'))
      geometry.setIndex(new BufferAttribute(indices, 1))
      return geometry
    })
    const mesh = new Mesh(geometries[0], material)
    mesh.visible = false
    mesh.raycast = () => {}
    source.add(mesh)
    overlays.push({ mesh, geometries })
  }

  return {
    material,
    show(active) {
      for (const { mesh, geometries } of overlays) {
        mesh.visible = active >= 0
        if (active >= 0) mesh.geometry = geometries[active]
      }
    },
    // Frees GPU memory only; overlays stay attached (safe with StrictMode's effect re-run,
    // three re-uploads on next use) and are garbage-collected with the cloned model.
    dispose() {
      material.dispose()
      for (const { geometries } of overlays) geometries.forEach((g) => g.dispose())
    },
  }
}
