# Day 16 · Đề A · Tìm thêm ảnh có người nhỏ bị bỏ sót

Tìm thêm ảnh chứa người nhỏ mà mô hình đã bỏ sót. So sánh cách tìm của nhóm với chọn ngẫu nhiên. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề A. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Trong `protocol.target_failure`, định nghĩa người nhỏ và thế nào là một ca bỏ sót. Nếu dùng mô hình phát hiện, ghi phiên bản, ngưỡng tin cậy và ngưỡng IoU (độ chồng giữa hai khung bao) dùng để xác minh.
- Chọn cùng `K` ảnh từ cùng kho ứng viên cho hai cách. Dùng chọn ngẫu nhiên làm đối chứng. Tách tập dùng để phát triển phương pháp khỏi kho ứng viên. Nếu giả lập kho chưa gán nhãn, chỉ mở nhãn sau khi đã chốt danh sách.
- Điền `evidence/selected.csv`. Đặt `method=baseline` cho chọn ngẫu nhiên và `method=proposed` cho cách của nhóm. Đánh `rank` từ 1 đến `K` riêng cho mỗi cách. `verified=true` khi ảnh có lỗi mục tiêu đã xác minh, `false` khi đã kiểm và ảnh không có lỗi đó.
- Báo tỷ lệ ảnh có lỗi mục tiêu cho từng cách và mức chênh theo điểm phần trăm. Nếu đối chứng bằng 0, chỉ báo chênh lệch. Minh họa ít nhất **3 ảnh** đúng hoặc sai bằng tư liệu được phép chia sẻ.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "A",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "image",
    "baseline": {
      "name": "Lấy mẫu ngẫu nhiên",
      "seed": 16
    },
    "proposed": {
      "name": "Tìm ảnh tương tự",
      "seed": null
    },
    "split_rule": "Tách tập dev khỏi kho ứng viên theo cảnh.",
    "verification_rule": "Đối chiếu nhãn gốc và dự đoán sau khi khóa danh sách. Ngưỡng tin cậy 0,30 và IoU 0,50.",
    "k": 2,
    "target_failure": "Ảnh có ít nhất một người cao dưới 32 px mà detector bỏ sót."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,img-02,false,README.md
