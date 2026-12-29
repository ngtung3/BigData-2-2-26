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
3. Kiểm thử code, không gọi Google. Kết quả đúng là `14 passed`.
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

- Bị ngắt giữa chừng: chạy lại cùng lệnh, chương trình tự bỏ qua phần đã có. Nếu đã sang ngày khác, thêm `--dot <ngày cũ>`, ví dụ `--dot 2026-12-26`.
- Google chặn (429): chờ ít nhất 1 giờ, đừng chạy lại liên tục.
- Đổi từ khóa sau khi đã chạy: thêm `--dot <tên mới>` để không trộn dữ liệu cũ và mới.

Không đẩy `.venv/`, `data/raw/` và `logs/` lên GitHub. Mô tả các cột nằm trong `docs/schema_du_lieu_tho.md`.
