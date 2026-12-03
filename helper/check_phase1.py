import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import HINH_RE, list_page_files, read_text  # noqa: E402

FOOT_MARK = "===CHÚ-THÍCH-TRANG==="


def check_balanced_tokens(text: str, open_tok: str, close_tok: str) -> tuple[int, int, bool]:
    """Return (open_count, close_count, order_valid) for non-overlapping tokens."""
    pattern = re.compile(re.escape(open_tok) + "|" + re.escape(close_tok))
    depth = 0
    opens = 0
    closes = 0
    order_valid = True
    for m in pattern.finditer(text):
        if m.group(0) == open_tok:
            opens += 1
            depth += 1
        else:
            closes += 1
            depth -= 1
            if depth < 0:
                order_valid = False
    if depth != 0:
        order_valid = False
    return opens, closes, order_valid


def check_phase1():
    os.makedirs("output/work", exist_ok=True)
    report_lines = []
    has_error = False

    in_pages = [p for p, _ in list_page_files("input", "jpg")]
    out_items = list_page_files("output", "md")
    out_pages = [p for p, _ in out_items]

    if not in_pages and not out_pages:
        has_error = True
        report_lines.append("LỖI: Không tìm thấy ảnh trong input/ và không có file page*.md nào trong output/.")

    missing_in_output = set(in_pages) - set(out_pages)
    extra_in_output = set(out_pages) - set(in_pages)

    if missing_in_output:
        has_error = True
        report_lines.append(
            f"LỖI THIẾU TRANG: Có {len(missing_in_output)} trang trong input/ nhưng chưa có trong output/: {sorted(missing_in_output)}"
        )
    if extra_in_output:
        has_error = True
        report_lines.append(
            f"LỖI THỪA TRANG: Có {len(extra_in_output)} trang trong output/ không có trong input/: {sorted(extra_in_output)}"
        )

    global_letter_depth = 0

    for p, pf in out_items:
        content = read_text(pf)
        errors = []

        # Blank page must be completely empty
        if content != "" and not content.strip():
            errors.append("Trang trắng có khoảng trắng hoặc ký tự xuống dòng thừa (phải rỗng hoàn toàn)")

        if "[có hình]" in content:
            errors.append("Chứa '[có hình]' (phải chuyển thành [hinh-k-pN])")

        if FOOT_MARK in content:
            parts = content.split(FOOT_MARK)
            if len(parts) > 2:
                errors.append(f"Có nhiều hơn 1 dòng phân cách {FOOT_MARK} ({len(parts) - 1} lần)")
            main_part = parts[0]
            fn_part = parts[1]
        else:
            main_part = content
            fn_part = None

        # Check [poem] balance & ordering
        p_open, p_close, p_ok = check_balanced_tokens(main_part, "[poem]", "[/poem]")
        if not p_ok:
            errors.append(f"Thẻ [poem]/[/poem] không cân bằng hoặc sai thứ tự ({p_open} mở, {p_close} đóng)")

        # Track [letter] across pages (may span page boundaries)
        for m in re.finditer(r"\[letter\]|\[/letter\]", main_part):
            if m.group(0) == "[letter]":
                global_letter_depth += 1
            else:
                global_letter_depth -= 1
                if global_letter_depth < 0:
                    errors.append("Thẻ [/letter] xuất hiện trước khi có [letter] mở")
                    global_letter_depth = 0

        # Check {{ and }} balance & ordering
        c_open, c_close, c_ok = check_balanced_tokens(main_part, "{{", "}}")
        if not c_ok:
            errors.append(f"Ký hiệu {{{{ }}}} không cân bằng hoặc sai thứ tự ({c_open} mở, {c_close} đóng)")

        # Check lines, quotes, markdown headings, bold syntax
        lines = main_part.split("\n")
        non_empty_indices = [idx for idx, l in enumerate(lines) if l.strip()]

        for i, l in enumerate(lines):
            l_str = l.strip()
            if not l_str:
                continue

            if re.match(r"^#{1,6}\s+\S", l_str):
                errors.append(f"Dòng {i+1}: Dùng heading markdown '{l_str[:40]}' (phải dùng @@ hoặc @)")

            if re.search(r"(?<!\*)\*\*[^*\s][^*\n]*\*\*(?!\*)", l_str):
                errors.append(f"Dòng {i+1}: Dùng in đậm '**...**' sai chuẩn (chỉ dùng 1 dấu sao '*...')")

            if re.match(r"^>[tp](?:\s|$)", l_str):
                errors.append(f"Dòng {i+1}: Dòng '>' có hậu tố canh lề không hợp lệ: '{l_str}'")
            elif l_str.startswith(">"):
                j = i - 1
                while j >= 0 and not lines[j].strip():
                    j -= 1
                prev_l = lines[j].strip() if j >= 0 else ""
                if not prev_l.startswith("~"):
                    errors.append(f"Dòng {i+1}: Dòng '>' đứng độc lập hoặc không nằm ngay sau dòng '~': '{l_str}'")

            if "[hinh" in l_str.lower() or "[hình" in l_str.lower():
                if not HINH_RE.match(l_str):
                    errors.append(f"Dòng {i+1}: Marker hình sai định dạng hoặc không đứng riêng dòng: '{l_str}'")

        # Check scene break marker ### (any other '#' only line is an error)
        for pos_idx, l_idx in enumerate(non_empty_indices):
            line_str = lines[l_idx].strip()
            if re.fullmatch(r"#+", line_str) and line_str != "###":
                errors.append(
                    f"Dòng {l_idx + 1}: Dòng chỉ gồm '{line_str}' là lỗi (chỉ dùng '###' cho ký hiệu ngắt cảnh; khoảng trắng để dòng trống bình thường)"
                )
            elif line_str == "###":
                if pos_idx == 0:
                    errors.append(
                        "Marker ngắt cảnh '###' là dòng có chữ đầu tiên của trang (phải có văn xuôi phía trên)"
                    )
                elif pos_idx == len(non_empty_indices) - 1:
                    errors.append(
                        "Marker ngắt cảnh '###' là dòng có chữ cuối cùng của trang (phải có văn xuôi phía dưới)"
                    )
                else:
                    prev_line = lines[non_empty_indices[pos_idx - 1]].strip()
                    next_line = lines[non_empty_indices[pos_idx + 1]].strip()
                    for neighbor, name in [(prev_line, "phía trên"), (next_line, "phía dưới")]:
                        if neighbor == "###":
                            errors.append(f"Marker '###' đứng cạnh một marker khác ở {name}: '{neighbor}'")
                        elif (
                            neighbor.startswith("@")
                            or neighbor.startswith("~")
                            or neighbor.startswith(">")
                            or neighbor.startswith("[poem]")
                            or neighbor.startswith("[/poem]")
                            or neighbor.startswith("[letter]")
                            or neighbor.startswith("[/letter]")
                            or neighbor.startswith("[hinh-")
                        ):
                            errors.append(
                                f"Marker '###' đứng cạnh dòng không phải văn xuôi ở {name}: '{neighbor}'"
                            )

        if non_empty_indices and all(re.fullmatch(r"#+", lines[idx].strip()) for idx in non_empty_indices):
            errors.append("File chỉ gồm marker ngắt cảnh, không có văn xuôi")

        # Check temp IDs {pN-k}
        tags = re.findall(r"\{p(\d+)-(?:t\d+-)?(\d+)\}", main_part)
        expected_k = 1
        for page_in_tag, k_in_tag in tags:
            if int(page_in_tag) != p:
                errors.append(
                    f"ID chú thích '{{p{page_in_tag}-{k_in_tag}}}' có số trang không khớp với file page{p}.md"
                )
            if int(k_in_tag) != expected_k:
                errors.append(
                    f"ID chú thích '{{p{page_in_tag}-{k_in_tag}}}' không liên tục từ 1 (k={k_in_tag}, kỳ vọng {expected_k})"
                )
            expected_k += 1

        # Check image markers [hinh-k-pN]
        hinh_markers = re.findall(r"\[hinh-(\d+)-p(\d+)\]", main_part)
        expected_h = 1
        for k_hinh, p_hinh in hinh_markers:
            if int(p_hinh) != p:
                errors.append(f"Marker hình '[hinh-{k_hinh}-p{p_hinh}]' có số trang không khớp với page{p}.md")
            if int(k_hinh) != expected_h:
                errors.append(
                    f"Marker hình '[hinh-{k_hinh}-p{p_hinh}]' không liên tục từ 1 (k={k_hinh}, kỳ vọng {expected_h})"
                )
            expected_h += 1

        # Check footnotes block format
        if fn_part is not None:
            fn_lines = [l.strip() for l in fn_part.split("\n") if l.strip()]
            if not fn_lines:
                errors.append(f"Có dòng {FOOT_MARK} nhưng không có dòng diễn giải nào bên dưới")
            elif not re.match(r"^\{p\d+-(?:t\d+-)?\d+\}\s*\S", fn_lines[0]):
                errors.append(f"Dòng đầu khối chú thích không bắt đầu bằng '{{pX-k}} <nội dung>': '{fn_lines[0]}'")

        if errors:
            has_error = True
            report_lines.append(f"=== page{p}.md ===")
            for e in errors:
                report_lines.append(f"  - {e}")

    if global_letter_depth != 0:
        has_error = True
        report_lines.append(f"LỖI TOÀN SÁCH: Có {global_letter_depth} thẻ [letter] chưa được đóng bằng [/letter].")

    report_text = "\n".join(report_lines) if report_lines else "Tất cả các file page*.md đều hợp lệ! Không có lỗi."
    with open("output/work/phase1_report.txt", "w", encoding="utf-8") as f:
        f.write(report_text + "\n")

    print(f"Checked {len(out_items)} pages.")
    if has_error:
        print("Phase 1 check completed with errors. See output/work/phase1_report.txt")
        sys.exit(1)
    else:
        print("Phase 1 check PASSED successfully (exit code 0).")
        sys.exit(0)


if __name__ == "__main__":
    check_phase1()
