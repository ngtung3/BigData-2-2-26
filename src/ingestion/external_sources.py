"""[TV1] Lấy nguồn dữ liệu ngoài Google Trends và lưu vào data/raw/external/<đợt>/.

    python -m src.ingestion.external_sources --dot 2026-12-28

- Lượt xem Wikipedia tiếng Việt theo ngày: tải từ Wikimedia Pageviews API.
- Khách quốc tế theo tháng: chép từ data/reference (số liệu của Cục Thống kê,
  đăng tại https://thongke.tourism.vn/). Có tháng mới thì thêm dòng vào file đó.
"""

import argparse
import sys
import time
from datetime import date, datetime, timezone
from urllib.parse import quote

import pandas as pd
import requests

from src.ingestion.batch_runner import GOC, doc_yaml

API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"
HEADERS = {"User-Agent": "BigData-course-project/1.0 (student project)"}


def tai_luot_xem(phien, du_an, bai, bat_dau, ket_thuc, so_lan_thu=3, ngu=time.sleep):
    """Lượt xem theo ngày của một bài, đã loại bot (agent = user)."""
    ten = quote(bai.replace(" ", "_"), safe="")
    khoang = f"{bat_dau.replace('-', '')}/{ket_thuc.replace('-', '')}"
    url = f"{API}/{du_an}/all-access/user/{ten}/daily/{khoang}"
    for lan in range(1, so_lan_thu + 1):
        tra_loi = phien.get(url, headers=HEADERS, timeout=30)
        if tra_loi.status_code == 429 or tra_loi.status_code >= 500:
            if lan < so_lan_thu:
                ngu(10 * lan)
                continue
        tra_loi.raise_for_status()  # 404 nghĩa là sai tên bài: báo lỗi để sửa cấu hình
        return [
            {"date": pd.to_datetime(d["timestamp"][:8]).strftime("%Y-%m-%d"), "views": d["views"]}
            for d in tra_loi.json()["items"]
        ]


def lay_wikipedia(cau_hinh, phien=None, ngu=time.sleep):
    """Mỗi dòng là một bài trong một ngày. Ngày không có lượt xem thì API bỏ trống, không ghi 0."""
    phien = phien or requests.Session()
    cac_bang = []
    for tu_khoa, cac_bai in cau_hinh["bai_viet"].items():
        for bai in cac_bai:
            dong = tai_luot_xem(
                phien, cau_hinh["du_an"], bai, cau_hinh["bat_dau"], cau_hinh["ket_thuc"], ngu=ngu
            )
            print(f"{tu_khoa:20} {bai:26} {len(dong):5} ngày")
            cac_bang.append(pd.DataFrame(dong).assign(keyword=tu_khoa, article=bai))
            ngu(0.5)
    return pd.concat(cac_bang, ignore_index=True)[["date", "keyword", "article", "views"]]


def doc_khach_quoc_te(file):
    bang = pd.read_csv(file, encoding="utf-8-sig")
    thang = pd.PeriodIndex(bang["month"], freq="M")
    if list(thang) != list(pd.period_range(thang[0], thang[-1], freq="M")):
        raise ValueError(f"{file}: các tháng phải liên tục và không trùng")
    if not (bang["international_arrivals"] > 0).all():
        raise ValueError(f"{file}: số khách phải lớn hơn 0")
    return bang


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):  # để terminal Windows in được tiếng Việt
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Lấy dữ liệu ngoài Google Trends")
    p.add_argument("--dot", default=date.today().isoformat(), help="tên đợt (mặc định: hôm nay)")
    a = p.parse_args(argv)

    cau_hinh = doc_yaml(GOC / "config" / "settings.yaml")
    khach = doc_khach_quoc_te(GOC / "data" / "reference" / "khach_quoc_te_theo_thang.csv")
    wiki = lay_wikipedia(doc_yaml(GOC / "config" / "wikipedia.yaml"))

    thu_muc = GOC / cau_hinh["luu_tru"]["thu_muc_tho"] / "external" / a.dot
    thu_muc.mkdir(parents=True, exist_ok=True)
    luc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for ten, bang in (("wikipedia_pageviews", wiki), ("khach_quoc_te_theo_thang", khach)):
        bang.assign(collected_at=luc).to_csv(
            thu_muc / f"{ten}.csv", index=False, encoding=cau_hinh["luu_tru"]["ma_hoa"]
        )
        print(f"Đã lưu {ten}.csv: {len(bang)} dòng")


if __name__ == "__main__":
    main()
