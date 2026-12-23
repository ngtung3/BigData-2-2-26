"""[TV1] Chạy thu thập theo lô, lưu ngay sau mỗi request để có thể chạy tiếp khi bị ngắt.

Cách dùng (chạy ở thư mục gốc của repo):
    python -m src.ingestion.batch_runner --xem-truoc   # chỉ liệt kê việc, không gọi Google
    python -m src.ingestion.batch_runner --mau         # lấy mẫu: 1 lô + 2 từ khóa
    python -m src.ingestion.batch_runner               # lấy đủ, tự bỏ qua phần đã có
    python -m src.ingestion.batch_runner --dot 2026-12-26   # chạy tiếp đợt của ngày khác
"""

import argparse
import hashlib
import json
import logging
import random
import re
import sys
import time
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

GOC = Path(__file__).resolve().parents[2]
log = logging.getLogger("collection")


def doc_yaml(duong_dan):
    return yaml.safe_load(Path(duong_dan).read_text(encoding="utf-8"))


def ten_file(tu_khoa):
    """'du lịch đà nẵng' -> 'du_lich_da_nang'"""
    chu = unicodedata.normalize("NFKD", tu_khoa.lower().replace("đ", "d"))
    return re.sub(r"[^a-z0-9]+", "_", chu.encode("ascii", "ignore").decode()).strip("_")


def kiem_tra_tu_khoa(bo, toi_da=5):
    """Trả về danh sách từ khóa; báo lỗi nếu file cấu hình có chỗ sai."""
    tat_ca = [tu for nhom in bo["nhom"].values() for tu in nhom]
    loi = []
    if len(tat_ca) != len(set(tat_ca)):
        loi.append("có từ khóa bị lặp trong phần 'nhom'")
    trong_lo = set()
    for lo in bo["lo"]:
        if not 2 <= len(lo["tu_khoa"]) <= toi_da:
            loi.append(f"lô {lo['ten']} phải có từ 2 đến {toi_da} từ khóa")
        trong_lo.update(lo["tu_khoa"])
    if set(tat_ca) != trong_lo:
        loi.append(f"'nhom' và 'lo' không khớp ở: {sorted(set(tat_ca) ^ trong_lo)}")
    # Mỗi lô phải nối được về từ khóa neo, trực tiếp hoặc qua từ chung với lô khác.
    noi_duoc, con_lai = {bo["tu_khoa_neo"]}, list(bo["lo"])
    while True:
        them = [lo for lo in con_lai if noi_duoc & set(lo["tu_khoa"])]
        if not them:
            break
        for lo in them:
            noi_duoc.update(lo["tu_khoa"])
            con_lai.remove(lo)
    if con_lai:
        loi.append(f"lô không nối được với từ khóa neo: {[lo['ten'] for lo in con_lai]}")
    if loi:
        raise ValueError("keywords.yaml: " + "; ".join(loi))
    return tat_ca


def lap_danh_sach_viec(bo, mau=False):
    tu_khoa = kiem_tra_tu_khoa(bo)
    cac_lo = bo["lo"]
    if mau:
        cac_lo = cac_lo[:1]
        tu_khoa = [tu for tu in cac_lo[0]["tu_khoa"] if tu != bo["tu_khoa_neo"]][:2]
    viec = [("thoi_gian", lo["ten"], lo["tu_khoa"]) for lo in cac_lo]
    return viec + [("tu_khoa", ten_file(tu), tu) for tu in tu_khoa]


