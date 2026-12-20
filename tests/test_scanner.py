"""Tests for play_audit.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCANNER = os.path.join(ROOT, "skills", "play-policy-audit", "scanner", "play_audit.py")
BAD_SAMPLE = os.path.join(ROOT, "examples", "bad-sample-app")


def scan(path, *extra):
    out = subprocess.run([sys.executable, "-I", SCANNER, path, "--format", "json", *extra],
                         capture_output=True, text=True)
    if out.returncode not in (0, 1):
        raise AssertionError(out.stderr)
    data = json.loads(out.stdout)
    return {f["id"]: f for f in data["findings"]}, data, out.returncode


def write(base, rel, text):
    path = os.path.join(base, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def tiny_elf(align):
    """64-bit little-endian ELF header with one PT_LOAD program header."""
    ehdr = bytearray(64)
    ehdr[0:4] = b"\x7fELF"
    ehdr[4] = 2  # 64-bit
    ehdr[5] = 1  # little endian
    struct.pack_into("<Q", ehdr, 32, 64)          # e_phoff
    struct.pack_into("<HH", ehdr, 54, 56, 1)       # e_phentsize, e_phnum
    phdr = bytearray(56)
    struct.pack_into("<I", phdr, 0, 1)             # PT_LOAD
    struct.pack_into("<Q", phdr, 48, align)        # p_align
    return bytes(ehdr + phdr)


class BadSampleTests(unittest.TestCase):
    def test_bad_sample_findings(self):
        f, data, _ = scan(BAD_SAMPLE, "--as-of", "2026-12-17")
        self.assertEqual(data["kind"], "native")
        for fid in ["TSDK-BELOW-REQUIRED", "BILLING-OLD-PBL", "PERM-SMS-CALLLOG", "ACCOUNT-DELETION-MISSING",
                    "CODE-SELF-UPDATE", "PAY-THIRD-PARTY", "PERM-BG-LOCATION", "PERM-QUERY-ALL-PACKAGES",
                    "PERM-PHOTO-VIDEO", "PERM-USE-EXACT-ALARM", "FGS-GEOFENCING", "PERM-CONTACTS",
                    "META-BRANDS", "META-CLAIMS", "BUILD-NO-R8", "TSDK-NEXT-37"]:
            self.assertIn(fid, f, fid)
        self.assertEqual(f["TSDK-BELOW-REQUIRED"]["bucket"], "now")
        self.assertEqual(f["PERM-CONTACTS"]["bucket"], "soon")
        self.assertEqual(f["TSDK-NEXT-37"]["bucket"], "later")
        self.assertIn("targetSdk 34", f["TSDK-BELOW-REQUIRED"]["title"])

    def test_dates_move_buckets(self):
        # In early 2026 API 35 was the bar, so targetSdk 34 is still below it but contacts rule is "later".
        f, _, _ = scan(BAD_SAMPLE, "--as-of", "2026-01-15")
        self.assertIn("API 35", f["TSDK-BELOW-REQUIRED"]["title"])
        self.assertEqual(f["PERM-CONTACTS"]["bucket"], "later")
        # After Jan 27 2027 the contacts rule is "now".
        f, _, _ = scan(BAD_SAMPLE, "--as-of", "2027-02-01")
        self.assertEqual(f["PERM-CONTACTS"]["bucket"], "now")

    def test_fail_on(self):
        _, _, code = scan(BAD_SAMPLE, "--as-of", "2026-12-17", "--fail-on", "now")
        self.assertEqual(code, 1)


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_clean_native_app(self):
        write(self.tmp, "settings.gradle.kts", 'include(":app")\n')
        write(self.tmp, "app/build.gradle.kts", """
plugins { id("com.android.application") version "8.7.0" }
android { compileSdk = 36
  defaultConfig { targetSdk = 36; minSdk = 24 }
  buildTypes { release { isMinifyEnabled = true } } }
dependencies { implementation("com.android.billingclient:billing-ktx:8.0.0") }
""")
        write(self.tmp, "app/src/main/AndroidManifest.xml", """<manifest xmlns:android="http://schemas.android.com/apk/res/android">
