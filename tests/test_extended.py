"""Tests for the built-app reader, merged manifests, new checks and output formats.
Run: python3 -m unittest discover -s tests"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_scanner import ROOT, SCANNER, scan, write, tiny_elf  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "skills", "play-policy-audit", "scanner"))
import artifact  # noqa: E402

ANDROID = "http://schemas.android.com/apk/res/android"
GRADLE = """plugins { id 'com.android.application' }
android { namespace 'com.example.t'; compileSdk 36
  defaultConfig { applicationId 'com.example.t'; minSdk 24; targetSdk 36 }
  buildTypes { release { minifyEnabled true } } }
"""
MANIFEST = """<manifest xmlns:android="http://schemas.android.com/apk/res/android"
  xmlns:tools="http://schemas.android.com/tools">
%s
  <application android:label="T">
    <activity android:name=".Main" android:exported="true">
      <intent-filter><action android:name="android.intent.action.MAIN"/>
      <category android:name="android.intent.category.LAUNCHER"/></intent-filter>
    </activity>
  </application>
</manifest>
"""


# ------------------------------------------------------------------ synthetic encoders

def axml(tree):
    """Encode (name, {(ns, attr): (type, value)}, [children]) as Android binary XML."""
    strings = []

    def sid(s):
        if s not in strings:
            strings.append(s)
        return strings.index(s)

    def walk(node):
        name, attrs, kids = node
        sid(name)
        for (ns, a), (t, v) in attrs.items():
            sid(ns); sid(a)
            if t == "str":
                sid(v)
        for k in kids:
            walk(k)
    sid("")
    walk(tree)
    body = b""
    offsets = []
    for s in strings:
        offsets.append(len(body))
        enc = s.encode("utf-16-le")
        body += struct.pack("<H", len(s)) + enc + b"\x00\x00"
    while len(body) % 4:
        body += b"\x00"
    start = 28 + 4 * len(strings)
    pool = struct.pack("<HHIIIIII", 0x0001, 28, start + len(body), len(strings), 0, 0, start, 0)
    pool += struct.pack("<%dI" % len(strings), *offsets) + body
    chunks = []

    def emit(node):
        name, attrs, kids = node
        recs = b""
        for (ns, a), (t, v) in attrs.items():
            if t == "str":
                recs += struct.pack("<iiiHBBI", sid(ns) if ns else -1, sid(a), sid(v), 8, 0, 0x03, sid(v))
            elif t == "int":
                recs += struct.pack("<iiiHBBI", sid(ns) if ns else -1, sid(a), -1, 8, 0, 0x10, v & 0xFFFFFFFF)
            elif t == "bool":
                recs += struct.pack("<iiiHBBI", sid(ns) if ns else -1, sid(a), -1, 8, 0, 0x12, 0xFFFFFFFF if v else 0)
        ext = struct.pack("<iiHHHHHH", -1, sid(name), 20, 20, len(attrs), 0, 0, 0)
        chunks.append(struct.pack("<HHIii", 0x0102, 16, 16 + len(ext) + len(recs), 1, -1) + ext + recs)
        for k in kids:
            emit(k)
        chunks.append(struct.pack("<HHIiiii", 0x0103, 16, 24, 1, -1, -1, sid(name)))
    emit(tree)
    rest = pool + b"".join(chunks)
    return struct.pack("<HHI", 0x0003, 8, 8 + len(rest)) + rest


def _v(n):
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out += bytes([b | 0x80])
        else:
            return out + bytes([b])


def _f(num, payload):
    return _v(num << 3 | 2) + _v(len(payload)) + payload


def pbxml(tree):
    """Encode (name, {(uri, attr): str|int}, [children]) as aapt2 protobuf XmlNode."""
    def el(node):
        name, attrs, kids = node
        b = _f(3, name.encode())
        for (uri, a), v in attrs.items():
            ab = (_f(1, uri.encode()) if uri else b"") + _f(2, a.encode())
            if isinstance(v, int):
                prim = _v(6 << 3 | 0) + _v(v)
                ab += _f(6, _f(7, prim))
            else:
                ab += _f(3, v.encode())
            b += _f(4, ab)
        for k in kids:
            b += _f(5, _f(1, el(k)))
        return b
    return _f(1, el(tree))


def project(tmp, manifest_body="", gradle=GRADLE):
    write(tmp, "settings.gradle", "include ':app'\n")
    write(tmp, "app/build.gradle", gradle)
    write(tmp, "app/src/main/AndroidManifest.xml", MANIFEST % manifest_body)
    return tmp


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_axml_decoder(self):
        data = axml(("manifest", {("", "package"): ("str", "com.x")}, [
            ("uses-sdk", {(ANDROID, "targetSdkVersion"): ("int", 33)}, []),
            ("application", {(ANDROID, "testOnly"): ("bool", True)}, []),
        ]))
        root = artifact.axml_to_element(data)
        self.assertEqual(root.get("package"), "com.x")
        self.assertEqual(root.find("uses-sdk").get("{%s}targetSdkVersion" % ANDROID), "33")
        self.assertEqual(root.find("application").get("{%s}testOnly" % ANDROID), "true")

    def test_pbxml_decoder(self):
        data = pbxml(("manifest", {}, [("uses-sdk", {(ANDROID, "targetSdkVersion"): 35}, []),
                                       ("service", {(ANDROID, "foregroundServiceType"): 0x8}, [])]))
        root = artifact.pbxml_to_element(data)
        self.assertEqual(root.find("uses-sdk").get("{%s}targetSdkVersion" % ANDROID), "35")
        self.assertEqual(root.find("service").get("{%s}foregroundServiceType" % ANDROID), "location")

    def test_apk_artifact(self):
        project(self.tmp)
        apk = os.path.join(self.tmp, "app-release.apk")
        man = axml(("manifest", {}, [
            ("uses-sdk", {(ANDROID, "minSdkVersion"): ("int", 24), (ANDROID, "targetSdkVersion"): ("int", 33)}, []),
            ("uses-permission", {(ANDROID, "name"): ("str", "android.permission.READ_SMS")}, []),
            ("application", {(ANDROID, "testOnly"): ("bool", True)}, []),
        ]))
        with zipfile.ZipFile(apk, "w") as z:
            z.writestr("AndroidManifest.xml", man)
            z.writestr("lib/armeabi-v7a/libfoo.so", b"\x7fELF\x01\x01" + b"\0" * 60)
            z.writestr("classes.dex", b"dex\n035\0")
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17", "--artifact", apk)
        self.assertEqual(data["manifest_source"], "artifact")
        self.assertIn("MANIFEST-TEST-ONLY", f)
        self.assertIn("NATIVE-NO-64BIT", f)
        self.assertIn("PERM-SMS-CALLLOG", f)
        self.assertIn("TSDK-BELOW-REQUIRED", f, "built targetSdk 33 should win over Gradle's 36")
        self.assertEqual(data["verdict"], "Not ready")

    def test_aab_artifact(self):
        project(self.tmp)
        aab = os.path.join(self.tmp, "app-release.aab")
        man = pbxml(("manifest", {}, [
            ("uses-sdk", {(ANDROID, "minSdkVersion"): 24, (ANDROID, "targetSdkVersion"): 36}, []),
            ("application", {}, [("meta-data", {(ANDROID, "name"): "com.google.android.play.billingclient.version",
                                                (ANDROID, "value"): "6.2.1"}, [])]),
        ]))
        with zipfile.ZipFile(aab, "w") as z:
            z.writestr("base/manifest/AndroidManifest.xml", man)
            z.writestr("base/lib/arm64-v8a/libx.so", tiny_elf(4096))
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17", "--artifact", aab)
        self.assertEqual(data["manifest_source"], "artifact")
        self.assertIn("BILLING-OLD-PBL", f)
        self.assertIn("16KB-UNALIGNED-SO", f)
        self.assertNotIn("TSDK-BELOW-REQUIRED", f)


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_tools_remove_drops_permission(self):
        project(self.tmp, '<uses-permission android:name="android.permission.QUERY_ALL_PACKAGES" tools:node="remove"/>')
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertNotIn("PERM-QUERY-ALL-PACKAGES", f)
        self.assertNotIn("android.permission.QUERY_ALL_PACKAGES", data["permissions"])

    def test_merged_manifest_is_preferred(self):
        project(self.tmp)
        write(self.tmp, "app/build/intermediates/merged_manifests/release/processReleaseManifest/AndroidManifest.xml",
              MANIFEST % '<uses-permission android:name="android.permission.QUERY_ALL_PACKAGES"/>')
        write(self.tmp, "app/build/intermediates/merged_manifests/debug/processDebugManifest/AndroidManifest.xml",
              MANIFEST % '<uses-permission android:name="android.permission.READ_SMS"/>')
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(data["manifest_source"], "merged")
        self.assertIn("PERM-QUERY-ALL-PACKAGES", f)
        self.assertNotIn("PERM-SMS-CALLLOG", f, "debug manifests must be ignored")
        self.assertNotIn("MERGED-PERMISSIONS", f)

    def test_exported_and_large_screen(self):
        body = ""
        m = MANIFEST.replace('<activity android:name=".Main" android:exported="true">',
                             '<activity android:name=".Main" android:screenOrientation="portrait">')
        write(self.tmp, "settings.gradle", "")
        write(self.tmp, "app/build.gradle", GRADLE)
        write(self.tmp, "app/src/main/AndroidManifest.xml", m % body)
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertIn("MANIFEST-EXPORTED-MISSING", f)
        self.assertIn("QUALITY-LARGE-SCREEN", f)


class SignalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = project(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_secret_is_found_but_not_printed(self):
        key = "sk_live_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
        write(self.tmp, "app/src/main/java/com/example/t/Pay.kt", 'const val KEY = "%s"\n' % key)
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertIn("SECURITY-SECRETS", f)
        self.assertNotIn(key, json.dumps(f["SECURITY-SECRETS"]))

    def test_listing_limits(self):
        write(self.tmp, "fastlane/metadata/android/en-US/title.txt", "A" * 40)
        write(self.tmp, "fastlane/metadata/android/en-US/short_description.txt", "Short")
        write(self.tmp, "fastlane/metadata/android/en-US/images/phoneScreenshots/1.png", "x")
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertIn("META-LENGTH", f)
        self.assertIn("META-SCREENSHOTS", f)

    def test_restore_credentials(self):
        write(self.tmp, "app/src/main/java/com/example/t/Login.kt",
              "fun go() { FirebaseAuth.getInstance().signInWithEmailAndPassword(a, b) }\n")
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertIn("QUALITY-RESTORE-CREDENTIALS", f)
        self.assertEqual(f["QUALITY-RESTORE-CREDENTIALS"]["bucket"], "soon")
        write(self.tmp, "app/src/main/java/com/example/t/Restore.kt", "val r = CreateRestoreCredentialRequest(json)\n")
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertNotIn("QUALITY-RESTORE-CREDENTIALS", f)

    def test_review_mode_is_verify_only(self):
        write(self.tmp, "app/src/main/java/com/example/t/Flags.kt", "if (remote.getBoolean(\"is_review_mode\")) hidePaywall()\n")
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(f["DECEPTIVE-REVIEW-MODE"]["bucket"], "verify")


class OutputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = project(tempfile.mkdtemp(), '<uses-permission android:name="android.permission.READ_CONTACTS"/>'
                                               '<uses-permission android:name="android.permission.QUERY_ALL_PACKAGES"/>')

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_release_date_moves_deadlines(self):
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(f["PERM-CONTACTS"]["bucket"], "soon")
        f, data, _ = scan(self.tmp, "--release-date", "2027-03-01")
        self.assertEqual(f["PERM-CONTACTS"]["bucket"], "now")
        self.assertTrue(data["release_date"])

    def test_ignore_config(self):
        write(self.tmp, ".play-audit.json", json.dumps({"ignore": [{"id": "PERM-QUERY-ALL-PACKAGES", "reason": "launcher app, declaration approved"}]}))
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertNotIn("PERM-QUERY-ALL-PACKAGES", f)
        self.assertEqual(data["ignored"][0]["reason"], "launcher app, declaration approved")
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17", "--ignore", "PERM-CONTACTS")
        self.assertNotIn("PERM-CONTACTS", f)

    def test_sarif(self):
        out = subprocess.run([sys.executable, "-I", SCANNER, self.tmp, "--as-of", "2026-12-17", "--format", "sarif"],
                             capture_output=True, text=True)
        sarif = json.loads(out.stdout)
        self.assertEqual(sarif["version"], "2.1.0")
        ids = {r["ruleId"] for r in sarif["runs"][0]["results"]}
        self.assertIn("PERM-QUERY-ALL-PACKAGES", ids)
        locs = [r for r in sarif["runs"][0]["results"] if r.get("locations")]
        self.assertTrue(locs, "manifest findings should carry a file location")

    def test_data_safety_and_declarations(self):
        ds = os.path.join(self.tmp, "ds.md")
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17", "--data-safety", ds)
        with open(ds, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("| Contacts | Contacts |", text)
        self.assertIn("QUERY_ALL_PACKAGES declaration", data["declarations_needed"])
        md = subprocess.run([sys.executable, "-I", SCANNER, self.tmp, "--as-of", "2026-12-17"], capture_output=True, text=True).stdout
        self.assertIn("**Verdict:", md)
        self.assertIn("Play Console declarations you'll need", md)


class FrameworkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_cordova_target_sdk(self):
        write(self.tmp, "config.xml", '<?xml version="1.0"?><widget id="com.x" xmlns="http://www.w3.org/ns/widgets">'
              '<platform name="android"><preference name="android-targetSdkVersion" value="34"/></platform></widget>')
        write(self.tmp, "package.json", '{"dependencies": {"cordova-android": "13.0.0"}}')
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(data["kind"], "cordova")
        self.assertIn("TSDK-BELOW-REQUIRED", f)

    def test_unity_automatic_target(self):
        write(self.tmp, "ProjectSettings/ProjectSettings.asset", "PlayerSettings:\n  AndroidMinSdkVersion: 24\n  AndroidTargetSdkVersion: 0\n")
        write(self.tmp, "Assets/Plugins/Android/AndroidManifest.xml", MANIFEST % "")
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(data["kind"], "unity")
        self.assertNotIn("TSDK-BELOW-REQUIRED", f)

    def test_capacitor_project(self):
        write(self.tmp, "capacitor.config.json", '{"appId": "com.x", "appName": "X", "webDir": "dist"}')
        write(self.tmp, "package.json", '{"dependencies": {"@capacitor/core": "7.0.0", "@capacitor/android": "7.0.0"}}')
        project(os.path.join(self.tmp, "android"))
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(data["kind"], "capacitor")
        self.assertNotIn("TSDK-BELOW-REQUIRED", f)


if __name__ == "__main__":
    unittest.main()
