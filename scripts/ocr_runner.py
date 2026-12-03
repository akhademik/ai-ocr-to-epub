import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DIR = os.path.join(ROOT_DIR, "input")
OUTPUT_DIR = os.path.join(ROOT_DIR, "output")
DEFAULT_TEMPLATE_PATH = os.path.join(ROOT_DIR, "scripts", "ocr_prompt_template.txt")


def find_agy_bin() -> str:
    return shutil.which("agy") or os.path.expanduser("~/.local/bin/agy")


def parse_page_specs(specs: list[str]) -> list[int]:
    """Parse page numbers and ranges (e.g. ['1', '5-10']) into a sorted unique list."""
    pages: set[int] = set()
    for spec in specs:
        for part in spec.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                start_s, end_s = part.split("-", 1)
                start_p, end_p = int(start_s), int(end_s)
                if start_p > end_p:
                    raise ValueError(f"Khoảng trang không hợp lệ: '{part}'")
                pages.update(range(start_p, end_p + 1))
            else:
                pages.add(int(part))
    return sorted(pages)


def load_extra_rules(rules_files: list[str], inline_rules: list[str]) -> str:
    """Load book-specific override rules from files and inline arguments."""
    chunks: list[str] = []
    for rf in rules_files:
        path = rf if os.path.isabs(rf) else os.path.join(ROOT_DIR, rf)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Không tìm thấy file quy tắc bổ sung: {path}")
        with open(path, "r", encoding="utf-8") as f:
            text = f.read().replace("\r\n", "\n").strip()
        if text:
            chunks.append(f"[Từ {os.path.basename(path)}]\n{text}")
    for rule in inline_rules:
        if rule.strip():
            chunks.append(rule.strip())
    return "\n\n".join(chunks)


def build_prompt(page_num: int, img_path: str, template: str, extra_rules: str) -> str:
    if extra_rules:
        extra_block = (
            "\nQUY TẮC BỔ SUNG / GHI ĐÈ RIÊNG CHO CUỐN SÁCH NÀY "
            "(ƯU TIÊN CAO NHẤT — NẾU MÂU THUẪN VỚI CÁC QUY TẮC MẶC ĐỊNH Ở TRÊN THÌ BẮT BUỘC LÀM THEO PHẦN NÀY):\n"
            f"{extra_rules}\n"
        )
    else:
        extra_block = ""

    if "{EXTRA_RULES_BLOCK}" in template:
        p_text = template.replace("{EXTRA_RULES_BLOCK}", extra_block)
    elif extra_block:
        p_text = template.rstrip() + "\n" + extra_block
    else:
        p_text = template

    p_text = p_text.replace("{N}", str(page_num))
    out_path = os.path.join(OUTPUT_DIR, f"page{page_num}.md")
    return (
        f"Trích xuất toàn bộ văn bản trong ảnh {img_path} và ghi trực tiếp vào file {out_path}:\n\n"
        f"{p_text}\n"
    )


def get_image_path(page_num: int) -> str:
    exact = os.path.join(INPUT_DIR, f"page{page_num}.jpg")
    if os.path.exists(exact):
        return exact
    if os.path.isdir(INPUT_DIR):
        for name in sorted(os.listdir(INPUT_DIR)):
            m = re.match(r"^page(\d+)\.jpg$", name)
            if m and int(m.group(1)) == page_num:
                return os.path.join(INPUT_DIR, name)
    return exact


def ocr_page(
    page_num: int,
    agy_bin: str,
    model: str | None,
    timeout: int,
    template: str,
    extra_rules: str,
) -> tuple[int, bool, str]:
    img_path = get_image_path(page_num)
    out_path = os.path.join(OUTPUT_DIR, f"page{page_num}.md")
    if not os.path.exists(img_path):
        return page_num, False, f"Image not found: {img_path}"

    # Backup and remove existing output before re-running so stale files never trigger false Success.
    prev_content: bytes | None = None
    if os.path.exists(out_path):
        with open(out_path, "rb") as f:
            prev_content = f.read()
        os.remove(out_path)

    prompt = build_prompt(page_num, img_path, template, extra_rules)
    cmd = [agy_bin]
    if model:
        cmd.extend(["--model", model])
    cmd.extend([
        "--mode",
        "accept-edits",
        "--sandbox",
        "--disable-slash-commands",
        "-p",
        prompt,
    ])
    max_retries = 2
    for attempt in range(max_retries + 1):
        try:
            res = subprocess.run(
                cmd,
                cwd=ROOT_DIR,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=timeout,
            )
            if res.returncode == 0 and os.path.exists(out_path):
                return page_num, True, "Success"
            if os.path.exists(out_path):
                os.remove(out_path)
            if attempt == max_retries:
                if prev_content is not None:
                    with open(out_path, "wb") as f:
                        f.write(prev_content)
                err_detail = res.stderr.strip()[:200] or f"returncode={res.returncode}"
                return page_num, False, f"Output file not created ({err_detail})"
            time.sleep(2 * (2 ** attempt))
        except subprocess.TimeoutExpired:
            if os.path.exists(out_path):
                os.remove(out_path)
            if attempt == max_retries:
                if prev_content is not None:
                    with open(out_path, "wb") as f:
                        f.write(prev_content)
                return page_num, False, "Timeout"
            time.sleep(2 * (2 ** attempt))
        except Exception as e:
            if os.path.exists(out_path):
                os.remove(out_path)
            if attempt == max_retries:
                if prev_content is not None:
                    with open(out_path, "wb") as f:
                        f.write(prev_content)
                return page_num, False, str(e)
            time.sleep(2 * (2 ** attempt))
    return page_num, False, "Unknown error"


