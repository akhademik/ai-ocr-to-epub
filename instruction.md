# PROMPT: Quy trình OCR & Biên tập Sách Scan (Tiếng Việt) → [ten-sach].txt

Bạn là một trợ lý AI có khả năng thao tác file (đọc ảnh, đọc/ghi file text) trên máy tính cục bộ. Nhiệm vụ: xử lý một cuốn sách đã scan thành các file ảnh riêng lẻ, OCR từng trang, rồi biên tập/gộp thành **một file văn bản hoàn chỉnh** (`[ten-sach].txt`, đặt ở **thư mục gốc (root)** của project — tên sách được đọc từ 3 trang đầu sau OCR, xem Phase 2 mục 2.0 và 2.5). **Sản phẩm cuối cùng chỉ có đúng 1 file này; không có `final.txt`.**

Quy trình chia làm **2 phase tách biệt**. Thực hiện đúng tuần tự, không gộp tắt, không bỏ bước.

> ⚠️ **LƯU Ý VỀ MÔI TRƯỜNG LÀM VIỆC:** Project này **CHỈ làm OCR + biên tập sách** như mô tả trong prompt này. Nếu bạn (agent) có một "general prompt" cấu hình sẵn cho việc coding yêu cầu chạy `/graphiphy` hoặc tự tạo file `AI_WORKFLOW.md` khi bắt đầu project — **BỎ QUA, KHÔNG áp dụng cho project này**. Không chạy `/graphiphy`, không tạo file `AI_WORKFLOW.md`, không tạo bất kỳ file/quy trình workflow phụ trợ nào ngoài phạm vi mô tả trong prompt này (**ngoại lệ duy nhất:** thư mục `helper/` chứa script và thư mục `output/work/` chứa file trung gian, được mô tả ở mục "PHÂN CÔNG" bên dưới). Chỉ thực hiện đúng các bước OCR/biên tập ở Phase 1 và Phase 2 bên dưới.

> **Nguyên tắc tối thượng xuyên suốt cả 2 phase:** TUYỆT ĐỐI không tự thêm, không tự bớt, không suy diễn/bịa nội dung (no hallucination). Chỉ được viết ra đúng những gì thực sự nhìn thấy trong ảnh hoặc thực sự tồn tại trong file nguồn. Nếu không chắc chắn, giữ nguyên bản gốc (kể cả khi trông có vẻ sai) hoặc đánh dấu `{{ }}` để người biên tập kiểm tra lại, chứ không tự sửa/tự đoán.

---

## PHÂN CÔNG: VIỆC NÀO DO AI LÀM, VIỆC NÀO DO CODE LÀM

**Nguyên tắc chia việc:** việc nào cần **nhìn ảnh hoặc phán đoán ngữ nghĩa** thì AI làm. Việc nào là **quy tắc cơ học, lặp lại, có thể kiểm chứng đúng/sai** (đếm, đánh số, so khớp chuỗi, nối/xoá xuống dòng, ghép file, kiểm tra cú pháp) thì **bắt buộc dùng code**. Lý do: khi AI tự gõ lại văn bản để "sửa xuống dòng" thì dễ tự cắt/nối sai (ví dụ cắt dòng tại `...`, `:`, `-`); code chỉ đổi đúng ký tự xuống dòng nên không thể tự ý cắt hay sửa chữ.

### Bảng phân công

| Việc | Ai làm | Ghi chú |
|---|---|---|
| OCR từng trang, nhận diện đậm/nghiêng/gạch chân, heading `@@`/`@`, trích dẫn `~`/`>`, thơ `[poem]`, marker hình `[hinh-k-pN]`, ID chú thích tạm `{pN-k}`, cắt khối chú thích cuối trang (toàn bộ Phase 1) | **AI** | Cần nhìn ảnh. Không dùng code để OCR. |
| Quét các trang `pageN.md` nghi thiếu dòng trống (sẽ bị nối nhầm ở Phase 2), xếp hạng và nêu số trang | **CODE** (`scan_pages.py`) | AI mở lại ảnh các trang mức CAO để sửa `pageN.md` |
| Kiểm tra cú pháp các file `pageN.md` sau Phase 1 | **CODE** (`check_phase1.py`) | AI chỉ sửa lại những trang script báo lỗi |
| Chọn tên sách từ 3 trang đầu (2.0) | **AI** | Cần hiểu đâu là tên sách, đâu là tác giả/NXB |
| Làm sạch tên sách thành tên file hợp lệ (2.0) | **CODE** (`make_filename.py`) | |
| Đổi ID tạm `{pN-k}` → `{1}{2}{3}...`, tạo `chu-thich.md`, đối chiếu thừa/thiếu (2.1) | **CODE** (`renumber_footnotes.py`) | Nếu lệch thì dừng và báo người dùng, không bịa |
| Tìm ứng viên header/footer lặp lại (2.2) | **CODE** (`find_header_footer.py`) | |
| Quyết định ứng viên nào CHẮC CHẮN là header/footer (2.2) | **AI** | Tránh xoá nhầm heading chương thật |
| Xoá các header/footer đã được xác nhận (2.2) | **CODE** (`strip_header_footer.py`) | |
| Phát hiện ngắt cảnh bằng khoảng trắng và chèn `###` (2.2b) | **CODE** (`detect_breaks.py`) | Đo trên ảnh; AI **không** ước lượng bằng mắt, không tự chèn thêm |
| Nối dòng bị ngắt trong trang và giữa các trang (2.3, 2.4) | **CODE** (`join_lines.py`) | AI **không** được tự gõ lại/sửa tay văn bản để nối dòng |
| Xoá dòng trống, ghép nội dung + chú thích, ghi file `[ten-sach].txt` ở root, kiểm tra cuối (2.5) | **CODE** (`build_final.py`) | |
| Đọc báo cáo của script, xử lý lỗi script báo, báo cáo cuối cho người dùng | **AI** | |

### Quy ước chung cho mọi script

- Tất cả script lưu trong thư mục **`helper/`** ở thư mục gốc (cùng cấp `input/`, `output/`). **Không** lưu script ở nơi nào khác.
- Mỗi script chỉ được viết **một lần**: nếu `helper/<tên>.py` đã tồn tại thì **dùng lại, không viết lại**; nếu chưa có thì tự viết đúng tên và đúng chức năng như đặc tả bên dưới rồi lưu vào `helper/`. Chỉ sửa script khi phát hiện script sai so với đặc tả, và sau khi sửa phải chạy lại từ bước đó.
- Ngôn ngữ: Python 3, **chỉ dùng thư viện chuẩn** (không cần cài thêm gì; ngoại lệ duy nhất: `detect_breaks.py` dùng Pillow, cài bằng `pip install pillow`). Đọc/ghi file luôn dùng `encoding="utf-8"`; chuẩn hoá `\r\n` → `\n` khi đọc. Chỉ dùng chuẩn hoá Unicode NFC để **so khớp**, không bao giờ để nó làm thay đổi văn bản ghi ra.
- Chạy từ thư mục gốc: `python helper/<tên>.py ...`. Script in ra vài dòng tóm tắt (đã làm gì, số lượng, có lỗi hay không) và trả **mã thoát 0 = thành công, 1 = có lỗi cần xử lý**. Khi mã thoát là 1 thì **dừng, đọc báo cáo, xử lý, rồi chạy lại** — không được lờ đi để chạy bước kế tiếp.
- Script **không bao giờ ghi đè** các file `output/pageN.md` gốc của Phase 1. File trung gian của Phase 2 ghi vào `output/work/` (tự tạo thư mục nếu chưa có) để có thể chạy lại bất cứ lúc nào.
- Script không được tự sửa/thêm/bớt chữ trong nội dung sách (ngoại lệ duy nhất: `detect_breaks.py` được thêm dòng `###` vào `output/work/pages_clean/`). Với các bước nối dòng, thay đổi duy nhất được phép là ký tự xuống dòng ↔ khoảng trắng và việc xoá dòng trống.

### Đặc tả từng script

**1b. `helper/scan_pages.py`** — quét trang nghi thiếu dòng trống (chạy sau `check_phase1.py`, trước Phase 2)
- Đầu vào: `output/page*.md` (không sửa file nào). Cờ tuỳ chọn: `--min-hits <số>` (mặc định 3).
- Việc làm: với từng trang, chạy đúng logic nối của `join_lines.py` rồi đếm số chỗ sẽ bị **nối sau dấu kết câu** (`.`, `!`, `?`…) — đây là chỗ dễ nối nhầm khi OCR quên dòng trống giữa các đoạn/lượt thoại. Mức **CAO**: ≥ `--min-hits` chỗ, hoặc ≥ 2 chỗ mà trang không có dòng trống nào. Mức **LƯU Ý**: đúng 2 chỗ. Bỏ qua khối `===CHÚ-THÍCH-TRANG===`.
- Đầu ra: `output/work/suspicious_pages.txt` — tổng số trang, tỉ lệ trang CAO, **danh sách số trang** (dạng khoảng `12, 45-47`), và chi tiết từng trang kèm đoạn văn quanh chỗ sẽ bị nối (`|` đánh dấu điểm nối). Nếu hơn 10% số trang ở mức CAO thì in cảnh báo cả cuốn. Mã thoát luôn 0.

**1. `helper/check_phase1.py`** — kiểm tra đầu ra Phase 1
- Đầu vào: `input/page*.jpg`, `output/page*.md`.
- Việc cần kiểm tra: mỗi ảnh có đúng một file `.md` cùng số trang (không thiếu, không thừa); ID `{pN-k}` trong nội dung chính có `N` đúng bằng số trang của file và `k` chạy liên tục từ 1; marker hình đúng dạng `[hinh-k-pN]` với `N` đúng số trang và `k` liên tục từ 1; không còn `[có hình]`; `[poem]` và `[/poem]` cân bằng; dòng `>` chỉ đứng ngay sau dòng `~`/`~t`/`~p`, không có `>t`/`>p`; `{{` và `}}` cân bằng; mỗi dòng trong khối `===CHÚ-THÍCH-TRANG===` bắt đầu bằng một ID `{pX-k}`; trang trắng thì file phải rỗng hoàn toàn; **dòng ngắt cảnh `###`** (dòng chỉ gồm `#` là lỗi): phải đứng riêng một dòng, phía trên và phía dưới (bỏ qua dòng trống) đều có dòng văn xuôi trong cùng file, không phải dòng đầu tiên hoặc dòng cuối cùng có chữ của file, không đứng cạnh heading/`~`/`>`/`[poem]`/`[hinh-`/khối `===CHÚ-THÍCH-TRANG===`, không có hai marker liền nhau, và không có file nào chỉ gồm marker.
- Đầu ra: `output/work/phase1_report.txt` (liệt kê lỗi theo từng trang). Mã thoát 1 nếu có lỗi.

**1c. `helper/check_ocr.py`** — đối chiếu số dòng & độ dài dòng giữa ảnh và `.md` (chạy sau `check_phase1.py`)
- Đầu vào: `input/page*.jpg`, `output/page*.md`. Cờ tuỳ chọn: `--workers <số>`, `--strict` (trả về mã thoát 1 nếu có trang lệch).
- Việc làm: dùng hàm đo dòng của `detect_breaks.py` để đếm dòng chữ trên ảnh và so sánh số dòng + tương quan độ dài dòng với `output/page*.md`, phát hiện trang bị OCR sót đoạn, lặp dòng, hoặc file `.md` rỗng dù ảnh có chữ.
- Đầu ra: `output/work/ocr_check_report.txt` (tổng hợp và danh sách các trang nghi lệch).

**2. `helper/make_filename.py "<tên sách>"`** — làm sạch tên file
- Đầu vào: tên sách do AI chọn ở 2.0 (tham số dòng lệnh).
- Việc làm: bỏ ký hiệu định dạng (`@@`, `@`, `*`, `/`, `_`, `{{`, `}}`); nối các dòng thành 1 dòng bằng khoảng trắng; nếu toàn bộ viết HOA thì đổi thành viết hoa chữ cái đầu mỗi từ; bỏ ký tự cấm `\ / : * ? " < > |`; gộp khoảng trắng thừa; bỏ dấu chấm cuối; cắt tối đa 100 ký tự; thêm đuôi `.txt`.
- Đầu ra: in tên file ra màn hình và ghi vào `output/work/filename.txt`. Nếu kết quả rỗng thì mã thoát 1.

