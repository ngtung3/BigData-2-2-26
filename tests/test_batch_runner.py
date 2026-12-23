"""[TV1] Kiểm thử không gọi Google: thay lớp tải dữ liệu bằng dữ liệu giả."""

import copy

import pandas as pd
import pytest
from trendspyg.compat.exceptions import TooManyRequestsError
from trendspyg.compat.request import TrendReq
from trendspyg.exceptions import BrowserError

from src.ingestion import batch_runner as br
from src.ingestion.trends_client import TrendsClient

BO = br.doc_yaml(br.GOC / "config" / "keywords.yaml")
CAU_HINH = br.doc_yaml(br.GOC / "config" / "settings.yaml")


@pytest.fixture
def google_gia(monkeypatch):
    """Giả lập phần tải của trendspyg; chan_tu = số thứ tự request bắt đầu bị chặn."""
    trang_thai = {"so_request": 0, "chan_tu": None}

    def fetch(self, keywords, **_):
        trang_thai["so_request"] += 1
        if trang_thai["chan_tu"] and trang_thai["so_request"] >= trang_thai["chan_tu"]:
            raise TooManyRequestsError("429")
        ngay = ["2024-01-07T00:00:00+00:00", "2024-01-14T00:00:00+00:00"]
        if len(keywords) > 1:
            return {"interest_over_time": [
                {"date": n, "values": {k: 10 * i for i, k in enumerate(keywords)}, "is_partial": n == ngay[1]}
                for n in ngay
            ]}
        hang = [{"geo_code": "VN-HN", "geo_name": "Hanoi", "value": 80},
                {"geo_code": "VN-SG", "geo_name": "Ho Chi Minh City", "value": 100}]
        return {
            "interest_over_time": [], "interest_by_region": hang,
            "region_variants": None,
            "related_queries": {"top": [{"query": "vé rẻ", "value": 100}], "rising": []},
        }

    monkeypatch.setattr(TrendReq, "_fetch", fetch)
    return trang_thai


def chay(tmp_path, mau=False):
    dot = br.DotThuThap(tmp_path, "thu", BO, CAU_HINH)
    return br.chay(TrendsClient(CAU_HINH), dot, br.lap_danh_sach_viec(BO, mau), 0, 0, ngu=lambda _: None)


def test_ten_file():
    assert br.ten_file("du lịch đà nẵng") == "du_lich_da_nang"


def test_ten_file_khong_trung():
    ten = [br.ten_file(tu) for tu in br.kiem_tra_tu_khoa(BO)]
    assert len(ten) == len(set(ten))


def test_bao_loi_khi_lo_khong_noi_voi_neo():
    bo = copy.deepcopy(BO)
    bo["lo"][-1]["tu_khoa"] = ["khách sạn", "vé máy bay"]
    with pytest.raises(ValueError, match="không nối được"):
        br.kiem_tra_tu_khoa(bo)


def test_bao_loi_khi_lo_qua_5_tu():
    bo = copy.deepcopy(BO)
    bo["lo"][0]["tu_khoa"].append("vé tàu")
    with pytest.raises(ValueError, match="từ 2 đến 5"):
        br.kiem_tra_tu_khoa(bo)


def test_luu_dung_cot_va_tieng_viet(tmp_path, google_gia):
    assert chay(tmp_path, mau=True)
    assert google_gia["so_request"] == 3  # 1 lô + 2 từ khóa, không phát sinh request ngầm
    tg = pd.read_csv(tmp_path / "trends_time/thu/nho_1.csv", encoding="utf-8-sig")
    assert list(tg.columns) == ["date", "keyword", "value", "is_partial", "batch", "geo", "timeframe", "collected_at"]
    assert len(tg) == 10 and "du lịch đà nẵng" in set(tg["keyword"])
    vung = pd.read_csv(tmp_path / "trends_region/thu/du_lich_da_nang.csv", encoding="utf-8-sig")
    assert vung.loc[0, "geo_name"] == "Ho Chi Minh City" and vung.loc[0, "value"] == 100
    lq = pd.read_csv(tmp_path / "trends_related/thu/du_lich_da_nang.csv", encoding="utf-8-sig")
    assert lq.loc[0, ["type", "rank", "query"]].tolist() == ["top", 1, "vé rẻ"]


def test_bi_chan_thi_dung_va_chay_tiep_duoc(tmp_path, google_gia):
    google_gia["chan_tu"] = 4
    assert not chay(tmp_path)
    assert google_gia["so_request"] == 4  # dừng ngay, không thử lại
    google_gia.update(so_request=0, chan_tu=None)
    assert chay(tmp_path)
    assert google_gia["so_request"] == len(br.lap_danh_sach_viec(BO)) - 3  # chỉ làm phần thiếu


def test_khong_mo_duoc_chrome_thi_dung(tmp_path, monkeypatch):
    def hong(self, *_, **__):
        raise BrowserError("Chrome not found")

    monkeypatch.setattr(TrendReq, "_fetch", hong)
    assert not chay(tmp_path)


def test_doi_tu_khoa_thi_phai_chay_dot_moi(tmp_path, google_gia):
    chay(tmp_path, mau=True)
    bo = copy.deepcopy(BO)
    bo["nhom"]["dich_vu"].append("khách sạn đà nẵng")
    with pytest.raises(ValueError, match="đợt mới"):
        br.DotThuThap(tmp_path, "thu", bo, CAU_HINH)
