# lungs.glb

- File: `frontend/public/models/lungs.glb`
- Source: "Vh-m-lung.stl" on Wikimedia Commons — https://commons.wikimedia.org/wiki/File:Vh-m-lung.stl
  - origin: HuBMAP Human Reference Atlas, 3D reference organ "lung, male" (Visible Human) — https://lod.humanatlas.io/ref-organ/
  - Commons lists author as "unknown"; credit the Human Reference Atlas (HuBMAP)
- Raw file: https://upload.wikimedia.org/wikipedia/commons/1/18/Vh-m-lung.stl (11,238,334 bytes, binary STL, 224,765 tris)
- License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) — needs attribution + note changes
- Download date: 2026-12-09
- Style: originally a realistic anatomical scan; heavily simplified (~1.2%) + flat shading → faceted low-poly look.
  Facets are less regular than the Poly-style brain/heart/hand (style match: ok). No trachea.

## Commands

```bash
# STL → GLB (scratchpad script stl2glb.cjs: parse binary STL, weld identical vertices, 1 mesh)
node stl2glb.cjs lung_raw.stl lung_conv.glb
# simplify with meshoptimizer (ratio 0.012, error 0.05) + same pipeline as heart.md:
#   bake transforms, neutral material [0.85, 0.83, 0.80, 1] metallic 0 roughness 0.6,
#   flat normals, center, scale largest side to 0.57, bake
node prep.cjs lung_conv.glb lungs.glb --simplify 0.012 --error 0.05 --fit 0.57
npx @gltf-transform/cli validate lungs.glb   # 0 errors, 0 warnings
```

No compression (no Draco / meshopt encoding) — simplify only changes the geometry.

## Result

- Size: 207,944 bytes (~203 KB)
- Triangles: 2,653 · vertices: 7,959 (POSITION + NORMAL, flat, no UV, no texture)
- 1 node (identity transform), 1 mesh (both lungs in one mesh), 1 material (`neutral`), 0 textures, 0 animations
- Orientation: Y up (apex up), anterior faces +Z (3-lobed right lung on screen-left from the front)
- Bounding box (world): x ±0.285, y ±0.252, z ±0.209 → 0.57 × 0.50 × 0.42 units (scale factor ×2.21 baked)
