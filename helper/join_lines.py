#!/usr/bin/env python3
"""join_lines.py - muc 2.3 + 2.4: noi cac dong bi ngat "cung", xoa dong trong.
Chi duoc phep: NOI hai dong (them 1 khoang trang hoac khong) hoac GIU NGUYEN.
KHONG BAO GIO cat mot dong thanh hai.
Dung:  python helper/join_lines.py --selftest
       python helper/join_lines.py            (doc output/work/pages_clean, ghi output/work/body.txt)
"""
import glob
import os
import re
import sys

WORK = os.path.join("output", "work")

JOIN_AFTER_TERMINAL = True   # Luat G; tat bang co dong lenh --keep-terminal-breaks (KHONG sua code)

SYM = "/*_"
QUOTE = '"“”'
CLOSE_PUNCT = set(".,;:!?)]”\"*/_")
TRAIL = '"”’\')]/*_ '

PROTECT = (
    "@",
    "~",
    ">",
    "###",
    "[poem]",
    "[/poem]",
    "[letter]",
    "[/letter]",
    "[hinh-",
)


def is_protected(s):
    x = s.strip()
    return x.startswith(PROTECT)


def tokens(line):
    """Tra ve list (idx, ky_hieu, 'open'|'close')."""
    out = []

    for i, c in enumerate(line):
        if c in SYM or c in QUOTE or c in "()[]":
            prev = line[i - 1] if i else " "
            nxt = line[i + 1] if i + 1 < len(line) else " "

            if c in "([":
                out.append((i, c, "open"))

            elif c in ")]":
                out.append((i, c, "close"))

            elif c == "“":
                out.append((i, c, "open"))

            elif c == "”":
                out.append((i, c, "close"))

            else:
                opens = (
                    (prev.isspace() or prev in "(“\"[*/_-—–")
                    and not nxt.isspace()
                )

                closes = (
                    (not prev.isspace())
                    and (nxt.isspace() or nxt in CLOSE_PUNCT)
                )

                if opens and not closes:
                    out.append((i, c, "open"))

                elif closes and not opens:
                    out.append((i, c, "close"))

                elif opens and closes:
                    out.append(
                        (
                            i,
                            c,
                            "close"
                            if prev not in "(“\"[*/_"
                            else "open",
                        )
                    )

    return out


KEY = {
    "(": ")",
    "[": "]",
    "“": "”",
}


def norm(sym):
    """Dua ve loai de dem can bang."""
    return {
        ")": "(",
        "]": "[",
        "”": "“",
    }.get(sym, sym)


def depth_map(line):
    depth = {}

    for _, c, kind in tokens(line):
        k = norm(c)

        if kind == "open":
            depth[k] = depth.get(k, 0) + 1
        else:
            depth[k] = depth.get(k, 0) - 1

    return depth


def is_open(line):
    return any(v > 0 for v in depth_map(line).values())


def is_closed(line):
    """Dong khep kin: ky tu dau la ky hieu mo va ky tu cuoi dong khop."""
    s = line.strip()

    if len(s) < 2 or s[0] not in "/*_\"“([":
        return False

    if is_open(s):
        return False

    depth = {}
    first_kind = norm(s[0])
    toks = tokens(s)

    if not toks or toks[0][0] != 0 or toks[0][2] != "open":
        return False

    for i, c, kind in toks:
        k = norm(c)

        depth[k] = depth.get(k, 0) + (
            1 if kind == "open" else -1
        )

        if k == first_kind and depth[k] == 0:
            return i == len(s) - 1

    return False


def inner_last(s):
    s = s.strip()
    return s[-2] if len(s) >= 2 else ""


FOOT = re.compile(r"(\s*\{[^{}]*\})+\s*$")


def core(s):
    """Bo marker chu thich {n}/{pN-k} o cuoi dong, roi bo dau dong o cuoi."""
    orig = s.rstrip()
    cur = orig
    while True:
        nxt = FOOT.sub("", cur).rstrip().rstrip(TRAIL)
        if not nxt:
            return orig
        if nxt == cur:
            return cur
        cur = nxt


