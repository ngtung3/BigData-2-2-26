# Dữ liệu thô từ TV1 (gửi TV2)

File CSV, mã hóa `utf-8-sig`, nằm trong `data/raw/<loại>/<đợt>/`. Không sửa trực tiếp.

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

Cả ba loại đều có thêm `geo`, `timeframe` và `collected_at` (giờ UTC).

## Quy đổi các lô về cùng thang
- Lô nhỏ và lô trung bình: nhân mỗi lô với hệ số sao cho trung bình của `tour du lịch` bằng nhau.
- Lô lớn (`khách sạn`, `vé máy bay`): quy đổi qua `homestay`, sau khi lô trung bình đã quy đổi.

`value` là chỉ số tương đối, **không phải số lượt tìm kiếm**.
Nhật ký từng request nằm trong `data/raw/metadata/<đợt>.json`.
