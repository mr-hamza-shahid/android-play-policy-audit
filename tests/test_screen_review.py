"""Tests for the play-screen-review helper scripts (standard library; Pillow optional)."""
import io
import os
import struct
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "play-screen-review", "scripts")
EXAMPLES = os.path.join(ROOT, "examples", "screens")
sys.path.insert(0, SCRIPTS)

import screen_measure as sm  # noqa: E402
import validate_screen_review as vsr  # noqa: E402

try:
    import PIL  # noqa: F401
    HAVE_PIL = True
except Exception:
    HAVE_PIL = False


def tiny_png(w, h):
    raw = b"".join(b"\x00" + b"\xff\xff\xff" * w for _ in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def tiny_jpeg_header(w, h):
    # SOI, an APP0 segment, then SOF0 with the size: enough for the header reader.
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof0 = b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, h, w, 1) + b"\x01\x11\x00"
    return b"\xff\xd8" + app0 + sof0 + b"\xff\xd9"


class ImageSizeTest(unittest.TestCase):
    def _write(self, data, suffix):
        fd, path = tempfile.mkstemp(suffix=suffix)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        self.addCleanup(os.remove, path)
        return path

    def test_png(self):
        self.assertEqual(sm.image_size(self._write(tiny_png(7, 5), ".png")), (7, 5))

    def test_jpeg(self):
        self.assertEqual(sm.image_size(self._write(tiny_jpeg_header(1080, 2340), ".jpg")), (1080, 2340))

    def test_gif(self):
        self.assertEqual(sm.image_size(self._write(b"GIF89a" + struct.pack("<HH", 40, 30) + b"\x00" * 10, ".gif")), (40, 30))

    def test_unknown(self):
        with self.assertRaises(ValueError):
            sm.image_size(self._write(b"not an image at all, really", ".bin"))

    def test_examples(self):
        for name in ("bad-paywall.png", "bad-ads.png", "good-paywall.png"):
            self.assertEqual(sm.image_size(os.path.join(EXAMPLES, name)), (1080, 2340))


class GeometryTest(unittest.TestCase):
    SIZE = (1000, 2000)

    def test_percent_boxes(self):
        name, box = sm.parse_box("ad=0,90%,100%,5%", self.SIZE)
        self.assertEqual(name, "ad")
        self.assertEqual(box, (0.0, 1800.0, 1000.0, 100.0))

    def test_bad_box(self):
        with self.assertRaises(ValueError):
            sm.parse_box("0,0,10,10", self.SIZE)
        with self.assertRaises(ValueError):
            sm.parse_box("x=0,0,0,10", self.SIZE)

    def test_overlap_and_gap(self):
        self.assertEqual(sm.intersect((0, 0, 10, 10), (5, 5, 10, 10)), 25)
        self.assertEqual(sm.intersect((0, 0, 10, 10), (20, 20, 5, 5)), 0)
        self.assertEqual(sm.gap((0, 0, 10, 10), (13, 14, 5, 5)), 5.0)
        self.assertEqual(sm.gap((0, 0, 10, 10), (10, 0, 5, 5)), 0)

    def test_contrast(self):
        self.assertAlmostEqual(sm.contrast((0, 0, 0), (255, 255, 255)), 21.0, places=1)
        self.assertAlmostEqual(sm.contrast(sm.hex_rgb("#777"), sm.hex_rgb("#FFFFFF")), 4.48, places=1)

    def _checks(self, r):
        return {s["check"] for s in r["signals"]}

    def test_banner_over_content_and_near_nav(self):
        ads = [sm.parse_box("banner=0,1700,1000,150", self.SIZE)]
        content = [sm.parse_box("feed=0,200,1000,1600", self.SIZE)]
        controls = [sm.parse_box("nav=0,1850,1000,150", self.SIZE)]
        r = sm.analyse(self.SIZE, ads, content, controls, [], [], 400)
        checks = self._checks(r)
        self.assertIn("AD-OVERLAP", checks)
        self.assertIn("AD-NEAR-CONTROL", checks)
        self.assertNotIn("AD-COVERS-CONTROLS", checks)

    def test_well_placed_banner_is_quiet(self):
        ads = [sm.parse_box("banner=0,200,1000,130", self.SIZE)]
        content = [sm.parse_box("feed=0,400,1000,1300", self.SIZE)]
        controls = [sm.parse_box("nav=0,1850,1000,150", self.SIZE)]
        r = sm.analyse(self.SIZE, ads, content, controls, [], [], 400)
        self.assertEqual(r["signals"], [])

    def test_fullscreen_ad_not_counted_as_share_or_near(self):
        ads = [sm.parse_box("interstitial=0,0,1000,2000", self.SIZE)]
        controls = [sm.parse_box("close_x=940,20,40,40", self.SIZE)]
        r = sm.analyse(self.SIZE, ads, [], controls, [], [], 400, fullscreen_ads={"interstitial"})
        checks = self._checks(r)
        self.assertNotIn("AD-ADS-OUTWEIGH", checks)
        self.assertNotIn("AD-NEAR-CONTROL", checks)
        self.assertIn("AD-COVERS-CONTROLS", checks)  # the close button sits on the ad itself
        self.assertIn("PW-DISMISS / INT-NO-DISMISS", checks)  # 16dp close button

    def test_fine_print_and_contrast(self):
        texts = [sm.parse_box("price=0,500,800,100", self.SIZE), sm.parse_box("terms=0,1900,800,30", self.SIZE)]
        r = sm.analyse(self.SIZE, [], [], [], texts, [("terms", sm.hex_rgb("#CCCCCC"), sm.hex_rgb("#FFFFFF"))], 400,
                       main_text="price")
        checks = self._checks(r)
        self.assertIn("PW-TRIAL-EMPHASIS / PW-MONTHLY-BREAKDOWN", checks)
        self.assertIn("PW-TRIAL-EMPHASIS / legibility", checks)

    def test_cli_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            sm.main(["--size", "1080x2340", "--ad", "b=0,2000,1080,170", "--control", "nav=0,2170,1080,170", "--json"])
        self.assertIn('"AD-NEAR-CONTROL"', buf.getvalue())


