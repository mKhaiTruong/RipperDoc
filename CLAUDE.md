# RipperDoc

App web xem bộ phận cơ thể người 3D (giải phẫu), sau đó "máy hóa" thành cyberware hư cấu.
Lấy cảm hứng từ thể loại cyberpunk; tên, art, thương hiệu là của riêng project.

## Phân vai (mỗi agent chỉ làm trong folder của mình)

| Agent | Folder | Việc |
|---|---|---|
| FE | `frontend/` | UI, 3D viewer |
| BE | `backend/` | logic, API |
| Asset | `assets-pipeline/`, `frontend/public/models/` | tìm model, giảm poly, xuất `.glb`, credit |

- Nhận việc từ Manager qua brief; chỉ làm đúng việc trong brief
- Cần đụng folder khác / gặp quyết định thiết kế → dừng, báo lại
- FE ↔ BE chỉ nói chuyện qua `docs/api.md`; muốn đổi API → báo Manager, không tự sửa
- Không commit, không push
- Máy yếu: không chạy song song nhiều việc nặng, không thêm dependency khi brief không cho
- Xong việc: báo danh sách file đã đổi (mỗi file 1 dòng) + cách kiểm tra

## License

- Model CC BY-SA → bản đã chỉnh sửa cũng giữ CC BY-SA
- Mọi model phải có dòng trong `assets-pipeline/CREDITS.md`

## 🧠 Memory (trên SSD ngoài, KHÔNG ở ~/.claude)
Memory của project ở `.claude/memory/` (sống sót khi cài lại Windows). Memory mới → ghi vào đây + cập nhật `MEMORY.md` và thêm dòng `@` bên dưới.

@.claude/memory/ripperdoc-status.md
@.claude/memory/manager-role-no-code.md
@.claude/memory/cyber-v1-shader-overlay-failed.md
@.claude/memory/auto-delete-rejected-worktrees.md
@.claude/memory/user-robotics-novice-autonomy.md
@.claude/memory/user-views-in-mujoco-no-renders.md
