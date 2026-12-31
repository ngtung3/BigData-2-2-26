"""[TV1] Kiểm thử nguồn ngoài, không gọi mạng."""

import pandas as pd
import pytest
import requests

from src.ingestion import external_sources as ex
from src.ingestion.batch_runner import GOC, doc_yaml

WIKI = doc_yaml(GOC / "config" / "wikipedia.yaml")


class TraLoi:
    def __init__(self, ma, items=()):
        self.status_code, self.items = ma, list(items)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        return {"items": self.items}


class PhienGia:
    def __init__(self, *cac_tra_loi):
        self.cac_tra_loi, self.urls = list(cac_tra_loi), []

    def get(self, url, **_):
        self.urls.append(url)
        return self.cac_tra_loi.pop(0) if len(self.cac_tra_loi) > 1 else self.cac_tra_loi[0]


NGAY = {"timestamp": "2024010100", "views": 5}


def test_moi_diem_den_deu_co_bai_wikipedia():
    tu_khoa = doc_yaml(GOC / "config" / "keywords.yaml")["nhom"]["diem_den"]
    assert set(WIKI["bai_viet"]) == set(tu_khoa)


def test_lay_du_bai_va_ma_hoa_ten():
    phien = PhienGia(TraLoi(200, [NGAY]))
    bang = ex.lay_wikipedia(WIKI, phien, ngu=lambda _: None)
    assert len(bang) == sum(len(b) for b in WIKI["bai_viet"].values())
    assert bang.loc[0].tolist() == ["2024-01-01", "du lịch đà nẵng", "Đà Nẵng", 5]
    assert "/%C4%90%C3%A0_N%E1%BA%B5ng/daily/20231231/20261226" in phien.urls[0]


def test_bi_429_thi_thu_lai():
    phien = PhienGia(TraLoi(429), TraLoi(200, [NGAY]))
    assert ex.tai_luot_xem(phien, "vi.wikipedia", "Huế", "2024-01-01", "2024-01-01", ngu=lambda _: None)


def test_sai_ten_bai_thi_bao_loi():
    with pytest.raises(requests.HTTPError):
        ex.tai_luot_xem(PhienGia(TraLoi(404)), "vi.wikipedia", "Sai", "2024-01-01", "2024-01-01")


def test_khach_quoc_te_du_thang(tmp_path):
    bang = ex.doc_khach_quoc_te(GOC / "data" / "reference" / "khach_quoc_te_theo_thang.csv")
    assert bang["month"].iloc[0] == "2024-01" and len(bang) >= 35
    thieu = tmp_path / "thieu.csv"
    bang.drop(index=3).to_csv(thieu, index=False)
    with pytest.raises(ValueError, match="liên tục"):
        ex.doc_khach_quoc_te(thieu)


def test_events_hop_le():
    bang = pd.read_csv(GOC / "config" / "events.csv", encoding="utf-8-sig", parse_dates=["start_date", "end_date"])
    assert (bang["start_date"] <= bang["end_date"]).all()
    assert bang["start_date"].is_monotonic_increasing
    assert not bang["event"].duplicated().any()
    assert set(bang["start_date"].dt.year) == {2024, 2025, 2026}
    assert (bang["type"] == "tet").sum() == 3
