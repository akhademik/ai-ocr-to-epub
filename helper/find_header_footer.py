import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import is_protected_line, list_page_files, normalize_edge_line, read_text  # noqa: E402


def main():
    pages = list_page_files("output/work/pages", "md")
    if not pages:
        print("Error: No pages found in output/work/pages/")
        sys.exit(1)

    pattern_pages = defaultdict(list)
    pattern_samples = {}

    for pnum, pf in pages:
        lines = [l.strip() for l in read_text(pf).split("\n") if l.strip()]
        if not lines:
            continue

        edge_lines = lines[:2] + (lines[-2:] if len(lines) > 2 else [])
        for l in edge_lines:
            if is_protected_line(l):
                continue
            if len(l) > 80:
                continue
            norm = normalize_edge_line(l)
            if pnum not in pattern_pages[norm]:
                pattern_pages[norm].append(pnum)
            if norm not in pattern_samples:
                pattern_samples[norm] = l

    candidates = []
    for norm, p_list in pattern_pages.items():
        # candidate if >= 3 pages or pure number pattern "#"
        if len(p_list) >= 3 or norm == "#":
            candidates.append((len(p_list), norm, p_list, pattern_samples[norm]))

    candidates.sort(key=lambda x: x[0], reverse=True)

    os.makedirs("output/work", exist_ok=True)
    out_lines = [
        f"Tìm thấy {len(candidates)} ứng viên header/footer:",
        "-" * 60,
    ]
    for count, norm, p_list, sample in candidates:
        sample_pages = ", ".join(map(str, p_list[:5]))
        if len(p_list) > 5:
            sample_pages += f"... (tổng {count} trang)"
        out_lines.append(f"Mẫu: {norm}")
        out_lines.append(f"Số trang: {count} | Các trang: {sample_pages}")
        out_lines.append(f"Dòng gốc mẫu: {sample}")
        out_lines.append("-" * 60)

    with open("output/work/header_footer_candidates.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines) + "\n")

    print(f"Found {len(candidates)} candidates. Saved to output/work/header_footer_candidates.txt")
    sys.exit(0)


if __name__ == "__main__":
    main()