baseline,2,img-03,false,README.md
proposed,1,img-01,true,README.md
proposed,2,img-02,false,README.md
```

Kết quả ví dụ: đối chứng 0/2, cách của nhóm 1/2, chênh lệch **+50 điểm phần trăm**.

## Khung báo cáo nộp bài

Điền nội dung thật dưới từng mục sau.

### Vấn đề và nghiên cứu

#### 1. Phạm vi bài toán và định nghĩa lỗi mục tiêu
- **Phạm vi:** Tìm thêm ảnh chứa **người nhỏ bị mô hình phát hiện bỏ sót** (False Negative) từ kho ứng viên chưa gán nhãn `pool` (160 ảnh, tách cứng từ 200 ảnh lấy mẫu ngẫu nhiên `seed=16` của `COCO 2017 Validation`, giữ riêng 40 ảnh làm tập phát triển `dev`) với ngân sách chọn cố định `K = 20` ảnh cho mỗi phương pháp.
- **Mô hình mục tiêu (Target Detector):** `ssdlite320_mobilenet_v3_large` (weights `COCO_V1` của `torchvision`).
- **Định nghĩa lỗi mục tiêu (`protocol.target_failure`):**
  - **Người nhỏ:** Ground-truth box lớp `person` (`iscrowd = 0`) có chiều cao `< 32 px` (tham chiếu chuẩn vật thể nhỏ `32×32 px` của COCO; kiểm tra nhanh trên tập `dev` cho thấy có `7/40` ảnh chứa ít nhất 1 người `height < 32 px` và `8/40` ảnh có `area < 32×32 px`, đủ tạo tập mẫu lỗi hạt giống `E_seed` mà không cần chạm vào `pool`).
  - **Bị bỏ sót (False Negative):** Không có dự đoán lớp `person` nào của `SSDlite320` đạt đồng thời độ tin cậy `score >= 0.30` và `IoU >= 0.50` so với GT box người nhỏ đó.
  - **Ảnh đạt `verified = true`:** Có ít nhất 1 người nhỏ bị bỏ sót theo điều kiện trên.
- **Nguyên tắc chống rò rỉ dữ liệu:** Tuyệt đối không đọc hoặc dùng nhãn GT của `pool` khi trích đặc trưng, lọc hay xếp hạng; nhãn `pool` được khóa riêng và chỉ mở để chấm `verified` sau khi đã chốt danh sách top `K = 20`.

#### 2. Giả thuyết nghiên cứu
Các ảnh khiến `SSDlite320` bỏ sót người nhỏ thường có đặc điểm bối cảnh toàn cảnh và bố cục tương đồng (ví dụ: cảnh góc rộng ngoài trời, đường phố, sân thể thao, bãi biển hoặc cảnh có chủ thể ở xa). Do đó, nếu dùng các ảnh lỗi đã xác minh trên tập `dev` làm tập hạt giống (`E_seed`), trích vector đặc trưng bằng `ResNet18` (pre-trained, chuẩn hóa L2) và xếp hạng ảnh trong `pool` theo độ tương đồng cosine cực đại:

$$s(x) = \max_{e \in E_{\text{seed}}} \cos\big(\phi(x), \phi(e)\big)$$

thì top `K = 20` ảnh được chọn (`proposed`) sẽ đạt tỷ lệ ảnh chứa lỗi mục tiêu (`verified = true`) cao hơn so với lấy mẫu ngẫu nhiên (`baseline`, `seed = 16`).

#### 3. Tài liệu kỹ thuật gốc đã đọc
1. **COCO Dataset Paper & Terms of Use `[R19]`** — Lin et al. (2014), *Microsoft COCO: Common Objects in Context* (ECCV 2014) và [COCO Terms of Use](https://cocodataset.org/#termsofuse):
   - Chuẩn COCO phân loại vật thể nhỏ ($\text{AP}_{\text{small}}$) là các đối tượng có diện tích `< 32×32 px` (`< 1024 px²`), làm căn cứ kỹ thuật trực tiếp cho ngưỡng người nhỏ (`height < 32 px`).
   - Nhãn COCO phát hành theo giấy phép `CC BY 4.0`, trong khi ảnh gốc thuộc bản quyền của tác giả trên Flickr theo từng giấy phép Creative Commons riêng; các ảnh mang điều khoản `NoDerivs` (`by-nd`, `by-nc-nd`) không được phép chia sẻ bản chỉnh sửa/vẽ đè khung bao (`share_allowed = no`).
2. **Torchvision `ssdlite320_mobilenet_v3_large` `[R26]`** — [PyTorch Torchvision Detection Docs](https://pytorch.org/vision/stable/models/generated/torchvision.models.detection.ssdlite320_mobilenet_v3_large.html) (`SSDLite320_MobileNet_V3_Large_Weights.COCO_V1`):
   - Detector một giai đoạn siêu nhẹ (~3.4M tham số, ~0.58 GFLOPS, COCO `val2017` box mAP = `21.3`), chạy nhanh trên CPU mà không cần GPU.
   - Do kiến trúc resize ảnh đầu vào về cố định `320×320`, các đối tượng người nhỏ (`< 32 px` trên ảnh gốc ~640×480) bị suy giảm độ phân giải nghiêm trọng trên feature map, tạo ra lỗi bỏ sót rõ rệt và thực tế để khai thác.
3. **ResNet18 `[R27]`** — He et al. (2016), *Deep Residual Learning for Image Recognition* (CVPR 2016) & [Torchvision ResNet18 Docs](https://pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html) (`ResNet18_Weights.DEFAULT`):
   - Khi thay tầng phân loại cuối `fc` bằng `Identity`, mô hình xuất vector đặc trưng 512 chiều sau lớp Global Average Pooling; gọn nhẹ trên CPU và chuẩn hóa L2 giúp phép tính cosine similarity quy về tích vô hướng nhanh, ổn định.
4. **FiftyOne Similarity Search `[R10]`** — [Voxel51 FiftyOne Brain Docs](https://docs.voxel51.com/user_guide/brain.html#similarity):
   - Khuyến nghị lập chỉ mục vector embedding đã chuẩn hóa và truy vấn lân cận theo khoảng cách/độ tương đồng cosine để ưu tiên tìm các mẫu có đặc điểm thị giác gần với nhóm ca lỗi đã biết, tối ưu ngân sách kiểm tra `K`.

#### 4. Lý do chọn phương pháp
- **Phù hợp ràng buộc CPU & thời gian lab:** Cả `SSDlite320` và `ResNet18` đều nhẹ, chạy toàn bộ 200 ảnh mượt mà trên CPU, không cần huấn luyện lại và cho kết quả tất định (`seed = null`) ở bước xếp hạng.
- **Công bằng & dễ kiểm chứng:** Phương pháp chỉ sử dụng thông tin từ `dev` (`E_seed`) và ảnh thô của `pool`, đảm bảo tách bạch hoàn toàn với nhãn `pool`.
- **Mở rộng đối chiếu (Thử thách bổ sung):** Ngoài so sánh với `baseline` (`seed = 16` và thống kê thêm 10 seeds để đánh giá độ biến thiên), nhóm dự kiến đối chiếu thêm phương pháp không dùng nhãn thứ 2 dựa trên **tín hiệu tin cậy thấp của box người nhỏ** (`score` trong `[0.05, 0.30)`, `height < 32 px` từ `SSDlite320`) nhằm so sánh hiệu quả giữa đặc trưng toàn cảnh (ResNet18) và tín hiệu cục bộ từ chính detector.

### Dữ liệu và quyền sử dụng

#### 1. Lý do chọn dữ liệu và cách chia tập
- **Nguồn dữ liệu:** Lấy mẫu con từ **COCO 2017 Validation** (`instances_val2017.json`, `5.000` ảnh gốc) vì bộ dữ liệu có sẵn nhãn khung bao lớp `person` (`iscrowd`, kích thước pixel chính xác), đa dạng bối cảnh ngoài trời/đô thị có người ở xa và có sẵn URL giấy phép từng ảnh để kiểm quyền minh bạch.
- **Cách chia tập & chống rò rỉ nhãn:**
  - Sắp xếp tất định toàn bộ `5.000` ảnh COCO `val2017` theo `image_id`, xáo trộn với `seed = 16` và lấy `200` ảnh đầu tiên (`scripts/01_prepare_data.py`).
  - Chia cứng **`40` ảnh đầu làm tập `dev`** (dùng để tìm tập lỗi hạt giống `E_seed` qua `work/dev_gt.json`) và **`160` ảnh tiếp theo làm kho ứng viên `pool`** (`work/pool_metadata.csv` hoàn toàn **không chứa nhãn**).
  - Toàn bộ nhãn GT của `pool` được tách và khóa riêng trong `locked/pool_gt_LOCKED.json` (đã đưa vào `.gitignore`), chỉ mở ở bước xác minh cuối cùng sau khi các phương pháp đã chốt danh sách `K = 20`.
- **Số mẫu, số cảnh và giới hạn:**
  - Tổng cộng `200` ảnh (`dev = 40`, `pool = 160`, `excluded = 0`), mỗi ảnh được lưu kèm `sha256` checksum trong `A/data_manifest.csv`.
  - **Giới hạn về `group_id` (nhóm cảnh):** Ảnh COCO 2017 được thu thập độc lập từ Flickr và không cung cấp mã chuyến/cảnh (`scene_id` / `session_id`), do đó cột `group_id` trong `A/data_manifest.csv` được ghi trung thực là `unknown`. Đây là giới hạn của bộ dữ liệu khi không thể đảm bảo tuyệt đối không có ảnh chụp cùng địa điểm giữa `dev` và `pool`.

#### 2. Quyền sử dụng dữ liệu, nhãn và mô hình
- **Nhãn COCO 2017:** Phát hành theo giấy phép `CC BY 4.0` ([COCO Terms of Use](https://cocodataset.org/#termsofuse)), được phép sử dụng cho mục đích học tập/nghiên cứu (`approved_use = lab`).
- **Ảnh gốc (Flickr Creative Commons):** Đã kiểm tra URL giấy phép từng ảnh trong `200/200` mẫu (`rights_status = allowed`, `excluded = 0`), ghi chi tiết trong `A/data_manifest.csv`:
  - Cho phép chia sẻ bản vẽ chồng khung bao minh họa (`share_allowed = yes`, **132 ảnh**): `CC BY-NC-SA 2.0` (`61`), `CC BY 2.0` (`32`), `CC BY-NC 2.0` (`23`), `CC BY-SA 2.0` (`16`).
  - Không cho phép chia sẻ bản chỉnh sửa/vẽ đè khung bao (`share_allowed = no`, **68 ảnh**): `CC BY-NC-ND 2.0` (`58`), `CC BY-ND 2.0` (`10`) do điều khoản `NoDerivs` (ND) — các ảnh này vẫn hợp lệ để chạy đánh giá nội bộ trong lab nhưng **tuyệt đối không** đẩy ảnh gốc hoặc ảnh vẽ đè box lên repo công khai.
  - Toàn bộ thư mục ảnh thô `data_local/` đã được đưa vào `.gitignore`; chỉ những ảnh minh họa có `share_allowed = yes` mới được xuất kèm nguồn giấy phép trong báo cáo.
- **Mô hình sử dụng:**
  - `torchvision.models.detection.ssdlite320_mobilenet_v3_large` (weights `COCO_V1`) và `torchvision.models.resnet18` (weights `IMAGENET1K_V1` / `DEFAULT`): thư viện PyTorch/Torchvision phát hành theo giấy phép **BSD-3-Clause**; trọng số huấn luyện sẵn được dùng ở chế độ suy luận (`eval`), không huấn luyện lại và không tái phân phối tệp trọng số trong repo.

### Cài đặt và chạy lại

#### 1. Môi trường và thư viện
- Python `3.10+` (chạy trên CPU, không yêu cầu GPU).
- Khởi tạo môi trường ảo và cài thư viện:
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  python -m pip install -U pip
  python -m pip install torch torchvision pillow matplotlib
  ```