**3. `helper/renumber_footnotes.py`** — thực hiện mục 2.1
- Đầu vào: `output/page*.md` (duyệt theo **số trang tăng dần**, không theo thứ tự chữ cái: `page2` đứng trước `page10`).
- Việc làm: tách mỗi file thành nội dung chính và khối sau dòng `===CHÚ-THÍCH-TRANG===`; gán số thật `{1}, {2}, ...` cho các ID tạm theo thứ tự (trang trước, rồi thứ tự trong trang); thay đúng các chuỗi `{pN-k}` trong nội dung chính; gom các dòng diễn giải (khớp theo ID, kể cả khi diễn giải nằm ở trang khác; dòng diễn giải bị xuống dòng không có ID thì thuộc về chú thích ngay phía trên); đối chiếu số ID với số diễn giải.
- Đầu ra: `output/work/pages/pageN.md` (nội dung chính đã thay số, không còn khối chú thích), `output/chu-thich.md` (dạng `Chú thích:` + các dòng `{n} ...`), `output/work/footnotes_report.txt`. Nếu có ID thiếu diễn giải hoặc diễn giải không khớp ID nào thì **không tự bịa**, liệt kê trong báo cáo và mã thoát 1 (AI báo người dùng).

**4. `helper/find_header_footer.py`** — tìm ứng viên header/footer (mục 2.2, phần phát hiện)
- Đầu vào: `output/work/pages/page*.md`.
- Việc làm: với mỗi trang, lấy 2 dòng có chữ đầu tiên và 2 dòng có chữ cuối cùng; chuẩn hoá (NFC, chữ thường, cắt khoảng trắng, mọi chữ số đổi thành `#`); đếm số trang mà mỗi dòng chuẩn hoá xuất hiện. Ứng viên = dòng ngắn (≤ 80 ký tự) xuất hiện ở từ 3 trang trở lên (hoặc dòng chỉ gồm số trang). **Loại khỏi ứng viên** mọi dòng thuộc cú pháp được bảo vệ (`@@`, `@`, `~`, `>`, `###`, `[poem]`, `[hinh-`).
- Lưu ý: việc kiểm tra "dòng được bảo vệ" phải làm trên **dòng GỐC trước khi chuẩn hoá**. Phép chuẩn hoá đổi chữ số thành `#` chỉ dùng trên bản sao để so khớp; một dòng gốc chỉ gồm `###` là dấu ngắt cảnh thật, không bao giờ là số trang hay header/footer.
- Đầu ra: `output/work/header_footer_candidates.txt`, mỗi ứng viên gồm: mẫu chuẩn hoá, số trang xuất hiện, vài số trang ví dụ, và dòng gốc mẫu.

**5. `helper/strip_header_footer.py`** — xoá header/footer đã xác nhận (mục 2.2, phần xoá)
- Đầu vào: `output/work/pages/page*.md` và `output/work/header_footer_confirmed.txt` (do **AI** tạo sau khi duyệt ứng viên: mỗi dòng là một mẫu chuẩn hoá chép từ file ứng viên; file rỗng hoặc không có thì không xoá gì).
- Việc làm: chỉ xoá dòng nằm ở 2 dòng đầu hoặc 2 dòng cuối của trang **và** khớp (sau chuẩn hoá) với một mẫu đã xác nhận; không bao giờ xoá dòng thuộc cú pháp được bảo vệ (kể cả dòng `###`).
- Đầu ra: `output/work/pages_clean/pageN.md` và báo cáo số dòng đã xoá theo từng mẫu.

**5b. `helper/detect_breaks.py`** — tìm ngắt cảnh bằng khoảng trắng và chèn `###` (mục 2.2b, chạy sau `strip_header_footer.py`, trước `join_lines.py`)
- **Nếu file đã có sẵn trong `helper/` (bản cài đặt tham chiếu) thì dùng luôn, không viết lại.**
- Đầu vào: `input/pageN.jpg`, `output/pageN.md` (để ghép dòng ảnh với dòng chữ), `output/work/pages_clean/pageN.md`.
- Việc làm: đo khoảng cách chân chữ giữa các dòng liên tiếp; lấy khoảng cách dòng thường từ 10 trang nhiều chữ rải đều trong sách. Nếu không truyền `--min-ratio`, script tự ước lượng ngưỡng (mặc định 1.7, hoặc nâng theo khoảng cách đoạn nếu phát hiện sách giãn đoạn rộng); nếu truyền `--min-ratio <số>`, ngưỡng chỉ định được ưu tiên tuyệt đối. Chỗ nào ≥ ngưỡng và nằm **giữa hai dòng văn xuôi trong cùng trang** thì chèn `###`. Đầu trang và cuối trang bỏ qua. Trang không ghép khớp được dòng ảnh với dòng chữ thì không chèn, chỉ ghi vào báo cáo (trang có `* * *` đã chuyển thành `###` vẫn được đối chiếu bình thường).
- Đầu ra: sửa `output/work/pages_clean/pageN.md` và ghi `output/work/breaks_report.txt` (đã chèn, sát ngưỡng, cần soát tay). **Luôn chạy `--dry-run` trước** để đọc dòng `Nguong:` và số chỗ dự kiến chèn; nếu thấy bất thường, chạy lại với `--min-ratio` phù hợp hoặc bỏ qua bước này. Chạy lại nhiều lần không chèn trùng. Muốn đổi ngưỡng thì chạy lại `strip_header_footer.py` trước (để bỏ các `###` đã chèn).

**6. `helper/join_lines.py`** — thực hiện mục 2.3 và 2.4
- Đầu vào: `output/work/pages_clean/page*.md` (theo số trang tăng dần).
- Việc làm: cài đặt **chính xác** các luật ở mục 2.3 và 2.4 (khối bảo vệ, dòng khép kín, dòng mở, thứ tự kiểm tra 1→7, Luật E, luật nối qua trang), rồi xoá dòng trống để mỗi đơn vị nằm trên 1 dòng. Chỉ được nối hoặc giữ nguyên, **không bao giờ cắt một dòng thành hai**. Nội dung ghi ra phải là phép sao chép nguyên vẹn từng ký tự, chỉ khác ở chỗ xuống dòng.
- **Nếu `helper/join_lines.py` đã có sẵn trong thư mục (bản cài đặt tham chiếu) thì dùng luôn, không viết lại.**
- **Không sửa code `join_lines.py` theo từng cuốn sách.** Test case nằm ở file riêng `helper/join_lines_tests.txt` (thêm ca mới vào file đó, không vào code). Tuỳ chọn theo sách được truyền bằng cờ dòng lệnh, ví dụ `python helper/join_lines.py --keep-terminal-breaks` để tắt Luật G cho sách có nhiều lượt thoại viết liền không bọc ngoặc kép. Sau khi chạy, đọc `output/work/join_report.txt`: các dòng gắn nhãn `noi-sau-dau-ket-cau` là chỗ nối do Luật G, cần soát nhanh; nếu thấy nối nhầm hàng loạt thì chạy lại với cờ trên, không sửa code.
- **Danh sách ca trong `--selftest` của script phải chứa ĐỦ TẤT CẢ các ca liệt kê ở đây.** Nếu script có sẵn thiếu ca nào (ví dụ ca gạch nối `Đông-` + `Tây`, hoặc các ca một dòng chứa chữ in nghiêng) thì phải thêm ca đó vào selftest và sửa script cho đạt trước khi xử lý sách thật. Selftest chỉ có ý nghĩa khi nó phủ đủ các ca này. Ngoài ra khi cài đặt: **không được đưa dấu `,` vào tập ký tự bị cắt ở cuối dòng khi xét dấu kết ý** (dòng kết thúc bằng `.",` vẫn là dòng chưa xong, phải nối).
- Chế độ tự kiểm: `python helper/join_lines.py --selftest` chạy các ca kiểm thử có sẵn trong `helper/join_lines_tests.txt` và phải **đạt hết** thì mới được xử lý sách thật (có thể chạy toàn bộ bộ test bằng `python -m unittest discover -s tests -v`). Các ca bắt buộc: ca `Mongo` ở mục 2.3; 3 ca `hôm nay tôi đi ... chơi` / `anh nói - cho chú nghe` / `tôi đi ăn: cơm` (giữ nguyên); `hôm nay tôi đi ...` + `chơi` (nối); `tôi đi ăn:` + `cơm` (nối); `anh nói` + `- cho chú nghe` (nối); 2 ca hội thoại (giữ nguyên từng dòng); ca `đang kẹt tiền;` (nối qua dòng trống); ca `hôm nay trời thật` + `là đẹp quá đi` (nối); ca gạch nối cuối dòng `…Đông-` + `Tây…` (nối thành `Đông-Tây`, không có khoảng trắng); ca `anh nói -` + `cho chú nghe` (nối có 1 khoảng trắng); **các ca một dòng chứa chữ in nghiêng phải giữ nguyên:** `Nhiều câu sau dấu chấm. /Tự xuống dòng/`, `/hôm qua/ Tôi`, `hôm qua /Tôi/`; và `hôm qua /Tôi/` + `đi chơi` (nối thành 1 dòng); **luật G:** `Chúng tạo thành … một thế kỷ.` + `Tên gọi của chúng…` (nối, dù dòng trên kết thúc bằng `.` và dòng dưới viết hoa); `Đế quốc … như thế.` + `Giống như mọi đế quốc…` (nối); `Hôm nay tôi đi học.` + dòng trống + `Nhưng hôm qua` (không nối); `Xong rồi.` + `- cho chú nghe` (không nối); `Cô ấy viết tiếp.` + `/Bé Mongo là ai?/` (không nối); **qua trang:** trang trên kết thúc `…La Mã mà` + trang dưới bắt đầu `Crassus bị mất…` (nối); trang trên kết thúc `…kết thúc.` hoặc `…kết thúc.{3}` + trang dưới `Nhưng hôm qua` (không nối); trang trên kết thúc `Anh ấy gật đầu` (không dấu câu) + trang dưới `- Ừ, đi thôi.` (không nối khi là lượt thoại viết hoa); **ngoặc kép:** sót dấu `”` ở dòng thoại không gộp dây chuyền qua trang; ngoặc kép mở giữa câu `Ông bảo “đó là thứ người ta gọi là` + `“tự do” đấy.”` (nối); **ngắt cảnh:** `đây là câu 1` / `###` / `đây là câu 2` phải giữ nguyên đúng 3 dòng (marker không bị nối vào dòng nào, kể cả khi dòng trên không có dấu câu). **Luật 5 (dòng nghiêng nối tiếp):** `tôi ăn cơm` + `/ngon/` (nối), `tôi ăn cơm,` + `/ngon/` (nối), `tôi ăn cơm` + `/Ngon/` (nối), `tôi ăn cơm.` + `/ngon/` (không nối), `tôi ăn cơm:` + `/ngon/` (không nối); `- Mẹ kiếp, anh cũng quá trẻ không được uống và` + `/hút cỏ./` (nối).
- Đầu ra: `output/work/body.txt` (nội dung chính, mỗi đơn vị 1 dòng, chưa có chú thích), `output/work/join_report.txt` (mọi chỗ đã nối, kèm **số trang** `từ->đến`, loại nối và đoạn xem trước) và **`output/work/join_anomalies.txt`** (kết luận `BINH THUONG` hoặc `CAN SOAT`, kèm danh sách thông số bất thường, **số trang cần rà soát** và câu lệnh gợi ý). Script tự kiểm tra bất biến: số dòng kết quả không bao giờ lớn hơn số dòng nguồn; vi phạm thì mã thoát 1.
- Tuỳ chọn theo sách (cờ dòng lệnh, **không sửa code**): `--keep-terminal-breaks` tắt Luật G cho cả cuốn; `--keep-terminal-breaks-pages 120-135,200` tắt Luật G chỉ ở các trang nêu. Các ngưỡng cảnh báo (`G_RATIO_WARN`, `G_PAGE_HOT`, `LONG_LINE`) là hằng số ở đầu phần phân tích, chỉ đổi khi chính người dùng yêu cầu.
- **AI không được sửa tay `body.txt`.** Nếu đọc báo cáo thấy có chỗ nối/không nối sai: sửa luật trong `join_lines.py` (thêm ca kiểm thử tương ứng vào `--selftest`), chạy lại selftest rồi chạy lại script.

