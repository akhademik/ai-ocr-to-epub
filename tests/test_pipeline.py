"""Automated regression test suite for ai-ocr-to-epub scripts."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent


def run_script(rel_path: str, args: list[str] | None = None, cwd: Path = ROOT) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(ROOT / rel_path)] + (args or [])
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def draw_text_page(
    img_path: Path,
    y_positions: list[int],
    widths: list[int],
    line_height: int = 12,
    thin_bars: list[int] | None = None,
) -> None:
    """Create a synthetic scanned page image with horizontal black text bars."""
    img = Image.new("L", (1000, 1400), 255)
    draw = ImageDraw.Draw(img)
    for y, w in zip(y_positions, widths):
        draw.rectangle([100, y, 100 + w, y + line_height], fill=0)
    for y in thin_bars or []:
        # Thin decorative bar (e.g. '* * *' or thin rule) shorter than 0.5 * line_height
        draw.rectangle([420, y, 580, y + 3], fill=0)
    img.save(img_path, format="JPEG", quality=95)


class TestJoinLines(unittest.TestCase):
    def test_selftest_all_pass(self):
        r = run_script("helper/join_lines.py", ["--selftest"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"TONG: (\d+)/\1 dat")

    def test_unclosed_quote_does_not_join_across_page_after_period(self):
        sys.path.insert(0, str(ROOT / "helper"))
        import join_lines  # noqa: E402

        pages = [
            "“Ở đó họ sẽ không biết lai lịch của ông.",
            "Nhưng không ai đáp.",
        ]
        got = join_lines.process(pages)
        self.assertEqual(
            got,
            [
                "“Ở đó họ sẽ không biết lai lịch của ông.",
                "Nhưng không ai đáp.",
            ],
        )

    def test_keep_terminal_breaks_respects_unclosed_quote(self):
        sys.path.insert(0, str(ROOT / "helper"))
        import join_lines  # noqa: E402

        pages = ["“Câu một.\nCâu hai."]
        got = join_lines.process(pages, g_off=frozenset({1}))
        self.assertEqual(got, ["“Câu một.", "Câu hai."])


class TestDetectBreaks(unittest.TestCase):
    def test_wide_paragraph_spacing_does_not_false_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "input").mkdir()
            (work / "output" / "work" / "pages_clean").mkdir(parents=True)

            # Build 10 sample pages with normal line pitch=25px and frequent paragraph gap=45px (1.8x)
            # Page 5 also has one true scene break gap=75px (3.0x).
            for p in range(1, 11):
                ys = []
                widths = []
                md_lines = []
                y = 100
                for para in range(4):
                    for ln in range(4):
                        ys.append(y)
                        w = 720 if ln < 3 else 400
                        widths.append(w)
                        text = f"Trang {p} doan {para} dong {ln} " + ("x" * (w // 12))
                        md_lines.append(text)
                        y += 25
                    if p == 5 and para == 1:
                        y += 50  # total gap from previous line = 25 + 50 = 75px (3.0x)
                    else:
                        y += 20  # total gap from previous line = 25 + 20 = 45px (1.8x)
                    md_lines.append("")

                draw_text_page(work / "input" / f"page{p:04d}.jpg", ys, widths)
                content = "\n".join(md_lines).strip() + "\n"
                (work / "output" / f"page{p:04d}.md").write_text(content, encoding="utf-8")
                (work / "output" / "work" / "pages_clean" / f"page{p:04d}.md").write_text(content, encoding="utf-8")

            r = run_script("helper/detect_breaks.py", cwd=work)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("Da chen: 1", r.stdout)

            p5 = (work / "output" / "work" / "pages_clean" / "page0005.md").read_text(encoding="utf-8")
            self.assertEqual(p5.count("###"), 1)

    def test_min_ratio_flag_overrides_auto_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "input").mkdir()
            (work / "output" / "work" / "pages_clean").mkdir(parents=True)

            # 10 pages each having two 1.8x breaks (treated as para spacing unless --min-ratio 1.7 is forced)
            for p in range(1, 11):
                ys, widths, md_lines = [], [], []
                y = 100
                for para in range(3):
                    for ln in range(5):
                        ys.append(y)
                        w = 720 if ln < 4 else 400
                        widths.append(w)
                        md_lines.append(f"Trang {p} doan {para} dong {ln} " + ("x" * (w // 12)))
                        y += 25
                    y += 20  # 45px = 1.8x
                    md_lines.append("")
                draw_text_page(work / "input" / f"page{p:04d}.jpg", ys, widths)
                content = "\n".join(md_lines).strip() + "\n"
                (work / "output" / f"page{p:04d}.md").write_text(content, encoding="utf-8")
                (work / "output" / "work" / "pages_clean" / f"page{p:04d}.md").write_text(content, encoding="utf-8")

            r_auto = run_script("helper/detect_breaks.py", ["--dry-run"], cwd=work)
            self.assertEqual(r_auto.returncode, 0, r_auto.stdout + r_auto.stderr)
            self.assertIn("Se chen: 0", r_auto.stdout)

            r_forced = run_script("helper/detect_breaks.py", ["--min-ratio", "1.7", "--dry-run"], cwd=work)
            self.assertEqual(r_forced.returncode, 0, r_forced.stdout + r_forced.stderr)
            self.assertIn("Se chen: 20", r_forced.stdout)

    def test_page_with_asterisk_separator_is_not_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "input").mkdir()
            (work / "output" / "work" / "pages_clean").mkdir(parents=True)

            # 9 dense sample pages
            for p in range(1, 10):
                ys = [100 + i * 25 for i in range(16)]
                widths = [700] * 16
                md_lines = [f"Trang {p} dong {i} " + ("a" * 50) for i in range(16)]
                draw_text_page(work / "input" / f"page{p}.jpg", ys, widths)
                txt = "\n".join(md_lines) + "\n"
                (work / "output" / f"page{p}.md").write_text(txt, encoding="utf-8")
                (work / "output" / "work" / "pages_clean" / f"page{p}.md").write_text(txt, encoding="utf-8")

            # Page 10 has a thin '* * *' separator (already '###' in md) AND a real blank-space break (65px)
            ys10 = [
                100, 125, 150, 175,       # block 1
                240, 265, 290, 315,       # block 2 (after thin '* * *' at y=208)
                380, 405, 430, 455,       # block 3 (after 65px whitespace break)
            ]
            widths10 = [700, 700, 700, 450, 700, 700, 700, 450, 700, 700, 700, 500]
            draw_text_page(work / "input" / "page10.jpg", ys10, widths10, thin_bars=[208])
            md10 = "\n".join([
                "Doan 1 dong 0 " + ("a" * 50),
                "Doan 1 dong 1 " + ("a" * 50),
                "Doan 1 dong 2 " + ("a" * 50),
                "Doan 1 dong 3 " + ("a" * 30),
                "",
                "###",
                "",
                "Doan 2 dong 0 " + ("a" * 50),
                "Doan 2 dong 1 " + ("a" * 50),
                "Doan 2 dong 2 " + ("a" * 50),
                "Doan 2 dong 3 " + ("a" * 30),
                "",
                "Doan 3 dong 0 " + ("a" * 50),
                "Doan 3 dong 1 " + ("a" * 50),
                "Doan 3 dong 2 " + ("a" * 50),
                "Doan 3 dong 3 " + ("a" * 35),
            ]) + "\n"
            (work / "output" / "page10.md").write_text(md10, encoding="utf-8")
            (work / "output" / "work" / "pages_clean" / "page10.md").write_text(md10, encoding="utf-8")

            r = run_script("helper/detect_breaks.py", cwd=work)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("Da chen: 1", r.stdout)

            p10_after = (work / "output" / "work" / "pages_clean" / "page10.md").read_text(encoding="utf-8")
            self.assertEqual(p10_after.count("###"), 2)


class TestBuildFinal(unittest.TestCase):
    def test_failed_validation_backs_up_existing_file_and_writes_no_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "output" / "work").mkdir(parents=True)
            (work / "output" / "work" / "filename.txt").write_text("Test Book.txt\n", encoding="utf-8")
            (work / "output" / "work" / "body.txt").write_text("Line with leftover {p1-1} tag.\n", encoding="utf-8")
            (work / "output" / "chu-thich.md").write_text("", encoding="utf-8")
            (work / "Test Book.txt").write_text("previous manual edit\n", encoding="utf-8")

            r = run_script("helper/build_final.py", cwd=work)
            self.assertEqual(r.returncode, 1)
            self.assertFalse((work / "Test Book.txt").exists())
            self.assertEqual((work / "Test Book.txt.bak").read_text(encoding="utf-8"), "previous manual edit\n")

    def test_uncertainty_markers_warn_with_context_and_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "output" / "work").mkdir(parents=True)
            (work / "output" / "work" / "filename.txt").write_text("Test Book.txt\n", encoding="utf-8")
            (work / "output" / "work" / "body.txt").write_text("Cau thu nhat co {{uncertain}} tu.\n", encoding="utf-8")
            (work / "output" / "chu-thich.md").write_text("", encoding="utf-8")

            r = run_script("helper/build_final.py", cwd=work)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("WARNING:", r.stdout)
            self.assertIn("{{uncertain}}", r.stdout)
            self.assertTrue((work / "Test Book.txt").exists())


class TestMergeVolumes(unittest.TestCase):
    def test_empty_footnote_definition_fails_and_writes_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            v1 = work / "v1.txt"
            out = work / "merged.txt"
            v1.write_text("Noi dung {tap1-1} va {tap1-2}.\n\nChú thích:\n{tap1-1} Co dien giai\n", encoding="utf-8")

            r = run_script("helper/merge_volumes.py", ["--volumes", str(v1), "--output", str(out)], cwd=work)
            self.assertEqual(r.returncode, 1)
            self.assertFalse(out.exists())
            self.assertIn("empty/missing definition", r.stdout)

    def test_valid_two_volumes_merge_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            v1 = work / "v1.txt"
            v2 = work / "v2.txt"
            out = work / "merged.txt"
            v1.write_text("Tap mot {tap1-1}.\n\nChú thích:\n{tap1-1} Giai thich 1\n", encoding="utf-8")
            v2.write_text("Tap hai {tap2-1}.\n\nChú thích:\n{tap2-1} Giai thich 2\n", encoding="utf-8")

            r = run_script("helper/merge_volumes.py", ["--volumes", str(v1), str(v2), "--output", str(out)], cwd=work)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            content = out.read_text(encoding="utf-8")
            self.assertIn("Tap mot {1}.", content)
            self.assertIn("Tap hai {2}.", content)
            self.assertIn("{1} Giai thich 1", content)
            self.assertIn("{2} Giai thich 2", content)


class TestOcrRunner(unittest.TestCase):
    def _make_fake_agy(self, script_dir: Path, body: str) -> Path:
        agy = script_dir / "fake_agy.py"
        agy.write_text(f"#!/usr/bin/env python3\n{body}\n", encoding="utf-8")
        agy.chmod(0o755)
        return agy

    def test_nonzero_exit_cleans_partial_file_and_restores_previous(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import ocr_runner  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            inp = work / "input"
            out = work / "output"
            inp.mkdir()
            out.mkdir()
            (inp / "page1.jpg").write_bytes(b"fakejpg")
            (inp / "page2.jpg").write_bytes(b"fakejpg")
            (out / "page1.md").write_text("GOOD OLD CONTENT\n", encoding="utf-8")

            # Fake agy writes partial content then exits 1, and logs argv
            args_log = work / "argv.txt"
            fake_agy = self._make_fake_agy(
                work,
                f"""
