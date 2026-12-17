# POC: EMG → cử chỉ → RD-H3

> Ngày: 2026-12-17 · Commit: `ca9b9de` · Idea: docs/IDEAS.md › **EMG → hand** · Trạng thái: 📝 thẻ đã viết, **chưa chạy**, chờ Khuê duyệt

**Cần POC vì:** cơ chế mới hoàn toàn trong repo (tín hiệu sinh học, classifier), chưa có số nào.

## 1. Thẻ (viết trước khi chạy, không sửa ngưỡng sau khi thấy số)

| Mục | Nội dung |
|---|---|
| Giả thuyết | Từ 200 ms tín hiệu EMG cẳng tay, model **riêng cho từng người** phân biệt được 5 lớp (nghỉ, nắm, chỉ, xoè, pinch) với macro-F1 trung bình ≥ 0.80 trên các lần lặp chưa thấy |
| Baseline | Repo chưa có gì. Mốc sàn: luôn đoán lớp đông nhất. Baseline thật: feature RMS + waveform length mỗi kênh → **LDA** và **Random Forest**, tự đo trên cùng split |
| Thử | 1D-CNN nhỏ trên cùng cửa sổ (Chặng 2) |
| Metric chính | Macro-F1 theo cửa sổ: tính từng người, rồi lấy trung bình 10 người |
| Guardrail | (a) người tệ nhất ≥ 0.60; (b) lúc nghỉ, sau khi làm mượt, tay động nhầm ≤ 5 % cửa sổ; (c) độ trễ ra quyết định ≤ 300 ms (gồm cửa sổ + làm mượt + tính toán, chỉ dùng dữ liệu quá khứ) |
| Ngưỡng GO | Model tốt nhất đạt macro-F1 ≥ 0.80 **và** cả 3 guardrail |
| Chọn CNN khi | Hơn model cổ điển tốt nhất ≥ 0.03 macro-F1 **và** thắng ở ≥ 7/10 người. Không thì dùng model cổ điển |
| NO-GO | Model tốt nhất < 0.60 sau Chặng 2 |
| Ở giữa | 🔁 ITERATE: đúng 1 thay đổi, tối đa 1 vòng |
| Ngân sách | $0 API · tải khoảng 230 MB · chỉ CPU, tối đa 30 phút máy chạy · 1 agent |

Các ngưỡng là đề xuất của Claude cho một demo, không phải chuẩn y tế.

## 2. Dữ liệu: Ninapro DB1

| | |
|---|---|
| Nguồn | https://ninapro.hevs.ch/instructions/DB1.html, zip theo từng người, link trực tiếp, không cần tài khoản |
| Dung lượng | s1 / s2 / s3 / s27 = 20.7 / 25.8 / 23.1 / 21.8 MB |
| Nội dung | 27 người không khuyết chi, 52 cử chỉ + nghỉ, 10 lần lặp, 10 điện cực, 22 cảm biến găng tay, 100 Hz |
| **License** | ⚠️ **Không thấy ghi** trên trang chủ và trang DB1, code, publications (đọc 2026-12-17). Chỉ yêu cầu trích dẫn paper. Trang lưu trữ cũ (Idiap) ghi công khai "for academic purposes" |
| Cách xử lý | Dùng cho học tập / nghiên cứu. **Không commit data** hay đoạn tín hiệu nào (repo public, `.gitignore` đã chặn). Trích dẫn paper. Muốn đưa data hoặc model đã train vào app public / bán → hỏi nhóm Ninapro trước |

Trích dẫn (trang DB1 yêu cầu): Atzori et al., *Scientific Data* 2014; Atzori et al., *IEEE TNSRE* 2014; "Building the NINAPRO Database".

**Lớp** (theo hình `SData_Movements.png` của Ninapro):

| Lớp | Cử chỉ |
|---|---|
| nghỉ | Rest |
| xoè | B5, abduction of all fingers |
| nắm | B6, fingers flexed together in fist |
| chỉ | B7, pointing index |
| pinch | C15, tip pinch grasp |

**Người:** s1–s10. **Split theo lần lặp:** train 1, 3, 4, 6, 9 · dev 8, 10 (chọn tham số, làm mượt) · test 2, 5, 7 (chỉ mở 1 lần, lúc báo số).
**Cửa sổ:** 200 ms (20 mẫu), bước 50 ms, không vắt qua ranh giới cử chỉ hoặc lần lặp. Nhãn `restimulus` / `rerepetition`. Lớp nghỉ lấy bớt cho cân với các lớp khác, riêng guardrail (b) tính trên toàn bộ đoạn nghỉ của test.

**Kiểm tra trước khi train** (sai thì dừng, báo lại):
1. Số trong cột `restimulus` có khớp số thứ tự trong hình không (có thể bị cộng dồn giữa các bài).
2. Tần số lấy mẫu 100 Hz có khớp độ dài dữ liệu không (con số này lấy từ paper khác, trang DB1 không ghi).
3. Đoạn nghỉ được gán lần lặp nào (gán theo cử chỉ ngay trước nó nếu dữ liệu để 0).
4. **Bẫy khác bài đo:** pinch nằm ở bài C, 3 cử chỉ kia ở bài B, nên model có thể nhận ra *bài đo* thay vì cử chỉ. Lấy nghỉ từ cả hai bài, rồi train thử "nghỉ bài B vs nghỉ bài C". Nếu macro-F1 > 0.70 thì ghi cảnh báo và báo thêm kết quả 4 lớp không có pinch.

## 3. Các chặng

1. **Cổ điển:** tải, 4 bước kiểm tra, LDA + Random Forest. Cần `numpy`, `scipy`, `scikit-learn`.
2. **CNN:** 1D-CNN nhỏ, 3 seed. Cần thêm `torch` bản CPU.
3. **Demo (chỉ khi GO):** phát tín hiệu test đã ghi → dự đoán → RD-H3 v3.2 cử động trong MuJoCo, hiện nhãn thật cạnh nhãn đoán.

Code ở folder này, có `.venv` riêng, không đụng code chính.

**Không chứng minh được gì về:** dùng cho người lạ (cross-subject), điện cực bị lệch, mỏi cơ, đeo thật theo thời gian thực, người khuyết chi.

## 4. Kết quả

_Chưa chạy._

| | Đoán lớp đông nhất | LDA | Random Forest | 1D-CNN |
|---|---|---|---|---|
| Macro-F1 trung bình | | | | |
| Người tệ nhất | | | | |
| Động nhầm lúc nghỉ | | | | |
| Độ trễ | | | | |

Kèm: confusion matrix, macro-F1 từng người, 3–5 lỗi tiêu biểu.

## 5. Quyết định

_Chưa có._
