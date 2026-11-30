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

- **Nhóm:** `36` · **Đề:** Track A (`day16-codex-v1`)
- **Thành viên:**
  - **Người 1:** Phạm Hữu Hưng (`2A202603087`) — Dữ liệu, Quyền & Kiểm chứng
  - **Người 2:** Nguyễn Thành Tài (`2A202603038`) — Nghiên cứu, Thuật toán & Phân tích lỗi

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
- Danh sách phiên bản thư viện chính xác đã được khóa trong `requirements.txt` (cài nhanh bằng `python -m pip install -r requirements.txt`).

#### 2. Thứ tự chạy lại toàn bộ pipeline
1. **Bước 1 — Tải 200 ảnh COCO 2017 val, kiểm quyền và chia tập `dev`/`pool`:**
   ```bash
   python scripts/01_prepare_data.py --seed 16 --num-dev 40 --num-pool 160 --checked-by "Phạm Hữu Hưng-2A202603087"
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

#### 1. Điều kiện so sánh và đơn vị đếm
- **Đơn vị đánh giá (`evaluation_unit`):** `image` (ảnh đạt `verified = true` khi có ít nhất 1 GT `person`, `iscrowd = 0`, `height < 32 px` không có dự đoán `person` nào của `SSDlite320` đạt đồng thời `score >= 0.30` và `IoU >= 0.50`).
- **Điều kiện công bằng:** Cả `baseline`, `proposed` và phương pháp thử thách bổ sung `proposed_lowconf` đều chọn cùng ngân sách **`K = 20` ảnh** từ cùng kho ứng viên **`pool = 160` ảnh** chưa gán nhãn; danh sách chọn được khóa cứng tại `work/locked_selections.json` và `work/selected_locked_top20.csv` trước khi mở `locked/pool_gt_LOCKED.json`.
- **Tỷ lệ nền thực tế của kho `pool` (chỉ tính sau khi mở nhãn để đối chiếu):** Toàn bộ `160` ảnh `pool` có **`13/160` ảnh (`8.12%`)** chứa lỗi mục tiêu, với tổng cộng **`56/56` hộp người nhỏ (`100.0%`)** bị `SSDlite320` bỏ sót hoàn toàn.

#### 2. Bảng so sánh kết quả chính và thử thách bổ sung

| Phương pháp | Thiết lập / Seed | Số ảnh đúng (`verified=true`) | Tỷ lệ (`%`) | Chênh vs `baseline` (`seed=16`) | Chênh vs `baseline` 10 seeds (`6.0%`) | Tổng box người nhỏ bị bỏ sót tìm được | Đường dẫn bằng chứng |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`baseline` (Đối chứng chính)** | Lấy mẫu ngẫu nhiên (`seed=16`) | **1/20** | **5.0%** | — | -1.0 pp | 4 / 56 | `evidence/selected.csv` |
| **`baseline` (Thử thách 10 seeds)** | Ngẫu nhiên 10 seeds (`16–25`) | **1.20/20** *(min `0/20`, max `3/20`)* | **6.0% ± 5.68 pp** | +1.0 pp | — | — | `work/pool_verification_summary.json` |
| **`proposed` (Chính)** | `ResNet18` max cosine (`seed=null`, 7 seeds `dev`) | **4/20** | **20.0%** | **+15.0 pp** | **+14.0 pp** | 24 / 56 | `evidence/selected.csv` |
| **`proposed_lowconf` (Thử thách Phương pháp 2)** | `SSDlite320` box `person` tin cậy thấp `[0.05, 0.30)`, `h < 32 px` (`seed=null`, không dùng nhãn `pool`) | **8/20** | **40.0%** | **+35.0 pp** | **+34.0 pp** | **44 / 56** | `work/bonus_selected_verified.csv` |

- **Chi tiết thử thách bổ sung 1 — Độ ổn định `baseline` qua 10 seeds (`16–25`):** Số ảnh `verified = true` trên `K = 20` lần lượt là `1, 1, 0, 0, 1, 2, 3, 1, 0, 3` (trung bình `1.20/20 = 6.0%`, độ lệch chuẩn mẫu `±5.68 pp`, có 3/10 seed rơi vào `0/20`). Kết quả `proposed` (`4/20 = 20.0%`) vượt trên cả mức cao nhất của 10 seed ngẫu nhiên (`3/20 = 15.0%`), khẳng định mức cải thiện **+15.0 điểm phần trăm** so với `seed=16` (và **+14.0 điểm phần trăm** so với trung bình 10 seeds, **+11.88 điểm phần trăm** so với tỷ lệ nền `8.12%`) không phải do may mắn ngẫu nhiên.
- **Chi tiết thử thách bổ sung 2 — So sánh với phương pháp tín hiệu cục bộ `proposed_lowconf`:** Chỉ cần tận dụng các dự đoán cận ngưỡng `[0.05, 0.30)` có chiều cao `< 32 px` từ chính `SSDlite320` (hoàn toàn không đọc nhãn `pool`), `proposed_lowconf` đạt **`8/20 = 40.0%`**, vượt `baseline (seed=16)` **+35.0 điểm phần trăm** và vượt `proposed` (`ResNet18`) **+20.0 điểm phần trăm**. Đáng chú ý, chỉ với ngân sách `20/160` ảnh (`12.5%` kho `pool`), `proposed_lowconf` đã thu hồi tới **`8/13` (`61.5%`)** tổng số ảnh lỗi và **`44/56` (`78.6%`)** tổng số người nhỏ bị bỏ sót trong toàn kho.

![So sánh tỷ lệ tìm ảnh có người nhỏ bị bỏ sót giữa các phương pháp](evidence/figures/fig06_method_comparison.png)

#### 3. Minh họa trực quan (chỉ dùng ảnh có `share_allowed = yes`, ghi rõ nguồn & giấy phép CC)

- **3 ca đúng tiêu biểu (`verified = true` — khung đỏ: GT người nhỏ `< 32 px` bị bỏ sót, khung xanh dương: dự đoán `SSDlite320 >= 0.30`):**
  1. `coco-000000446206` (`proposed #2`, `baseline #2`) — bỏ sót `4/4` người nhỏ (`h` từ `11.8 px` đến `23.3 px`, `0` dự đoán `>= 0.30`). Nguồn: [COCO 446206](http://images.cocodataset.org/val2017/000000446206.jpg) · Giấy phép: [CC BY-NC 2.0](http://creativecommons.org/licenses/by-nc/2.0/) (`share_allowed = yes`).
     ![Minh họa ca đúng coco-000000446206](evidence/figures/fig01_verified_true_coco-000000446206.png)
  2. `coco-000000207844` (`proposed #13`, `proposed_lowconf #4`) — bỏ sót `7/7` người nhỏ trong tổng số `14` GT `person` (`SSDlite320` chỉ bắt được `2` người lớn `>= 0.30`). Nguồn: [COCO 207844](http://images.cocodataset.org/val2017/000000207844.jpg) · Giấy phép: [CC BY-SA 2.0](http://creativecommons.org/licenses/by-sa/2.0/) (`share_allowed = yes`).
     ![Minh họa ca đúng coco-000000207844](evidence/figures/fig02_verified_true_coco-000000207844.png)
  3. `coco-000000389451` (`proposed #18`, `proposed_lowconf #8`) — bỏ sót `12/12` người nhỏ (`0` dự đoán `>= 0.30`). Nguồn: [COCO 389451](http://images.cocodataset.org/val2017/000000389451.jpg) · Giấy phép: [CC BY 2.0](http://creativecommons.org/licenses/by/2.0/) (`share_allowed = yes`).
     ![Minh họa ca đúng coco-000000389451](evidence/figures/fig03_verified_true_coco-000000389451.png)

### Phân tích lỗi và bước tiếp theo

#### 1. Phân loại các ca sai (`verified = false`) của `proposed`
Trong `16/20` ảnh `proposed` chọn nhầm (`verified = false`), phân tích nhãn GT cho thấy hai nhóm lỗi rõ rệt:
- **Nhóm A — Nhiễu nền toàn cảnh, hoàn toàn không có người (`6/16` ca, `GT person = 0`):** `ResNet18` bị chi phối bởi hậu cảnh (cỏ xanh, bầu trời, đường phố, kiến trúc) tương đồng với ảnh hạt giống `dev` dù ảnh `pool` không chứa người.
- **Nhóm B — Có người nhưng không đạt ngưỡng nhỏ (`10/16` ca, `GT person > 0` nhưng `0` người `iscrowd = 0, h < 32 px`):** `ResNet18` tìm đúng loại cảnh có người ngoài trời nhưng không phân biệt được kích thước pixel tuyệt đối của người (`< 32 px` so với `>= 32 px`), hoặc đám đông ở xa được COCO gán cờ `iscrowd = 1`.

#### 2. Soi kỹ 2 ca sai tiêu biểu

1. **Ca sai 1 — `coco-000000416837` (`proposed #1`, `max_cos = 0.7858`, `verified = false`):**
   - **Hiện tượng:** Đứng hạng **#1** toàn kho `pool` theo `ResNet18`, nhưng có **`0` GT `person`**, `0` dự đoán `SSDlite320 >= 0.30` và `0` dự đoán tin cậy thấp `[0.05, 0.30)`.
   - **Nguyên nhân:** Ảnh `coco-000000416837` chụp một con bò trên sườn đồi cỏ xanh, có cây và đường mòn ngoài trời; ảnh hạt giống `dev` gần nhất kéo nó lên là `coco-000000107851` (`cos = 0.786`, chứa `8` người nhỏ cưỡi voi bị bỏ sót) cũng có thảm cỏ xanh, cây cối, ánh nắng ngoài trời và động vật cỡ lớn (voi). Do `ResNet18` dùng Global Average Pooling nén toàn bộ khung hình thành một vector 512 chiều duy nhất, đặc trưng **nền thiên nhiên + động vật lớn** chiếm >95% diện tích đã lấn át hoàn toàn tín hiệu của 8 người nhỏ `< 32 px` trên lưng voi. Đáng chú ý, `proposed_lowconf` **loại bỏ hoàn toàn** ca sai này vì `SSDlite320` không phát sinh box `person` tin cậy thấp nào trên ảnh.
   - Nguồn: [COCO 416837](http://images.cocodataset.org/val2017/000000416837.jpg) · Giấy phép: [CC BY-SA 2.0](http://creativecommons.org/licenses/by-sa/2.0/) (`share_allowed = yes`).
   ![Minh họa ca sai coco-000000416837](evidence/figures/fig04_verified_false_coco-000000416837.png)

2. **Ca sai 2 — `coco-000000561958` (`proposed #10`, `max_cos = 0.7296` & `proposed_lowconf #3`, `max_score = 0.2304`, `verified = false`):**
   - **Hiện tượng:** Cả `proposed` lẫn phương pháp bonus `proposed_lowconf` đều chọn nhầm ảnh khu trượt tuyết đông người này (`12` GT `person`, nhưng **`0` người nhỏ** thuộc `iscrowd = 0, h < 32 px`).
   - **Nguyên nhân kép:**
     - Với `proposed`: `ResNet18` ghép ảnh này với seed `coco-000000138639` (`cos = 0.730`, góc rộng tòa nhà lớn + người đi bộ ngoài trời) do tương đồng bố cục **tòa nhà lớn + nhóm người đứng ngoài trời**, nhưng thực tế các người riêng lẻ (`iscrowd = 0`) trong ảnh đều đứng ở cự ly trung bình–gần (`h >= 32 px`, `SSDlite320` đã phát hiện `6` người với `score` `0.31–0.91`), còn nhóm người xa hơn lại bị COCO gom thành vùng `iscrowd = 1` (khung nét đứt xanh lá lớn).
     - Với `proposed_lowconf`: `SSDlite320` sinh tới `54` hộp tin cậy thấp `h < 32 px` (`max_score = 0.2304`), chủ yếu là các mảnh dự đoán phụ (fragment/duplicate boxes) quanh quần áo và thân người của nhóm người lớn đứng chen chúc bị che khuất một phần, không phải người nhỏ độc lập.
   - Nguồn: [COCO 561958](http://images.cocodataset.org/val2017/000000561958.jpg) · Giấy phép: [CC BY-NC-SA 2.0](http://creativecommons.org/licenses/by-nc-sa/2.0/) (`share_allowed = yes`).
   ![Minh họa ca sai coco-000000561958](evidence/figures/fig05_verified_false_coco-000000561958.png)

#### 3. Giới hạn và bước tiếp theo
1. **Khắc phục nhiễu nền toàn cảnh của `ResNet18` (Crop/Tile-based Embedding):** Thay vì trích 1 vector toàn ảnh, chia ảnh thành lưới ô nhỏ (tiling 2×2 hoặc 3×3) hoặc trích embedding quanh vùng có tín hiệu vật thể nhỏ rồi so khớp với vùng crop chứa người nhỏ từ `E_seed`; giúp loại bỏ các ca nền giống nhưng không có người như `coco-000000416837`.
2. **Tinh lọc và kết hợp tín hiệu cục bộ (`proposed_lowconf` + lọc chồng lấn + bất đồng 2 detector):**
   - Lọc bỏ các box tin cậy thấp `[0.05, 0.30)` nằm lọt bên trong hoặc chồng lấn lớn với các box `person` đã phát hiện (`score >= 0.30`) để giảm nhiễu mảnh dự đoán trên đám đông người lớn như `coco-000000561958`.
   - Kết hợp điểm xếp hạng lai giữa tín hiệu tin cậy thấp đã lọc (hoặc bất đồng giữa `SSDlite320` và một detector mạnh hơn như `Faster R-CNN` / `YOLOv8n`) với độ tương đồng embedding.
3. **Cách kiểm chứng tiếp theo:** Thử nghiệm các cải tiến trên với cùng giao thức khóa danh sách `K` trước khi mở nhãn trên kho `pool` lớn hơn (`500–1.000` ảnh) hoặc bộ dữ liệu có mã cảnh `scene_id` rõ ràng để tách `dev`/`pool` theo cảnh; đồng thời dùng các ca lỗi khai thác được để kiểm chứng hiệu quả của **sliced inference (SAHI)** hoặc fine-tuning nhằm kéo tỷ lệ bỏ sót người nhỏ giảm khỏi mức `100%` hiện tại.

### Demo và đóng góp

#### 1. Đóng góp của từng thành viên (Nhóm 36)
- **Người 1 (`Phạm Hữu Hưng-2A202603087`) — Dữ liệu, Quyền & Kiểm chứng:**
  - Tải `200` ảnh `COCO 2017 Validation` (`seed=16`), kiểm tra URL giấy phép Creative Commons từng ảnh (`132` ảnh `share_allowed=yes`, `68` ảnh `NoDerivs` `share_allowed=no`), xuất `A/data_manifest.csv` (`16` cột, UTF-8) và tách cứng `dev` (`40` ảnh) / `pool` (`160` ảnh không nhãn) kèm khóa riêng `locked/pool_gt_LOCKED.json` (`scripts/01_prepare_data.py`).
  - Xây dựng hàm xác minh độc lập `scripts/verify.py` và chạy xác minh tập `dev` (`scripts/03_verify_dev.py`) để xuất `7` ảnh lỗi hạt giống `work/seed_error_ids.json`.
  - Mở nhãn `pool` sau khi khóa danh sách (`scripts/05_verify_pool_and_visualize.py`), xuất `A/evidence/selected.csv`, `work/pool_verification_summary.json`, `work/bonus_selected_verified.csv`, vẽ `6` biểu đồ/ảnh minh họa tuân thủ quyền CC (`evidence/figures/fig01..fig06_*.png`), tạo `requirements.txt`, điền `A/submission.json` và viết mục **Dữ liệu và quyền sử dụng** + **Cài đặt và chạy lại**.
- **Người 2 (`Nguyễn Thành Tài-2A202603038`) — Nghiên cứu, Thuật toán & Phân tích lỗi:**
  - Đọc và tổng hợp 4 tài liệu gốc (`[R19]` COCO, `[R26]` Torchvision `SSDlite320`, `[R27]` `ResNet18`, `[R10]` FiftyOne Similarity Search).
  - Xây dựng module mô hình tái sử dụng `scripts/models.py` và kiểm thử chạy mượt trên `5` ảnh `dev` (`scripts/02_smoke_test_models.py`).
  - Viết và chạy pipeline xếp hạng không chạm nhãn `scripts/04_rank_pool.py` cho cả `baseline` (`seed=16` + bonus `10 seeds 16–25`), `proposed` (`ResNet18` max cosine similarity) và phương pháp bonus `proposed_lowconf`, khóa danh sách top `K=20` tại `work/locked_selections.json` và `work/selected_locked_top20.csv`.
  - Viết các mục **Vấn đề và nghiên cứu**, **Đối chứng và kết quả**, **Phân tích lỗi và bước tiếp theo** và hoàn thiện rà soát cuối.

#### 2. Kịch bản Demo và lời giải thích ca sai
- **Phần Người 1 (`Phạm Hữu Hưng-2A202603087` — tái lập & quyền dữ liệu):**
  - Trình bày quy tắc tách cứng `dev`/`pool`, cơ chế khóa `locked/pool_gt_LOCKED.json` chống rò rỉ nhãn và cách lọc giấy phép CC (`NoDerivs` → `share_allowed=no`).
  - Chạy lại trực tiếp `python scripts/verify.py`, `python scripts/03_verify_dev.py` và `python scripts/05_verify_pool_and_visualize.py` (chạy CPU ~10–15 giây) để tái lập bảng `A/evidence/selected.csv` và các hình minh họa.
- **Phần Người 2 (`Nguyễn Thành Tài-2A202603038` — thuật toán, đối chứng & phân tích 1 ca sai):**
  - Chạy lại bước xếp hạng tất định `python scripts/04_rank_pool.py --reuse-pool-preds` (~12 giây trên CPU) để chứng minh không đọc nhãn `pool` và tái lập chính xác top `K=20`.
  - Trình bày kết quả đối chứng (`baseline`: `1/20 = 5.0%`; `proposed`: `4/20 = 20.0%`, **+15.0 pp**; bonus `proposed_lowconf`: `8/20 = 40.0%`, **+35.0 pp**).
  - **Giải thích 1 ca sai tiêu biểu khi demo — `coco-000000416837` (`proposed #1`, `verified=false`, `evidence/figures/fig04_verified_false_coco-000000416837.png`):** Dù xếp hạng #1 theo `ResNet18` (`cos = 0.7858`), ảnh thực tế chỉ có một con bò trên sườn đồi cỏ xanh (`0` người). Nguyên nhân là ảnh hạt giống gần nhất `coco-000000107851` (người nhỏ cưỡi voi) cũng có nền cỏ xanh + cây cối + động vật lớn chiếm >95% khung hình, nên Global Average Pooling của `ResNet18` bị **nhiễu nền toàn cảnh (background dominance)** áp đảo tín hiệu người nhỏ `< 32 px`. Khi chuyển sang tín hiệu cục bộ (`proposed_lowconf`), ca sai này bị loại hoàn toàn (`0` box `person` tin cậy thấp).

#### 3. Minh chứng thử thách bổ sung
- **Thử thách 1 — Đánh giá độ ổn định `baseline` trên 10 seeds (`16–25`):** Danh sách 10 seeds lưu tại `work/locked_selections.json` (`baseline_multi_seed`), kết quả chấm chi tiết lưu tại `work/pool_verification_summary.json` (`bonus_baseline_10_seeds`: trung bình `1.20/20 = 6.0% ± 5.68 pp`, min `0/20`, max `3/20`) và hiển thị thanh sai số trên `evidence/figures/fig06_method_comparison.png`.
- **Thử thách 2 — Phương pháp đề xuất số 2 không dùng nhãn `pool` (`proposed_lowconf`):** Cài đặt trong `scripts/04_rank_pool.py`, kết quả xác minh từng ảnh lưu tại `work/bonus_selected_verified.csv` (`8/20 = 40.0%`, **+35.0 pp** vs `baseline seed=16`, **+20.0 pp** vs `proposed`, thu hồi `44/56 = 78.6%` tổng số hộp người nhỏ bị bỏ sót) và so sánh trực quan trên `evidence/figures/fig06_method_comparison.png`.