def discover_pending_pages(force: bool) -> list[int]:
    in_pages: set[int] = set()
    if os.path.isdir(INPUT_DIR):
        for name in os.listdir(INPUT_DIR):
            m = re.match(r"^page(\d+)\.jpg$", name)
            if m:
                in_pages.add(int(m.group(1)))

    if force:
        return sorted(in_pages)

    out_pages: set[int] = set()
    if os.path.isdir(OUTPUT_DIR):
        for name in os.listdir(OUTPUT_DIR):
            m = re.match(r"^page(\d+)\.md$", name)
            if m:
                out_pages.add(int(m.group(1)))
    return sorted(in_pages - out_pages)


def main():
    parser = argparse.ArgumentParser(
        description="Chạy OCR song song từng trang qua agy với prompt chuẩn và tuỳ chọn ghi đè theo sách."
    )
    parser.add_argument(
        "pages",
        nargs="*",
        help="Danh sách trang hoặc khoảng trang cần OCR (vd: 1 5 10-20). Bỏ trống = tự tìm trang chưa OCR.",
    )
    parser.add_argument(
        "--rules-file",
        nargs="+",
        default=[],
        help="File quy tắc ghi đè riêng cho sách (vd: bo-letter-poem.md bo-quote.md)",
    )
    parser.add_argument(
        "--extra-rule",
        action="append",
        default=[],
        help="Chuỗi quy tắc ghi đè bổ sung trực tiếp",
    )
    parser.add_argument(
        "--prompt",
        default=DEFAULT_TEMPLATE_PATH,
        help="Đường dẫn file prompt template chuẩn",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Model truyền cho agy (mặc định: dùng model đang cấu hình trong agy)",
    )
    parser.add_argument("--concurrency", type=int, default=8, help="Số luồng OCR đồng thời (mặc định: 8)")
    parser.add_argument("--timeout", type=int, default=120, help="Timeout mỗi trang tính bằng giây (mặc định: 120)")
    parser.add_argument("--force", action="store_true", help="Chạy lại tất cả trang kể cả khi đã có output/pageN.md")
    parser.add_argument("--dry-run", action="store_true", help="In thử danh sách trang và prompt mẫu, không gọi agy")
    args = parser.parse_args()

    prompt_path = args.prompt if os.path.isabs(args.prompt) else os.path.join(ROOT_DIR, args.prompt)
    if not os.path.isfile(prompt_path):
        print(f"Error: Prompt template not found: {prompt_path}")
        sys.exit(1)

    with open(prompt_path, "r", encoding="utf-8") as f:
        template = f.read().replace("\r\n", "\n")

    try:
        extra_rules = load_extra_rules(args.rules_file, args.extra_rule)
        pages = parse_page_specs(args.pages) if args.pages else discover_pending_pages(args.force)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

    if not pages:
        print("No pages to OCR.")
        sys.exit(0)

    if args.dry_run:
        sample_p = pages[0]
        print(f"Target pages ({len(pages)}): {pages[:20]}{'...' if len(pages) > 20 else ''}")
        print(f"Model: {args.model or 'agy default'} | Concurrency: {args.concurrency}")
        print("-" * 60)
        print(build_prompt(sample_p, get_image_path(sample_p), template, extra_rules))
        sys.exit(0)

    agy_bin = find_agy_bin()
    if not agy_bin or not os.path.exists(agy_bin):
        print(f"Error: agy binary not found ({agy_bin}).")
        sys.exit(1)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    model_label = args.model or "agy default"
    print(
        f"Starting OCR with Vision Model ({model_label}) for {len(pages)} pages "
        f"with concurrency={args.concurrency}...",
        flush=True,
    )

    failures = 0
    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = {
            executor.submit(ocr_page, p, agy_bin, args.model, args.timeout, template, extra_rules): p
            for p in pages
        }
        completed = 0
        total = len(pages)
        for future in as_completed(futures):
            p = futures[future]
            completed += 1
            try:
                page_num, success, msg = future.result()
                if not success:
                    failures += 1
                status = "OK" if success else f"FAIL ({msg})"
                print(f"[{completed}/{total}] [Page {page_num}] {status}", flush=True)
            except Exception as e:
                failures += 1
                print(f"[{completed}/{total}] [Page {p}] ERROR: {e}", flush=True)

    if failures:
        print(f"Completed with {failures} failed page(s).")
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