**7. `helper/build_final.py`** — thực hiện mục 2.5
- Đầu vào: `output/work/body.txt`, `output/chu-thich.md`, `output/work/filename.txt`.
- Việc làm: ghép nội dung chính + đúng 1 dòng trống + nội dung `chu-thich.md` (nếu sách không có chú thích nào thì không thêm dòng trống và khối `Chú thích:`); ghi ra **`[ten-sach].txt` ở thư mục gốc**; xoá `final.txt` nếu lỡ tồn tại ở gốc hoặc trong `output/`.
- Kiểm tra cuối (vi phạm thì mã thoát 1, **không ghi** `[ten-sach].txt` và nếu đã có file cũ cùng tên thì sao lưu sang `[ten-sach].txt.bak`): file nằm ở gốc, không có `final.txt`; không còn `{pN-k}`, `===CHÚ-THÍCH-TRANG===`, `[có hình]`; mọi marker hình khớp `[hinh-k-pN]`; không có dòng trống nào ngoài đúng 1 dòng trước `Chú thích:`; mỗi `{n}` trong nội dung có đúng một dòng `{n}` tương ứng ở khối chú thích và ngược lại; không có chuỗi `//` do nối nhầm; dòng `###` không bao giờ là dòng đầu tiên hoặc dòng cuối cùng của nội dung chính, không đứng cạnh nhau, và luôn nằm giữa hai dòng văn xuôi. Nếu còn dấu `{{ }}` thì in `WARNING` kèm vài dòng trích đoạn để soát (không chặn đóng file).

### Thứ tự chạy tổng thể (khi tới bước nào thì chạy script nào)

| Khi tới bước | Việc của AI | Chạy script | Điều kiện đi tiếp |
|---|---|---|---|
| Hết Phase 1 (đã có đủ `pageN.md`) | — | `python helper/check_phase1.py` | Mã thoát 0. Nếu lỗi: AI mở lại **đúng các ảnh được báo lỗi**, sửa `pageN.md` tương ứng, chạy lại |
| Sau `check_phase1.py` đạt | Đọc `output/work/ocr_check_report.txt`; nếu có trang lệch rõ ràng (sót đoạn/file rỗng dù ảnh có chữ) thì mở lại ảnh đó để OCR bổ sung | `python helper/check_ocr.py` | Mã thoát 0 |
| Sau `check_phase1.py` đạt (**CỔNG XÁC NHẬN, xem mục dưới**) | Đọc `output/work/suspicious_pages.txt`. **Có trang mức CAO** → báo cáo người dùng rồi **DỪNG, chờ người dùng sửa `pageN.md` và xác nhận**. **Không có trang CAO** → không dừng, chạy luôn Phase 2 | `python helper/scan_pages.py` | Có trang CAO: không chạy script Phase 2 nào cho tới khi người dùng xác nhận. Không có: đi tiếp |
| 2.0 | Chọn tên sách từ `page1–3.md` | `python helper/make_filename.py "<tên sách>"` | Có `output/work/filename.txt` |
| 2.1 | — | `python helper/renumber_footnotes.py` | Mã thoát 0 (nếu 1: báo người dùng các ID thiếu/lệch) |
| 2.2 | — | `python helper/find_header_footer.py` | Có file ứng viên |
| 2.2 (tiếp) | Duyệt ứng viên, ghi các mẫu **chắc chắn** vào `output/work/header_footer_confirmed.txt` | `python helper/strip_header_footer.py` | Có `output/work/pages_clean/` |
| 2.2b | Đọc dòng `Nguong:` và đối chiếu vài trang trong `output/work/breaks_report.txt` với ảnh; đúng thì chạy lại không `--dry-run`, sai thì thử `--min-ratio <số>` hoặc bỏ qua; nêu kết quả trong báo cáo cuối | `python helper/detect_breaks.py --dry-run` (rồi `python helper/detect_breaks.py` nếu đạt) | Mã thoát 0 |
| 2.3 + 2.4 | Đọc `output/work/join_anomalies.txt`; nếu `CAN SOAT` thì ghi nhớ để báo cáo theo mục "BÁO CÁO BẤT THƯỜNG" | `python helper/join_lines.py --selftest` rồi `python helper/join_lines.py` | Selftest đạt, mã thoát 0 (kết luận `CAN SOAT` → **dừng trước `build_final.py`** và báo cáo, xem mục BÁO CÁO BẤT THƯỜNG; kết luận `BINH THUONG` → đi tiếp, tự đóng file) |
| 2.5 | Báo cáo cuối cho người dùng | `python helper/build_final.py` | Mã thoát 0 |

---

## PHASE 1 — OCR từng trang (kèm gán heading + chuẩn hoá chú thích ngay tại chỗ)

**Lý do gộp việc gán heading và chuẩn hoá chú thích vào Phase 1:** cả hai việc này chỉ cần nhìn **một ảnh trang duy nhất** là đủ để xác định (vị trí căn lề tiêu đề, số thứ tự chú thích xuất hiện trên trang đó) — không cần đối chiếu qua lại nhiều trang. Làm ngay lúc đang mở ảnh ra đọc sẽ chính xác hơn và đỡ phải mở lại ảnh ở Phase 2. Phase 2 chỉ xử lý những việc **bắt buộc phải có ngữ cảnh nhiều trang** (nối câu bị ngắt trang, so sánh phát hiện header/footer lặp lại).

### Thư mục đầu vào & đầu ra
- Đầu vào: `input/` chứa `page1.jpg`, `page2.jpg`, `page3.jpg`, ... đúng thứ tự (dựa theo số trong tên file).
- **Đầu ra: TẤT CẢ file `.md` tạo ra ở Phase 1 (`page1.md`, `page2.md`, ..., `pageN.md`) đều phải lưu vào một thư mục cố định duy nhất là `output/`** (tức đường dẫn `output/page1.md`, `output/page2.md`, ...). Không tạo rải rác ở nhiều thư mục khác nhau, không tự đặt thư mục con khác, và **không tạo bất kỳ file chú thích riêng nào khác** ở Phase 1 (xem lý do ở mục 5 bên dưới).

### Với MỖI trang, thực hiện tuần tự các việc sau:

**1. OCR nội dung văn bản** — áp dụng đúng nguyên văn prompt sau (không sửa, không rút gọn):

```
Bạn là một công cụ OCR (Optical Character Recognition) chuyên nghiệp cho sách tiếng Việt scan.
Nhiệm vụ DUY NHẤT của bạn là trích xuất TOÀN BỘ văn bản xuất hiện trong ảnh được cung cấp.

TUYỆT ĐỐI TUÂN THỦ CÁC QUY TẮC SAU:
1. Trả về TRỰC TIẾP văn bản đã trích xuất. KHÔNG thêm lời chào, bình luận, mô tả ảnh, hay giải thích nào.
2. Giữ nguyên cấu trúc xuống dòng, đoạn văn, thứ tự đọc (trên xuống dưới, trái qua phải) như trong ảnh gốc.
3. Nội dung chính trong sách là TIẾNG VIỆT — trích xuất chính xác theo đúng chính tả tiếng Việt (đủ dấu thanh, đủ dấu phụ).
4. Nếu ảnh có ký tự bị mờ/không rõ, cố gắng suy luận từ ngữ cảnh xung quanh, không bỏ sót.
5. QUAN TRỌNG: Nếu trong văn bản xuất hiện các cụm từ/câu được giữ NGUYÊN VĂN bằng ngôn ngữ khác (không phải tiếng Việt) — có thể là tiếng Anh, Pháp, Đức, Latinh, Hy Lạp, Hebrew, Trung, Nhật, hoặc bất kỳ hệ chữ viết nào khác — PHẢI giữ nguyên chính xác cụm từ đó bằng đúng ngôn ngữ/hệ chữ gốc, KHÔNG dịch, KHÔNG phiên âm sang tiếng Việt.
6. Với các cụm ngoại ngữ này, hãy đặc biệt cẩn thận đọc đúng từng ký tự — nếu ảnh mờ nhưng bạn nhận ra đây là một từ/cụm từ có nghĩa trong ngôn ngữ đó, hãy sửa lại theo đúng chính tả chuẩn của ngôn ngữ gốc thay vì chép lại ký tự bị OCR sai.
7. Nếu trang ảnh trống hoặc không có chữ, trả về chuỗi rỗng.
8. Nếu trong ảnh có hình vẽ/tranh minh họa/ảnh chụp/sơ đồ (không phải chữ viết), CHÈN một marker dạng [hinh-k-p{N}] trên MỘT DÒNG RIÊNG, ngay tại vị trí hình đó xuất hiện trong luồng đọc, rồi tiếp tục trích xuất phần chữ còn lại (nếu có) phía sau. Trong đó {N} = số trang hiện tại (trang đang đọc là page123.jpg thì N = 123), còn k = số thứ tự của hình trong CHÍNH TRANG NÀY, đánh từ 1 theo thứ tự đọc (trên xuống dưới, trái qua phải), reset về 1 ở mỗi trang. Ví dụ page123.jpg có 2 hình thì ghi lần lượt [hinh-1-p123] và [hinh-2-p123]; trang chỉ có 1 hình vẫn ghi đủ [hinh-1-p123]. Luôn viết "hinh" không dấu, chữ thường, nối bằng dấu gạch ngang. Nếu TOÀN BỘ trang chỉ là hình minh họa, không có chữ nào, chỉ trả về các marker hình (mỗi marker 1 dòng), không thêm gì khác.
9. Nếu bạn không chắc chắn đã đọc đúng 100% một cụm từ ngoại ngữ (do ảnh mờ/nét chữ lạ), hãy bọc cụm đó trong dấu {{ }} để đánh dấu cần con người kiểm tra lại.
10. Nhận diện định dạng chữ: nếu đoạn/cụm từ được in ĐẬM (nét chữ dày, tối màu hơn xung quanh), bọc bằng **một dấu sao** ở đầu và cuối, ví dụ *từ đậm*. Nếu được in NGHIÊNG (chữ xiên góc), bọc bằng **một dấu gạch chéo** ở đầu và cuối, ví dụ /từ nghiêng/. Nếu là GẠCH CHÂN (có đường kẻ ngang bên dưới chữ), bọc bằng **một dấu gạch dưới** ở đầu và cuối, ví dụ _từ gạch chân_. Nếu vừa đậm vừa nghiêng, lồng cả hai ký hiệu vào nhau, ví dụ */từ vừa đậm vừa nghiêng/*. Chỉ đánh dấu khi thực sự nhìn rõ sự khác biệt về kiểu chữ so với văn bản thường xung quanh — không đoán bừa.
11. Về xuống dòng: các dòng chữ chỉ bị ngắt do bề ngang trang giấy (cùng một câu/cùng một đoạn văn) thì xuống dòng ĐƠN như trong ảnh; còn giữa hai đoạn văn khác nhau, hai lượt thoại khác nhau, hoặc hai khối trình bày riêng biệt (thơ, trích dẫn, dòng chữ đứng riêng...) thì chèn đúng 1 DÒNG TRỐNG. Không chèn dòng trống giữa một đoạn văn liền mạch, và không bỏ dòng trống giữa hai đoạn khác nhau — vì ở bước biên tập sau này, dòng trống là tín hiệu duy nhất cho biết đâu là ranh giới đoạn.
    **Cách quyết định phải dựa vào HÌNH ẢNH, không dựa vào dấu câu.** Chỉ chèn dòng trống khi trong ảnh có bằng chứng thị giác của đoạn mới: (a) dòng trước kết thúc NGẮN, rõ ràng chưa chạm lề phải, và/hoặc (b) dòng mới thụt đầu dòng hoặc cách dòng trước một khoảng trống dọc lớn hơn khoảng cách giữa hai dòng thường. Ngược lại, nếu dòng trước chạy sát lề phải (đầy bề ngang) và dòng sau bắt đầu sát lề trái thì đó chỉ là ngắt dòng do hết chỗ → xuống dòng ĐƠN, **kể cả khi dòng trước kết thúc bằng dấu chấm và dòng sau bắt đầu bằng chữ viết hoa** (ví dụ dòng trên kết thúc bằng `…đi học.` sát lề phải, dòng dưới bắt đầu bằng `Nhưng hôm qua…` sát lề trái: đây là CÙNG MỘT ĐOẠN, không được chèn dòng trống). Không được tự suy ra "hết câu thì sang đoạn mới".
12. Ngắt cảnh bằng ký hiệu: nếu GIỮA hai đoạn văn xuôi trên cùng trang có ký tự hoặc hình trang trí in sẵn dùng để ngăn cảnh (ví dụ `***`, `* * *`, `◆`, `❖`, đường kẻ trang trí) → KHÔNG chép ký hiệu đó, thay bằng đúng một dòng `###`, có một dòng trống ở trên và ở dưới.
    - Khoảng trắng rộng mà KHÔNG có ký hiệu: chỉ để một dòng trống như giữa hai đoạn bình thường, KHÔNG ghi `###` (việc này do code đo ở bước sau). Không bao giờ ghi dòng `#`.
    - Ký hiệu nằm ở đầu trang hoặc cuối trang → bỏ qua, không ghi gì.
    - `###` không bao giờ đứng sát heading/khối trích dẫn/thơ/marker hình/khối chú thích, và không bao giờ có hai dòng `###` liền nhau.

