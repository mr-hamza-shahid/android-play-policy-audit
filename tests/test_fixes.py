"""Regression tests for over-reporting found when auditing a real app.
Run: python3 -m unittest discover -s tests"""
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_scanner import scan, write  # noqa: E402
from test_extended import MANIFEST, project  # noqa: E402

AD_ID = "com.google.android.gms.permission.AD_ID"
MERGED = "app/build/intermediates/merged_manifests/%s/process%sManifest/AndroidManifest.xml"
FIREBASE_GRADLE = """plugins { id 'com.android.application' }
android { namespace 'com.example.t'; compileSdk 36
  defaultConfig { applicationId 'com.example.t'; minSdk 24; targetSdk 36 } }
dependencies { implementation 'com.google.firebase:firebase-analytics:22.1.0' }
"""


def age(path, seconds):
    t = time.time() - seconds
    os.utime(path, (t, t))


class StaleMergedManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_old_merged_manifest_is_skipped(self):
        project(self.tmp)
        old = write(self.tmp, MERGED % ("release", "Release"),
                    MANIFEST % '<uses-permission android:name="android.permission.QUERY_ALL_PACKAGES"/>')
        age(old, 3600)
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(data["manifest_source"], "source")
        self.assertNotIn("PERM-QUERY-ALL-PACKAGES", f)
        self.assertIn("MERGED-STALE", f)

    def test_non_shipping_variants_and_copies_are_ignored(self):
        project(self.tmp)
        write(self.tmp, MERGED % ("release", "Release"), MANIFEST % "")
        write(self.tmp, "app/build/intermediates/merged_manifest/release/processReleaseMainManifest/AndroidManifest.xml", MANIFEST % "")
        write(self.tmp, MERGED % ("nonMinifiedRelease", "NonMinifiedRelease"),
              MANIFEST % '<uses-permission android:name="android.permission.READ_SMS"/>')
        write(self.tmp, MERGED % ("benchmarkRelease", "BenchmarkRelease"),
              MANIFEST % '<uses-permission android:name="android.permission.READ_SMS"/>')
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertEqual(data["manifest_source"], "merged")
        self.assertNotIn("PERM-SMS-CALLLOG", f)

    def test_source_removal_beats_merged_manifest(self):
        project(self.tmp, '<uses-permission android:name="android.permission.QUERY_ALL_PACKAGES" tools:node="remove"/>')
        write(self.tmp, MERGED % ("release", "Release"),
              MANIFEST % '<uses-permission android:name="android.permission.QUERY_ALL_PACKAGES"/>')
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertNotIn("PERM-QUERY-ALL-PACKAGES", f)
        self.assertNotIn("android.permission.QUERY_ALL_PACKAGES", data["permissions"])


class AdvertisingIdTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_removed_ad_id_says_no_and_no_contains_ads(self):
        body = ('<uses-permission android:name="%s" tools:node="remove"/>\n'
                '<meta-data android:name="google_analytics_adid_collection_enabled" android:value="false"/>' % AD_ID)
        project(self.tmp, body, FIREBASE_GRADLE)
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        ad = f["CONSOLE-AD-ID"]
        self.assertEqual(ad["bucket"], "verify")
        self.assertIn("'No'", ad["fix"])
        self.assertNotIn("Answer 'Yes'", ad["fix"])
        self.assertNotIn("'Contains ads' declaration", data["declarations_needed"])
        self.assertIn("Advertising ID declaration", data["declarations_needed"])

    def test_firebase_without_removal_still_asks_to_declare(self):
        project(self.tmp, "", FIREBASE_GRADLE)
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertIn("Answer 'Yes'", f["CONSOLE-AD-ID"]["fix"])
        self.assertNotIn("'Contains ads' declaration", data["declarations_needed"])

    def test_ads_sdk_needs_contains_ads(self):
        gradle = FIREBASE_GRADLE.replace("firebase-analytics:22.1.0", "play-services-ads:23.6.0")
        project(self.tmp, '<uses-permission android:name="%s" tools:node="remove"/>' % AD_ID, gradle)
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertIn("'Contains ads' declaration", data["declarations_needed"])
        self.assertNotIn("Advertising ID removed", f["CONSOLE-AD-ID"]["title"])


class HealthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_health_connect_is_a_declaration_with_line_evidence(self):
        project(self.tmp, '<uses-permission android:name="android.permission.health.READ_STEPS"/>')
        f, data, _ = scan(self.tmp, "--as-of", "2026-12-17")
        h = f["PERM-HEALTH"]
        self.assertEqual(h["bucket"], "verify")
        self.assertTrue(all("AndroidManifest.xml:" in e for e in h["evidence"]), h["evidence"])
        self.assertNotEqual(data["verdict"], "Not ready")


class ConventionPluginTargetSdkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _project(self, target):
        gradle = "plugins { id 'com.android.application' }\nandroid { namespace 'com.example.t' }\n"
        project(self.tmp, "", gradle)
        write(self.tmp, "build-logic/convention/build.gradle.kts", "plugins { `kotlin-dsl` }\n")
        write(self.tmp, "build-logic/convention/src/main/kotlin/AndroidApplicationConventionPlugin.kt",
              "class AndroidApplicationConventionPlugin {\n  fun apply() {\n"
              "    defaultConfig.targetSdk = %d\n    testOptions.targetSdk = 99\n    lint.targetSdk = 99\n  }\n}\n" % target)

    def test_target_sdk_in_build_logic_is_found(self):
        self._project(36)
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertNotIn("TSDK-UNKNOWN", f)
        self.assertNotIn("TSDK-BELOW-REQUIRED", f)

    def test_low_target_sdk_in_build_logic_is_flagged(self):
        self._project(34)
        f, _, _ = scan(self.tmp, "--as-of", "2026-12-17")
        self.assertIn("TSDK-BELOW-REQUIRED", f)
        self.assertIn("build-logic", f["TSDK-BELOW-REQUIRED"]["evidence"][0])


if __name__ == "__main__":
    unittest.main()