<uses-permission android:name="android.permission.INTERNET"/>
<application><activity android:name=".Main" android:exported="true"><intent-filter>
<action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/>
</intent-filter></activity></application></manifest>""")
        f, _, code = scan(self.tmp, "--as-of", "2026-12-17", "--fail-on", "now")
        self.assertEqual(code, 0, list(f))
        self.assertNotIn("TSDK-BELOW-REQUIRED", f)
        self.assertNotIn("BILLING-OLD-PBL", f)
        self.assertIn("BILLING-PBL-DEPRECATION", f)  # PBL 8 ends Aug 2027
        self.assertEqual(f["BILLING-PBL-DEPRECATION"]["bucket"], "later")

    def test_flutter_project(self):
        write(self.tmp, "pubspec.yaml", "name: demo\ndependencies:\n  flutter:\n    sdk: flutter\n  geolocator: ^13.0.0\n  google_mobile_ads: ^5.0.0\n  in_app_purchase: ^3.2.0\n")
        write(self.tmp, "android/settings.gradle", 'plugins { id "com.android.application" version "8.1.0" apply false }\n')
        write(self.tmp, "android/app/build.gradle", "android { defaultConfig { targetSdkVersion flutter.targetSdkVersion } }\n")
        write(self.tmp, "android/app/src/main/AndroidManifest.xml", """<manifest xmlns:android="http://schemas.android.com/apk/res/android">
<uses-permission android:name="android.permission.ACCESS_BACKGROUND_LOCATION"/>
<application><activity android:name=".MainActivity" android:exported="true"><intent-filter>
<action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/>
</intent-filter></activity></application></manifest>""")
        write(self.tmp, "web/index.html", "<html></html>")
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(data["kind"], "flutter")
        self.assertIn("TSDK-UNRESOLVED", f)
        self.assertIn("16KB-OLD-AGP", f)
        self.assertIn("ADS-SDK", f)
        self.assertIn("BILLING-WRAPPER", f)
        self.assertIn("PERM-BG-LOCATION", f)

    def test_expo_permissions(self):
        write(self.tmp, "package.json", json.dumps({"dependencies": {"expo": "~52.0.0", "react-native": "0.76.0"}}))
        write(self.tmp, "app.json", json.dumps({"expo": {"android": {"permissions": ["READ_CONTACTS", "READ_SMS"]}}}))
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(data["kind"], "expo")
        self.assertIn("PERM-SMS-CALLLOG", f)
        self.assertIn("PERM-CONTACTS", f)
        self.assertIn("TSDK-UNKNOWN", f)

    def test_elf_alignment(self):
        write(self.tmp, "app/build.gradle", "android { defaultConfig { targetSdkVersion 36 } }\n")
        write(self.tmp, "app/src/main/AndroidManifest.xml", '<manifest xmlns:android="http://schemas.android.com/apk/res/android"/>')
        os.makedirs(os.path.join(self.tmp, "app/src/main/jniLibs/arm64-v8a"))
        with open(os.path.join(self.tmp, "app/src/main/jniLibs/arm64-v8a/libold.so"), "wb") as fh:
            fh.write(tiny_elf(4096))
        with open(os.path.join(self.tmp, "app/src/main/jniLibs/arm64-v8a/libnew.so"), "wb") as fh:
            fh.write(tiny_elf(16384))
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertIn("16KB-UNALIGNED-SO", f)
        ev = " ".join(f["16KB-UNALIGNED-SO"]["evidence"])
        self.assertIn("libold.so", ev)
        self.assertNotIn("libnew.so", ev)
        self.assertEqual(f["16KB-UNALIGNED-SO"]["bucket"], "soon")
        f, _, _ = scan(self.tmp, "--as-of", "2027-02-02")
        self.assertEqual(f["16KB-UNALIGNED-SO"]["bucket"], "now")

    def test_not_android(self):
        write(self.tmp, "README.md", "hello")
        out = subprocess.run([sys.executable, "-I", SCANNER, self.tmp], capture_output=True, text=True)
        self.assertEqual(out.returncode, 2)


if __name__ == "__main__":
    unittest.main()
