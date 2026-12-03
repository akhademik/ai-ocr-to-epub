#!/usr/bin/env python3
"""Tim ngat canh do khoang trang GIUA trang va chen '###'.

Doc : input/pageN.jpg, output/pageN.md (doi chieu dong), output/work/pages_clean/pageN.md
Ghi : output/work/pages_clean/pageN.md (bo qua neu --dry-run), output/work/breaks_report.txt
Can : Pillow (pip install pillow)
"""
import argparse, re, sys, unicodedata
from pathlib import Path
from statistics import median
from PIL import Image, ImageFilter, ImageOps

WIDTH = 1000          # moi anh duoc thu ve cung be ngang
SAMPLE_PAGES = 10     # so trang lay mau de do dong thuong
SEP = "===CHÚ-THÍCH-TRANG==="


def page_no(path):
    m = re.fullmatch(r"page(\d+)", path.stem)
    return int(m.group(1)) if m else None


def read_lines(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")


# ---------------------------------------------------------------- anh
def binarize(path):
    img = ImageOps.exif_transpose(Image.open(path)).convert("L")
    img = img.resize((WIDTH, round(img.height * WIDTH / img.width)))
    hist, total = img.histogram(), img.width * img.height
    s_all = sum(i * h for i, h in enumerate(hist))
    best, thr, w, s = -1.0, 128, 0, 0
    for i, h in enumerate(hist):                       # nguong Otsu
        w += h
        s += i * h
        if 0 < w < total:
            v = w * (total - w) * (s / w - (s_all - s) / (total - w)) ** 2
            if v > best:
                best, thr = v, i
    ink = img.point(lambda p: 255 if p <= thr else 0)  # muc = 255
    dx, dy = int(ink.width * 0.04), int(ink.height * 0.02)  # bo vien den
    return ink.crop((dx, dy, ink.width - dx, ink.height - dy))


def profile(ink):
    """So diem muc tren moi hang."""
    column = ink.resize((1, ink.height), Image.Resampling.BOX)
    return [v * ink.width / 255 for v in column.tobytes()]


def deskew(ink):
    small = ink.resize((ink.width // 2, ink.height // 2))

    def score(angle):
        return sum(v * v for v in profile(small.rotate(angle)))

    angle = max((a / 5 for a in range(-12, 13)), key=lambda a: (score(a), -abs(a)))
    return ink.rotate(angle) if angle else ink


def find_lines(path):
    """Tra ve danh sach dong chu: (chan_chu, be_ngang)."""
    ink = deskew(binarize(path))
    rows = profile(ink)
    bands, start = [], None
    for y, v in enumerate(rows + [0]):
        if v >= 2 and start is None:
            start = y
        elif v < 2 and start is not None:
            if y - start >= 2:
                bands.append([start, y])
            start = None
    if not bands:
        return []
    tall = [b - a for a, b in bands if b - a >= 8]
    if not tall:
        return []
    height = median(tall)
    # gop dau thanh / dau nang bi tach roi vao dong gan nhat
    while len(bands) > 1:
        small = [(b - a, i) for i, (a, b) in enumerate(bands) if b - a < 0.5 * height]
        if not small:
            break
        _, i = min(small)
        gaps = []
        if i > 0:
            gaps.append((bands[i][0] - bands[i - 1][1], i - 1))
        if i < len(bands) - 1:
            gaps.append((bands[i + 1][0] - bands[i][1], i))
        gap, j = min(gaps)
        if gap > 0.5 * height:
            del bands[i]                               # vet ban dung rieng
        else:
            bands[j:j + 2] = [[bands[j][0], bands[j + 1][1]]]
    solid = ink.filter(ImageFilter.MedianFilter(3))    # bo cham ban khi do be ngang
    lines = []
    for a, b in bands:
        if not 0.5 * height <= b - a <= 2.5 * height:  # hinh ve, duong ke
            continue
        peak = max(rows[a:b])
        base = max(y for y in range(a, b) if rows[y] >= 0.45 * peak)
        box = solid.crop((0, a, ink.width, b)).getbbox()
        lines.append((base, box[2] - box[0] if box else 0))
    return lines


def pitches(lines):
    return [b[0] - a[0] for a, b in zip(lines, lines[1:])]


# ---------------------------------------------------------------- van ban
def text_lines(md):
    """Cac dong co in tren anh: [(noi_dung, la_van_xuoi)]."""
    out, poem, note = [], False, False
    for raw in md:
        s = raw.strip()
        if not s:
            continue
        if s == SEP:
            note = True
        elif s == "[poem]":
            poem = True
        elif s == "[/poem]":
            poem = False
        elif not s.startswith("[hinh-"):
            prose = not (poem or note or s.startswith(("@", "~", ">", "#"))
                         or s.isdigit())
            out.append((s, prose))
    return out


def correlation(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sx = sum((x - mx) ** 2 for x in xs) ** 0.5
    sy = sum((y - my) ** 2 for y in ys) ** 0.5
    if not sx or not sy:
        return 1.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def align(lines, texts):
    """Ghep dong anh voi dong chu. Tra ve (lines, texts, None) hoac (None, None, ly_do)."""
    lines = list(lines)
    # so trang co tren anh nhung OCR khong chep
    while len(lines) > len(texts) and lines and min(lines[0][1], lines[-1][1]) < 0.1 * WIDTH:
        del lines[0 if lines[0][1] <= lines[-1][1] else -1]
    if len(lines) != len(texts) and any(t == "###" for t, _ in texts):
        # Ky hieu * * * / duong ke thap hon 0.5*height thuong bi loai khoi lines tren anh
        no_hash = [(t, p) for t, p in texts if t != "###"]
        if len(lines) == len(no_hash):
            texts = no_hash
    if len(lines) != len(texts):
        return None, None, f"anh {len(lines)} dong, md {len(texts)} dong"
    plain = [(w, len(t)) for (_, w), (t, p) in zip(lines, texts) if p]
    if len(plain) >= 6:
        widths, sizes = zip(*plain)
        if max(sizes) - min(sizes) > 20 and correlation(widths, sizes) < 0.6:
            return None, None, "do dai dong tren anh khong khop voi md"
    return lines, texts, None


def key(s):
    return unicodedata.normalize("NFC", re.sub(r"\{[^{}]*\}", "{}", s.strip()))


def insert_break(md, above, below):
    """Chen ### giua hai dong lien tiep. Tra ve 'them', 'da-co' hoac 'khong-thay'."""
    idx = [i for i, s in enumerate(md) if s.strip()]
    for n, (i, j) in enumerate(zip(idx, idx[1:])):
        if key(md[i]) == key(above):
            if key(md[j]) == key(below):
                md[i + 1:j] = ["", "###", ""]
                return "them"
            if md[j].strip() == "###" and n + 2 < len(idx) and key(md[idx[n + 2]]) == key(below):
                return "da-co"
    return "khong-thay"


def find_page_files(folder, pattern, unpadded_fmt):
    """Map so trang -> file (ho tro page1.ext, page0001.ext, ...)."""
    files = {}
    if not folder.is_dir():
        return files
    for p in sorted(folder.glob(pattern)):
        n = page_no(p)
        if n is not None and (n not in files or p.name == unpadded_fmt.format(n)):
            files[n] = p
    return files


# ---------------------------------------------------------------- chinh
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-ratio", type=float, default=None,
                    help="ep nguong cu the (mac dinh: tu tinh theo sach, toi thieu 1.7)")
    ap.add_argument("--dry-run", action="store_true", help="chi bao cao")
    args = ap.parse_args()

    clean_dir = Path("output/work/pages_clean")
    pages = sorted((p for p in clean_dir.glob("page*.md") if page_no(p) is not None),
                   key=page_no)
    if not pages:
        print("LOI: chua co output/work/pages_clean/ (chay strip_header_footer.py truoc)")
        return 1

    img_map = find_page_files(Path("input"), "page*.jpg", "page{}.jpg")
    raw_map = find_page_files(Path("output"), "page*.md", "page{}.md")
    data, errors = {}, []
    for p in pages:
        n = page_no(p)
        img, raw = img_map.get(n), raw_map.get(n)
        if img is None or not img.exists() or raw is None or not raw.exists():
            errors.append(f"trang {n}: thieu anh hoac output/page{n}.md")
            continue
        data[n] = (p, find_lines(img), text_lines(read_lines(raw)))

    # lay mau: cac trang nhieu chu, rai deu giua sach
    full = [n for n, (_, ln, _) in data.items() if len(ln) >= 15] or \
           [n for n, (_, ln, _) in data.items() if len(ln) >= 5]
    if not full:
        print("LOI: khong trang nao du dong chu de do")
        return 1
    k = min(SAMPLE_PAGES, len(full))
    sample = [full[int((i + 0.5) * len(full) / k)] for i in range(k)]
    book_pitch = median(median(pitches(data[n][1])) for n in sample)

    # Phat hien sach gian doan rong (khoang cach giua cac doan thuong xuat hien nhieu lan tren trang mau)
    mid_ratios = [
        g / book_pitch
        for n in sample
        for g in pitches(data[n][1])
        if 1.2 <= g / book_pitch <= 2.3
    ]
    para_ratio = median(mid_ratios) if len(mid_ratios) >= max(5, int(len(sample) * 1.5)) else None
    if args.min_ratio is not None:
        eff_ratio = args.min_ratio
    else:
        eff_ratio = max(1.7, para_ratio * 1.35) if para_ratio else 1.7

    found, review, skipped = [], [], []
    for n, (path, lines, texts) in data.items():
        if len(texts) < 2:
            continue
        gaps = pitches(lines)
        # trang du dong thi dung so do cua chinh no, it dong thi dung mau ca sach
        unit = median(gaps) if len(gaps) >= 8 else book_pitch
        if not 0.8 <= unit / book_pitch <= 1.25:
            unit = book_pitch
        big = [g / unit for g in gaps if g / unit >= eff_ratio - 0.25]
        lines, aligned_texts, why = align(lines, texts)
        if why:
            if big:
                skipped.append(f"trang {n}: {why}; co khoang rong x{max(big):.2f}")
            continue
        md = read_lines(path)
        changed = False
        for i, g in enumerate(pitches(lines)):
            ratio = g / unit
            (above, p1), (below, p2) = aligned_texts[i], aligned_texts[i + 1]
            if ratio < eff_ratio - 0.25 or not (p1 and p2):
                continue
            info = f"trang {n}: x{ratio:.2f} | {above[-40:]} || {below[:40]}"
            if ratio < eff_ratio:
                review.append(info)
                continue
            present = {key(x) for x in md}
            if key(above) not in present or key(below) not in present:
                continue                               # canh header/footer da xoa
            result = insert_break(md, above, below)
            if result == "them":
                found.append(info)
                changed = True
            elif result == "khong-thay":
                skipped.append(info + " (khong tim thay trong pages_clean)")
        if changed and not args.dry_run:
            path.write_text("\n".join(md), encoding="utf-8", newline="\n")

    ratio_note = f"Nguong: x{eff_ratio:.2f}" + (f" (gian doan x{para_ratio:.2f})" if para_ratio else "")
    head = [f"Dong thuong: {book_pitch:.1f}px (anh rong {WIDTH}px), lay mau trang {sample}",
            ratio_note,
            f"{'Se chen' if args.dry_run else 'Da chen'}: {len(found)} | "
            f"Sat nguong: {len(review)} | Can soat tay: {len(skipped)} | Loi: {len(errors)}"]
    report = head + ["", "## CHEN ###", *found, "", "## SAT NGUONG (khong chen)", *review,
                     "", "## CAN SOAT TAY (khong chen)", *skipped, "", "## LOI", *errors]
    out = Path("output/work/breaks_report.txt")
    out.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(head))
    print(f"Bao cao: {out}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
