import { Box3, BufferAttribute, Vector3, type Color, type Mesh, type Object3D } from 'three'
import type { NormPoint, RegionRule } from '../data/regions'

/** Region index of every vertex, per mesh. */
export type RegionMap = Map<Mesh, Uint8Array>

/**
 * Assign each vertex of every mesh under `root` to a region rule.
 *
 * Positions are taken after node transforms (world matrix relative to `root`),
 * then normalized to the bounding box of the whole model (each axis -0.5..0.5).
 * Also adds a fresh RGB `color` attribute to each geometry for highlighting.
 *
 * Args:
 *     root: Cloned model (its meshes must own their geometry).
 *     rules: Ordered rules; first match wins, the last one is the fallback.
 *
 * Returns:
 *     Map from mesh to a Uint8Array where item i = rule index of vertex i.
 */
export function assignRegions(root: Object3D, rules: RegionRule[]): RegionMap {
  root.updateMatrixWorld(true)
  const box = new Box3().setFromObject(root)
  const size = box.getSize(new Vector3())
  const center = box.getCenter(new Vector3())
  const v = new Vector3()
  const p: NormPoint = { x: 0, y: 0, z: 0 }
  const map: RegionMap = new Map()

  root.traverse((obj) => {
    const mesh = obj as Mesh
    if (!mesh.isMesh) return
    const pos = mesh.geometry.getAttribute('position')
    const region = new Uint8Array(pos.count)
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld)
      p.x = (v.x - center.x) / (size.x || 1)
      p.y = (v.y - center.y) / (size.y || 1)
      p.z = (v.z - center.z) / (size.z || 1)
      const index = rules.findIndex((rule) => rule.test(p))
      region[i] = index < 0 ? rules.length - 1 : index
    }
    mesh.geometry.setAttribute('color', new BufferAttribute(new Float32Array(pos.count * 3), 3))
    map.set(mesh, region)
  })
  return map
}

/** Fill every vertex color with the organ's base color (the glow overlay handles hover). */
export function paintBase(map: RegionMap, base: Color): void {
  for (const [mesh, region] of map) {
    const colors = mesh.geometry.getAttribute('color') as BufferAttribute
    for (let i = 0; i < region.length; i++) colors.setXYZ(i, base.r, base.g, base.b)
    colors.needsUpdate = true
  }
}
