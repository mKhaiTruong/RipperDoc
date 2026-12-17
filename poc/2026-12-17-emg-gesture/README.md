# POC: EMG → cử chỉ → RD-H3

> Ngày: 2026-12-17 · Idea: docs/IDEAS.md › **EMG → hand** · Trạng thái: 📝 thẻ v2 (DB5 + Kaggle + TinyMyo), Khuê duyệt 2026-12-17 · Chặng 1 (LDA, RF) xong: **GO tạm thời** · CNN + TinyMyo chờ chạy trên Kaggle
> v1 dùng DB1 + chạy máy nhà. Đổi **trước khi có bất kỳ số nào**, vì: TinyMyo đã được finetune trên DB5, và Khuê dùng 4G nên mọi thứ nặng phải nằm trên Kaggle.

**Cần POC vì:** cơ chế mới hoàn toàn trong repo (tín hiệu sinh học, classifier), chưa có số nào.

## 1. Thẻ (viết trước khi chạy, không sửa ngưỡng sau khi thấy số)

| Mục | Nội dung |
|---|---|
| Giả thuyết | Từ 200 ms tín hiệu EMG cẳng tay, model **riêng cho từng người** phân biệt được 5 lớp (nghỉ, nắm, chỉ, xoè, pinch) với macro-F1 trung bình ≥ 0.80 trên các lần lặp chưa thấy |
| Baseline | Mốc sàn: luôn đoán lớp đông nhất. Baseline thật: RMS + waveform length mỗi kênh → **LDA** và **Random Forest** |
| Thử | (1) **1D-CNN** nhỏ tự train · (2) **TinyMyo** pretrained, finetune |
| Metric chính | Macro-F1 theo cửa sổ: tính từng người (gộp 6 fold), rồi lấy trung bình 10 người |
| Guardrail | (a) người tệ nhất ≥ 0.60; (b) lúc nghỉ, sau làm mượt, tay động nhầm ≤ 5 % cửa sổ; (c) độ trễ ra quyết định ≤ 300 ms (cửa sổ + làm mượt + tính toán, chỉ dùng dữ liệu quá khứ) |
| Ngưỡng GO | Model tốt nhất đạt macro-F1 ≥ 0.80 **và** cả 3 guardrail |
| Chọn model phức tạp hơn khi | Hơn model đơn giản tốt nhất ≥ 0.03 macro-F1 **và** thắng ở ≥ 7/10 người. Thứ tự đơn giản → phức tạp: LDA, RF, CNN, TinyMyo |
| NO-GO | Model tốt nhất < 0.60 |
| Ở giữa | 🔁 ITERATE: đúng 1 thay đổi, tối đa 1 vòng |
| Ngân sách | $0 · Kaggle bản miễn phí, tối đa 3 giờ GPU cho cả bảng |

Các ngưỡng là đề xuất của Claude cho một demo, không phải chuẩn y tế.

## 2. Dữ liệu: Ninapro DB5

| | |
|---|---|
| Nguồn | https://ninapro.hevs.ch/instructions/DB5.html, link trực tiếp, không cần tài khoản. `https://ninapro.hevs.ch/files/DB5_Preproc/s<1..10>.zip` |
| Dung lượng | 10 file, tổng 201 MB (tải từ Kaggle, không qua máy Khuê) |
| Nội dung | 10 người không khuyết chi, 52 cử chỉ + nghỉ, 6 lần lặp (nhãn `restimulus` thật dài khoảng 3–4 s), 2 vòng Myo = 16 kênh, 200 Hz |
| **License data** | ⚠️ Trang không hiển thị license. Trong mã HTML có dòng **bị ẩn** (comment) "Creative Commons Attribution No Derivatives 4.0". Xử lý: học tập / nghiên cứu, trích dẫn, **không commit và không đăng lại data** hay đoạn tín hiệu nào |
| Trích dẫn | Pizzolato et al., "Comparison of six electromyography acquisition setups on hand movement classification tasks", *PLOS ONE* 2017 |

**Lớp** (theo hình `SData_Movements.png` của Ninapro): nghỉ = Rest · xoè = B5 (abduction of all fingers) · nắm = B6 (fist) · chỉ = B7 (pointing index) · pinch = C15 (tip pinch grasp).

**Chia dữ liệu:** xoay vòng theo lần lặp, 6 fold. Mỗi fold: 1 lần lặp để test, 1 để dev (chọn epoch, làm mượt), 4 để train. Lý do: 1 lần lặp test duy nhất chỉ có 40 lượt cử chỉ cho cả 10 người, quá ít. Paper TinyMyo dùng train 1-3-4-6, val 2, test 5 trên đủ 52 cử chỉ, nên **số của mình không so trực tiếp với số trong paper được**.
**Cửa sổ:** 200 ms (40 mẫu), bước 50 ms, không vắt qua ranh giới cử chỉ hoặc lần lặp. Nhãn `restimulus` / `rerepetition`. Lớp nghỉ lấy bớt cho cân, riêng guardrail (b) tính trên toàn bộ đoạn nghỉ của test.
**Lọc / chuẩn hoá:** chỉ tính thống kê trên train, và lọc kiểu nhân quả (không nhìn tương lai), vì đích đến là điều khiển thời gian thực.

