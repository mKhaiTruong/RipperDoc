import { EdgesGeometry, LineBasicMaterial, LineSegments, type Color, type Mesh } from 'three'

/**
 * Add crease lines (neon in dark, ink in light) on facet edges sharper than `thresholdAngle`.
 *
 * Lines are children of their mesh (same transform), unlit, ignore tone mapping
 * and never capture pointer events.
 *
 * Args:
 *     meshes: Meshes to outline.
 *     color: Line color (components > 1 make the bloom brighter).
 *     thresholdAngle: Minimum angle in degrees between faces to draw an edge.
 *     opacity: Line opacity (< 1 makes the material transparent).
 *
 * Returns:
 *     Cleanup function that removes the lines and frees their GPU memory.
 */
export function addNeonEdges(meshes: Iterable<Mesh>, color: Color, thresholdAngle: number, opacity = 1): () => void {
  const material = new LineBasicMaterial({ color, toneMapped: false, transparent: opacity < 1, opacity })
  const lines: LineSegments[] = []
  for (const mesh of meshes) {
    const line = new LineSegments(new EdgesGeometry(mesh.geometry, thresholdAngle), material)
    line.raycast = () => {}
    mesh.add(line)
    lines.push(line)
  }
  return () => {
    for (const line of lines) {
      line.removeFromParent()
      line.geometry.dispose()
    }
    material.dispose()
  }
}
