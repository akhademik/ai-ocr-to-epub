# Hướng dẫn trích xuất PDF thành ảnh JPG vào thư mục `input/`

Tài liệu này hướng dẫn cách sử dụng script [helper/extract_pdf_to_jpg.py](file:///home/hajtran/dev/ai-ocr-to-epub/helper/extract_pdf_to_jpg.py) trong trường hợp người dùng chỉ cung cấp file sách dạng `.pdf` mà chưa có các file ảnh trang riêng lẻ (`page1.jpg`, `page2.jpg`, ...) trong thư mục `input/`.

---

## 1. Mục đích & Chuẩn đầu ra

Quy trình OCR và biên tập sách (xem [instruction.md](file:///home/hajtran/dev/ai-ocr-to-epub/instruction.md)) yêu cầu đầu vào trong thư mục `input/` phải là các file ảnh trang được đánh số thứ tự liên tục:
```text
input/
  ├── page1.jpg
  ├── page2.jpg
  ├── page3.jpg
  └── ...
```

Script `helper/extract_pdf_to_jpg.py` tự động đọc file PDF, trích xuất từng trang với độ phân giải cao (300 DPI tiêu chuẩn cho OCR) và tự động đặt tên đúng chuẩn `page1.jpg`, `page2.jpg`... vào thư mục `input/`.

---

## 2. Cách sử dụng

Chạy lệnh từ thư mục gốc của project:

### 2.1. Lệnh cơ bản (Khuyến nghị)

```bash
python3 helper/extract_pdf_to_jpg.py <duong_dan_file_pdf>
```

**Ví dụ:**
```bash
python3 helper/extract_pdf_to_jpg.py /path/to/cuon_sach.pdf
# hoặc nếu file pdf nằm ngay trong project:
python3 helper/extract_pdf_to_jpg.py book.pdf
```

### 2.2. Dọn dẹp thư mục input trước khi xuất mới (`--clean`)

Nếu trong thư mục `input/` đang có ảnh cũ từ lần chạy trước và bạn muốn xoá sạch trước khi xuất sách mới:

```bash
python3 helper/extract_pdf_to_jpg.py <duong_dan_file_pdf> --clean
```

### 2.3. Tùy chỉnh DPI hoặc chất lượng ảnh (Tùy chọn)

- Mặc định script trích xuất ở **300 DPI** (độ phân giải tối ưu cho việc nhận diện văn bản OCR tiếng Việt rõ nét).
- Bạn có thể chỉnh DPI nếu file PDF quá nặng hoặc muốn tăng/giảm dung lượng:

```bash
# Trích xuất 200 DPI để giảm dung lượng file
python3 helper/extract_pdf_to_jpg.py book.pdf --dpi 200

# Trích xuất với thư mục chỉ định khác
python3 helper/extract_pdf_to_jpg.py book.pdf -o input --dpi 300 --quality 95
```

---

## 3. Cơ chế hoạt động & Dự phòng (Fallback)

Script được tích hợp cơ chế tự động phát hiện engine:
1. **Ưu tiên 1**: Sử dụng thư viện Python `pymupdf` (đã cài đặt sẵn trong môi trường). Tốc độ xử lý cực nhanh, không phụ thuộc công cụ ngoài.
2. **Dự phòng (Fallback)**: Nếu `pymupdf` không khả dụng hoặc lỗi, script sẽ tự động fallback sang `pdftoppm` (công cụ hệ thống Linux/poppler-utils) và tự động chuẩn hoá tên file thành `page1.jpg`, `page2.jpg`...

---

## 4. Các bước tiếp theo sau khi trích xuất

Sau khi các trang ảnh đã được lưu vào thư mục `input/`:
1. Kiểm tra nhanh số lượng file trong `input/`:
   ```bash
   ls input/ | wc -l
   ```
2. Tiến hành thực hiện **Phase 1** theo hướng dẫn trong [instruction.md](file:///home/hajtran/dev/ai-ocr-to-epub/instruction.md) (đọc ảnh từ `input/` và tạo các file `output/page*.md`).