**Kiểm tra trước khi train** (`check_data.py`, sai thì dừng):
1. Số trong `restimulus` khớp số thứ tự trong hình (có thể bị cộng dồn giữa các bài).
2. Trường `frequency` = 200 Hz, độ dài khớp khoảng 5 s / lần lặp, đủ 6 lần lặp.
3. Đoạn nghỉ thuộc lần lặp nào. Thực tế: đoạn nghỉ mang số của cử chỉ **ngay sau** nó, chỉ phần đuôi file là 0.
4. **Bẫy khác bài đo:** pinch ở bài C, 3 cử chỉ kia ở bài B, nên model có thể nhận ra *bài đo* thay vì cử chỉ. Lấy nghỉ từ cả hai bài rồi train thử "nghỉ bài B vs nghỉ bài C". Macro-F1 > 0.70 → cảnh báo và báo thêm kết quả 4 lớp không có pinch.

## 3. Model HuggingFace: TinyMyo

| | |
|---|---|
| Weights | [`braindecode/tinymyo-pretrained`](https://huggingface.co/braindecode/tinymyo-pretrained), 3.57M tham số, 14 MB; bản gốc [`PulpBio/TinyMyo`](https://huggingface.co/PulpBio/TinyMyo) |
| Pretrain trên | Ninapro DB6, DB7, emg2pose, ở 2 kHz (DB5 không nằm trong đó) |
| Đầu vào | Dùng **400 mẫu** (200 ms nội suy lên 2 kHz, đúng tần số lúc pretrain). Model card ghi 1000; đổi trước khi chạy TinyMyo, muốn thử thì `--input-samples 1000` |
| **License** | **CC BY-ND 4.0**: finetune để học thì được, nhưng **không chia sẻ weights đã finetune**. Nếu GO và muốn vào app public thì phải hỏi tác giả hoặc dùng LDA / RF / CNN của mình |
| Kỳ vọng | Vừa phải: benchmark [arXiv 2611.08199](https://arxiv.org/abs/2611.08199) báo pretrain gần như không giúp trên DB5 |

## 4. Cách chạy (Kaggle)

Notebook `kaggle_emg.ipynb` chỉ là lớp mỏng gọi CLI; mỗi lệnh viết đủ tham số. Xem notebook.

## 5. Kết quả

Chặng 1, chạy trên laptop 2026-12-17 bằng đúng lệnh trong notebook, 10 người × 6 fold, không chỉnh gì sau khi thấy điểm. Manager chạy lại RF cho người 5: khớp (0.957).

| | Lớp đông nhất | LDA | Random Forest | 1D-CNN | TinyMyo | Ngưỡng |
|---|---|---|---|---|---|---|
| Macro-F1 trung bình | 0.083 | 0.857 | **0.909** | chờ | chờ | ≥ 0.80 |
| Người tệ nhất | 0.073 | 0.806 | 0.834 | | | ≥ 0.60 |
| Động nhầm lúc nghỉ | 100 % | 5.3 % ❌ | 4.4 % | | | ≤ 5 % |
| Độ trễ (ms) | 200 | 251 | 293 | | | ≤ 300 |
| 4 lớp không pinch (tham khảo) | | 0.863 | 0.911 | | | |

Lỗi hay gặp của RF: nắm → chỉ 8 %, chỉ → nắm 6 %, pinch → nghỉ 4 %, nắm → xoè 4 %.

**Vì sao GO này mong manh**
- Độ trễ 293 ms gồm khoảng 43 ms tính toán trên laptop; CPU chậm hơn là vượt 300. Theo định nghĩa của thẻ, nó **chưa** tính tối đa 50 ms chờ cửa sổ kế và khoảng 8–24 ms trễ của filter. Tính cả vào thì RF trượt.
- Động nhầm 4.4 % là trung bình; người 2, 7, 8, 9 vượt 5 %, tệ nhất 8.5 %.
- Nghỉ bài B vs nghỉ bài C phân biệt được (LDA 0.73, RF 0.78, mức cảnh báo 0.70). Bù lại, bỏ pinch thì điểm không giảm.
- Cửa sổ vắt qua lúc chuyển cử chỉ bị bỏ ra, nên lỗi lúc bắt đầu cử động chưa được đo.

## 6. Quyết định

**GO tạm thời với Random Forest.** Chốt sau khi có CNN và TinyMyo: theo luật ở mục 1, chúng cần ≥ 0.939 và thắng ≥ 7/10 người mới thay được RF.

## 7. Để sau (không làm trong POC này)

- TinyMyo train **từ đầu** (cùng kiến trúc, không pretrain): cách duy nhất đo được pretrain giúp bao nhiêu.
- Demo tín hiệu ghi sẵn → RD-H3 trong MuJoCo: chỉ khi GO.
- Người lạ (cross-subject), điện cực lệch, mỏi cơ, đeo thật, người khuyết chi.
