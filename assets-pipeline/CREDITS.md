# Credits

| Model | Nguồn | Tác giả | License | Đã chỉnh sửa |
|---|---|---|---|---|
| `brain.glb` (Brain, low-poly) | https://poly.pizza/m/YihDCHsOPO | J-Toastie | CC BY 3.0 | center về gốc tọa độ; đổi material sang màu trung tính sáng (metallic 0) |
| `heart.glb` (Heart, low-poly) | https://poly.pizza/m/5POtMKIT_Ze | Poly by Google | CC BY 3.0 | bake transform; center; scale (cạnh dài nhất 0.57); bỏ texture/UV; material trung tính sáng (metallic 0); flat normals |
| `hand.glb` (Hand, low-poly) | https://poly.pizza/m/btWmPNVSKUc | Poly by Google | CC BY 3.0 | bake transform; center; scale (cạnh dài nhất 0.57); gộp 2 material (da + móng) thành 1 material trung tính sáng; flat normals |
| `lungs.glb` (Vh-m-lung) | https://commons.wikimedia.org/wiki/File:Vh-m-lung.stl (gốc: HuBMAP Human Reference Atlas, https://lod.humanatlas.io/ref-organ/) | HuBMAP Human Reference Atlas (Commons ghi "unknown author") | CC BY 4.0 | STL → GLB; simplify còn ~1.2% (224,765 → 2,653 tam giác); center; scale (cạnh dài nhất 0.57); material trung tính sáng; flat normals |
| `cyber-hand-mk3.glb` (RD-H3 "Hexline Grip", cyberware hand) | tự làm — procedural, `assets-pipeline/blender/cyber_hand_mk3.py` (Blender bpy) | RipperDoc project | theo license của project (original work) | không có model gốc; concept ref (`docs/design-refs/hand/`) do user tạo bằng ChatGPT từ prompt của mình, chỉ dùng để tham khảo bằng mắt |
| `shadow_hand` (Shadow Hand E3M5 MJCF, **chỉ tham chiếu, không ship**) | https://github.com/google-deepmind/mujoco_menagerie/tree/main/shadow_hand (commit c78175e) | Shadow Robot Company; MJCF by Google DeepMind (MuJoCo Menagerie) | Apache-2.0 (`shadow_hand/LICENSE`) | không chỉnh sửa; tải về `assets-pipeline/lab/vendor/` (gitignored), chỉ dùng làm tay chuẩn để calibrate test trong MuJoCo lab |