def decide(l1, l2, kind, allow_g=True):
    """
    kind:
      hard  = xuong dong don trong trang
      page  = chuyen trang
      blank = qua dong trong

    Tra ve:
      None = giu nguyen
      str  = dong sau khi noi
    """

    a = l1.rstrip()
    b = l2.strip()

    if not a or not b:
        return None

    if is_protected(a) or is_protected(b):
        return None

    c = core(a)

    lower2 = (
        b[0].isalpha()
        and b[0].islower()
    )

    # ------------------------------------------------------------
    # Rule E - qua dong trong
    # ------------------------------------------------------------
    if kind == "blank":
        if is_closed(a) or is_open(a):
            return None

        if c.endswith(("...", "…", ".", "!", "?", ":")):
            return None

        if lower2:
            return a + " " + b

        return None

    # ------------------------------------------------------------
    # Rule 2 - L1 la dong mo
    # ------------------------------------------------------------
    if is_open(a):
        open_keys = {k for k, v in depth_map(a).items() if v > 0}
        only_quotes = open_keys <= {'"', "“"}
        if only_quotes:
            if b.startswith(('"', "“")) and c.endswith((".", "!", "?", "…", ":")):
                return None
            if c.endswith((".", "!", "?", "…", "...")) and (
                kind == "page"
                or not allow_g
                or not JOIN_AFTER_TERMINAL
                or b.startswith(("—", "–", "- "))
            ):
                pass  # Roi xuong Rule 4 / Rule G de quyet dinh
            else:
                return a + " " + b
        else:
            return a + " " + b

    # ------------------------------------------------------------
    # Rule 3 - L1 la dong khep kin
    # ------------------------------------------------------------
    if is_closed(a):
        # Ngoai le: dong khep kin ket thuc bang , hoac ;
        # van co the dang tiep tuc cau.
        if inner_last(a) in ",;":
            return a + " " + b

        m = a.strip()[0]

        # Ngoai le hep cho italic bi bam dong:
        #
        # /abc/
        # /def/
        #
        # => /abc def/
        #
        # Chi ap dung khi L2 bat dau chu thuong va L1
        # khong co dau ket y truoc dau dong.
        if (
            m in SYM
            and is_closed(b)
            and b[0] == m
            and b[-1] == m
            and kind == "hard"
            and inner_last(a) not in ".!?…:"
            and b[1:2].islower()
        ):
            return (
                a.rstrip()[:-1].rstrip()
                + " "
                + b[1:]
            )

        return None

    # ------------------------------------------------------------
    # Rule 4 - ..., …, :
    #
    # Phai xu ly truoc "." vi "..." cung ket thuc bang "."
    # ------------------------------------------------------------
    if c.endswith(("...", "…")) or c.endswith(":"):
        if lower2 and not is_closed(b):
            return a + " " + b

        return None

    # ------------------------------------------------------------
    # Rule G - xuong dong don sau dau ket cau
    #
    # Neu L1 ket thuc bang . ! ? thi van co the chi la ngat
    # do be ngang trang.
    #
    # Khong ap dung:
    #   - qua trang
    #   - dong trong
    #   - luot thoai moi
    #   - dong khep kin
    # ------------------------------------------------------------
    if c.endswith((".", "!", "?")):
        if (
            kind == "hard"
            and JOIN_AFTER_TERMINAL
            and allow_g
            and not b.startswith(
                ('"', "“", "—", "–", "- ")
            )
            and not is_closed(b)
        ):
            return a + " " + b

        # Qua trang khong ap dung Rule G.
        return None

    # ------------------------------------------------------------
    # Rule 5 - L2 la dong khep kin dung rieng (/.../, *...*, _..._)
    #
    # Khong con chan rieng: chi dua vao dau ket thuc cua L1.
    #   L1 ket thuc bang . ! ? : ... -> da return None o Rule 4 / Rule G.
    #   Con lai (",", ";", hoac khong dau cau) -> di xuong Rule 6/7 de NOI,
    #   bat ke chu dau trong L2 la hoa hay thuong.
    # ------------------------------------------------------------

    # ------------------------------------------------------------
    # Rule 6 - , ; - – — hoac khong co dau cau
    # ------------------------------------------------------------
    # Qua trang: dong duoi la luot thoai moi (- / — / – + chu hoa) thi khong noi
    if kind == "page" and b.startswith(("- ", "—", "–")):
        first_alpha = next((ch for ch in b if ch.isalpha()), "")
        if first_alpha.isupper():
            return None
    if c.endswith((",", ";")):
        return a + " " + b

    if c.endswith(("-", "–", "—")):
        attached = (
            len(c) >= 2
            and not c[-2].isspace()
        )

        if attached and b[0].isalpha():
            return a + b

        return a + " " + b

    # ------------------------------------------------------------
    # Rule 2.4 - qua trang
    #
    # Neu L1 chua co dau ket y thi noi bat ke L2 viet hoa
    # hay viet thuong.
    #
    # Neu L1 da co dau ket y thi cac nhanh tren da return None.
    # ------------------------------------------------------------
    if kind == "page":
        return a + " " + b

    # ------------------------------------------------------------
    # Rule 7 - khong chac
    #
    # Truong hop nay la dong van xuoi binh thuong, khong co
    # dau ket cau => noi.
    # ------------------------------------------------------------
    return a + " " + b


