import argparse
import os
import shutil
import subprocess
import sys
import tempfile


def extract_with_pymupdf(
    pdf_path: str,
    output_dir: str,
    dpi: int = 300,
    quality: int = 95,
    start_page: int = 1,
    end_page: int | None = None,
):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz

    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    first = max(1, start_page)
    last = min(total_pages, end_page) if end_page is not None else total_pages
    if first > last:
        doc.close()
        raise ValueError(f"Khoảng trang không hợp lệ: {first}..{last} (PDF có {total_pages} trang)")

    print(f"Bắt đầu trích xuất trang {first}..{last}/{total_pages} từ '{pdf_path}' bằng PyMuPDF (DPI: {dpi})...")

    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)

    for page_num in range(first, last + 1):
        page = doc[page_num - 1]
        out_filename = os.path.join(output_dir, f"page{page_num}.jpg")
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, alpha=False)
        pix.save(out_filename, "jpeg", jpg_quality=quality)
        if (page_num - first + 1) % 10 == 0 or page_num == last:
            print(f"  Đã trích xuất: {page_num}/{last} -> {out_filename}")

    doc.close()
    print(f"Hoàn thành! Đã lưu {last - first + 1} trang vào thư mục: {output_dir}")


def extract_with_pdftoppm(
    pdf_path: str,
    output_dir: str,
    dpi: int = 300,
    quality: int = 95,
    start_page: int = 1,
    end_page: int | None = None,
):
    print(f"Bắt đầu trích xuất từ '{pdf_path}' bằng pdftoppm (DPI: {dpi})...")
    with tempfile.TemporaryDirectory(prefix="pdf_extract_") as tmp_dir:
        temp_prefix = os.path.join(tmp_dir, "temp_page")
        cmd = [
            "pdftoppm",
            "-jpeg",
            "-jpegopt",
            f"quality={quality}",
            "-r",
            str(dpi),
            "-f",
            str(max(1, start_page)),
        ]
        if end_page is not None:
            cmd.extend(["-l", str(end_page)])
        cmd.extend([pdf_path, temp_prefix])
        subprocess.run(cmd, check=True)

        files = sorted(
            [f for f in os.listdir(tmp_dir) if f.startswith("temp_page-") and f.endswith(".jpg")],
            key=lambda x: int(x.split("-")[-1].split(".")[0]),
        )

        for offset, fname in enumerate(files):
            page_num = max(1, start_page) + offset
            old_path = os.path.join(tmp_dir, fname)
            new_path = os.path.join(output_dir, f"page{page_num}.jpg")
            os.replace(old_path, new_path)

    print(f"Hoàn thành! Đã chuyển đổi và chuẩn hoá tên {len(files)} trang vào: {output_dir}")


def main():
    parser = argparse.ArgumentParser(
        description="Trích xuất các trang trong file PDF thành các file ảnh page1.jpg, page2.jpg... lưu vào thư mục input/."
    )
    parser.add_argument("pdf_path", help="Đường dẫn tới file PDF cần trích xuất")
    parser.add_argument(
        "--output", "-o", default="input", help="Thư mục lưu ảnh đầu ra (mặc định: 'input')"
    )
    parser.add_argument(
        "--dpi", type=int, default=300, help="Độ phân giải DPI ảnh trích xuất (mặc định: 300 dpi)"
    )
    parser.add_argument(
        "--quality", type=int, default=95, help="Chất lượng JPEG (1-100, mặc định: 95)"
    )
    parser.add_argument("--start-page", type=int, default=1, help="Trang bắt đầu trích xuất (mặc định: 1)")
    parser.add_argument("--end-page", type=int, default=None, help="Trang kết thúc trích xuất (mặc định: hết sách)")
    parser.add_argument(
        "--clean", action="store_true", help="Xoá sạch các file ảnh cũ trong thư mục output trước khi trích xuất"
    )

    args = parser.parse_args()

    if not os.path.isfile(args.pdf_path):
        print(f"Lỗi: Không tìm thấy file PDF tại '{args.pdf_path}'")
        sys.exit(1)
    if args.dpi <= 0:
        print("Lỗi: --dpi phải lớn hơn 0")
        sys.exit(1)
    if not (1 <= args.quality <= 100):
        print("Lỗi: --quality phải nằm trong khoảng 1-100")
        sys.exit(1)

    os.makedirs(args.output, exist_ok=True)

    if args.clean:
        print(f"Đang dọn dẹp các file cũ trong '{args.output}'...")
        for item in os.listdir(args.output):
            item_path = os.path.join(args.output, item)
            if os.path.isfile(item_path) and item.lower().endswith((".jpg", ".jpeg", ".png")):
                os.remove(item_path)
    else:
        existing_imgs = [
            item for item in os.listdir(args.output) if item.lower().endswith((".jpg", ".jpeg", ".png"))
        ]
        if existing_imgs:
            print(
                f"Cảnh báo: Thư mục '{args.output}' đang có sẵn {len(existing_imgs)} ảnh cũ. "
                "Nếu đổi sang sách khác, hãy chạy kèm --clean để tránh sót trang cũ."
            )

    has_pymupdf = False
    try:
        import pymupdf  # noqa: F401
        has_pymupdf = True
    except ImportError:
        try:
            import fitz  # noqa: F401
            has_pymupdf = True
        except ImportError:
            has_pymupdf = False

    if has_pymupdf:
        try:
            extract_with_pymupdf(
                args.pdf_path,
                args.output,
                dpi=args.dpi,
                quality=args.quality,
                start_page=args.start_page,
                end_page=args.end_page,
            )
            sys.exit(0)
        except Exception as e:
            print(f"Cảnh báo: Trích xuất bằng PyMuPDF gặp lỗi ({e}). Đang thử pdftoppm...")

    if shutil.which("pdftoppm"):
        try:
            extract_with_pdftoppm(
                args.pdf_path,
                args.output,
                dpi=args.dpi,
                quality=args.quality,
                start_page=args.start_page,
                end_page=args.end_page,
            )
            sys.exit(0)
        except Exception as e:
            print(f"Lỗi khi chạy pdftoppm: {e}")
            sys.exit(1)

    print("Lỗi: Không tìm thấy thư viện PyMuPDF hoặc công cụ pdftoppm trong môi trường.")
    print("Vui lòng cài đặt qua: pip install pymupdf hoặc sudo apt-get install poppler-utils")
    sys.exit(1)


if __name__ == "__main__":
    main()
