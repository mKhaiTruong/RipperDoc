# hand.glb

- File: `frontend/public/models/hand.glb`
- Source: "Hand" by Poly by Google, Poly Pizza — https://poly.pizza/m/btWmPNVSKUc
- Raw file: https://static.poly.pizza/591a397b-9dca-49d3-8cae-5792e57739f7.glb (53,624 bytes)
- License: CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/) — needs attribution
- Download date: 2026-12-09
- Style: low-poly, faceted human hand (open, fingers slightly spread, short wrist stump)

## Commands

```bash
# inspect (raw: 1 node, no transform; 2 primitives / 2 materials: skin + nails; 2,740 tris)
node prep.cjs hand_raw.glb x --inspect-only
# process (same scratchpad script as heart.md): bake transforms, 1 neutral material
#   [0.85, 0.83, 0.80, 1] metallic 0 roughness 0.6 (skin + nail materials merged → 1 primitive),
#   flat normals, center, scale largest side to 0.57, bake
node prep.cjs hand_raw.glb hand.glb --fit 0.57
npx @gltf-transform/cli validate hand.glb   # 0 errors, 0 warnings
```

No simplify, no compression (no Draco / meshopt).

## Result

- Size: 214,772 bytes (~210 KB; bigger than raw because flat shading needs unwelded vertices)
- Triangles: 2,740 · vertices: 8,220 (POSITION + NORMAL, no UV, no texture)
- 1 node (identity transform), 1 mesh, 1 material (`neutral`), 0 textures, 0 animations
- Orientation: Y up, hand lies flat in the XZ plane (back of hand ~+Y, thumb dips toward -Y), fingers point to +Z, wrist at -Z
- Bounding box (world): x ±0.189, y ±0.104, z ±0.285 → 0.38 × 0.21 × 0.57 units (scale factor ×0.22 baked)
