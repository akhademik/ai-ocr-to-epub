import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    clear_page_files,
    is_protected_line,
    list_page_files,
    normalize_edge_line,
    read_text,
)


def main():
    out_dir = "output/work/pages_clean"
    os.makedirs(out_dir, exist_ok=True)

    confirmed_patterns = set()
    confirmed_path = "output/work/header_footer_confirmed.txt"
    if os.path.exists(confirmed_path):
        for l in read_text(confirmed_path).split("\n"):
            l_str = l.strip()
            if l_str and not l_str.startswith("//"):
                norm_pat = " ".join(unicodedata.normalize("NFC", l_str).lower().split())
                confirmed_patterns.add(norm_pat)

    pages = list_page_files("output/work/pages", "md")
    if not pages:
        print("Error: No pages found in output/work/pages/")
        sys.exit(1)

    clear_page_files(out_dir, "md")

    total_stripped = 0
    pattern_counts = {p: 0 for p in confirmed_patterns}

    for pnum, pf in pages:
        text = read_text(pf)
        lines = text.splitlines(keepends=True)
        non_empty_indices = [i for i, l in enumerate(lines) if l.strip()]
        out_path = os.path.join(out_dir, f"page{pnum}.md")

        if pnum == 1 or not non_empty_indices:
            # Page 1 is typically title/cover page without running headers/footers.
            with open(out_path, "w", encoding="utf-8") as out_f:
                out_f.write("".join(lines))
            continue

        edge_indices = list(dict.fromkeys(non_empty_indices[:2] + non_empty_indices[-2:]))
        to_remove = set()

        for idx in edge_indices:
            line_str = lines[idx].strip()
            if is_protected_line(line_str):
                continue
            norm = normalize_edge_line(line_str)
            if norm in confirmed_patterns:
                to_remove.add(idx)
                pattern_counts[norm] += 1
                total_stripped += 1

        cleaned_lines = [l for i, l in enumerate(lines) if i not in to_remove]
        with open(out_path, "w", encoding="utf-8") as out_f:
            out_f.write("".join(cleaned_lines))

    print(f"Stripped {total_stripped} header/footer lines across {len(pages)} pages.")
    for p, c in pattern_counts.items():
        print(f"  Pattern '{p}': {c} times")
    sys.exit(0)


if __name__ == "__main__":
    main()