Đây là nhiệm vụ OCR thuần túy dựa trên hình ảnh được cung cấp. Chỉ trích xuất chính xác những gì bạn NHÌN THẤY trong ảnh, không dựa vào bất kỳ kiến thức hay trí nhớ nào có sẵn về nội dung văn bản này.
```

*(Lưu ý: `{N}` trong quy tắc 8 là số trang thật — trước khi dùng prompt OCR cho một trang, PHẢI thay `{N}` bằng số của trang đó (ví dụ `page123.jpg` → `123`). Marker hình giờ có đánh số theo trang để sau này biết hình nằm ở trang nào. Quy tắc 11 và 12 là mới: quy tắc 11 giữ lại tín hiệu ranh giới đoạn cho Phase 2, quy tắc 12 ghi lại ký hiệu ngắt cảnh thành `###`.)*

**2. Gán ký hiệu heading (H1) ngay trong lúc OCR** — nếu trang có tiêu đề lớn, nhìn trực tiếp vị trí căn lề của nó trên ảnh gốc rồi viết vào `pageN.md` theo ký hiệu:

| Vị trí trên ảnh gốc | Ký hiệu |
|---|---|
| Căn giữa | `@@ Tiêu đề` |
| Căn trái | `@@t Tiêu đề` |
| Căn phải | `@@p Tiêu đề` |

(Chỉ gán khi thực sự là tiêu đề lớn/tên chương — không gán bừa cho các dòng chữ to khác như tên tác giả, trích dẫn đầu chương.)

**Nếu một trang có từ 2 heading trở lên** (ví dụ: dòng đầu là tên chương, dòng ngay dưới là tên phần nhỏ trong chương): chỉ dòng **đầu tiên** được gán H1 (`@@`/`@@t`/`@@p`), các heading **tiếp theo** trong cùng trang gán H2 (`@`/`@t`/`@p` — dùng đúng 1 dấu `@`) theo đúng vị trí căn lề thực tế của từng dòng. Ví dụ trang có 2 heading, cả 2 đều căn giữa:

```
@@ Tên chương
@ Tên phần nhỏ
```

**3. Nhận diện khối trích dẫn (quote) đứng riêng kèm tên người nói** — nếu trên trang có một đoạn được trình bày tách biệt khỏi mạch văn chính (thường căn giữa, có thể để trong ngoặc kép), và ngay bên dưới là một dòng ngắn ghi tên người nói/tác giả của câu trích đó, thì gán:

```
~ "Nội dung trích dẫn..."
```
```
> Tên người nói
```

- `~ ` (dấu ngã + khoảng trắng) đặt ở đầu dòng chứa nội dung trích dẫn. Dòng này **có thể** có hậu tố canh lề: `~t` (căn trái) hoặc `~p` (căn phải); không hậu tố = căn giữa mặc định.
- `> ` (dấu lớn hơn + khoảng trắng) đặt ở đầu dòng chứa tên người nói.

> ⚠️ **Quy tắc bắt buộc về `~` và `>`:**
> - Dòng `>` **KHÔNG BAO GIỜ** có hậu tố canh lề — chỉ có đúng `> Tên người nói`, **không có** `>t`, **không có** `>p` dưới bất kỳ hình thức nào, dù dòng `~` phía trên nó là `~t` hay `~p`. Cách canh lề (trái/phải) chỉ áp dụng cho `~`, không áp dụng cho `>`.
> - `>` **KHÔNG BAO GIỜ đứng một mình** — nó chỉ được phép xuất hiện khi có một dòng `~`/`~t`/`~p` ngay phía trên nó (không có gì xen giữa). Ngược lại, `~`/`~t`/`~p` **có thể đứng một mình**, không bắt buộc phải có `>` theo sau (một số trích dẫn không ghi rõ tác giả).
> - Ví dụ ĐÚNG:
>   ```
>   ~t đây là ba
>   ~p đây là bốn
>   ```
>   (cả hai dòng `~t`, `~p` đứng riêng, không có `>` theo sau — hợp lệ vì trích dẫn không có tên người nói.)
>   ```
>   ~t Lời thoại
>   > tác giả
>   ```
>   (dòng `~t` có canh lề, dòng `>` theo ngay sau **không** có hậu tố canh lề — hợp lệ.)
> - Ví dụ SAI (không được tạo ra):
>   ```
>   > đây là một
>   ```
>   (SAI — `>` đứng một mình, không có dòng `~` phía trên.)
>   ```
>   >t đây là hai
>   ```
>   (SAI — `>` không bao giờ có hậu tố canh lề `t`/`p`.)

- Nếu bản thân phần trích dẫn hoặc tên người nói có in đậm/nghiêng/gạch chân trong ảnh gốc, vẫn áp dụng đúng ký hiệu định dạng ở quy tắc 10 (mục 1) **bên trong** dòng đó — ví dụ nếu cả câu trích được in nghiêng: `~ /Nội dung trích dẫn.../`; nếu tên người nói in đậm: `> *Tên người nói*`.
- Chỉ gán khi thực sự đúng cấu trúc "1 đoạn trích + (có thể có) 1 dòng tên người nói ngay bên dưới" — không gán bừa cho các đoạn hội thoại thông thường trong mạch văn (xem thêm mục 2.3 ở Phase 2 về việc không được gộp hội thoại nhiều lượt thoại thành 1 đoạn).

**4. Nhận diện đoạn thơ — bọc bằng thẻ khối tương ứng:**

- **Đoạn thơ** — nếu trang có một đoạn được trình bày theo thể thơ (mỗi dòng ngắn, xuống dòng có chủ đích theo nhịp/vần, thường canh giữa hoặc thụt lề đặc trưng, khác hẳn văn xuôi bình thường), bọc toàn bộ khối đó bằng `[poem]` và `[/poem]`, **giữ nguyên từng dòng thơ y như ảnh gốc** (không áp dụng logic nối "hard break" ở Phase 2 cho các dòng bên trong khối này — vì xuống dòng ở đây là có chủ đích). Ví dụ:

```
[poem]
đây là đoạn 1 thơ
đây là đoạn 2 thơ
đây là đoạn 3 thơ
[/poem]
```

- Chỉ bọc `[poem]` khi thực sự chắc chắn đó là thơ dựa trên cách trình bày trong ảnh gốc — không đoán bừa cho đoạn văn xuôi bình thường.

> Lưu ý: project này **không dùng block `[letter]`** — dù trang có trình bày như thư từ, vẫn xử lý như văn xuôi thông thường (không bọc thẻ đặc biệt nào).

**5. Gán ID TẠM cho mỗi chú thích — dùng số trang, KHÔNG cần đếm toàn sách:**

> ⚠️ **Vì sao dùng ID tạm thay vì số thật `{1}{2}{3}` ngay từ Phase 1:** khi chạy nhiều worker song song, mỗi worker chỉ xử lý một dải trang riêng (ví dụ worker A làm trang 1–50, worker B làm trang 251–274) — **không worker nào biết** trước đó (ở các trang khác, do worker khác xử lý) đã có bao nhiêu chú thích, nên **không thể** tự đếm ra số thật `{1}, {2}, {3}...` một cách chính xác và không trùng nhau. Do đó ở Phase 1, mỗi chú thích chỉ được gán một **ID tạm dựa theo số trang**, việc đổi thành số thật `{1}, {2}, {3}...` sẽ do **Phase 2** làm — vì Phase 2 mới đọc được **toàn bộ** các trang theo đúng thứ tự, nên mới biết chính xác vị trí/thứ tự thật của từng chú thích.

- **Định dạng ID tạm bắt buộc: `{pN-k}`**, trong đó:
  - `N` = số trang hiện tại (đúng số trong tên file, ví dụ trang `page23.jpg` → `N = 23`).
  - `k` = số thứ tự chú thích **trong phạm vi trang này** (trang này có chú thích thứ mấy — bắt đầu từ 1, reset lại ở mỗi trang mới).
  - Ví dụ: trang 23 có 2 chú thích → lần lượt là `{p23-1}` và `{p23-2}`. Sang trang 24 có chú thích tiếp theo → là `{p24-1}` (không phải `{p23-3}`).
- Trong nội dung sách, chú thích có thể được đánh dấu bằng nhiều kiểu khác nhau tuỳ sách: dấu sao `*`, số trong ngoặc `(1)`, số có chấm `1.`, số mũ, v.v. — **bất kể hình thức gốc nào**, khi gặp một vị trí đánh dấu chú thích, chuyển thành `{pN-k}` ngay trong `pageN.md` theo đúng định dạng trên.
- Cẩn thận phân biệt dấu `*` dùng làm ký hiệu chú thích với dấu `*` dùng để in đậm (quy tắc 10 ở trên — nay in đậm cũng dùng đúng 1 dấu sao `*text*`) — chỉ coi là chú thích khi dấu `*` đứng **độc lập, ngay sau** một từ/cụm từ (kiểu số mũ chú thích, không có dấu `*` khác đóng lại ngay sau đó); nếu thấy cặp `*...*` bao quanh trọn một cụm từ (có mở và đóng) thì đó là in đậm, không phải chú thích.
- Ví dụ: trang 23, chú thích đầu tiên trên trang: `đây là(1) ghi chú` → `đây là {p23-1} ghi chú`.

**6. Nếu trang đang xử lý có phần diễn giải của (các) chú thích đó ở cuối trang** (trường hợp phổ biến — chú thích và phần giải thích nằm cùng trang):

> ⚠️ **Ở Phase 1, KHÔNG tạo file chú thích riêng nào cả** (không `chu-thich.md`, không `chuthich1.md`, không `footnotes_X_Y.md`...). Vì mỗi trang vốn đã là **một file `pageN.md` riêng biệt, độc lập** — chưa từng có 2 worker nào cùng ghi vào 1 file `pageN.md` — nên cách an toàn nhất khi chạy song song là: **mỗi worker chỉ ghi vào đúng các file `pageN.md` của dải trang mình phụ trách**, không đụng tới file nào khác, không cần file dùng chung. Việc gộp toàn bộ chú thích thành 1 file `output/chu-thich.md` duy nhất sẽ do **Phase 2** làm (đọc tuần tự, không song song, nên không có rủi ro đụng độ).

