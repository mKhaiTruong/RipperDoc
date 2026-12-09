# brain.glb

- File: `frontend/public/models/brain.glb`
- Source: "Brain" by J-Toastie, Poly Pizza — https://poly.pizza/m/YihDCHsOPO
- Raw file: https://static.poly.pizza/ced5c1af-0289-48ef-9622-ee4ba5382141.glb (121,876 bytes)
- License: CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/) — needs attribution
- Download date: 2026-12-09
- Style: low-poly, stylized (flat-shaded facets, recognizable lobes + cerebellum), not medically accurate

## Commands

```bash
# inspect
npx @gltf-transform/cli inspect ced5c1af-0289-48ef-9622-ee4ba5382141.glb
# center bounding box at origin
npx @gltf-transform/cli center ced5c1af-0289-48ef-9622-ee4ba5382141.glb brain.glb --pivot center
# neutral material (scratchpad script neutral-mat.js: rewrites GLB JSON chunk)
#   baseColorFactor [0.85, 0.83, 0.80, 1], metallic 0, roughness 0.6 (was pink-red, metallic 0.4)
node neutral-mat.js brain.glb brain-tmp.glb
npx @gltf-transform/cli validate brain-tmp.glb   # 0 errors, 0 warnings
```

No simplify, no compression (no Draco / meshopt) → plain `<model-viewer>` / three.js GLTFLoader works.

## Result

- Size: 121,416 bytes (~119 KB)
- Triangles: 2,224 · vertices: 4,448 (POSITION + NORMAL, no UV, no texture)
- 1 mesh, 1 material (`brain_colour`), 0 textures, 0 animations
- Orientation: Y up (node rotation from FBX converts Z-up → Y-up); long axis (front-back) along Z
- Bounding box (world, after center): x ±0.240, y ±0.227, z ±0.287 → ~0.48 × 0.45 × 0.57 units (~0.5 m-ish)
