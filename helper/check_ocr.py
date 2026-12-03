#!/usr/bin/env python3
"""check_ocr.py - Doi chieu so dong & do dai dong giua anh scan va file OCR Phase 1.

Chay sau check_phase1.py de phat hien trang nghi bi AI bo sot doan, lap dong, hoac bia chu.
Doc : input/page*.jpg, output/page*.md
Ghi : output/work/ocr_check_report.txt
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from detect_breaks import align, find_lines, find_page_files, page_no, read_lines, text_lines  # noqa: E402


def _check_one(item: tuple[int, Path, Path]) -> tuple[int, str | None]:
    n, img_path, md_path = item
    img_lines = find_lines(img_path)
    md_raw = read_lines(md_path)
    texts = text_lines(md_raw)

    # Truong hop trang trang / sot toan trang
    if not texts and len(img_lines) >= 2:
        return n, f"file md rong nhung anh co {len(img_lines)} dong chu"
    if texts and not img_lines:
        return n, f"anh khong thay dong chu nhung md co {len(texts)} dong"
    if not texts and not img_lines:
        return n, None

    # Bo qua trang qua it dong (<= 2) vi de dinh so trang hoac trang bia/hinh
    if len(img_lines) <= 2 and len(texts) <= 2:
        return n, None

    _, _, why = align(img_lines, texts)
    if why:
        return n, why
    return n, None


def _compress(nums: list[int]) -> str:
    if not nums:
        return "(khong co)"
    nums = sorted(set(nums))
    res, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        res.append(str(nums[i]) if i == j else f"{nums[i]}-{nums[j]}")
        i = j + 1
    return ", ".join(res)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Doi chieu so dong anh va file OCR Phase 1.")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1), help="So tien trinh song song")
    ap.add_argument("--strict", action="store_true", help="Tra ve ma thoat 1 neu co trang lech")
    args = ap.parse_args(argv)

    img_map = find_page_files(Path("input"), "page*.jpg", "page{}.jpg")
    md_map = find_page_files(Path("output"), "page*.md", "page{}.md")

    common_pages = sorted(set(img_map) & set(md_map))
    missing_md = sorted(set(img_map) - set(md_map))
    if not common_pages:
        print("LOI: khong tim thay cap anh input/page*.jpg va output/page*.md nao.")
        return 1

    tasks = [(n, img_map[n], md_map[n]) for n in common_pages]
    flagged: list[tuple[int, str]] = []

    if args.workers > 1 and len(tasks) >= 4:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for n, reason in pool.map(_check_one, tasks):
                if reason:
                    flagged.append((n, reason))
    else:
        for item in tasks:
            n, reason = _check_one(item)
            if reason:
                flagged.append((n, reason))

    for n in missing_md:
        flagged.append((n, "thieu file output/page*.md"))
    flagged.sort(key=lambda x: x[0])

    out_dir = Path("output/work")
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "ocr_check_report.txt"

    flagged_nums = [n for n, _ in flagged]
    pct = 100.0 * len(flagged) / max(len(img_map), 1)
    lines = [
        f"TONG: {len(common_pages)}/{len(img_map)} trang da doi chieu. Trang nghi lech: {len(flagged)} ({pct:.1f}%).",
        f"Danh sach trang: {_compress(flagged_nums)}",
        "",
        "## CHI TIET",
    ]
    if flagged:
        for n, reason in flagged:
            lines.append(f"trang {n}: {reason}")
    else:
        lines.append("Khong phat hien trang nao lech so dong hoac do dai dong.")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Doi chieu {len(common_pages)} trang: nghi lech {len(flagged)} trang ({pct:.1f}%). Bao cao: {report_path}")
    if flagged:
        print(f"Trang can soat: {_compress(flagged_nums)}")
    return 1 if (args.strict and flagged) else 0


if __name__ == "__main__":
    sys.exit(main())
