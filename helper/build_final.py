import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import HINH_RE, is_protected_line, read_text  # noqa: E402


def validate_scene_breaks(body_text: str, errors: list[str]) -> None:
    """Validate that ### appears only between two prose lines and '#' is rejected."""
    lines = [l.strip() for l in body_text.split("\n") if l.strip()]
    for idx, line in enumerate(lines):
        if line == "#":
            errors.append("Invalid scene break '#' found in body (only '###' is allowed).")
            continue
        if line != "###":
            continue
        if idx == 0 or idx == len(lines) - 1:
            errors.append("Scene break '###' cannot be the first or last line of body.")
            continue
        prev_l = lines[idx - 1]
        next_l = lines[idx + 1]
        for neighbor, pos in ((prev_l, "above"), (next_l, "below")):
            if neighbor == "###":
                errors.append(f"Scene break '###' is adjacent to '###' ({pos}).")
            elif is_protected_line(neighbor):
                errors.append(f"Scene break '###' is adjacent to non-prose line '{neighbor}' ({pos}).")


def validate_image_markers(final_content: str, errors: list[str]) -> None:
    """Ensure all image-like markers strictly match [hinh-k-pN] on their own line."""
    for lineno, raw in enumerate(final_content.split("\n"), start=1):
        s = raw.strip()
        if "[hinh" in s.lower() or "[hình" in s.lower():
            if not HINH_RE.match(s):
                errors.append(f"Line {lineno}: Invalid image marker format or not standalone: '{s}'")


def main():
    if not os.path.exists("output/work/filename.txt"):
        print("Error: output/work/filename.txt not found. Run make_filename.py first.")
        sys.exit(1)

    target_filename = read_text("output/work/filename.txt").strip()
    if not target_filename:
        print("Error: Target filename is empty.")
        sys.exit(1)

    if not os.path.exists("output/work/body.txt"):
        print("Error: output/work/body.txt not found. Run join_lines.py first.")
        sys.exit(1)

    raw_body = read_text("output/work/body.txt").strip()
    # Collapse any unexpected blank lines in body just in case, while checking below
    body_lines = [l for l in raw_body.split("\n") if l.strip()]
    body_text = "\n".join(body_lines)
    if not body_text:
        print("Error: body.txt is empty.")
        sys.exit(1)

    chu_thich_text = ""
    if os.path.exists("output/chu-thich.md"):
        raw_ct = read_text("output/chu-thich.md").strip()
        ct_lines = [l for l in raw_ct.split("\n") if l.strip()]
        # Ignore empty header-only Chú thích: block (0 footnotes)
        if len(ct_lines) > 1 or (len(ct_lines) == 1 and ct_lines[0].strip() != "Chú thích:"):
            chu_thich_text = "\n".join(ct_lines)

    if chu_thich_text:
        final_content = body_text + "\n\n" + chu_thich_text + "\n"
    else:
        final_content = body_text + "\n"

    for dummy_path in ("final.txt", "output/final.txt", "output/work/final.txt"):
        if os.path.exists(dummy_path):
            os.remove(dummy_path)
            print(f"Removed forbidden file: {dummy_path}")

    errors = []

    if os.path.exists("final.txt") or os.path.exists("output/final.txt"):
        errors.append("File final.txt exists.")

    if "{{" in final_content or "}}" in final_content:
        matches = [ln.strip() for ln in final_content.splitlines() if "{{" in ln or "}}" in ln]
        print(f"WARNING: Found {len(matches)} line(s) with unresolved uncertainty markers '{{{{' or '}}}}':")
        for sample in matches[:5]:
            print(f"  - {sample[:120]}")

    temp_tags = re.findall(r"\{p\d+-(?:t\d+-)?\d+\}", final_content)
    if temp_tags:
        errors.append(f"Found temporary footnote tags: {temp_tags[:10]}")

    if "===CHÚ-THÍCH-TRANG===" in final_content:
        errors.append("Found '===CHÚ-THÍCH-TRANG===' in output.")

    if "[có hình]" in final_content:
        errors.append("Found '[có hình]' in output.")

    validate_image_markers(final_content, errors)
    validate_scene_breaks(body_text, errors)

    double_newlines = re.findall(r"\n\n+", final_content)
    if chu_thich_text:
        if len(double_newlines) != 1 or double_newlines[0] != "\n\n":
            errors.append(f"Found unexpected blank lines: count={len(double_newlines)}")
    else:
        if len(double_newlines) != 0:
            errors.append(f"Found unexpected blank lines in body: count={len(double_newlines)}")

    double_slashes = re.findall(r"(?<!https:)(?<!http:)//", final_content)
    if double_slashes:
        errors.append(f"Found invalid double slashes '//': {double_slashes}")

    body_fn_tags = set(re.findall(r"(?<!\{)\{([a-zA-Z0-9_\-]+)\}(?!\})", body_text))
    def_fn_tags = (
        set(re.findall(r"^\{([a-zA-Z0-9_\-]+)\}\s+\S", chu_thich_text, re.MULTILINE))
        if chu_thich_text
        else set()
    )

    missing_in_defs = body_fn_tags - def_fn_tags
    missing_in_body = def_fn_tags - body_fn_tags
    if missing_in_defs:
        errors.append(f"Footnotes in body missing definitions: {sorted(missing_in_defs)}")
    if missing_in_body:
        errors.append(f"Footnotes in definitions missing in body: {sorted(missing_in_body)}")

    if errors:
        if os.path.exists(target_filename):
            bak_path = target_filename + ".bak"
            os.replace(target_filename, bak_path)
            print(f"Backed up previous file to '{bak_path}'.")
        print("Final verification FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    with open(target_filename, "w", encoding="utf-8") as f:
        f.write(final_content)

    print(f"Build final PASSED: '{target_filename}' successfully created at root.")
    sys.exit(0)


if __name__ == "__main__":
    main()