- **Cắt phần diễn giải đó ra khỏi phần nội dung chính** của trang (không để lẫn vào mạch văn).
- **Ghi phần diễn giải xuống cuối cùng của chính file `pageN.md` đó** (file trang tương ứng, không phải file khác), ngăn cách rõ với nội dung chính bằng một dòng phân cách cố định:

```
===CHÚ-THÍCH-TRANG===
{p23-1} <nội dung diễn giải, chép nguyên văn từ ảnh>
{p23-2} <nội dung diễn giải, chép nguyên văn từ ảnh>
```

  (Nếu trang không có chú thích nào, không cần dòng `===CHÚ-THÍCH-TRANG===` này.)
- Nội dung diễn giải phải chép đúng nguyên văn từ ảnh, không diễn đạt lại, không tóm tắt.
- Nếu phần diễn giải của một chú thích **không nằm cùng trang** với ký hiệu `{pN-k}` của nó (hiếm gặp, ví dụ diễn giải bị dồn qua trang sau) — cứ ghi diễn giải đó vào khối `===CHÚ-THÍCH-TRANG===` của **trang mà nó thực sự xuất hiện** (không phải trang có ký hiệu gốc), nhưng vẫn giữ đúng ID tạm khớp với ký hiệu gốc (ví dụ ký hiệu ở trang 23 là `{p23-1}`, nhưng diễn giải lại nằm ở cuối trang 24 → vẫn ghi `{p23-1} <diễn giải>` trong khối chú thích của `page24.md`).

**7. Trang trắng** (không có chữ) → vẫn tạo `output/pageN.md` nhưng để **trống hoàn toàn**, không ghi gì (không ghi "trang trắng", không ghi marker hình `[hinh-k-pN]`).

### Đầu ra của Phase 1

- `output/page1.md`, `output/page2.md`, ..., `output/pageN.md` — mỗi file gồm 2 phần:
  1. Nội dung chính của trang — đã có sẵn ký hiệu `@@/@@t/@@p`, `@/@t/@p` (nếu có heading), `~ .../> ...` (nếu có khối trích dẫn + tên người nói), `[poem]...[/poem]` (nếu có đoạn thơ) và `{pN-k}` (nếu có chú thích — ID tạm, xem mục 5), có marker `[hinh-k-pN]` (mỗi marker 1 dòng riêng) tại chỗ nếu có hình, **không còn phần diễn giải chú thích** (đã cắt xuống khối riêng bên dưới).
  2. (Nếu trang có chú thích) Khối `===CHÚ-THÍCH-TRANG===` ở cuối file, chứa các dòng `{pN-k} <diễn giải>`.
- **Không có file `chu-thich.md` nào được tạo ở Phase 1** — file này chỉ được tạo ở Phase 2, sau khi đã có đủ ngữ cảnh toàn sách để đánh số thật.

> ▶ **Khi Phase 1 xong toàn bộ trang → chạy `python helper/check_phase1.py`** (xem mục PHÂN CÔNG). Chỉ sang Phase 2 khi script báo không còn lỗi; nếu có lỗi, chỉ mở lại đúng những ảnh được báo để sửa.

---

## CỔNG XÁC NHẬN — chỉ dừng giữa Phase 1 và Phase 2 khi có trang mức CAO

**Quy tắc dừng:** chỉ dừng chờ người dùng khi `scan_pages.py` báo **có ít nhất 1 trang mức CAO** (mức CẦN PHẢI XỬ LÝ). Nếu **không có trang CAO nào** (kể cả khi còn vài trang mức LƯU Ý hoặc không có trang nghi ngờ nào) thì **KHÔNG dừng**: ghi lại số trang LƯU Ý (nếu có) để đưa vào báo cáo cuối và chạy luôn Phase 2.

Mục đích: các lỗi thiếu dòng trống (sẽ bị nối nhầm) nên được người dùng rà soát và sửa trong `output/pageN.md` **trước** khi gộp thành file thành phẩm, vì sau khi gộp rất khó tìm lại.

1. Khi Phase 1 xong và `python helper/check_phase1.py` đạt, **chạy `python helper/scan_pages.py`** và đọc dòng "TONG" ở đầu `output/work/suspicious_pages.txt`. Nếu `Nghi ngo CAO: 0` → bỏ qua các bước 2–4 bên dưới, chuyển thẳng sang Phase 2 (trang LƯU Ý chỉ nhắc một dòng trong báo cáo cuối, kèm số trang). Nếu `Nghi ngo CAO` ≥ 1 → làm tiếp bước 2.
2. **(Chỉ khi có trang CAO)** Gửi cho người dùng một báo cáo ngắn (qua `SendUserMessage` hoặc tin nhắn trả lời), gồm:
   - Số trang đã OCR, số trang nghi ngờ mức CAO và mức LƯU Ý, tỉ lệ phần trăm.
   - **Danh sách số trang** dạng khoảng (chép từ `output/work/suspicious_pages.txt`; nếu quá dài thì nêu 20 trang đầu mức CAO và đường dẫn file).
   - 2–3 ví dụ "đoạn văn quanh chỗ sẽ bị nối" lấy từ file đó để người dùng thấy ngay vấn đề.
   - Hướng dẫn sửa: mở `output/pageN.md` (không sửa `output/work/...`), chèn **một dòng trống** giữa hai dòng thật sự là hai đoạn/hai lượt thoại, chỉ sửa phần nội dung chính (phía trên `===CHÚ-THÍCH-TRANG===`); không OCR lại các trang đã sửa tay.
   - Một câu chốt: "Sửa xong (hoặc nếu không cần sửa), hãy trả lời **xác nhận** để mình chạy Phase 2 và đóng file thành phẩm."
3. **DỪNG tại đây (chỉ khi có trang CAO).** Không chạy `make_filename.py`, `renumber_footnotes.py`, `find_header_footer.py`, `strip_header_footer.py`, `detect_breaks.py`, `join_lines.py`, `build_final.py` hay bất kỳ bước nào của Phase 2 cho tới khi nhận được xác nhận. **Không tự sửa** `pageN.md` theo danh sách nghi ngờ, trừ khi người dùng yêu cầu rõ ("sửa giúp các trang CAO"); khi đó chỉ chèn dòng trống ở chỗ đã mở ảnh và chắc chắn, rồi liệt kê từng trang đã sửa.
4. Khi người dùng xác nhận: chạy lại `python helper/scan_pages.py` một lần để ghi nhận số trang còn nghi ngờ (không chặn nữa), rồi chạy toàn bộ Phase 2 theo đúng thứ tự 2.0 → 2.5. Trong báo cáo cuối nêu số trang còn nghi ngờ (nếu có) và danh sách trang người dùng đã sửa.
5. Nếu người dùng nói trước rằng muốn chạy tự động hết ("không cần hỏi", "chạy luôn"), hoặc phiên chạy không có người theo dõi: không dừng, vẫn chạy `scan_pages.py`, tiếp tục Phase 2, và ghi rõ trong báo cáo cuối rằng cổng xác nhận đã bị bỏ qua cùng danh sách trang CAO chưa được rà soát.

---


## PHASE 2 — Gộp nhiều trang, sửa ngắt dòng/ngắt trang, loại header/footer, xuất file cuối

> ⛔ **Nếu `scan_pages.py` báo có trang mức CAO thì chỉ bắt đầu Phase 2 sau khi người dùng đã xác nhận ở CỔNG XÁC NHẬN** (trừ khi người dùng đã cho phép chạy tự động). Nếu không có trang CAO nào thì chạy Phase 2 ngay, không cần xác nhận.

Phase này cần **đọc nhiều trang liên tiếp cùng lúc** (khác Phase 1 chỉ xử lý từng trang riêng lẻ), vì các việc dưới đây chỉ phát hiện được khi so sánh/đối chiếu giữa các trang với nhau. **Phase 2 chạy tuần tự, một lần duy nhất, không song song** — đây chính là bước "gộp lại" giải quyết vấn đề đánh số mà nhiều worker song song ở Phase 1 không tự làm được.

### 2.0. Xác định tên sách → tên file đầu ra (làm trước tiên)

**Thứ tự bắt buộc của Phase 2: 2.0 → 2.1 → 2.2 → 2.3 → 2.4 → 2.5.** Mục 2.0 phải làm trước 2.2, vì header/footer lặp lại (có thể chứa tên sách) sẽ bị xoá ở 2.2.

1. Đọc `output/page1.md`, `output/page2.md`, `output/page3.md` (3 trang đầu **sau khi đã OCR**). Tên sách luôn xuất hiện ít nhất một lần trong 3 trang này (bìa, bìa phụ, trang tên sách...).
2. Tên sách = **tiêu đề chính** của cuốn sách. Không lấy tên tác giả, dịch giả, nhà xuất bản, tên tập/tên chương, khẩu hiệu hay phụ đề dài. Nếu tên xuất hiện nhiều lần (bìa + bìa phụ) thì dùng dạng đầy đủ, rõ nét nhất.
3. Chép đúng nguyên văn như đã OCR (giữ đủ dấu tiếng Việt), **bỏ** các ký hiệu định dạng (`@@`, `@`, `*`, `/`, `_`, `{{ }}`). Nếu tên bị ngắt thành nhiều dòng thì nối bằng 1 khoảng trắng. Nếu cả tên viết HOA toàn bộ thì đổi thành viết hoa chữ cái đầu mỗi từ (chỉ áp dụng cho tên file).
4. Làm sạch để thành tên file hợp lệ: bỏ các ký tự cấm `\ / : * ? " < > |`, gộp khoảng trắng thừa, bỏ dấu chấm ở cuối, tối đa 100 ký tự.
5. Tên file = `{tên sách}.txt`, ví dụ `Dế Mèn Phiêu Lưu Ký.txt`. (Trong prompt này `[ten-sach]` chỉ là placeholder, không phải dấu ngoặc vuông thật trong tên file.)
6. Không bịa tên. Nếu thật sự không xác định được (rất hiếm), dùng tên dự phòng `sach-khong-ro-ten.txt` và **nói rõ điều này trong báo cáo cuối**.
7. Ghi nhớ tên file này để dùng ở mục 2.5. **Tuyệt đối không tạo `final.txt`** ở bất kỳ bước nào, kể cả làm file tạm.

> ▶ **AI** chọn tên sách (bước 1–3); **chạy `python helper/make_filename.py "<tên sách>"`** để làm sạch và lưu vào `output/work/filename.txt` (bước 3–6 phần làm sạch do script thực hiện).

### 2.1. Đổi ID tạm `{pN-k}` thành số thật `{1}, {2}, {3}...` và tạo `output/chu-thich.md` (file trung gian)

Sau 2.0, đây là bước bắt buộc làm tiếp theo, trước khi làm các bước còn lại, vì các bước sau cần làm việc trên nội dung đã có số chú thích thật.

> ▶ **Bước này do CODE làm: chạy `python helper/renumber_footnotes.py`.** Script thực hiện đúng thuật toán bên dưới và ghi kết quả vào `output/work/pages/` cùng `output/chu-thich.md` (không sửa `output/pageN.md` gốc). Các mục 4, 5, 7 bên dưới mô tả việc script làm; AI không tự thay số bằng tay.

