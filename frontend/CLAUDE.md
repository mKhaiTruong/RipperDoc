# Frontend — FE agent

Stack: Vite + React + TypeScript + React Three Fiber (three.js, @react-three/drei).

## Cách làm việc (QUAN TRỌNG)

- Người dùng tự chạy `npm run dev` và xem thay đổi real-time qua HMR
    - KHÔNG tự chạy `npm run dev` / `npm run build` / mở trình duyệt / chụp màn hình
    - KHÔNG tạo file HTML demo riêng; mọi thứ nằm trong app Vite (`src/`)
- Sửa nhỏ, đúng chỗ:
    - dùng Edit thay vài dòng, KHÔNG viết lại cả file khi chỉ đổi một phần
    - không đọc lại file vừa sửa, không đọc `node_modules/`, `dist/`
- Component nhỏ: mỗi file 1 component, mục tiêu < ~150 dòng; quá thì tách
- Kiểm tra cuối việc (1 lần): `npx tsc --noEmit -p tsconfig.app.json`

## Cấu trúc

- `src/components/`: component UI
- `src/scenes/`: scene 3D (R3F)
- `src/styles/`: CSS, token màu ở `:root`
- `public/models/`: `.glb` (Asset agent quản lý, FE chỉ đọc)

## Giao diện

- Theme sáng, tông natural (xanh lá, xanh biển, nền trắng / kem), tránh neon gắt
    - ngoại lệ: phần cyberware (v1) được dùng neon / kim loại
- Thoáng, bo tròn nhiều, chạy được trên màn hình điện thoại
- Model 3D load lazy (`Suspense`), có trạng thái loading