class DotThuThap:
    """Một đợt thu thập: nơi lưu file và nhật ký việc nào đã xong."""

    def __init__(self, thu_muc_tho, dot, bo, cau_hinh):
        self.tho, self.dot = Path(thu_muc_tho), dot
        self.gt = cau_hinh["google_trends"]
        self.ma_hoa = cau_hinh["luu_tru"]["ma_hoa"]
        self.file_meta = self.tho / "metadata" / f"{dot}.json"
        noi_dung = json.dumps([bo["nhom"], bo["lo"], self.gt], ensure_ascii=False, sort_keys=True)
        dau_van = hashlib.sha256(noi_dung.encode("utf-8")).hexdigest()[:12]
        if self.file_meta.exists():
            self.meta = json.loads(self.file_meta.read_text(encoding="utf-8"))
            if self.meta["cau_hinh"] != dau_van:
                raise ValueError(
                    f"Từ khóa hoặc cấu hình đã đổi so với đợt {dot}. "
                    f"Hãy chạy đợt mới, ví dụ: --dot {dot}b"
                )
        else:
            self.meta = {
                "dot": dot,
                "cau_hinh": dau_van,
                "geo": self.gt["geo"],
                "timeframe": self.gt["timeframe"],
                "thu_vien": self.gt["thu_vien"],
                "viec": {},
            }

    def da_xong(self, ma):
        return self.meta["viec"].get(ma, {}).get("trang_thai") == "xong"

    def luu(self, bang, loai, ten):
        """Ghi file tạm rồi đổi tên, để file CSV không bao giờ bị dở dang."""
        file = self.tho / loai / self.dot / f"{ten}.csv"
        file.parent.mkdir(parents=True, exist_ok=True)
        bang = bang.assign(
            geo=self.gt["geo"],
            timeframe=self.gt["timeframe"],
            collected_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        tam = file.with_suffix(".tmp")
        bang.to_csv(tam, index=False, encoding=self.ma_hoa)
        tam.replace(file)
        return len(bang)

    def ghi_nhan(self, ma, **thong_tin):
        self.meta["viec"][ma] = {
            "luc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **thong_tin,
        }
        self.file_meta.parent.mkdir(parents=True, exist_ok=True)
        self.file_meta.write_text(
            json.dumps(self.meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )


def lam_mot_viec(client, dot, loai, ten, dau_vao):
    if loai == "thoi_gian":
        bang = client.lay_theo_thoi_gian(dau_vao)
        if bang.empty:
            raise ValueError("Google không trả về dòng nào")
        for tu, nhom in bang.groupby("keyword", sort=False):
            so_0 = int((nhom["value"] == 0).sum())
            if so_0:
                log.warning("  '%s' có %d/%d kỳ bằng 0", tu, so_0, len(nhom))
        return {"so_dong": dot.luu(bang.assign(batch=ten), "trends_time", ten)}
    vung, lien_quan = client.lay_vung_va_lien_quan(dau_vao)
    # Từ khóa ít người tìm có thể không có dữ liệu vùng: vẫn lưu file rỗng để TV2 biết.
    for nhan, bang in (("vùng", vung), ("truy vấn liên quan", lien_quan)):
        if bang.empty:
            log.warning("  '%s' không có dữ liệu %s", dau_vao, nhan)
    return {
        "so_dong_vung": dot.luu(vung, "trends_region", ten),
        "so_dong_lien_quan": dot.luu(lien_quan, "trends_related", ten),
    }


def chay(client, dot, viec, nghi_giay, them_giay, ngu=time.sleep):
    """Trả về True nếu mọi việc đã xong."""
    from src.ingestion.trends_client import BiChan

    can_lam = [v for v in viec if not dot.da_xong(f"{v[0]}/{v[1]}")]
    log.info("Đợt %s: %d việc, còn %d việc cần làm", dot.dot, len(viec), len(can_lam))
    so_loi = 0
    for i, (loai, ten, dau_vao) in enumerate(can_lam, 1):
        ma = f"{loai}/{ten}"
        log.info("[%d/%d] %s", i, len(can_lam), ma)
        try:
            dot.ghi_nhan(ma, trang_thai="xong", **lam_mot_viec(client, dot, loai, ten, dau_vao))
        except BiChan as loi:
            dot.ghi_nhan(ma, trang_thai="bi_chan", loi=str(loi))
            log.error("Phải dừng: %s", str(loi).splitlines()[0] if str(loi) else "429")
            log.error("Kiểm tra máy đã cài Chrome, chờ ít nhất 1 giờ rồi chạy lại với --dot %s", dot.dot)
            return False
        except Exception as loi:  # một việc hỏng không được làm mất cả đợt
            so_loi += 1
            dot.ghi_nhan(ma, trang_thai="loi", loi=f"{type(loi).__name__}: {loi}")
            log.exception("Việc %s bị lỗi", ma)
        if i < len(can_lam):
            nghi = nghi_giay + random.uniform(0, them_giay)
            log.info("  Nghỉ %d giây", nghi)
            ngu(nghi)
    if so_loi:
        log.error("%d việc bị lỗi. Chạy lại cùng lệnh để làm tiếp phần thiếu.", so_loi)
    else:
        log.info("Xong. Dữ liệu nằm trong %s", dot.tho)
    return so_loi == 0


def main(argv=None):
    for luong in (sys.stdout, sys.stderr):  # để terminal Windows in được tiếng Việt
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Thu thập dữ liệu Google Trends")
    p.add_argument("--mau", action="store_true", help="chỉ lấy mẫu: 1 lô + 2 từ khóa")
    p.add_argument("--xem-truoc", action="store_true", help="liệt kê việc, không gọi Google")
    p.add_argument("--dot", default=date.today().isoformat(), help="tên đợt (mặc định: hôm nay)")
    a = p.parse_args(argv)
    if not re.fullmatch(r"[\w-]+", a.dot):
        p.error("--dot chỉ gồm chữ, số, gạch ngang và gạch dưới")

    bo = doc_yaml(GOC / "config" / "keywords.yaml")
    cau_hinh = doc_yaml(GOC / "config" / "settings.yaml")
    viec = lap_danh_sach_viec(bo, a.mau)
    gh = cau_hinh["gioi_han_request"]
    if a.xem_truoc:
        for loai, ten, dau_vao in viec:
            print(f"{loai:10} {ten:24} {dau_vao}")
        phut = (len(viec) - 1) * (gh["nghi_giua_request_giay"] + gh["nghi_ngau_nhien_them_giay"] / 2) / 60
        print(f"\n{len(viec)} request, riêng thời gian nghỉ khoảng {phut:.0f} phút")
        return 0

    (GOC / "logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(GOC / "logs" / "collection.log", encoding="utf-8"),
        ],
    )
    from src.ingestion.trends_client import TrendsClient

    dot = DotThuThap(GOC / cau_hinh["luu_tru"]["thu_muc_tho"], a.dot, bo, cau_hinh)
    xong = chay(
        TrendsClient(cau_hinh), dot, viec,
        gh["nghi_giua_request_giay"], gh["nghi_ngau_nhien_them_giay"],
    )
    return 0 if xong else 1


if __name__ == "__main__":
    sys.exit(main())
