#!/usr/bin/env python3
"""scan_pages.py - thong ke cac trang pageN.md NGHI THIEU DONG TRONG (se bi noi nham o Phase 2).

Van de: neu OCR quen chen dong trong giua cac doan/luot thoai, Phase 2 (Luat G) se noi chung thanh 1 dong.
Script nay chay dung logic noi cua join_lines.py tren TUNG TRANG cua output/page*.md, dem so cho
"noi sau dau ket cau" (. ! ? ...) - day chinh la cho de noi nham - roi xep hang cac trang de ban soat.

Dung (sau Phase 1, truoc Phase 2):
    python helper/scan_pages.py
    python helper/scan_pages.py --min-hits 3        (doi nguong, khong sua code)
Doc  : output/page*.md           (KHONG sua file nao)
Ghi  : output/work/suspicious_pages.txt
Ma thoat: luon 0 (day la bao cao tham khao).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import join_lines as J  # noqa: E402
from _common import list_page_files, read_text  # noqa: E402

PAGES_DIR = "output"
OUT = os.path.join("output", "work", "suspicious_pages.txt")
FOOT_MARK = "===CHÚ-THÍCH-TRANG==="


def compress(nums):
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else "%d-%d" % (nums[i], nums[j]))
        i = j + 1
    return ", ".join(out)


def main(argv):
    parser = argparse.ArgumentParser(
        description="Quet cac trang pageN.md nghi thieu dong trong (se bi noi nham o Phase 2)."
    )
    parser.add_argument("--min-hits", type=int, default=3, help="Nguong so cho noi sau dau ket cau muc CAO (mac dinh: 3)")
    args = parser.parse_args(argv)
    min_hits = args.min_hits

    files = list_page_files(PAGES_DIR, "md")
    if not files:
        print("Khong co output/page*.md")
        return 0

    high, note, rows = [], [], []
    for n, f in files:
        text = read_text(f)
        main_part = text.split(FOOT_MARK)[0]
        lines = [l for l in main_part.split("\n")]
        body = [l for l in lines if l.strip()]
        # dong trong "ben trong" (bo dong trong dau/cuoi trang)
        inner = main_part.strip("\n").split("\n") if main_part.strip() else []
        blanks = sum(1 for l in inner if not l.strip())
        log = []
        J.process([main_part], log=log, nums=[n])
        hits = [e for e in log if e["tag"] == "sau-dau-ket-cau"]
        level = None
        if len(hits) >= min_hits or (len(hits) >= 2 and blanks == 0):
            level = "CAO"
            high.append(n)
        elif len(hits) == 2:
            level = "LUU Y"
            note.append(n)
        if level:
            rows.append((level, n, hits, len(body), blanks))

    rows.sort(key=lambda r: (r[0] != "CAO", -len(r[2]), r[1]))
    total = len(files)
    rep = ["TONG: %d trang. Nghi ngo CAO: %d (%.1f%%). Luu y: %d."
           % (total, len(high), 100.0 * len(high) / total, len(note)),
           "Nguong CAO: >= %d cho se bi noi sau dau ket cau, hoac >= 2 cho ma trang khong co dong trong nao." % min_hits,
           ""]
    rep.append("Trang CAO : %s" % (compress(high) or "(khong co)"))
    rep.append("Trang LUU Y: %s" % (compress(note) or "(khong co)"))
    if total >= 20 and len(high) / float(total) > 0.10:
        rep += ["", "CANH BAO CA CUON: hon 10%% so trang nghi ngo -> OCR (quy tac 11) bo sot dong trong tren dien rong.",
                "Nen: (a) OCR lai cac trang CAO voi quy tac 11 duoc nhan manh, hoac (b) neu sach co nhieu thoai viet lien,",
                "chay Phase 2 voi --keep-terminal-breaks (hoac --keep-terminal-breaks-pages <cac trang CAO>)."]
    rep += ["", "CHI TIET (nghi ngo cao truoc). Moi cho hien thi quanh diem se bi noi; '|' danh dau diem noi:"]
    for level, n, hits, nl, nb in rows:
        rep.append("")
        rep.append("trang %d [%s]: %d cho se bi noi, %d dong chu, %d dong trong" % (n, level, len(hits), nl, nb))
        for e in hits[:5]:
            at, m = e.get("at"), e.get("merged", e["preview"])
            if at is not None:
                rep.append('   "...%s | %s..."' % (m[max(0, at - 35):at].strip(), m[at:at + 35].strip()))
            else:
                rep.append('   "%s"' % e["preview"])
        if len(hits) > 5:
            rep.append("   ... va %d cho nua" % (len(hits) - 5))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("Quet %d trang: CAO %d, LUU Y %d. Chi tiet: %s" % (total, len(high), len(note), OUT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))