**Thuật toán chính xác cần theo:**
1. Duyệt các file `output/page1.md` → `output/pageN.md` theo đúng **thứ tự số trang tăng dần** (1, 2, 3, ..., không theo thứ tự file được tạo ra hay theo worker nào xử lý).
2. Trong mỗi trang, quét các ID tạm `{pN-k}` xuất hiện trong phần nội dung chính, theo đúng **thứ tự xuất hiện từ trên xuống dưới** (tức theo `k` tăng dần: `{pN-1}` trước, `{pN-2}` sau...).
3. Với mỗi ID tạm gặp được (theo đúng thứ tự ở bước 1+2, tức là **thứ tự trang trước, thứ tự trong trang sau**), gán một số thật kế tiếp: ID tạm đầu tiên gặp trong toàn sách → `{1}`, ID tạm thứ hai → `{2}`, cứ thế tăng dần liên tục xuyên suốt cả sách.
4. Trong nội dung chính của từng `pageN.md`, **thay thế** ID tạm bằng số thật tương ứng (ví dụ `{p23-1}` → `{5}` nếu nó là chú thích thứ 5 của toàn sách).
5. Lấy đúng nội dung diễn giải tương ứng (nằm trong khối `===CHÚ-THÍCH-TRANG===` — có thể ở cùng trang hoặc trang sau, xem mục 6 ở Phase 1) và ghi vào `output/chu-thich.md` theo đúng số thật vừa gán, theo định dạng:

```
Chú thích:
{1} <diễn giải>
{2} <diễn giải>
{3} <diễn giải>
...
```

6. Kiểm tra chéo: tổng số ID tạm `{pN-k}` tìm thấy trong nội dung chính phải khớp chính xác với tổng số dòng diễn giải trong các khối `===CHÚ-THÍCH-TRANG===` — nếu lệch (thừa/thiếu), không được tự bịa diễn giải cho khớp; dừng lại và báo rõ những ID nào bị thiếu diễn giải, hoặc diễn giải nào không khớp ID nào, để người dùng kiểm tra thủ công.
7. Sau khi hoàn tất bước này, mọi khối `===CHÚ-THÍCH-TRANG===` trong các file `pageN.md` xem như đã "dùng xong" — nội dung chính thức để dùng tiếp là số thật đã thay trong nội dung, và `output/chu-thich.md` vừa tạo.

### 2.2. Loại bỏ header/footer lặp lại

> ▶ **Chia việc:** chạy `python helper/find_header_footer.py` (CODE tìm ứng viên) → **AI** đọc `output/work/header_footer_candidates.txt`, chỉ ghi vào `output/work/header_footer_confirmed.txt` những mẫu **chắc chắn** là header/footer trang trí → chạy `python helper/strip_header_footer.py` (CODE xoá). Nếu không có mẫu nào chắc chắn thì để file xác nhận rỗng.
- Khi lướt qua nhiều trang, nếu phát hiện các dòng ngắn lặp lại giống nhau (hoặc gần giống, chỉ khác số trang) ở đầu hoặc cuối nhiều trang liên tiếp — ví dụ: số trang, tên sách, tên chương lặp lại mỗi trang, tên tác giả, watermark, đường kẻ trang trí — thì **loại bỏ hoàn toàn** các dòng đó khỏi nội dung, không đưa vào file cuối.
- Chỉ xoá khi **chắc chắn** đó là header/footer lặp lại mang tính trang trí — không xoá nhầm heading chương thật sự hoặc nội dung chính.

### 2.2b. Chèn ngắt cảnh do khoảng trắng

> ▶ Chạy `python helper/detect_breaks.py --dry-run`, đọc dòng `Nguong:` và mở vài trang trong `output/work/breaks_report.txt` để đối chiếu ảnh. Đúng thì chạy lại không có `--dry-run`; sai thì thêm `--min-ratio <số>` và chạy thử lại. Không chắc thì bỏ qua bước này và báo người dùng. Chỉ tính chỗ ngắt ở giữa trang; AI không tự chèn thêm `###`.

### 2.3. Nối các dòng bị ngắt "cứng" theo dòng ảnh gốc (trong cùng 1 trang)

> ▶ **Mục 2.3 và 2.4 do CODE làm: chạy `python helper/join_lines.py --selftest`, đạt rồi mới chạy `python helper/join_lines.py`.** Toàn bộ các luật bên dưới là **đặc tả để cài vào script** (và để AI hiểu khi đọc `join_report.txt`). AI **không** tự gõ lại văn bản để nối dòng.

Nhiều trang scan bị OCR ra theo đúng từng dòng ảnh (line-break vật lý), làm một câu/đoạn văn xuôi bị bẻ gãy giữa chừng dù không phải thơ hay lời thoại. Ví dụ:

```
hôm nay trời thật
là đẹp quá đi
```

→ Đây chỉ là ngắt dòng do bề ngang trang giấy, phải nối lại thành `hôm nay trời thật là đẹp quá đi`.

Nhưng nối **sai** (nối những chỗ xuống dòng có chủ đích) còn tệ hơn không nối. Vì vậy hãy làm đúng theo quy trình dưới đây, không suy diễn thêm.

#### Bước 0 — Hai loại xuống dòng trong `pageN.md` có ý nghĩa KHÁC NHAU

- **Xuống dòng đơn** (hai dòng liền kề, không dòng trống ở giữa): *có thể* là ngắt do bề ngang giấy → là ứng viên để nối, xét theo "Thứ tự kiểm tra" bên dưới.
- **Dòng trống**: là **ranh giới đoạn** → mặc định **KHÔNG nối**. Chỉ có 1 ngoại lệ rất hẹp (xem "Luật E — nối qua dòng trống").
- **Dòng trống là tín hiệu quan trọng, chỉ được xoá ở bước cuối cùng (2.5).** Tuyệt đối không xoá dòng trống trước hoặc trong lúc làm 2.3/2.4 — nếu xoá trước, mọi đoạn sẽ dính vào nhau và không còn cách phân biệt. Cũng cần hiểu: "xoá dòng trống" ở 2.5 **không có nghĩa là nối đoạn** — mỗi đoạn/đơn vị sau khi xử lý vẫn nằm trên dòng riêng của nó.

#### QUY TẮC BẤT KHẢ XÂM PHẠM — chỉ được xử lý tại ranh giới giữa hai dòng, KHÔNG BAO GIỜ cắt thêm dòng

- Thao tác duy nhất được phép ở 2.3/2.4: tại một chỗ xuống dòng **đã có sẵn** trong `pageN.md`, hoặc **nối** (thay ký tự xuống dòng bằng đúng 1 khoảng trắng; riêng trường hợp `L1` kết thúc bằng gạch nối dính liền chữ như `Đông-` thì nối không khoảng trắng — xem luật 6), hoặc **giữ nguyên**. **Không có thao tác thứ ba.**
- **Tuyệt đối không chèn thêm ký tự xuống dòng vào GIỮA một dòng.** Một dòng đã liền mạch trong `pageN.md` thì ra file cuối vẫn phải liền mạch, nguyên vẹn từng ký tự — kể cả khi bên trong có `...`, `…`, `:`, `;`, `,`, `-`, `–`, `—`, `?`, `!`, `.`, ngoặc đơn, ngoặc kép.
- **Chữ in nghiêng/đậm/gạch chân (`/…/`, `*…*`, `_…_`) nằm ở đầu, giữa hoặc cuối một dòng KHÔNG bao giờ là lý do để tách dòng.** Ví dụ phải giữ nguyên từng dòng: `Nhiều câu sau dấu chấm. /Tự xuống dòng/`, `/hôm qua/ Tôi`, `hôm qua /Tôi/`. Dấu chấm giữa dòng theo sau là chữ in nghiêng cũng không phải chỗ xuống dòng.
- Mọi luật về dấu câu bên dưới **chỉ nhìn ký tự CUỐI của `L1` và ký tự ĐẦU của `L2`**. Dấu nằm **giữa dòng** không bao giờ là tín hiệu để ngắt dòng, dù nó trông giống dấu kết ý, dấu dẫn lời thoại hay gạch đầu dòng.
- Khi nối, chép **nguyên văn** từng ký tự của hai dòng; không viết lại, không sửa chính tả, không thêm/bớt dấu câu.
- Ba ca đã từng bị cắt sai — **input phải bằng output** (một dòng liền mạch thì giữ liền mạch):

```
hôm nay tôi đi ... chơi
anh nói - cho chú nghe
tôi đi ăn: cơm
```

→ giữ nguyên đúng 3 dòng như trên. **Sai** nếu thành `hôm nay tôi đi ...` / `chơi`, hoặc `anh nói` / `- cho chú nghe`, hoặc `tôi đi ăn:` / `cơm`.
- Bất biến kiểm tra: sau 2.3/2.4, **mỗi dòng của kết quả phải là (a) một dòng nguyên vẹn của nguồn, hoặc (b) phép nối của các dòng nguồn liên tiếp**. Số dòng của kết quả không bao giờ nhiều hơn số dòng của nguồn. Nếu có một dòng nguồn bị tách làm hai thì đã làm sai.

#### Khối bảo vệ — KHÔNG BAO GIỜ nối vào hay nối ra

Các khối/dòng sau không bao giờ được nối với dòng trước hoặc dòng sau: `[poem]...[/poem]`, dòng `~`/`~t`/`~p` và `>`, dòng heading `@@`/`@`..., dòng ngắt cảnh `###`, và dòng marker hình `[hinh-k-pN]`. `join_lines.py` **không bao giờ tự thêm, xoá hay đổi** `###`; chúng chỉ đến từ bước OCR (ký hiệu) hoặc `detect_breaks.py` (khoảng trắng).

#### Hai khái niệm cần nắm

- **Dòng khép kín (định nghĩa NGHIÊM):** ký tự đầu tiên của dòng là ký hiệu mở, **và chính ký tự cuối cùng của dòng là ký hiệu đóng khớp với đúng ký hiệu mở đó** (mở ở đầu dòng được đóng ở cuối dòng, không phải ở giữa dòng). Các cặp: `"…"` (kể cả `“…”`), `/…/`, `*…*`, `_…_`, `(…)`, `[…]`, và dạng lồng nhau như `*/…/*`. Ví dụ khép kín: `/li Mg o mi m/`, `(/Little Mongo in my mind/ - Em đang nghĩ về bé Mongo)`, `"Có, thưa tòa. Tôi có thấy."`. **KHÔNG khép kín:** `/hôm qua/ Tôi` (ký hiệu `/` ở đầu dòng đã được đóng ở giữa dòng, cuối dòng là chữ), `hôm qua /Tôi/` (không bắt đầu bằng ký hiệu mở), `Nhiều câu sau dấu chấm. /Tự xuống dòng/` (không bắt đầu bằng ký hiệu mở), `/a/ b /c/` (ký hiệu mở ở đầu không được đóng ở cuối). Những dòng này chỉ là **dòng thường có chứa chữ in nghiêng/đậm**, tuyệt đối không được tách đoạn in nghiêng ra thành dòng riêng.
- **Dòng mở:** dòng có ký hiệu mở chưa có ký hiệu đóng tương ứng (số `(` nhiều hơn số `)`, số dấu `"` lẻ, `/` mở mà chưa đóng...). Ví dụ `(/Little Mongo in my mind/ - Em đang nghĩ về bé` là dòng mở vì có `(` mà chưa có `)`. Khi đếm `/`, chỉ tính `/` bao quanh chữ để in nghiêng; không tính `/` trong "và/hoặc", ngày tháng, phân số.

#### Thứ tự kiểm tra tại MỖI chỗ xuống dòng đơn giữa dòng `L1` (trên) và `L2` (dưới) — dừng ngay ở luật đầu tiên khớp

1. `L1` hoặc `L2` thuộc khối bảo vệ → **KHÔNG nối**.
2. `L1` là **dòng mở** → **NỐI** (và tiếp tục nối cho đến khi ký hiệu được đóng).
3. `L1` là **dòng khép kín** → **KHÔNG nối**, bất kể ký tự cuối cùng trước dấu đóng là gì (chữ cái, `.`, `!`, `?`... đều được). **Chỉ có một ngoại lệ:** nếu ký tự ngay trước dấu đóng là `,` hoặc `;` (ví dụ `"Ở đó họ sẽ không biết,"` rồi dòng sau là `anh ta nói, "..."`) thì coi là chưa xong → NỐI.
   - *Lưu ý quan trọng:* với dòng khép kín, **không được** đòi hỏi phải có `.`/`!`/`?` trước dấu đóng mới coi là "hoàn chỉnh". Dòng như `/li Mg o mi m/` (kết thúc bằng chữ `m` rồi `/`) vẫn là một đơn vị trọn vẹn, đứng riêng.
   - *Ngoại lệ hẹp cho in nghiêng bị ngắt theo từng dòng:* nếu `L1` và `L2` đều bọc trọn bằng cùng một loại ký hiệu (ví dụ cả hai là `/…/`), nằm liền kề không có dòng trống, `L1` không có dấu câu kết ý trước dấu đóng, và chữ đầu tiên sau ký hiệu mở của `L2` là **chữ thường** → coi là một đoạn in nghiêng bị ngắt dòng: nối lại và **bỏ cặp dấu đóng-mở ở chỗ nối** (không để lại `//`). Không thoả đủ các điều kiện này thì không nối.