def process(pages, log=None, nums=None, g_off=frozenset()):
    """
    pages: list[str]

    Tra ve list dong ket qua.
    Moi don vi ket qua la mot dong.
    """

    out = []
    cur = None
    boundary = "page"
    in_poem = False
    in_letter = False
    nums = nums or list(range(1, len(pages) + 1))
    last_page = None

    def flush():
        nonlocal cur

        if cur is not None:
            out.append(cur)
            cur = None

    for pi, text in enumerate(pages):
        pn = nums[pi]
        lines = text.replace(
            "\r\n",
            "\n",
        ).split("\n")

        # Bo dong trong dau/cuoi trang.
        while lines and not lines[0].strip():
            lines.pop(0)

        while lines and not lines[-1].strip():
            lines.pop()

        if not lines:
            continue

        # Dau moi trang la boundary = page.
        #
        # cur van duoc giu lai de xet dong cuoi trang truoc
        # voi dong dau trang nay.
        boundary = "page"

        for ln in lines:
            if not ln.strip():
                if boundary == "hard":
                    boundary = "blank"

                continue

            s = ln.rstrip()

            if s.strip() == "[poem]":
                in_poem = True
            if s.strip() == "[letter]":
                in_letter = True

            prot = (
                in_poem
                or in_letter
                or is_protected(s)
            )

            if s.strip() == "[/poem]":
                in_poem = False
            if s.strip() == "[/letter]":
                in_letter = False

            if cur is None or prot:
                flush()

                cur = s
                boundary = "hard"
                last_page = pn

                if prot:
                    flush()

                continue

            tag = boundary
            if boundary == "hard" and core(cur).endswith((".", "!", "?")):
                tag = "sau-dau-ket-cau"      # Luat G: de nguoi dung soat rieng
            at = len(cur)                      # vi tri cho noi (de bao cao hien thi quanh cho noi)
            merged = decide(cur, s, boundary, allow_g=(pn not in g_off))

            if merged is None:
                flush()
                cur = s

            else:
                if log is not None:
                    log.append({
                        "tag": tag,
                        "from": last_page,
                        "to": pn,
                        "upper2": s[:1].isupper(),
                        "preview": merged[:70],
                        "at": at,
                        "merged": merged,
                    })

                cur = merged

            last_page = pn
            boundary = "hard"

    flush()

    return out


# ============================================================
# TEST CASES nam o FILE RIENG (helper/join_lines_tests.txt), khong nam trong code.
# Dinh dang:
#   @@ ten ca kiem thu
#   [input]        cac dong cua trang (dong trong giu nguyen y nghia)
#   [page]         (tuy chon) bat dau trang ke tiep
#   [expect]       cac dong ket qua mong doi
# Dong bat dau bang "# " ngoai cac khoi la ghi chu.
# ============================================================
def parse_tests(path):
    cases, cur, mode = [], None, None
    lines = open(path, encoding="utf-8").read().replace("\r\n", "\n").split("\n")
    for idx, raw in enumerate(lines):
        next_line = lines[idx + 1].strip() if idx + 1 < len(lines) else ""
        is_test_hdr = raw.startswith("===TEST=== ") or (
            raw.startswith("@@ ") and mode != "pages" and next_line == "[input]"
        )
        if is_test_hdr:
            name = raw.split(" ", 1)[1].strip()
            cur = {"name": name, "pages": [[]], "expect": []}
            cases.append(cur)
            mode = None
        elif cur is None:
            continue
        elif raw.strip() == "[input]":
            mode = "pages"
        elif raw.strip() == "[page]":
            cur["pages"].append([])
        elif raw.strip() == "[expect]":
            mode = "expect"
        elif mode == "pages":
            cur["pages"][-1].append(raw)
        elif mode == "expect":
            cur["expect"].append(raw)
    for c in cases:
        c["pages"] = ["\n".join(p).strip("\n") for p in c["pages"]]
        while c["expect"] and not c["expect"][-1].strip():
            c["expect"].pop()
    return cases


