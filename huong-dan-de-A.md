# Hướng dẫn làm Đề A — Tìm thêm ảnh có người nhỏ bị bỏ sót (Nhóm 2 người · 120 phút)

Dựa trên yêu cầu lab **120 phút** và rubric chấm điểm (chấm mạnh vào **bằng chứng kiểm chứng, đối chứng công bằng, không cần thắng baseline, không bắt buộc GPU**), dưới đây là thiết kế kỹ thuật và kế hoạch chia việc song song cho nhóm 2 người.

---

## 1. Chốt thiết kế kỹ thuật (chạy mượt trên CPU, không cần GPU)

- **Dữ liệu:** Tải **200 ảnh** từ `COCO 2017 validation` (dùng snippet `fiftyone` ở slide 49 với `seed=16`, nhớ lấy kèm `license_url`).
  - Lọc bỏ ảnh không rõ bản quyền vào `role=excluded`.
  - Chia cứng **40 ảnh làm `dev`** và **~160 ảnh làm `pool`** (giả lập kho chưa gán nhãn).
- **Mô hình cần tìm lỗi (Target Detector):** `ssdlite320_mobilenet_v3_large` của `torchvision` (nhẹ, chạy CPU 200 ảnh chỉ ~20–30 giây, và vì resize về 320×320 nên rất hay bỏ sót người nhỏ).
- **Định nghĩa lỗi mục tiêu (`protocol.target_failure`):**
  - **Người nhỏ:** Ground-truth box lớp `person` (`iscrowd=0`) có **chiều cao `< 32 px`** *(hoặc diện tích `< 32×32 px` theo chuẩn COCO small object — kiểm tra nhanh trên `dev` xem định nghĩa nào cho ít nhất 5–10 ảnh lỗi rồi chốt cố định trước khi chạm vào `pool`)*.
  - **Bị bỏ sót (False Negative):** Không có dự đoán lớp `person` nào của SSDlite đạt `score >= 0.30` và `IoU >= 0.50` với GT box đó.
  - **Ảnh đạt `verified=true`:** Có **ít nhất 1** người nhỏ bị bỏ sót.
- **Ngân sách chọn (`K = 20`) & Đối chứng:**
  - **`baseline`:** Chọn ngẫu nhiên `K = 20` ảnh từ `pool` (`seed = 16`).
  - **`proposed`:** Chạy SSDlite trên `dev` để tìm các ảnh lỗi làm tập mẫu (`E_seed`), trích vector đặc trưng bằng `ResNet18` (pre-trained, L2-normalize) cho `E_seed` và `pool` (**tuyệt đối không đọc nhãn `pool`**), rồi xếp hạng theo `max cosine similarity` (đúng công thức slide 58) để lấy top `K = 20`.
- **Cách ăn nhanh +15 điểm Thử thách bổ sung:**
  1. Chạy `baseline` thêm **10 seeds** (VD: seed 16–25) để báo trung bình ± độ lệch chuẩn trong báo cáo (file `evidence/selected.csv` vẫn giữ đúng `seed=16`).
  2. Thử thêm **1 phương pháp đề xuất số 2** (không đụng nhãn `pool`): ví dụ **tín hiệu tin cậy thấp cho box nhỏ** (lấy các ảnh `pool` mà SSDlite có dự đoán `person` chiều cao `< 32 px` với `score` nằm trong khoảng `[0.05, 0.30)`) hoặc **bất đồng giữa 2 detector** (SSDlite320 vs FasterRCNN/YOLOv8n). So sánh 2 phương pháp trong báo cáo sẽ rất ấn tượng.

---

## 2. Chia việc hợp lý cho nhóm 2 người (120 phút)

### Phút 00–15: Cả 2 người cùng chốt (15 phút)
- Thống nhất `group_id` (mã nhóm), môi trường chạy (Colab hay máy cá nhân), định nghĩa `target_failure`, `K = 20`.
- Copy nguyên thư mục mẫu `A/` để làm repo/notebook nộp bài.

### Phút 15–100: Chia 2 luồng làm song song