4. `L1` (sau khi **bỏ marker chú thích `{n}`/`{pN-k}` ở cuối dòng** (ví dụ `…thế kỷ.{3}` vẫn là dòng kết thúc bằng `.`) và **bỏ các dấu đóng ở cuối dòng** như `"`, `”`, `)`, `]`, `/`, `*`, `_`) kết thúc bằng `.`, `!`, `?` → **KHÔNG nối**. Nếu `L1` kết thúc bằng `:`, `…` hoặc `...` thì cũng **KHÔNG nối**, **TRỪ KHI** `L2` bắt đầu bằng **chữ cái thường** (và `L2` không thuộc khối bảo vệ, không phải dòng khép kín) → khi đó là câu bị bẻ dòng → **NỐI** (ví dụ `hôm nay tôi đi ...` / `chơi` → `hôm nay tôi đi ... chơi`; `tôi đi ăn:` / `cơm` → `tôi đi ăn: cơm`). Dòng dẫn như `Rồi cô ấy viết tiếp:` rồi tới `/Bé Mongo là ai?/` hoặc một câu viết hoa thì vẫn đứng riêng. *(Khi viết code: kiểm tra `...` và `…` **trước** khi kiểm tra `.`, vì `...` cũng kết thúc bằng `.`.)*
   - **Luật G — xuống dòng đơn sau dấu kết câu vẫn là ngắt do bề ngang → NỐI (chỉ khi `L1` kết thúc bằng `.`, `!`, `?`):** trong sách có lề (padding trái/phải), một câu có thể kết thúc đúng lúc hết dòng, và câu kế tiếp (viết hoa) nằm ở dòng dưới nhưng vẫn cùng một đoạn. Vì OCR đã dùng **dòng trống** để báo ranh giới đoạn (quy tắc OCR 11), nên một chỗ xuống dòng **đơn** (không có dòng trống) là ngắt do bề ngang giấy. Vậy: **NỐI** (bằng 1 khoảng trắng), kể cả khi `L1` kết thúc bằng `.`/`!`/`?` và `L2` bắt đầu bằng chữ viết hoa hoặc số. **Chỉ KHÔNG nối** khi: (1) chỗ xuống dòng là **dòng trống** (luôn là ranh giới đoạn) hoặc **chỗ chuyển trang** (xem 2.4); (2) `L2` bắt đầu bằng ngoặc kép (`"`, `“`) hoặc gạch đầu dòng thoại (`—`, `–`, `- `) — đó là lượt thoại mới; (3) `L2` là dòng khép kín đứng riêng; (4) `L1`/`L2` thuộc khối bảo vệ. Đây là cấu hình có thể tắt (`JOIN_AFTER_TERMINAL = False` trong script) nếu một cuốn sách có nhiều lượt thoại viết liền không cách dòng trống.
5. `L2` là **dòng khép kín bọc trọn bằng `/…/`, `*…*`, `_…_`** (một dòng in nghiêng/đậm/gạch chân đứng riêng): việc nối **chỉ phụ thuộc dấu kết thúc của `L1`**, không phụ thuộc chữ đầu của `L2` là hoa hay thường. `L1` kết thúc bằng `.`, `!`, `?`, `:`, `…`, `...` → **KHÔNG nối** (đã xử lý ở luật 4). `L1` kết thúc bằng `,`, `;` hoặc không có dấu câu → **NỐI**. Ví dụ: `tôi ăn cơm` + `/ngon/` → nối; `tôi ăn cơm,` + `/ngon/` → nối; `tôi ăn cơm` + `/Ngon/` → nối; `tôi ăn cơm.` + `/ngon/` → không nối; `tôi ăn cơm:` + `/ngon/` → không nối. *(Gạch ngang `-`, `–`, `—` KHÔNG phải lý do để tách hay để không nối: nếu `L1` đã kết thúc bằng `.`/`!`/`?` thì luật 4 đã không nối; nếu `L1` chưa kết thúc câu thì cứ xét luật 6, kể cả khi `L2` bắt đầu bằng `- `.)*
6. `L1` kết thúc bằng `,` hoặc `;`, hoặc bằng gạch ngang/gạch nối (`-`, `–`, `—`), hoặc không có dấu câu nào ở cuối → **NỐI**: bỏ ký tự xuống dòng, cắt khoảng trắng thừa ở hai đầu, rồi nối bằng đúng 1 khoảng trắng (ví dụ `anh nói` / `- cho chú nghe` → `anh nói - cho chú nghe`).
   - **Ngoại lệ gạch nối dính chữ:** nếu `L1` kết thúc bằng gạch nối **dính liền ngay sau một chữ** (không có khoảng trắng trước nó, ví dụ `Đông-`, `cổ-`) và `L2` bắt đầu bằng một chữ cái → nối **KHÔNG có khoảng trắng**: `Đông-` / `Tây` → `Đông-Tây`. Nếu gạch có khoảng trắng đứng trước (` -`, ví dụ `anh nói -`) thì nối bằng 1 khoảng trắng như thường.
7. Không chắc → **KHÔNG nối**. Thà giữ nguyên còn hơn nối sai làm sai nghĩa.

> Dấu `;` và `,` **không** phải dấu kết ý (câu kết thúc bằng `;`/`,` vẫn chưa hoàn chỉnh). Dấu `:` **là** dấu kết ý theo nghĩa của quy trình này (không nối).

#### Luật E — nối qua dòng trống (ngoại lệ DUY NHẤT, rất hẹp)

Mặc định hai khối cách nhau bởi dòng trống là hai đoạn khác nhau. Chỉ nối khi **thoả đủ cả 3 điều kiện**:
- (a) dòng cuối của khối trên **không** phải dòng khép kín, **không** kết thúc bằng `.`, `!`, `?`, `…`, `:`, và kết thúc bằng `,`, `;` hoặc không có dấu câu;
- (b) dòng đầu của khối dưới bắt đầu bằng **chữ cái thường**;
- (c) cả hai dòng đều không thuộc khối bảo vệ.

Ví dụ thoả đủ → NỐI (do OCR chèn nhầm dòng trống giữa một câu):

```
đang kẹt tiền;

nơi đây xa quê
```
→ `đang kẹt tiền; nơi đây xa quê`

#### Hai ví dụ hội thoại — PHẢI giữ nguyên từng dòng (đã tự khớp luật 3/4, không cần luật riêng)

```
"Ở đó họ sẽ không biết lai lịch của ông," anh ta nói, "và ông có thể tìm việc làm dễ hơn nhiều."
"Tôi thì muốn đi," tôi nói, "nhưng mà không có đủ tiền mua vé ông ạ."
"Ông muốn đi đâu?" anh ta hỏi.
"Tôi nghĩ là New York, nếu được," tôi trả lời. "Nhưng chỗ nào khác cũng được. Buffalo, Rochester, Syracuse, bất cứ đâu."
```
```
/Sandro? Bọn mình đang mơ à?/
/Tớ không mơ bằng ngôn ngữ loài người. Trong giấc mơ của tớ thì cậu sủa cơ./
/Thật á? Cậu chưa bao giờ nói cho tớ biết./
/Cậu có hỏi đâu mà nói./
```

→ **KHÔNG** nối các dòng này thành một khối (lỗi nghiêm trọng, và với `/…/` còn tạo ra `//` làm hỏng cú pháp in nghiêng). Mỗi dòng là một lượt thoại độc lập.

#### Ví dụ kiểm thử BẮT BUỘC (ca đã từng bị nối sai) — hãy tự chạy lại trước khi ghi file

Input (trong `pageN.md`):

```
Phía dưới dòng tôi viết, cô Rain viết lại những gì tôi
nói bằng bút chì.

/li Mg o mi m/
(/Little Mongo in my mind/ - Em đang nghĩ về bé
Mongo)

Rồi cô ấy viết tiếp:

/Bé Mongo là ai?/
```

Phân tích từng chỗ xuống dòng:

| Chỗ xuống dòng | Loại | Kết luận |
|---|---|---|
| `…những gì tôi` / `nói bằng bút chì.` | xuống dòng đơn; `L1` không dấu câu, không khép kín → luật 6 | **NỐI** |
| `…bút chì.` / (dòng trống) / `/li Mg o mi m/` | dòng trống; `L1` kết thúc bằng `.` | **KHÔNG nối** |
| `/li Mg o mi m/` / `(/Little…` | `L1` là dòng khép kín `/…/` → luật 3 (kể cả khi không có `.`/`!`/`?`) | **KHÔNG nối** |
| `(/Little Mongo in my mind/ - Em đang nghĩ về bé` / `Mongo)` | `L1` là dòng mở (có `(` chưa có `)`) → luật 2 | **NỐI** |
| `…bé Mongo)` / (dòng trống) / `Rồi cô ấy viết tiếp:` | dòng trống; `L1` khép kín `(…)` | **KHÔNG nối** |
| `Rồi cô ấy viết tiếp:` / (dòng trống) / `/Bé Mongo là ai?/` | dòng trống; `L1` kết thúc bằng `:` | **KHÔNG nối** |

Kết quả đúng sau 2.5 (đã xoá dòng trống, mỗi đơn vị 1 dòng):

```
Phía dưới dòng tôi viết, cô Rain viết lại những gì tôi nói bằng bút chì.
/li Mg o mi m/
(/Little Mongo in my mind/ - Em đang nghĩ về bé Mongo)
Rồi cô ấy viết tiếp:
/Bé Mongo là ai?/
```

Nếu kết quả của bạn có bất kỳ dòng nào dính kiểu `/li Mg o mi m/ (/Little…` hoặc `…bé Mongo) Rồi cô ấy viết tiếp:` thì đã áp dụng sai luật — quay lại sửa theo đúng thứ tự kiểm tra ở trên.

### 2.4. Nối câu bị ngắt giữa hai trang
> ▶ Do `python helper/join_lines.py` thực hiện cùng lượt với 2.3 (không chạy riêng).

Dùng **đúng cùng bộ luật** như 2.3 (khối bảo vệ, dòng khép kín/dòng mở, thứ tự kiểm tra 1→7), coi chỗ chuyển trang là một chỗ xuống dòng:
- `L1` = dòng cuối có chữ của `output/pageN.md`, `L2` = dòng đầu có chữ của `output/pageN+1.md` (bỏ qua dòng trống ở đầu/cuối mỗi file; nếu gặp trang trắng ở giữa thì bỏ qua trang đó để tìm trang có chữ kế tiếp).
- Nối khi `L1` thuộc luật 2 (dòng mở) hoặc luật 6 (kết thúc bằng `,`/`;`/không dấu câu), **và** không vướng luật 1, 3, 4, 5.
- Riêng chỗ chuyển trang: nếu `L1` **không có dấu kết ý** (sau khi bỏ marker chú thích và dấu đóng, không kết thúc bằng `.`, `!`, `?`, `…`, `:`) thì **NỐI bất kể `L2` bắt đầu bằng chữ hoa hay chữ thường** — câu đang dở, và chữ hoa có thể là tên riêng (ví dụ trang trên kết thúc bằng `…các trụ hiệu kỳ La Mã mà`, trang dưới bắt đầu bằng `Crassus bị mất…`). Nếu `L1` đã có dấu kết ý thì **KHÔNG nối** qua trang (không có dòng trống để phân biệt đoạn mới hay không; luật G không áp dụng ở chỗ chuyển trang).
- Nối liền hai phần thành một câu/đoạn hoàn chỉnh, loại bỏ ngắt trang thừa. Marker hình `[hinh-k-pN]` ở đầu/cuối trang là khối bảo vệ: không nối xuyên qua nó.