- Danh sách phiên bản chính xác được lưu trong `requirements.txt` (cập nhật sau khi hoàn tất chạy thử nghiệm cuối).

#### 2. Thứ tự chạy lại toàn bộ pipeline
1. **Bước 1 — Tải 200 ảnh COCO 2017 val, kiểm quyền và chia tập `dev`/`pool`:**
   ```bash
   python scripts/01_prepare_data.py --seed 16 --num-dev 40 --num-pool 160 --checked-by "Nguoi-1 (hungtun)"
   ```
   - Đầu ra: `A/data_manifest.csv`, `work/dev_gt.json`, `work/pool_metadata.csv`, `locked/pool_gt_LOCKED.json` (khóa riêng) và ảnh lưu cục bộ tại `data_local/images/`.
2. **Bước 2 — Kiểm tra mô hình (`smoke test` 5 ảnh `dev`):**
   ```bash
   python scripts/02_smoke_test_models.py
   ```
3. **Bước 3 — Chạy `SSDlite320` và xác minh lỗi trên tập `dev` để xuất `seed_error_ids`:**
   ```bash
   python scripts/03_verify_dev.py --score-thresh 0.30 --iou-thresh 0.50 --max-height 32.0
   ```
   - Đầu ra: `work/dev_ssdlite_preds.json`, `work/dev_verification.json`, `work/seed_error_ids.json`.
   - Kiểm tra nhanh unit test của hàm xác minh độc lập: `python scripts/verify.py`.
