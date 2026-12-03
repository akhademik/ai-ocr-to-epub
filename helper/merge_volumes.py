import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import read_text  # noqa: E402


def process_volume(file_path, tap_num, start_counter):
    content = read_text(file_path).strip()

    parts = re.split(r"\n\s*Chú thích:\s*\n", content, maxsplit=1)
    body_part = parts[0].strip()
    fn_part = parts[1].strip() if len(parts) > 1 else ""

    fn_defs = {}
    current_fid = None
    current_lines = []

    for line in fn_part.split("\n"):
        line_str = line.strip()
        if not line_str:
            continue
        m = re.match(r"^(\{tap\d+-\d+\})\s*(.*)$", line_str)
        if m:
            if current_fid:
                fn_defs[current_fid] = " ".join(current_lines)
            current_fid = m.group(1)
            current_lines = [m.group(2).strip()] if m.group(2).strip() else []
        else:
            if current_fid:
                current_lines.append(line_str)
    if current_fid:
        fn_defs[current_fid] = " ".join(current_lines)

    raw_tags = re.findall(rf"\{{tap{tap_num}-\d+\}}", body_part)
    seen_tags = []
    for t in raw_tags:
        if t not in seen_tags:
            seen_tags.append(t)

    for t in fn_defs:
        if t not in seen_tags:
            seen_tags.append(t)

    seen_tags.sort(key=lambda x: int(re.search(r"-(\d+)", x).group(1)))

    mapping = {}
    counter = start_counter
    fn_list_renumbered = []
    missing_defs = []

    for t in seen_tags:
        new_tag = f"{{{counter}}}"
        mapping[t] = new_tag
        d_text = fn_defs.get(t, "").strip()
        if not d_text:
            missing_defs.append(f"{t} -> {new_tag}")
        fn_list_renumbered.append(f"{new_tag} {d_text}" if d_text else new_tag)
        counter += 1

    for old_tag, new_tag in mapping.items():
        escaped_old = re.escape(old_tag)
        body_part = re.sub(rf"(?<!\{{){escaped_old}(?!\}})", new_tag, body_part)

    return body_part, fn_list_renumbered, counter, missing_defs


def main():
    parser = argparse.ArgumentParser(description="Gộp nhiều tập sách đã OCR thành 1 file hoàn chỉnh.")
    parser.add_argument(
        "--volumes",
        nargs="+",
        default=[
            "t1 - Sự suy tàn và sụp đổ của Đế chế La Mã.txt",
            "t2 - Sự suy tàn và sụp đổ của Đế chế La Mã.txt",
            "t3 - Sự suy tàn và sụp đổ của Đế chế La Mã.txt",
        ],
        help="Danh sách các file tập theo đúng thứ tự",
    )
    parser.add_argument(
        "--output",
        default="Sự suy tàn và sụp đổ của Đế chế La Mã - Trọn bộ.txt",
        help="Tên file đầu ra sau khi gộp",
    )
    args = parser.parse_args()

    for vf in args.volumes:
        if not os.path.exists(vf):
            print(f"Error: {vf} not found.")
            sys.exit(1)

    all_bodies = []
    all_footnotes = []
    all_missing_defs = []
    current_counter = 1

    for i, vf in enumerate(args.volumes, 1):
        print(f"Processing {vf} (Tap {i}, start footnote={current_counter})...")
        body, fn_lines, next_counter, missing_defs = process_volume(vf, i, current_counter)
        print(f"  -> Added {len(fn_lines)} footnotes (ending at {next_counter - 1})")
        all_bodies.append(body)
        all_footnotes.extend(fn_lines)
        all_missing_defs.extend((vf, m) for m in missing_defs)
        current_counter = next_counter

    combined_body = "\n".join(all_bodies)
    if all_footnotes:
        chu_thich_block = "Chú thích:\n" + "\n".join(all_footnotes)
        final_text = combined_body + "\n\n" + chu_thich_block + "\n"
    else:
        final_text = combined_body + "\n"

    if all_footnotes:
        print(f"\nTotal footnotes: {len(all_footnotes)} ({all_footnotes[0].split()[0]} to {all_footnotes[-1].split()[0]})")
    else:
        print("\nTotal footnotes: 0")

    double_nl = re.findall(r"\n\n+", final_text)
    expected_gaps = 1 if all_footnotes else 0
    if len(double_nl) != expected_gaps:
        print(f"Error: Found {len(double_nl)} blank line gaps (expected {expected_gaps}).")
        sys.exit(1)

    if all_missing_defs:
        print("Error: Found footnote(s) with empty/missing definition:")
        for vf, m in all_missing_defs[:10]:
            print(f"  - {vf}: {m}")
        sys.exit(1)

    if all_footnotes:
        body_part, fn_part = final_text.split("\n\n", 1)
        body_tags = set(map(int, re.findall(r"(?<!\{)\{(\d+)\}(?!\})", body_part)))
        def_tags = set(map(int, re.findall(r"^\{(\d+)\}\s+\S", fn_part, re.MULTILINE)))
        print(f"Verification: {len(body_tags)} distinct footnote tags found in body, {len(def_tags)} non-empty definitions in footer.")
        if body_tags != def_tags:
            print(f"Error: Mismatch in tags! Diff: {body_tags ^ def_tags}")
            sys.exit(1)

    leftovers = re.findall(r"\{tap\d+-\d+\}", final_text)
    if leftovers:
        print(f"Error: Found leftover tap tags: {leftovers[:10]}")
        sys.exit(1)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_text)

    print(f"Created '{args.output}' successfully.")
    print("ALL VERIFICATIONS PASSED SUCCESSFULLY!")
    sys.exit(0)


if __name__ == "__main__":
    main()