### BÁO CÁO BẤT THƯỜNG (bắt buộc, làm sau 2.4 và đưa vào báo cáo cuối)

Nguyên tắc chung của cả quy trình: **mọi thứ bình thường thì tự chạy hết và tạo file thành phẩm; chỉ khi có điều thật sự bất thường (trang mức CAO ở cổng xác nhận, hoặc `CAN SOAT` ở bước nối dòng, hoặc script báo lỗi mã thoát 1) mới dừng lại báo cáo để người dùng điều chỉnh rồi mới đóng file.** Người dùng không thể nhớ từng trang của cả cuốn, nên **không được im lặng bỏ qua** các chỗ script nghi ngờ. Quy trình:

1. Sau khi `join_lines.py` chạy xong, **mở và đọc `output/work/join_anomalies.txt`**.
2. Nếu kết luận là `BINH THUONG`: **không dừng**, ghi một dòng trong báo cáo cuối ("nối dòng: không có thông số bất thường") và chạy luôn `build_final.py` để tạo file thành phẩm.
3. Nếu kết luận là `CAN SOAT` (thông số thật sự bất thường): **DỪNG trước `build_final.py`** — chưa tạo file thành phẩm. Gửi người dùng báo cáo theo bước 4 rồi chờ. **Không tự chạy lại `join_lines.py` với cờ, không tự đoán cờ nào đúng** — quyết định đó thuộc về người dùng. Ngoại lệ: người dùng đã cho phép chạy tự động ("chạy luôn", "không cần hỏi") hoặc phiên không có người theo dõi → vẫn chạy `build_final.py`, và báo cáo cuối phải nêu rõ file được tạo khi còn cảnh báo chưa rà soát.
4. Báo cáo (gửi ngay khi dừng, hoặc báo cáo cuối nếu chạy tự động) **phải mở đầu bằng mục "Cần bạn rà soát"** (đặt trước mọi nội dung khác), gồm với MỖI cảnh báo:
   - Cảnh báo là gì, nói bằng ngôn ngữ thường (ví dụ: "ở các trang 120–135 có rất nhiều chỗ nối sau dấu chấm, nghi là đoạn hội thoại không có ngoặc kép").
   - **Số trang cụ thể** cần mở (chép từ `join_anomalies.txt`, dạng khoảng như `120-135`; nếu quá 40 trang thì nêu 10 trang đầu và nói tên file để xem đầy đủ).
   - 1–2 ví dụ đoạn xem trước lấy từ `output/work/join_report.txt` ở các trang đó.
   - **Câu lệnh chính xác** để bật cờ phù hợp, và nói rõ khi nào nên dùng: nếu chỉ vài trang nghi ngờ → `python helper/join_lines.py --keep-terminal-breaks-pages <các trang>` rồi `python helper/build_final.py`; nếu nghi ngờ rải khắp sách → `python helper/join_lines.py --keep-terminal-breaks` rồi `python helper/build_final.py`; nếu người dùng sửa `output/pageN.md` thì phải chạy lại chuỗi `renumber_footnotes.py` → `strip_header_footer.py` → `detect_breaks.py` → `join_lines.py` → `build_final.py`; nếu người dùng thấy nối đúng thì chỉ cần trả lời "đúng, đóng file" để AI chạy `build_final.py`.
5. Mục "LƯU Ý" trong `join_anomalies.txt` (không ảnh hưởng kết luận) chỉ nhắc ngắn một dòng trong báo cáo, kèm đường dẫn file; không liệt kê dài.
6. Khi người dùng trả lời cách xử lý, chạy đúng các lệnh tương ứng ở bước 4, đọc lại `join_anomalies.txt`, rồi chạy `build_final.py`; **không sửa code** `join_lines.py`. Lần chạy lại này không chặn thêm lần nữa: nếu còn cảnh báo thì ghi vào báo cáo cuối.

### 2.5. Gộp toàn bộ và xuất file cuối cùng

> ▶ **Bước này do CODE làm: chạy `python helper/build_final.py`.** Các bước 1–6 bên dưới là đặc tả việc script làm (script đã gồm cả kiểm tra cuối). AI chỉ chạy script, đọc kết quả và báo cáo cho người dùng.
Làm theo đúng thứ tự:

1. Đọc `output/page1.md` → `output/pageN.md` theo thứ tự số trang, sau khi đã xử lý 2.1, 2.2, 2.3, 2.4, nối thành nội dung liền mạch của toàn cuốn sách. Bỏ qua các trang trắng (không tạo dòng trống thừa).
2. **Chỉ đến bước này mới xoá dòng trắng thừa** (sau khi mọi việc nối ở 2.3/2.4 đã xong): các đoạn/đơn vị liên tiếp trong nội dung chính phải được ghi **mỗi đơn vị 1 dòng, không chèn dòng trống giữa chúng**. Việc xoá dòng trống chỉ bỏ các dòng rỗng, **không** gộp các dòng có chữ lại với nhau. Ví dụ:

```
đây là dòng A

đây là dòng B

đây là dòng C
```
→
```
đây là dòng A
đây là dòng B
đây là dòng C
```

3. **Ngoại lệ duy nhất được phép có dòng trắng:** đúng **1 dòng trắng** ngăn cách phần nội dung chính và khối `Chú thích:` ở cuối file. Không thêm dòng trắng ở chỗ nào khác, kể cả giữa các dòng chú thích `{n}` (các dòng này phải liền nhau). Ví dụ đúng của toàn file:

```
đây là dòng A
đây là dòng B
đây là dòng C

Chú thích:
{1} ...
```

4. Sau toàn bộ nội dung chính, append nguyên văn nội dung `output/chu-thich.md` (bắt đầu bằng dòng `Chú thích:` rồi các dòng `{n} ...`), cách nội dung chính đúng 1 dòng trắng.
5. **Ghi kết quả ra DUY NHẤT một file: `[ten-sach].txt` (tên lấy từ mục 2.0), lưu ở THƯ MỤC GỐC (root) của project** — cùng cấp với thư mục `input/` và `output/`, **KHÔNG** nằm trong `output/`. Không tạo `final.txt`, không tạo bản sao dưới tên khác. Nếu file cùng tên đã tồn tại thì ghi đè.
6. Kiểm tra lần cuối trước khi báo hoàn thành:
   - File `[ten-sach].txt` nằm ở root; không có file `final.txt` ở bất kỳ đâu.
   - Không còn ID tạm `{pN-k}`, không còn dòng `===CHÚ-THÍCH-TRANG===`, không còn marker `[có hình]` (mọi hình đều ở dạng `[hinh-k-pN]`).
   - Không có dòng trống nào ngoài đúng 1 dòng trống trước `Chú thích:`.
   - Không có dòng nguồn nào bị cắt làm đôi (đặc biệt tại `...`, `…`, `:`, `-`, `–`, `—`): mỗi dòng của file cuối phải là dòng nguyên vẹn của nguồn hoặc phép nối các dòng nguồn liên tiếp.
   - Không có chuỗi `//` sinh ra do nối nhầm hai dòng in nghiêng; ví dụ kiểm thử ở 2.3 cho kết quả đúng.
   - Báo cáo cuối ngắn gọn: **trước hết là mục "Cần bạn rà soát" theo mục BÁO CÁO BẤT THƯỜNG (nếu có)**, rồi tên file đã tạo, số trang xử lý, số chú thích, số marker hình, và các điểm đã đánh dấu `{{ }}` hoặc cần người xem lại.

---

## Bảng cú pháp bắt buộc dùng trong `[ten-sach].txt`

Đây là cú pháp cố định dùng trong file kết quả — chỉ cần viết đúng các ký hiệu này, **không cần quan tâm/không cần biết nó sẽ được xử lý tiếp thế nào ở bước sau** (không phải việc của bạn). Không tự sáng tạo cú pháp khác, không tự thêm thẻ/định dạng nào ngoài danh sách dưới đây.

| Cú pháp trong TXT | Ý nghĩa |
|---|---|
| `@@ Tiêu đề` | Tiêu đề lớn (H1) — tên chương chính |
| `@ Tiêu đề` | Tiêu đề nhỏ (H2) — phần/mục nhỏ trong chương |
| Hậu tố `t` (vd `@@t`, `@t`, `~t`) | Căn trái |
| Hậu tố `p` (vd `@@p`, `@p`, `~p`) | Căn phải |
| Không hậu tố | Căn giữa mặc định |
| `~ Lời thoại` (hỗ trợ `~t`, `~p`) | Khối trích dẫn/lời thoại đứng riêng — có thể đứng một mình, không bắt buộc có `>` theo sau |
| `> Tác giả` (chỉ được đứng ngay sau dòng `~`/`~t`/`~p`) | Tên người nói/tác giả của khối trích dẫn — **không bao giờ** có hậu tố `t`/`p`, **không bao giờ** đứng một mình |
| `*in đậm*` | Chữ in đậm |
| `/in nghiêng/` | Chữ in nghiêng |
| `_gạch chân_` | Chữ gạch chân |
| `{n}` | Liên kết chú thích — số chú thích trong nội dung, khớp với dòng `{n} ...` trong khối `Chú thích:` ở cuối file |
| `###` (dòng riêng) | Ngắt cảnh (khoảng trắng rộng hơn hẳn, hoặc có ký hiệu ngăn cảnh). Chỉ đứng giữa hai đoạn văn xuôi trong cùng trang; không bao giờ ở đầu/cuối trang, không bao giờ đứng một mình |
| `[poem]...[/poem]` | Khối thơ — mỗi dòng bên trong giữ nguyên như ảnh gốc, không nối dòng |
| `[hinh-k-pN]` (dòng riêng) | Vị trí có hình minh họa/tranh vẽ: `N` = số trang chứa hình (page123.jpg → `123`), `k` = số thứ tự hình trong trang đó, bắt đầu từ 1. Ví dụ `[hinh-1-p123]`, `[hinh-2-p123]`. Không tách file ảnh |

---

## Đầu ra cuối cùng cần có

**Sau Phase 1** (có thể chạy nhiều worker song song, mỗi worker phụ trách 1 dải trang) — file trung gian trong `output/`:
1. `output/page1.md`, `output/page2.md`, ..., `output/pageN.md` — mỗi file có ID tạm `{pN-k}` cho chú thích (nếu có), marker hình `[hinh-k-pN]` (nếu có), và khối `===CHÚ-THÍCH-TRANG===` ở cuối (nếu trang đó có chú thích).

**Sau Phase 2** (chạy tuần tự, một lần, không song song):
2. `output/chu-thich.md` — file trung gian, chứa chú thích đã đánh số thật `{1}, {2}, {3}...`, tạo ở bước 2.1 để dùng cho 2.5. Không phải sản phẩm cuối.
3. **`[ten-sach].txt` ở thư mục gốc (root) — SẢN PHẨM DUY NHẤT.** Tên file lấy từ tên sách đọc được trong 3 trang đầu (mục 2.0). Nội dung đầy đủ, liền mạch, đúng cú pháp, đã dùng số chú thích thật (không còn ID tạm `{pN-k}`), không thừa/thiếu header-footer, không ngắt dòng/ngắt trang sai, không nối nhầm các dòng thoại/dòng in nghiêng/dòng khép kín, có khối `Chú thích:` ở cuối — **không hallucination, không tự thêm/bớt nội dung so với bản gốc**.
4. **Không có `final.txt`** ở bất kỳ vị trí nào.
5. Thư mục `helper/` (script) và `output/work/` (file trung gian, báo cáo) là công cụ làm việc, **không phải sản phẩm**; sản phẩm vẫn chỉ là 1 file `[ten-sach].txt` ở root.