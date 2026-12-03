import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import clear_page_files, list_page_files, read_text  # noqa: E402

FOOT_MARK = "===CHÚ-THÍCH-TRANG==="
TEMP_ID_RE = re.compile(r"\{p\d+-(?:t\d+-)?\d+\}")
DEF_LINE_RE = re.compile(r"^(\{p\d+-(?:t\d+-)?\d+\})\s*(.*)$")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Đổi ID chú thích tạm {pN-k} thành số thật {1}, {2}... và xuất output/chu-thich.md."
    )
    parser.add_argument("pos_prefix", nargs="?", default="", help="Tiền tố tuỳ chọn cho ID (vd: tap1-)")
    parser.add_argument("--prefix", default="", help="Tiền tố cho ID chú thích (vd: tap1-)")
    parser.add_argument(
        "--strip-orphans",
        action="store_true",
        help="Xoá các ID tạm trong nội dung nếu không có diễn giải tương ứng",
    )
    args = parser.parse_args()
    prefix = args.prefix or args.pos_prefix
    return prefix, args.strip_orphans


def main():
    prefix, strip_orphans = parse_args()
    pages_out_dir = "output/work/pages"
    os.makedirs(pages_out_dir, exist_ok=True)

    page_files = list_page_files("output", "md")
    if not page_files:
        print("Error: No page*.md files found in output/")
        sys.exit(1)

    # 1. Collect all definitions from ===CHÚ-THÍCH-TRANG=== blocks
    all_defs = {}
    duplicate_defs = []
    orphan_def_lines = []
    empty_defs = []
    extra_markers = []

    for pnum, fpath in page_files:
        content = read_text(fpath)
        if FOOT_MARK not in content:
            continue
        parts = content.split(FOOT_MARK)
        if len(parts) > 2:
            extra_markers.append(pnum)
        fn_part = parts[1].strip()
        curr_id = None
        curr_lines = []

        def flush_def():
            if not curr_id:
                return
            text = " ".join(curr_lines).strip()
            if curr_id in all_defs:
                duplicate_defs.append((pnum, curr_id))
            else:
                all_defs[curr_id] = text
                if not text:
                    empty_defs.append((pnum, curr_id))

        for l in fn_part.split("\n"):
            l_str = l.strip()
            if not l_str:
                continue
            m = DEF_LINE_RE.match(l_str)
            if m:
                flush_def()
                curr_id = m.group(1)
                rest = m.group(2).strip()
                curr_lines = [rest] if rest else []
            else:
                if curr_id:
                    curr_lines.append(l_str)
                else:
                    orphan_def_lines.append((pnum, l_str))
        flush_def()

    # 2. Scan main contents in page order to discover and renumber temp IDs
    fn_map = {}
    real_counter = 1
    fn_list = []
    processed_pages = []

    for pnum, fpath in page_files:
        content = read_text(fpath)
        main_part = content.split(FOOT_MARK)[0]

        for tid in TEMP_ID_RE.findall(main_part):
            if tid in all_defs or not strip_orphans:
                if tid not in fn_map:
                    fid = f"{prefix}{real_counter}" if prefix else str(real_counter)
                    fn_map[tid] = fid
                    fn_list.append((fid, tid, all_defs.get(tid)))
                    real_counter += 1

        def replace_tid(match):
            tid = match.group(0)
            if tid in fn_map:
                return f"{{{fn_map[tid]}}}"
            return "" if strip_orphans else tid

        main_part = TEMP_ID_RE.sub(replace_tid, main_part)
        processed_pages.append((pnum, main_part))

    # 3. Validate cross-checks
    missing_defs = [tid for _, tid, d_text in fn_list if d_text is None]
    unused_defs = [tid for tid in all_defs if tid not in fn_map]

    report_lines = [
        f"Tổng số trang: {len(page_files)}",
        f"Tổng số chú thích được tìm thấy trong nội dung: {len(fn_list)}",
        f"Tổng số chú thích có định nghĩa: {len(all_defs)}",
    ]

    has_error = False
    if extra_markers:
        has_error = True
        report_lines.append(f"LỖI: Trang có nhiều hơn 1 dòng {FOOT_MARK}: {extra_markers}")
    if duplicate_defs:
        has_error = True
        report_lines.append(f"LỖI: ID định nghĩa bị trùng lặp: {duplicate_defs}")
    if orphan_def_lines:
        has_error = True
        report_lines.append(f"LỖI: Có dòng trong khối chú thích đứng trước ID đầu tiên: {orphan_def_lines[:5]}")
    if empty_defs:
        has_error = True
        report_lines.append(f"LỖI: Có ID chú thích nhưng phần diễn giải bị rỗng: {empty_defs}")
    if missing_defs and not strip_orphans:
        has_error = True
        report_lines.append(f"LỖI: Các ID sau có trong nội dung nhưng thiếu định nghĩa: {missing_defs}")
    if unused_defs:
        has_error = True
        report_lines.append(f"LỖI: Các định nghĩa sau không khớp với ID nào trong nội dung: {unused_defs}")

    report_content = "\n".join(report_lines)
    with open("output/work/footnotes_report.txt", "w", encoding="utf-8") as f:
        f.write(report_content + "\n")

    if has_error:
        print("Renumber footnotes FAILED with errors:")
        print(report_content)
        sys.exit(1)

    clear_page_files(pages_out_dir, "md")
    for pnum, main_content in processed_pages:
        out_page_path = os.path.join(pages_out_dir, f"page{pnum}.md")
        with open(out_page_path, "w", encoding="utf-8") as f:
            f.write(main_content)

    chu_thich_path = "output/chu-thich.md"
    if fn_list:
        chu_thich_lines = ["Chú thích:"]
        for r_num, _, def_text in fn_list:
            chu_thich_lines.append(f"{{{r_num}}} {def_text}")
        with open(chu_thich_path, "w", encoding="utf-8") as f:
            f.write("\n".join(chu_thich_lines) + "\n")
    elif os.path.exists(chu_thich_path):
        os.remove(chu_thich_path)

    print(f"Renumbered {len(fn_list)} footnotes successfully.")
    if fn_list:
        print("Files written to output/work/pages/ and output/chu-thich.md")
    else:
        print("No footnotes found. Files written to output/work/pages/ (no chu-thich.md generated).")
    sys.exit(0)


if __name__ == "__main__":
    main()