| Giai đoạn | **Người 1 — Dữ liệu, Quyền & Kiểm chứng** | **Người 2 — Nghiên cứu, Thuật toán & Phân tích lỗi** |
| :--- | :--- | :--- |
| **15–40** | • Tải 200 ảnh COCO 2017 val (`seed=16`), kiểm tra URL giấy phép từng ảnh.<br>• Chia cứng `dev` (40 ảnh) / `pool` (160 ảnh), xuất **2 file riêng**: metadata ảnh `pool` (không có nhãn) đưa Người 2, giữ riêng file nhãn GT của `pool` để khóa.<br>• Xuất `A/data_manifest.csv` đầy đủ 16 cột, UTF-8. | • Đọc nhanh 2 tài liệu gốc từ slide 61–63 (VD: COCO paper/terms `[R19]`, Torchvision SSDlite320 `[R26]`, ResNet18 `[R27]`, FiftyOne Similarity Search `[R10]`).<br>• Viết code chạy `SSDlite320` + hàm trích embedding `ResNet18` (chạy thử trên 5 ảnh trước cho mượt).<br>• Viết trước mục **Vấn đề và nghiên cứu** trong `A/README.md`. |
| **40–75** | • Viết hàm kiểm chứng `verify_failure(preds, gt)` tính IoU 0.50 & ngưỡng 0.30.<br>• Chạy xác minh trên tập **`dev`** để đưa danh sách `seed_error_ids` cho Người 2.<br>• Điền khung `A/submission.json` và mục **Dữ liệu và quyền sử dụng** + **Cài đặt và chạy lại**. | • Dùng `seed_error_ids` từ `dev` và ảnh `pool` (không có nhãn) để chạy:<br>&nbsp;&nbsp;1. `baseline` (`seed=16` + bonus 10 seeds).<br>&nbsp;&nbsp;2. `proposed` (ResNet18 cosine max).<br>&nbsp;&nbsp;3. *(Bonus)* Phương pháp 2 (low-conf small box / 2-model disagreement).<br>• Khóa danh sách top `K=20` của từng cách gửi lại Người 1. |
| **75–100** | • **Mở nhãn GT của `pool`**, chấm `verified` (`true`/`false`), xuất `A/evidence/selected.csv`.<br>• Tính tỷ lệ (kèm tử số/mẫu số) & chênh lệch điểm phần trăm.<br>• Vẽ và lưu tối thiểu **3–4 ảnh minh họa** (khung GT người nhỏ bị bỏ sót vs dự đoán SSDlite; chỉ chọn ảnh `share_allowed=yes` và ghi nguồn CC). | • Dựa trên bảng kết quả và ảnh minh họa, viết mục **Đối chứng và kết quả** (bảng so sánh + kết quả thử thách bổ sung).<br>• Soi kỹ 1–2 ca `proposed` bị sai (`verified=false`) để viết mục **Phân tích lỗi và bước tiếp theo** (VD: embedding toàn cảnh bị nhiễu bởi nền đường phố/sân bãi giống nhau dù không có người nhỏ, nên bước tiếp theo nên dùng crop/tile hoặc kết hợp tín hiệu detector). |

### Phút 100–120: Ghép bài, rà soát bẫy mất điểm & luyện Demo (Cả 2 người)
- Chạy lại từ đầu 1 lần để chắc chắn không lỗi đường dẫn/thiếu thư viện (`pip freeze > requirements.txt`).
- Ghi rõ mục **Demo và đóng góp** trong `A/README.md`.
- Khi demo: **Người 1** chạy lại 1 bước tái lập (ví dụ bước xếp hạng + mở nhãn) và trình bày quyền dữ liệu/cách chia tập; **Người 2** giải thích thuật toán, bảng đối chứng và phân tích 1 ca sai.

---

## 3. Checklist 5 "bẫy" dễ bị trừ điểm hoặc không nghiệm thu

1. **Không rò rỉ nhãn `pool`:** Tuyệt đối không dùng GT của `pool` khi trích đặc trưng, lọc ảnh hay xếp hạng — chỉ mở nhãn sau khi chốt top `K`.
2. **Không nhầm `group_id`:**
   - Trong `A/submission.json`: `group_id` = mã **nhóm học viên** (VD `"NHOM-05"`).
   - Trong `A/data_manifest.csv`: `group_id` = mã **cảnh/phiên thu** (với COCO không có scene ID thì ghi `unknown` hoặc ID ảnh và giải thích rõ).
3. **Quyền chia sẻ ảnh minh họa:** Chỉ nhúng/đẩy lên repo các ảnh có giấy phép cho phép chia sẻ (`share_allowed=yes`, ghi rõ `license_ref` + `source_url` trong manifest).
4. **Định dạng CSV & JSON:** Giữ nguyên tên file, tên cột, dùng `true`/`false` chữ thường trong CSV, đổi `"status": "completed"` trong `submission.json`.
5. **Báo cáo số liệu:** Luôn ghi đủ **tử số/mẫu số** (VD `9/20 = 45%`) và chênh lệch theo **điểm phần trăm** (nếu baseline bằng `0/20` thì không được ghi "gấp X lần").
