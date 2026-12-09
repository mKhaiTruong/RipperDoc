# heart.glb

- File: `frontend/public/models/heart.glb`
- Source: "Heart" by Poly by Google, Poly Pizza — https://poly.pizza/m/5POtMKIT_Ze
- Raw file: https://static.poly.pizza/a82a0fd9-24dc-429c-ae5b-f894b0778171.glb (28,500 bytes)
- License: CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/) — needs attribution
- Download date: 2026-12-09
- Style: low-poly, flat-shaded anatomical heart (ventricles + aorta, pulmonary trunk, vena cava stubs) — not a ❤️ symbol, not medically accurate

## Commands

```bash
# inspect (raw: 1 node, no transform; 733 tris; POSITION + TEXCOORD_0, no NORMAL; 1 palette texture)
node prep.cjs heart_raw.glb x --inspect-only
# process (scratchpad script prep.cjs, uses @gltf-transform/core + functions from the npx cache):
#   flatten + clearNodeTransform (bake node TRS into vertices), neutral material
#   baseColorFactor [0.85, 0.83, 0.80, 1], metallic 0, roughness 0.6, remove texture + UV,
#   join/weld, unweld + recompute normals (= flat shading), center bbox at origin,
#   uniform scale so the largest side = 0.57 (same as brain), bake again
node prep.cjs heart_raw.glb heart.glb --fit 0.57
npx @gltf-transform/cli validate heart.glb   # 0 errors, 0 warnings
```

No simplify, no compression (no Draco / meshopt).

## Result

- Size: 58,228 bytes (~57 KB)
- Triangles: 733 · vertices: 2,199 (POSITION + NORMAL, flat, no UV, no texture)
- 1 node (identity transform, everything baked), 1 mesh, 1 material (`neutral`), 0 textures, 0 animations
- Orientation: Y up (apex down, great vessels up); front faces +Z
- Bounding box (world): x ±0.221, y ±0.285, z ±0.197 → 0.44 × 0.57 × 0.39 units (scale factor ×0.0097 baked)
