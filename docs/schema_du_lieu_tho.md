# Dữ liệu thô từ TV1 (gửi TV2)

File CSV, mã hóa `utf-8-sig`, nằm trong `data/raw/<loại>/<đợt>/`, riêng `events.csv` nằm trong `config/`. Không sửa trực tiếp.

## trends_time: một file mỗi lô
| Cột | Ý nghĩa |
|---|---|
| date | Ngày đầu tuần (YYYY-MM-DD) |
| keyword | Từ khóa |
| value | Mức quan tâm 0–100, **chỉ so sánh được trong cùng một lô** |
| is_partial | True nếu tuần chưa đủ dữ liệu, nên loại khi phân tích |
| batch | Tên lô trong `keywords.yaml` |

## trends_region: một file mỗi từ khóa
| Cột | Ý nghĩa |
|---|---|
| geo_code, geo_name | Mã và tên tỉnh/thành (tên tiếng Anh, cần chuẩn hóa) |
| keyword | Từ khóa |
| value | 0–100, so sánh **giữa các tỉnh của cùng một từ khóa**. Tỉnh không có dữ liệu sẽ không có dòng |

## trends_related: một file mỗi từ khóa
| Cột | Ý nghĩa |
|---|---|
| keyword | Từ khóa gốc |
| type | `top` (phổ biến) hoặc `rising` (đang tăng) |
| rank | Thứ tự, từ 1 |
| query | Truy vấn liên quan |
| value | `top`: 0–100. `rising`: phần trăm tăng; số rất lớn nghĩa là "Đột phá" (Breakout) |

Ba loại trên đều có thêm `geo`, `timeframe` và `collected_at` (giờ UTC).

## external/wikipedia_pageviews.csv: lượt xem Wikipedia tiếng Việt
| Cột | Ý nghĩa |
|---|---|
| date | Ngày (YYYY-MM-DD) |
| keyword | Từ khóa điểm đến tương ứng |
| article | Tên bài. Một điểm đến có thể có nhiều bài vì bài bị đổi tên sau sáp nhập 7/2025 |
| views | Lượt xem của người dùng, đã loại bot. Ngày thiếu dòng tính là 0 |

Khi dùng: **cộng `views` của mọi bài cùng `keyword`**, rồi gộp theo tuần bắt đầu từ Chủ nhật để khớp với Google Trends.

## external/khach_quoc_te_theo_thang.csv
| Cột | Ý nghĩa |
|---|---|
| month | Tháng (YYYY-MM), từ 2024-01 đến 2026-11 |
| international_arrivals | Số lượt khách quốc tế đến Việt Nam |
| source | Nơi lấy số liệu |

Đây là khách **quốc tế**, còn từ khóa là tiếng Việt nên chủ yếu phản ánh người Việt. Cẩn thận khi diễn giải tương quan.

## config/events.csv: lịch nghỉ lễ và sự kiện
| Cột | Ý nghĩa |
|---|---|
| start_date, end_date | Ngày đầu và ngày cuối, tính cả hai |
| event | Tên sự kiện |
| type | `tet`, `nghi_le`, `mua_he`, `su_kien_du_lich`, `thien_tai` |
| destination | Điểm đến bị ảnh hưởng, cách nhau bằng `;`. Để trống nghĩa là cả nước |
| source | Nguồn |

## Quy đổi các lô về cùng thang
- Lô nhỏ và lô trung bình: nhân mỗi lô với hệ số sao cho trung bình của `tour du lịch` bằng nhau.
- Lô lớn (`khách sạn`, `vé máy bay`): quy đổi qua `homestay`, sau khi lô trung bình đã quy đổi.

`value` là chỉ số tương đối, **không phải số lượt tìm kiếm**.
Nhật ký từng request nằm trong `data/raw/metadata/<đợt>.json`.