4. **Bước 4 — Xếp hạng `pool` không chạm nhãn (`baseline`, `proposed`, bonus 10 seeds & `proposed_lowconf`):**
   ```bash
   python scripts/04_rank_pool.py --k 20 --baseline-seed 16 --bonus-num-seeds 10
   ```
   - Đầu ra: `work/pool_ssdlite_preds.json`, `work/pool_resnet18_ranking.json`, `work/locked_selections.json` (`pool_gt_accessed: false`), `work/selected_locked_top20.csv`.
5. **Bước 5 — Mở nhãn GT của `pool`, chấm `verified`, tính chênh lệch điểm phần trăm & vẽ ảnh minh họa CC:**
   ```bash
   python scripts/05_verify_pool_and_visualize.py --score-thresh 0.30 --iou-thresh 0.50 --max-height 32.0
   ```
   - Đầu ra: `A/evidence/selected.csv`, `A/evidence/figures/fig01..fig06_*.png` (chỉ chọn ảnh `share_allowed=yes` kèm nguồn CC), `work/pool_verification_summary.json`, `work/bonus_selected_verified.csv`.

#### 3. Bước chạy lại khi demo
- Chạy trực tiếp `python scripts/verify.py`, `python scripts/03_verify_dev.py` và `python scripts/05_verify_pool_and_visualize.py` (chạy CPU ~10–15 giây) để chứng minh quy trình xác minh độc lập `IoU >= 0.50`, `score >= 0.30`, `height < 32 px` và tái tạo chính xác `A/evidence/selected.csv` cùng các ảnh minh họa trong `A/evidence/figures/`.

### Đối chứng và kết quả

[Nêu đối chứng, điều kiện so sánh, bảng kết quả, đơn vị đếm và đường dẫn tới bằng chứng. Ghi tử số và mẫu số với các tỷ lệ.]

### Phân tích lỗi và bước tiếp theo

[Mô tả ít nhất một ca sai hoặc một giới hạn của phương pháp. Nêu cách xử lý hoặc cách kiểm chứng tiếp.]

### Demo và đóng góp

[Ghi mỗi thành viên làm gì, bước đã demo và lời giải thích một ca sai. Nếu có thử thách bổ sung, dẫn tới phần minh chứng.]
