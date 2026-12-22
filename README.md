# BigData-2-2-26

**Đề tài: Phân tích xu hướng tìm kiếm và hành vi người dùng thông qua Google Trends.**

Thu thập dữ liệu tìm kiếm Google Trends về **du lịch Việt Nam**, kết hợp với nguồn dữ liệu ngoài, rồi làm sạch, tích hợp, phân tích và hiển thị trên dashboard. Mục tiêu là hiểu người dùng quan tâm đến du lịch khi nào, ở đâu và vì sao.

## Thành viên 
|**STT**|**Họ và tên**|**Mã sinh viên**|**Nhiệm vụ**|
|:---:|---|:---:|---|
|1|Nguyễn Minh Tùng|23010412|Tích hợp, làm sạch và lưu trữ dữ liệu|
|2|Nguyễn Kim Khương|23010428|Trực quan hóa dashboard|
|3|Lê Tiến Đạt|23010040|Phân tích dữ liệu|
|4|Hoàng Trung Tuyến|23010188|Thu thập dữ liệu thô|


## Phạm vi

| **Lĩnh vực** | Du lịch Việt Nam |
|---|---|
| **Thời gian** | 2-3 năm gần nhất (12/2023 đến 12/2026), theo tuần |
| **Địa lý** | Việt Nam, theo tỉnh/thành |
| **Từ khóa** | 25-30 từ khóa (điểm đến, dịch vụ, ý định, thời điểm) |
| **Dữ liệu** | Google Trends, Wikipedia pageviews, số liệu khách du lịch theo tháng, bảng sự kiện/dịp lễ |
| **Phân tích** | Xu hướng và mùa vụ, so sánh vùng, ý định tìm kiếm, phân cụm từ khóa, tương quan, dự báo ngắn hạn |
| **Kết quả** | Bộ dữ liệu sạch, pipeline chạy lại được, notebook phân tích, dashboard, báo cáo |


## Công nghệ

| Mục đích | Công cụ |
|---|---|
| Ngôn ngữ | Python 3.10+, Jupyter Notebook |
| Thu thập | `trendspyg` |
| Xử lý, lưu trữ | `pandas`, `pyarrow` (Parquet), `duckdb` |
| Phân tích | `statsmodels`, `scikit-learn`, `scipy`, `prophet`, `ruptures` |
| Trực quan, dashboard | `plotly`, `matplotlib`, `geopandas`, `wordcloud`, `streamlit` |
| Kiểm thử, cộng tác | `pytest`, Git, GitHub |

## Luồng dữ liệu

```
Thu thập  →  Làm sạch  →  Tích hợp  →  Phân tích  →  Dashboard
(raw)        (interim)     (processed)   (outputs)     (app)
```