def selftest(path):
    if not os.path.exists(path):
        print("KHONG THAY FILE TEST:", path)
        return 1
    cases = parse_tests(path)
    bad = 0
    for c in cases:
        got = process(c["pages"])
        ok = got == c["expect"]
        bad += not ok
        print(("PASS " if ok else "FAIL ") + c["name"])
        if not ok:
            print("  mong doi :", repr(c["expect"]))
            print("  nhan duoc:", repr(got))
    print("TONG: %d/%d dat" % (len(cases) - bad, len(cases)))
    return 1 if bad else 0


def parse_ranges(text):
    """'120-135,200,210-215' -> set cac so trang."""
    out = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            x, y = part.split("-", 1)
            out.update(range(int(x), int(y) + 1))
        else:
            out.add(int(part))
    return out


def compress(nums):
    """[3,4,5,9] -> '3-5, 9'"""
    nums = sorted(set(nums))
    res, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        res.append(str(nums[i]) if i == j else "%d-%d" % (nums[i], nums[j]))
        i = j + 1
    return ", ".join(res)


# Nguong canh bao (chinh o day neu muon doi, khong can sua logic):
G_RATIO_WARN = 0.05     # so lan noi Luat G tren moi dong nguon: >5% -> can soat
G_PAGE_HOT = 3          # mot trang co >= 3 lan noi Luat G -> trang nong
LONG_LINE = 2500        # dong ket qua dai hon -> nghi noi lan man


def analyse(log, res, src_lines, g_on):
    """Tra ve (ket_luan, danh_sach_dong_bao_cao)."""
    warn, notes = [], []
    g = [e for e in log if e["tag"] == "sau-dau-ket-cau"]
    e_ = [e for e in log if e["tag"] == "blank"]
    pg = [e for e in log if e["tag"] == "page"]
    pg_upper = [e for e in pg if e["upper2"]]

    ratio = len(g) / max(src_lines, 1)
    if g_on and ratio > G_RATIO_WARN:
        warn.append((
            "LUAT G NOI NHIEU BAT THUONG: %d lan / %d dong nguon (%.1f%%, nguong %.0f%%)."
            % (len(g), src_lines, ratio * 100, G_RATIO_WARN * 100),
            "Sach nay co the viet thoai lien khong ngoac kep/gach dau dong. "
            "Soat cac trang: %s. Neu thay noi nham thi chay lai voi --keep-terminal-breaks "
            "(ca cuon) hoac --keep-terminal-breaks-pages <khoang trang> (chi cac trang do)."
            % compress([e["to"] for e in g])))
    hot = {}
    for e in g:
        hot[e["to"]] = hot.get(e["to"], 0) + 1
    hot = sorted(p for p, n in hot.items() if n >= G_PAGE_HOT)
    if g_on and hot:
        warn.append((
            "TRANG NONG (>= %d lan noi Luat G tren 1 trang): trang %s." % (G_PAGE_HOT, compress(hot)),
            "Mo cac trang nay xem co phai doan thoai khong. Neu dung, chay lai voi "
            "--keep-terminal-breaks-pages %s" % compress(hot).replace(" ", "")))
    if e_:
        warn.append((
            "NOI QUA DONG TRONG (Luat E, hiem): %d cho o trang %s." % (len(e_), compress([e["to"] for e in e_])),
            "Dong trong thuong la ranh gioi doan. Soat xem OCR co chen nham dong trong giua mot cau khong."))
    if pg_upper:
        notes.append((
            "NOI QUA TRANG, DONG DAU TRANG SAU VIET HOA: %d cho (trang %s)."
            % (len(pg_upper), ", ".join("%d->%d" % (e["from"], e["to"]) for e in pg_upper[:40])),
            "Thuong la ten rieng (dung). Nhung neu la dau doan moi thi da noi nham: soat cac cap trang nay."))
    longs = [l for l in res if len(l) > LONG_LINE]
    if longs:
        warn.append((
            "CO %d DONG KET QUA QUA DAI (> %d ky tu)." % (len(longs), LONG_LINE),
            "Nghi noi lan man nhieu doan. Bat dau o: " + " | ".join(l[:40] for l in longs[:5])))
    return ("CAN SOAT" if warn else "BINH THUONG"), warn, notes