import sys, pathlib
pathlib.Path({str(args_log)!r}).write_text(" ".join(sys.argv[1:]), encoding="utf-8")
prompt = sys.argv[-1]
for p in ("page1.md", "page2.md"):
    if p in prompt:
        pathlib.Path({str(out)!r}, p).write_text("NUA CHUNG", encoding="utf-8")
sys.exit(1)
""",
            )

            orig_in, orig_out = ocr_runner.INPUT_DIR, ocr_runner.OUTPUT_DIR
            try:
                ocr_runner.INPUT_DIR = str(inp)
                ocr_runner.OUTPUT_DIR = str(out)
                # Reduce retry sleep by patching time.sleep briefly
                orig_sleep = ocr_runner.time.sleep
                ocr_runner.time.sleep = lambda _: None
                try:
                    _, ok1, _ = ocr_runner.ocr_page(1, str(fake_agy), None, 10, "{PAGE_NUM} {IMAGE_PATH} {OUTPUT_PATH}", "")
                    _, ok2, _ = ocr_runner.ocr_page(2, str(fake_agy), None, 10, "{PAGE_NUM} {IMAGE_PATH} {OUTPUT_PATH}", "")
                finally:
                    ocr_runner.time.sleep = orig_sleep
            finally:
                ocr_runner.INPUT_DIR, ocr_runner.OUTPUT_DIR = orig_in, orig_out

            self.assertFalse(ok1)
            self.assertFalse(ok2)
            # page1 restored, page2 partial removed
            self.assertEqual((out / "page1.md").read_text(encoding="utf-8"), "GOOD OLD CONTENT\n")
            self.assertFalse((out / "page2.md").exists())
            # Security flags check
            invoked = args_log.read_text(encoding="utf-8")
            self.assertNotIn("--dangerously-skip-permissions", invoked)
            self.assertIn("--mode accept-edits", invoked)
            self.assertIn("--sandbox", invoked)


class TestEndToEndPipeline(unittest.TestCase):
    def test_mini_book_phase1_to_final(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "input").mkdir()
            (work / "output").mkdir()
            for p in (1, 2, 3, 4):
                draw_text_page(work / "input" / f"page{p:04d}.jpg", [100, 130], [600, 600])

            (work / "output" / "page0001.md").write_text("@@ *SÁCH THỬ*\n", encoding="utf-8")
            (work / "output" / "page0002.md").write_text(
                "HEADER TEST\n\nĐây là câu đầu{p2-1} chưa\nxong.\n\n===CHÚ-THÍCH-TRANG===\n{p2-1} Giải thích một.\n",
                encoding="utf-8",
            )
            (work / "output" / "page0003.md").write_text(
                "HEADER TEST\n\nTiếp tục đoạn hai.\n",
                encoding="utf-8",
            )
            (work / "output" / "page0004.md").write_text(
                "HEADER TEST\n\nĐoạn ba kết thúc.\n",
                encoding="utf-8",
            )

            self.assertEqual(run_script("helper/check_phase1.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/scan_pages.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/make_filename.py", ["Sách Thử"], cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/renumber_footnotes.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/find_header_footer.py", cwd=work).returncode, 0)
            (work / "output" / "work" / "header_footer_confirmed.txt").write_text("header test\n", encoding="utf-8")
            self.assertEqual(run_script("helper/strip_header_footer.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/join_lines.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/build_final.py", cwd=work).returncode, 0)

            out_txt = (work / "Sách Thử.txt").read_text(encoding="utf-8")
            self.assertNotIn("HEADER TEST", out_txt)
            self.assertIn("Đây là câu đầu{1} chưa xong.", out_txt)
            self.assertIn("Chú thích:\n{1} Giải thích một.", out_txt)

    def test_sample_book_fixture_pipeline(self):
        fixture = ROOT / "tests" / "fixtures" / "sample_book"
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copytree(fixture / "input", work / "input")
            shutil.copytree(fixture / "output", work / "output")

            self.assertEqual(run_script("helper/check_phase1.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/scan_pages.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/make_filename.py", ["Cuốn Sách Mẫu"], cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/renumber_footnotes.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/find_header_footer.py", cwd=work).returncode, 0)
            shutil.copy(
                fixture / "header_footer_confirmed.txt",
                work / "output" / "work" / "header_footer_confirmed.txt",
            )
            self.assertEqual(run_script("helper/strip_header_footer.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/join_lines.py", cwd=work).returncode, 0)
            self.assertEqual(run_script("helper/build_final.py", cwd=work).returncode, 0)

            actual = (work / "Cuốn Sách Mẫu.txt").read_text(encoding="utf-8")
            expected = (fixture / "expected_final.txt").read_text(encoding="utf-8")
            self.assertEqual(actual, expected)

    def test_volumes_fixture_merge(self):
        fixture = ROOT / "tests" / "fixtures" / "volumes"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "merged.txt"
            r = run_script(
                "helper/merge_volumes.py",
                ["--volumes", str(fixture / "tap1.txt"), str(fixture / "tap2.txt"), "--output", str(out)],
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(
                out.read_text(encoding="utf-8"),
                (fixture / "expected_merged.txt").read_text(encoding="utf-8"),
            )


class TestCheckOcr(unittest.TestCase):
    def test_detects_missing_lines_and_empty_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "input").mkdir()
            (work / "output").mkdir()

            # Page 1: matching 8 lines
            ys = [100 + i * 25 for i in range(8)]
            widths = [700] * 8
            draw_text_page(work / "input" / "page0001.jpg", ys, widths)
            (work / "output" / "page0001.md").write_text(
                "\n".join(f"Dong {i} " + ("a" * 50) for i in range(8)) + "\n",
                encoding="utf-8",
            )

            # Page 2: image has 8 lines, OCR dropped 3 lines (5 lines in md)
            draw_text_page(work / "input" / "page0002.jpg", ys, widths)
            (work / "output" / "page0002.md").write_text(
                "\n".join(f"Dong {i} " + ("a" * 50) for i in range(5)) + "\n",
                encoding="utf-8",
            )

            # Page 3: image has 8 lines, OCR returned empty file
            draw_text_page(work / "input" / "page0003.jpg", ys, widths)
            (work / "output" / "page0003.md").write_text("", encoding="utf-8")

            r = run_script("helper/check_ocr.py", ["--workers", "1"], cwd=work)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("nghi lech 2 trang", r.stdout)

            rep = (work / "output" / "work" / "ocr_check_report.txt").read_text(encoding="utf-8")
            self.assertIn("trang 2: anh 8 dong, md 5 dong", rep)
            self.assertIn("trang 3: file md rong nhung anh co 8 dong chu", rep)

            r_strict = run_script("helper/check_ocr.py", ["--workers", "1", "--strict"], cwd=work)
            self.assertEqual(r_strict.returncode, 1)

    def test_all_matching_pages_strict_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "input").mkdir()
            (work / "output").mkdir()
            for p in range(1, 5):
                ys = [100 + i * 25 for i in range(6)]
                widths = [650, 700, 680, 620, 710, 400]
                draw_text_page(work / "input" / f"page{p:04d}.jpg", ys, widths)
                (work / "output" / f"page{p:04d}.md").write_text(
                    "\n".join(f"Dong {i} " + ("a" * (w // 12)) for i, w in enumerate(widths)) + "\n",
                    encoding="utf-8",
                )

            r = run_script("helper/check_ocr.py", ["--workers", "2", "--strict"], cwd=work)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("nghi lech 0 trang", r.stdout)


if __name__ == "__main__":
    unittest.main()
