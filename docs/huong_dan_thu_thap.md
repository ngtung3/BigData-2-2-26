# Chạy phần thu thập dữ liệu (Windows)

Cần có Python 3.10 trở lên và Google Chrome. Mở thư mục gốc của repo bằng VS Code, chọn **Terminal > New Terminal**, rồi chạy lần lượt:

```
py -m venv .venv
.venv\Scripts\python -m pip install "trendspyg[analysis]==1.9.0" pyyaml pytest
.venv\Scripts\python -m pytest
.venv\Scripts\python -m src.ingestion.batch_runner --xem-truoc
.venv\Scripts\python -m src.ingestion.batch_runner --mau
```

1. Tạo môi trường Python riêng cho dự án.
2. Cài thư viện.
3. Kiểm thử code, không gọi Google. Kết quả đúng là `16 passed`.
4. Xem danh sách request sẽ chạy.
5. Lấy dữ liệu mẫu: 3 request, khoảng 5 phút.

Khi nhóm đã duyệt từ khóa, lấy đủ dữ liệu (33 request, hơn 1 giờ):

```
.venv\Scripts\python -m src.ingestion.batch_runner
```

Lấy thêm lượt xem Wikipedia và số khách quốc tế (chưa tới 1 phút):

```
.venv\Scripts\python -m src.ingestion.external_sources
```

## Khi gặp sự cố

Chương trình bỏ qua phần đã lấy xong, nên cách xử lý chung là chạy lại cùng lệnh. Nếu đã sang ngày khác, thêm `--dot <ngày cũ>`, ví dụ `--dot 2026-12-28`.

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `Lỗi lần 1 (...), thử lại sau 30 giây` | Mạng chập chờn | Không cần làm gì, chương trình tự thử tối đa 5 lần |
| `... việc bị lỗi. Chạy lại cùng lệnh...` ở cuối | Mất mạng lâu, hoặc máy ngủ | Kiểm tra mạng, tắt chế độ ngủ rồi chạy lại |
| `Phải dừng` | Google chặn (429), Chrome dự phòng cũng không lấy được | Chờ ít nhất 1 giờ rồi chạy lại, đừng chạy lại liên tục |
| `Từ khóa hoặc cấu hình đã đổi so với đợt ...` | Đã sửa `keywords.yaml` hoặc `settings.yaml` | Chạy đợt mới: `--dot <tên mới>`, để không trộn dữ liệu cũ và mới |
| `404` khi lấy Wikipedia | Bài đã đổi tên | Tìm tên mới trên Wikipedia rồi sửa `config/wikipedia.yaml` |

Trong lúc chạy, cắm sạc và đừng để máy ngủ. Nhật ký nằm ở `logs/collection.log`, trạng thái từng việc ở `data/raw/metadata/<đợt>.json`.

## Kiểm tra trước khi bàn giao

- Trong file metadata, cả 33 việc đều có `"trang_thai": "xong"`.
- `trends_time` có 7 file; `trends_region` và `trends_related` mỗi loại 26 file; `external` có 2 file.
- Gửi kèm `config/events.csv`, `config/keywords.yaml` và `docs/schema_du_lieu_tho.md`.

Không đẩy `.venv/`, `data/raw/`, `logs/` và `__pycache__/` lên GitHub. Mô tả các cột nằm trong `docs/schema_du_lieu_tho.md`.
