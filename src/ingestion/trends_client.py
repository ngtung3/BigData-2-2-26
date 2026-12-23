"""[TV1] Gọi Google Trends qua trendspyg và trả về bảng dạng dài (mỗi dòng một giá trị).

Có hai kiểu lấy dữ liệu:
- lay_theo_thoi_gian(lô 2-5 từ khóa): các từ trong lô dùng chung thang 0-100, so sánh được với nhau.
- lay_vung_va_lien_quan(một từ khóa): mức quan tâm theo tỉnh/thành và truy vấn liên quan.
  Phải lấy riêng từng từ, vì khi so sánh nhiều từ, Google trả về tỷ lệ giữa các từ trong
  mỗi tỉnh chứ không phải mức quan tâm của từng từ giữa các tỉnh.
"""

import logging
import time

import pandas as pd
from trendspyg.compat.request import TrendReq
from trendspyg.exceptions import BrowserError, DownloadError, ParseError, RateLimitError

log = logging.getLogger("collection")

COT_THOI_GIAN = ["date", "keyword", "value", "is_partial"]
COT_VUNG = ["geo_code", "geo_name", "keyword", "value"]
COT_LIEN_QUAN = ["keyword", "type", "rank", "query", "value"]


class BiChan(Exception):
    """Google từ chối (429), hoặc từ chối và Chrome dự phòng không mở được: phải dừng hẳn."""


class TrendsClient:
    def __init__(self, cau_hinh, so_lan_thu=3, cho_giay=20):
        gt, gh = cau_hinh["google_trends"], cau_hinh["gioi_han_request"]
        self.geo = gt["geo"]
        self.timeframe = gt["timeframe"]
        self.so_lan_thu = so_lan_thu
        self.cho_giay = cho_giay
        self.api = TrendReq(
            hl=gt["hl"], tz=gt["tz"], cache=gh["cache"], cookies=gh["cookies"], engine="auto"
        )

    def _goi(self, tu_khoa, ham):
        """Lỗi mạng thì chờ lâu dần rồi thử lại; lỗi 429 thì dừng ngay."""
        for lan in range(1, self.so_lan_thu + 1):
            try:
                self.api.build_payload(tu_khoa, geo=self.geo, timeframe=self.timeframe)
                return ham()
            except (RateLimitError, BrowserError) as loi:
                raise BiChan(str(loi)) from loi
            except (DownloadError, ParseError) as loi:
                if lan == self.so_lan_thu:
                    raise
                cho = self.cho_giay * 2 ** (lan - 1)
                log.warning("Lỗi lần %d (%s), thử lại sau %d giây", lan, loi, cho)
                time.sleep(cho)

    def lay_theo_thoi_gian(self, lo):
        bang = self._goi(lo, self.api.interest_over_time)
        if bang.empty:
            return pd.DataFrame(columns=COT_THOI_GIAN)
        dai = bang.reset_index().melt(
            id_vars=["date", "isPartial"], var_name="keyword", value_name="value"
        )
        dai["date"] = pd.to_datetime(dai["date"]).dt.strftime("%Y-%m-%d")
        return dai.rename(columns={"isPartial": "is_partial"})[COT_THOI_GIAN]

    def lay_vung_va_lien_quan(self, tu):
        # Cả hai bảng đến từ cùng một lần tải nên chỉ tốn một request.
        vung, lien_quan = self._goi(
            [tu],
            lambda: (
                self.api.interest_by_region(inc_low_vol=True, inc_geo_code=True),
                self.api.related_queries(),
            ),
        )
        return self._bang_vung(vung, tu), self._bang_lien_quan(lien_quan, tu)

    @staticmethod
    def _bang_vung(bang, tu):
        if bang.empty:
            return pd.DataFrame(columns=COT_VUNG)
        bang = bang.reset_index().rename(
            columns={"geoName": "geo_name", "geoCode": "geo_code", tu: "value"}
        )
        bang["keyword"] = tu
        return bang[COT_VUNG].sort_values("value", ascending=False, ignore_index=True)

    @staticmethod
    def _bang_lien_quan(ket_qua, tu):
        cac_bang = []
        for loai in ("top", "rising"):
            bang = (ket_qua.get(tu) or {}).get(loai)
            if bang is None or bang.empty:
                continue
            bang = bang.reset_index(drop=True)
            cac_bang.append(bang.assign(keyword=tu, type=loai, rank=bang.index + 1))
        if not cac_bang:
            return pd.DataFrame(columns=COT_LIEN_QUAN)
        return pd.concat(cac_bang, ignore_index=True)[COT_LIEN_QUAN]