@unittest.skipUnless(HAVE_PIL, "Pillow not installed")
class SampleScreensTest(unittest.TestCase):
    def test_bad_paywall_fine_print_is_hidden(self):
        img = os.path.join(EXAMPLES, "bad-paywall.png")
        size = sm.image_size(img)
        r = sm.analyse(size, [], [], [], [sm.parse_box("fine_print=200,2100,680,30", size)], [], 411, image=img)
        self.assertLess(r["texts"][0]["contrast"], 3.0)

    def test_good_paywall_terms_readable(self):
        img = os.path.join(EXAMPLES, "good-paywall.png")
        size = sm.image_size(img)
        r = sm.analyse(size, [], [], [], [sm.parse_box("renew_terms=200,1230,680,50", size)], [], 411, image=img)
        self.assertGreater(r["texts"][0]["contrast"], 4.5)


class ValidatorTest(unittest.TestCase):
    GOOD = """# Play screen review: x

**Verdict: Violation.** reason

> It is not Google's decision.

**Screen:** paywall

## 🔴 Violations

### `PW-RENEW` Missing renewal
- **Where:** bottom
- **What I see:** nothing
- **Why:** rule
- **Fix:** add it
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9900533

## 🟠 Potential issues

None.

## ❓ Can't tell from the image

None.

## ✅ Checked and OK

- `PW-PRICE`: shown.
"""

    def test_good(self):
        self.assertEqual(vsr.check(self.GOOD), [])

    def test_missing_fields(self):
        bad = self.GOOD.replace("- **Fix:** add it\n", "").replace("**Screen:** paywall", "")
        problems = vsr.check(bad)
        self.assertTrue(any("Fix" in p for p in problems))
        self.assertTrue(any("Screen" in p for p in problems))

    def test_verdict_must_match_findings(self):
        self.assertTrue(vsr.check(self.GOOD.replace("Verdict: Violation", "Verdict: Looks OK")))
        no_findings = self.GOOD.split("### `PW-RENEW`")[0] + "None.\n\n## 🟠 Potential issues\n\nNone.\n\n## ❓ Can't tell from the image\n\nNone.\n\n## ✅ Checked and OK\n\nNone.\n"
        self.assertTrue(vsr.check(no_findings))
        self.assertEqual(vsr.check(no_findings.replace("Verdict: Violation", "Verdict: Looks OK")), [])

    def test_examples_pass(self):
        for name in sorted(os.listdir(EXAMPLES)):
            if name.startswith("review-") and name.endswith(".md"):
                with open(os.path.join(EXAMPLES, name), encoding="utf-8") as f:
                    self.assertEqual(vsr.check(f.read()), [], name)


class ChecklistTest(unittest.TestCase):
    def test_every_id_has_level_and_source(self):
        path = os.path.join(ROOT, "skills", "play-screen-review", "rules", "checklist.md")
        with open(path, encoding="utf-8") as f:
            rows = [l for l in f if l.startswith("| ") and not l.startswith("| Id") and not l.startswith("|---")]
        self.assertGreater(len(rows), 40)
        ids = set()
        for row in rows:
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            self.assertNotIn(cells[0], ids, "duplicate id %s" % cells[0])
            ids.add(cells[0])
            joined = " ".join(cells)
            self.assertRegex(joined, r"VIOLATION|POTENTIAL ISSUE|CAN'T TELL|SOON", cells[0])
            self.assertRegex(cells[-1], r"S\d", cells[0])


if __name__ == "__main__":
    unittest.main()