def main(argv):
    global JOIN_AFTER_TERMINAL
    g_off = set()
    if "--keep-terminal-breaks" in argv:
        JOIN_AFTER_TERMINAL = False
    if "--keep-terminal-breaks-pages" in argv:
        g_off = parse_ranges(argv[argv.index("--keep-terminal-breaks-pages") + 1])

    files = sorted(
        glob.glob(os.path.join(WORK, "pages_clean", "page*.md")),
        key=lambda f: int(re.search(r"page(\d+)\.md$", f).group(1)),
    )
    if not files:
        print("Loi: khong co trang nao trong output/work/pages_clean/")
        return 1
    nums = [int(re.search(r"page(\d+)\.md$", f).group(1)) for f in files]
    pages = [open(f, encoding="utf-8").read() for f in files]

    log = []
    res = process(pages, log=log, nums=nums, g_off=g_off)

    src_lines = sum(len([l for l in p.split("\n") if l.strip()]) for p in pages)
    if len(res) > src_lines:
        print("Loi: so dong tang len (%d > %d) -> co dong bi cat" % (len(res), src_lines))
        return 1

    os.makedirs(WORK, exist_ok=True)
    open(os.path.join(WORK, "body.txt"), "w", encoding="utf-8").write("\n".join(res) + "\n")

    names = {
        "hard": "noi-trong-trang",
        "sau-dau-ket-cau": "noi-sau-dau-ket-cau (Luat G)",
        "blank": "noi-qua-dong-trong (Luat E)",
        "page": "noi-qua-trang",
    }
    counts = {}
    for e in log:
        counts[e["tag"]] = counts.get(e["tag"], 0) + 1
    g_on = JOIN_AFTER_TERMINAL
    rep = ["So dong nguon: %d -> ket qua: %d" % (src_lines, len(res)),
           "Tong so lan noi: %d" % len(log)]
    rep += ["  - %s: %d" % (names.get(k, k), v) for k, v in sorted(counts.items())]
    gtxt = "BAT" if g_on else "TAT (ca cuon)"
    if g_on and g_off:
        gtxt = "BAT, TAT o trang: " + compress(g_off)
    rep += ["Luat G: " + gtxt, "-" * 50]
    rep += ["[%s] trang %s->%s: %s" % (names.get(e["tag"], e["tag"]), e["from"], e["to"], e["preview"]) for e in log]
    open(os.path.join(WORK, "join_report.txt"), "w", encoding="utf-8").write("\n".join(rep) + "\n")

    verdict, warns, notes = analyse(log, res, src_lines, g_on)
    an = ["KET LUAN: " + verdict, "Luat G: " + gtxt, ""]
    for i, (w, hint) in enumerate(warns, 1):
        an += ["%d. %s" % (i, w), "   -> " + hint, ""]
    if not warns:
        an.append("Khong co thong so nao vuot nguong.")
    if notes:
        an += ["", "LUU Y (khong anh huong ket luan, soat khi co thoi gian):"]
        for w, hint in notes:
            an += ["- " + w, "   -> " + hint]
    open(os.path.join(WORK, "join_anomalies.txt"), "w", encoding="utf-8").write("\n".join(an) + "\n")

    print("%d trang, %d dong nguon -> %d dong; %d lan noi (Luat G: %d)"
          % (len(pages), src_lines, len(res), len(log), counts.get("sau-dau-ket-cau", 0)))
    print("KET LUAN: %s  (chi tiet: output/work/join_anomalies.txt)" % verdict)
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--selftest" in argv:
        tests = os.path.join(os.path.dirname(os.path.abspath(__file__)), "join_lines_tests.txt")
        if "--tests" in argv:
            tests = argv[argv.index("--tests") + 1]
        sys.exit(selftest(tests))
    sys.exit(main(argv))