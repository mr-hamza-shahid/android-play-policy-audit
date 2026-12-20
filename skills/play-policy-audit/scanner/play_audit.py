#!/usr/bin/env python3
"""
play_audit.py - static Google Play policy pre-check for Android projects.

Works on native Android (Kotlin/Java), Flutter, React Native and Expo projects.
Python 3.8+ standard library only. It never modifies the project.

Usage:
  python3 play_audit.py [PROJECT_DIR] [--format md|json] [--out FILE]
                        [--as-of YYYY-MM-DD] [--soon-days 180] [--fail-on now|soon|never]

The scanner finds *signals*. Many findings are "check" items: they say a policy
applies and what to prove, not that the app is definitely in violation. An AI agent
(see ../SKILL.md) or a human should confirm each one against the code and Play Console.
"""

import argparse
import datetime as dt
import json
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import artifact as artifact_reader  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "deadlines.json")

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
TOOLS_NS = "{http://schemas.android.com/tools}"
SKIP_DIRS = {
    "build", ".gradle", ".git", ".idea", "node_modules", ".dart_tool", "Pods",
    ".cxx", ".externalNativeBuild", "intermediates", ".fvm", ".venv", "venv",
    "__pycache__", "play-policy-audit",
}
SKIP_TOP = {"ios", "macos", "windows", "linux", "web"}            # Flutter / RN platform folders
ADS_SDKS = ("play-services-ads", "google_mobile_ads", "react-native-google-mobile-ads", "applovin", "unity3d.ads",
            "unity-ads", "audience-network", "facebook_audience", "ironsource", "mintegral", "vungle", "liftoff",
            "pangle", "bytedance", "inmobi", "chartboost", "yandex.mobile.ads", "admob")
# Release-like build variants that never ship to Play (baseline profile and benchmark plugins).
NON_SHIPPING_VARIANTS = ("benchmark", "nonminified", "baselineprofile")
SKIP_UNDER_SRC = {"test", "androidTest", "testDebug", "testRelease", "debug", "sharedTest"}
CODE_EXT = (".kt", ".java", ".dart", ".js", ".jsx", ".ts", ".tsx")
MAX_FILE_BYTES = 1_500_000
SECRET_EXT = (".json", ".properties", ".env", ".xml", ".yaml", ".yml", ".kt", ".java", ".dart", ".js", ".ts", ".gradle", ".kts")
SECRET_SKIP = {"package-lock.json", "yarn.lock", "pubspec.lock", "Podfile.lock", "google-services.json"}

# Dependencies known to merge permissions into the release manifest even though the
# app's own manifest never lists them. Shown when no merged manifest or artifact was read.
MAY_ADD_PERMISSIONS = {
    "play-services-ads": ["com.google.android.gms.permission.AD_ID", "android.permission.INTERNET", "android.permission.ACCESS_NETWORK_STATE"],
    "google_mobile_ads": ["com.google.android.gms.permission.AD_ID"],
    "react-native-google-mobile-ads": ["com.google.android.gms.permission.AD_ID"],
    "play-services-measurement": ["com.google.android.gms.permission.AD_ID"],
    "firebase-analytics": ["com.google.android.gms.permission.AD_ID"],
    "firebase_analytics": ["com.google.android.gms.permission.AD_ID"],
    "@react-native-firebase/analytics": ["com.google.android.gms.permission.AD_ID"],
    "firebase-messaging": ["android.permission.POST_NOTIFICATIONS", "android.permission.WAKE_LOCK"],
    "firebase_messaging": ["android.permission.POST_NOTIFICATIONS", "android.permission.WAKE_LOCK"],
    "androidx.work:work-runtime": ["android.permission.WAKE_LOCK", "android.permission.RECEIVE_BOOT_COMPLETED", "android.permission.FOREGROUND_SERVICE"],
}

POLICY = {
    "target": "https://support.google.com/googleplay/android-developer/answer/11926878",
    "permissions": "https://support.google.com/googleplay/android-developer/answer/9888170",
    "sms": "https://support.google.com/googleplay/android-developer/answer/10208820",
    "location": "https://support.google.com/googleplay/android-developer/answer/9799150",
    "qap": "https://support.google.com/googleplay/android-developer/answer/10158779",
    "storage": "https://support.google.com/googleplay/android-developer/answer/10467955",
    "media": "https://support.google.com/googleplay/android-developer/answer/14115180",
    "fgs": "https://support.google.com/googleplay/android-developer/answer/13392821",
    "exact_alarm": "https://support.google.com/googleplay/android-developer/answer/9888170",
    "accessibility": "https://support.google.com/googleplay/android-developer/answer/10964491",
    "vpn": "https://support.google.com/googleplay/android-developer/answer/9888170",
    "install": "https://support.google.com/googleplay/android-developer/answer/12085295",
    "health": "https://support.google.com/googleplay/android-developer/answer/12991134",
    "account_deletion": "https://support.google.com/googleplay/android-developer/answer/13327111",
    "data_safety": "https://support.google.com/googleplay/android-developer/answer/10787469",
    "user_data": "https://support.google.com/googleplay/android-developer/answer/10144311",
    "payments": "https://support.google.com/googleplay/android-developer/answer/9858738",
    "billing_deprecation": "https://developer.android.com/google/play/billing/deprecation-faq",
    "ads": "https://support.google.com/googleplay/android-developer/answer/9857753",
    "families": "https://support.google.com/googleplay/android-developer/answer/9893335",
    "ad_id": "https://support.google.com/googleplay/android-developer/answer/6048248",
    "device_abuse": "https://support.google.com/googleplay/android-developer/answer/9888379",
    "ai_content": "https://support.google.com/googleplay/android-developer/answer/14094294",
    "page_size": "https://developer.android.com/guide/practices/page-sizes",
    "deadlines": "https://support.google.com/googleplay/android-developer/table/12921780",
    "impersonation": "https://support.google.com/googleplay/android-developer/answer/9888374",
    "metadata": "https://support.google.com/googleplay/android-developer/answer/9898842",
    "policy_center": "https://play.google/developer-content-policy/",
}


# --------------------------------------------------------------------------- helpers

def parse_date(s):
    return dt.date.fromisoformat(s)


def rel(root, path):
    try:
        return os.path.relpath(path, root)
    except ValueError:
        return path


def read_text(path):
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return ""
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def walk(root):
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        at_top = os.path.abspath(dirpath) == root
        under_src = os.path.basename(dirpath) == "src"
        dirnames[:] = [d for d in dirnames
                       if d not in SKIP_DIRS and not d.startswith(".")
                       and not (at_top and d in SKIP_TOP)
                       and not (under_src and d in SKIP_UNDER_SRC)]
        for name in filenames:
            yield os.path.join(dirpath, name)


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def version_tuple(v):
    parts = re.findall(r"\d+", v or "")
    return tuple(int(p) for p in parts[:3]) if parts else ()


class Finding:
    ORDER = {"now": 0, "soon": 1, "later": 2}
    RISK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}

    def __init__(self, fid, title, area, timing, risk, certainty, why, fix,
                 policy, evidence=None, deadline=None):
        self.id = fid
        self.title = title
        self.area = area
        self.timing = timing          # now | soon | later | verify (a declaration or Console check, whatever the risk)
        self.risk = risk              # critical | high | medium | low | info
        self.certainty = certainty    # confirmed | likely | check
        self.why = why
        self.fix = fix
        self.policy = policy
        seen = []
        for e in evidence or []:
            if e and e not in seen:
                seen.append(e)
        self.evidence = seen
        self.deadline = deadline

    @property
    def bucket(self):
        if self.timing == "soon":
            return "soon"
        if self.timing == "later":
            return "later"
        if self.timing == "verify":
            return "verify"
        if self.risk in ("low", "info"):
            return "advisory"
        if self.certainty == "check" and self.risk == "medium":
            return "verify"
        return "now"

    def to_dict(self):
        d = dict(self.__dict__)
        d["bucket"] = self.bucket
        return d


# --------------------------------------------------------------------------- project model

class Project:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.kind = "native"
        self.manifests = []        # (path, ElementTree root)
        self.gradle_files = []     # (path, text)
        self.toml_text = ""
        self.toml_files = []       # (path, text) gradle/libs.versions.toml
        self.props_text = ""
        self.code_files = []       # (path, text)
        self.string_files = []     # (path, text)  strings.xml / arb / json i18n
        self.so_files = []
        self.native_build = []     # CMakeLists.txt / Android.mk
        self.pubspec = ""
        self.pubspec_lock = ""
        self.package_json = {}
        self.app_json = {}
        self.metadata_files = []   # fastlane / store listing text
        self.permissions = {}      # name -> [evidence]
        self.removed_permissions = {}  # name -> evidence (tools:node="remove" / Expo blockedPermissions)
        self.dependencies = set()  # lowercase coordinate / package names
        self.merged_manifests = [] # (path, ElementTree root) from build/intermediates or --artifact
        self.stale_merged = []     # merged manifests skipped because the sources changed after that build
        self.manifest_source = "source"   # source | merged | artifact
        self.listing = {}          # locale -> {"title": (path, text), ..., "screenshots": n}
        self.secret_files = []     # (path, text)
        self.cordova_xml = ""
        self.unity_settings = ""
        self.artifact = None       # dict filled by read_artifact()

    def load(self):
        for path in walk(self.root):
            name = os.path.basename(path)
            low = path.lower()
            if name == "AndroidManifest.xml":
                try:
                    self.manifests.append((path, ET.parse(path).getroot()))
                except ET.ParseError:
                    pass
            elif name.endswith((".gradle", ".gradle.kts")):
                self.gradle_files.append((path, read_text(path)))
            elif name.endswith(".versions.toml"):
                self.toml_text += "\n" + read_text(path)
                self.toml_files.append((path, read_text(path)))
            elif name == "gradle.properties":
                self.props_text += "\n" + read_text(path)
            elif name.endswith(CODE_EXT):
                self.code_files.append((path, read_text(path)))
            elif name == "strings.xml" or name.endswith(".arb") or (
                    name.endswith(".json") and ("/locales/" in low or "/i18n/" in low or "/l10n/" in low)):
                self.string_files.append((path, read_text(path)))
            elif name.endswith(".so"):
                self.so_files.append(path)
            elif name in ("CMakeLists.txt", "Android.mk"):
                self.native_build.append(path)
            elif name == "config.xml" and os.path.dirname(path) == self.root:
                self.cordova_xml = read_text(path)
            elif name == "ProjectSettings.asset":
                self.unity_settings = read_text(path)
            elif name.startswith("capacitor.config.") and os.path.dirname(path) == self.root:
                self.kind = "capacitor"
            elif name == "pubspec.yaml" and not self.pubspec:
                self.pubspec = read_text(path)
            elif name == "pubspec.lock" and not self.pubspec_lock:
                self.pubspec_lock = read_text(path)
            elif name == "package.json" and not self.package_json and os.path.dirname(path) == self.root:
                try:
                    self.package_json = json.loads(read_text(path) or "{}")
                except ValueError:
                    pass
            elif name in ("app.json", "app.config.json") and os.path.dirname(path) == self.root:
                try:
                    self.app_json = json.loads(read_text(path) or "{}")
                except ValueError:
                    pass
            if ("fastlane/metadata/android" in low or "/play/listings/" in low) and name.endswith(".txt"):
                self.metadata_files.append((path, read_text(path)))
                parts = os.path.normpath(rel(self.root, path)).split(os.sep)
                key = name[:-4]
                for i, part in enumerate(parts):
                    if part in ("android", "listings") and i + 2 < len(parts):
                        locale = parts[i + 1]
                        if key in ("title", "short_description", "full_description", "short-description", "full-description"):
                            self.listing.setdefault(locale, {})[key.replace("-", "_")] = (path, read_text(path))
                        break
            if ("fastlane/metadata/android" in low or "/play/listings/" in low) and "phonescreenshots" in low.replace("-", "").replace("_", "") \
                    and name.lower().endswith((".png", ".jpg", ".jpeg")):
                parts = os.path.normpath(rel(self.root, path)).split(os.sep)
                for i, part in enumerate(parts):
                    if part in ("android", "listings") and i + 1 < len(parts):
                        loc = self.listing.setdefault(parts[i + 1], {})
                        loc["screenshots"] = loc.get("screenshots", 0) + 1
                        break
            if name.endswith(SECRET_EXT) and name not in SECRET_SKIP and "/l10n/" not in low:
                self.secret_files.append((path, read_text(path)))

        deps = {}
        deps.update(self.package_json.get("dependencies", {}) or {})
        deps.update(self.package_json.get("devDependencies", {}) or {})
        if "flutter:" in self.pubspec or "sdk: flutter" in self.pubspec:
            self.kind = "flutter"
        elif self.kind == "capacitor" or "@capacitor/core" in deps:
            self.kind = "capacitor"
        elif self.cordova_xml and ("cordova-android" in deps or "<widget" in self.cordova_xml):
            self.kind = "cordova"
        elif self.unity_settings and "AndroidTargetSdkVersion" in self.unity_settings:
            self.kind = "unity"
        elif "expo" in deps and not self.manifests:
            self.kind = "expo"
        elif "react-native" in deps:
            self.kind = "react-native"

        for d in deps:
            self.dependencies.add(d.lower())
        for m in re.finditer(r"^\s{2}([a-z0-9_]+):", self.pubspec, re.M):
            self.dependencies.add(m.group(1).lower())
        dep_re = re.compile(r"""["']([a-zA-Z0-9_.\-]+:[a-zA-Z0-9_.\-]+)(?::([^"'$\s]+))?["']""")
        for _, text in self.gradle_files:
            for m in dep_re.finditer(text):
                self.dependencies.add(m.group(1).lower())
        for m in re.finditer(r"""module\s*=\s*["']([^"']+)["']""", self.toml_text):
            self.dependencies.add(m.group(1).lower())
        for m in re.finditer(r"""group\s*=\s*["']([^"']+)["']\s*,\s*name\s*=\s*["']([^"']+)["']""", self.toml_text):
            self.dependencies.add((m.group(1) + ":" + m.group(2)).lower())

        self.find_merged_manifests()
        self.collect_permissions()

    def collect_permissions(self):
        """Fill self.permissions from the best manifest source available:
        a built artifact > merged release manifest > source manifests."""
        self.permissions = {}
        self.removed_permissions = {}
        if self.merged_manifests:
            sources = self.merged_manifests
        else:
            sources = self.manifests
        for path, mroot in sources:
            mtext = read_text(path) if os.path.isfile(path) else ""
            label = rel(self.root, path) if os.path.isfile(path) else path
            for tag in ("uses-permission", "uses-permission-sdk-23"):
                for el in mroot.iter(tag):
                    perm = el.get(ANDROID_NS + "name")
                    if not perm:
                        continue
                    idx = mtext.find('"%s"' % perm) if mtext else -1
                    ev = label + (":%d" % line_of(mtext, idx) if idx >= 0 else "")
                    if (el.get(TOOLS_NS + "node") or "") in ("remove", "removeAll"):
                        self.removed_permissions[perm] = ev
                        continue
                    if el.get(ANDROID_NS + "maxSdkVersion"):
                        ev += " (maxSdkVersion=%s)" % el.get(ANDROID_NS + "maxSdkVersion")
                    flags = el.get(ANDROID_NS + "usesPermissionFlags")
                    if flags:
                        ev += " (usesPermissionFlags=%s)" % flags
                    self.permissions.setdefault(perm, []).append(ev)
        for perm in list(self.removed_permissions):
            if not self.merged_manifests:
                self.permissions.pop(perm, None)
        if self.merged_manifests:
            # The manifest merger always applies the app's own tools:node="remove", so a permission
            # the source removes can't ship. If a merged manifest still lists it, that build is out of date.
            for path, mroot in self.manifests:
                mtext = read_text(path)
                for tag in ("uses-permission", "uses-permission-sdk-23"):
                    for el in mroot.iter(tag):
                        perm = el.get(ANDROID_NS + "name")
                        if perm and (el.get(TOOLS_NS + "node") or "") in ("remove", "removeAll"):
                            idx = mtext.find('"%s"' % perm)
                            self.removed_permissions[perm] = rel(self.root, path) + (":%d" % line_of(mtext, idx) if idx >= 0 else "")
                            self.permissions.pop(perm, None)
        # Expo / app.json permissions
        android_cfg = (self.app_json.get("expo", self.app_json) or {}).get("android", {}) if isinstance(self.app_json, dict) else {}
        for perm in android_cfg.get("permissions", []) or []:
            full = perm if "." in perm else "android.permission." + perm
            self.permissions.setdefault(full, []).append("app.json android.permissions")
        for perm in android_cfg.get("blockedPermissions", []) or []:
            full = perm if "." in perm else "android.permission." + perm
            self.removed_permissions[full] = "app.json android.blockedPermissions"
            if not self.merged_manifests:
                self.permissions.pop(full, None)

    def find_merged_manifests(self):
        """Use merged release manifests from an earlier build if they exist: they include
        everything libraries add. Debug and test manifests are ignored."""
        found = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            base = os.path.basename(dirpath)
            if base == "build":
                dirnames[:] = [d for d in dirnames if d == "intermediates"]
            elif base == "intermediates":
                dirnames[:] = [d for d in dirnames if d.startswith("merged_manifest")]
            else:
                dirnames[:] = [d for d in dirnames if d not in ("node_modules", ".git", ".gradle", "Pods", ".dart_tool", ".cxx")
                               and not d.startswith(".")]
            norm = dirpath.replace(os.sep, "/").lower()
            if "/intermediates/merged_manifest" in norm and "AndroidManifest.xml" in filenames \
                    and "release" in norm and "androidtest" not in norm and "unittest" not in norm \
                    and not any(v in norm for v in NON_SHIPPING_VARIANTS):
                path = os.path.join(dirpath, "AndroidManifest.xml")
                try:
                    found.append((path, ET.parse(path).getroot()))
                except ET.ParseError:
                    pass
        # AGP writes the same variant's manifest to more than one intermediates folder. Keep the newest
        # copy per module and variant so one build doesn't show up (and repeat its evidence) several times.
        newest = {}
        for path, mroot in found:
            norm = path.replace(os.sep, "/")
            module, _, tail = norm.partition("/build/intermediates/")
            parts = tail.split("/")
            variant = parts[1].lower() if len(parts) > 2 else ""
            key = (module, variant)
            if key not in newest or os.path.getmtime(path) > os.path.getmtime(newest[key][0]):
                newest[key] = (path, mroot)
        found = list(newest.values())
        # A merged manifest older than the source manifests or Gradle files is from an old build and may
        # list permissions that have since been removed. Skip it and say so.
        src_times = [os.path.getmtime(p) for p, _ in self.manifests if os.path.isfile(p)] + \
                    [os.path.getmtime(p) for p, _ in self.gradle_files if os.path.isfile(p)]
        if src_times:
            latest_src = max(src_times)
            self.stale_merged = [p for p, _ in found if os.path.getmtime(p) + 2 < latest_src]
            found = [(p, r) for p, r in found if p not in self.stale_merged]
        apps = [(p, r) for p, r in found if "android.intent.category.LAUNCHER" in ET.tostring(r, encoding="unicode")]
        self.merged_manifests = apps or found
        if self.merged_manifests:
            self.manifest_source = "merged"

    def release_manifests(self):
        return self.merged_manifests or self.manifests

    def use_artifact(self, path):
        a = artifact_reader.read_artifact(path)
        self.artifact = a
        if a["manifest"] is not None:
            self.merged_manifests = [(os.path.basename(path), a["manifest"])]
            self.manifest_source = "artifact"
            self.collect_permissions()
        return a

    def built_sdk(self, attr):
        """targetSdkVersion / minSdkVersion from a merged manifest or artifact, if read."""
        for _, mroot in self.merged_manifests:
            for el in mroot.iter("uses-sdk"):
                v = el.get(ANDROID_NS + attr)
                if v and v.isdigit():
                    return int(v)
        return None

    def has_dep(self, *needles):
        for d in self.dependencies:
            for n in needles:
                if n in d:
                    return d
        return None

    def grep(self, pattern, files=None, flags=0, limit=5):
        rx = re.compile(pattern, flags)
        out = []
        for path, text in (files if files is not None else self.code_files):
            for m in rx.finditer(text):
                out.append("%s:%d" % (rel(self.root, path), line_of(text, m.start())))
                if len(out) >= limit:
                    return out
                break
        return out

    def gradle_all(self):
        return "\n".join(t for _, t in self.gradle_files)

    # ----- version extraction
    def resolve_number(self, raw):
        raw = raw.strip().strip("()").strip()
        if raw.isdigit():
            return int(raw), raw
        skip = {"get", "toInt", "libs", "versions", "rootProject", "ext", "project", "android", "it", "properties", "findProperty", "property", "toInteger", "as", "Integer"}
        tokens = [t for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", raw) if t not in skip]
        if not tokens or tokens[-1].lower() == "flutter":
            return None, raw
        key = tokens[-1]
        pools = [self.toml_text, self.props_text, self.gradle_all()]
        for pool in pools:
            m = re.search(r"""(?:^|[\s{,])["']?%s["']?\s*[=:]\s*["']?(\d{2})["']?""" % re.escape(key), pool, re.M)
            if m:
                return int(m.group(1)), raw
        return None, raw

    def sdk_values(self, key):
        """Return list of (value_or_None, raw, evidence) for targetSdk / minSdk / compileSdk."""
        built = self.built_sdk(key + "Version") if key in ("targetSdk", "minSdk") else None
        if built:
            src = "release artifact" if self.manifest_source == "artifact" else "merged release manifest"
            return [(built, str(built), "%s (%s)" % (rel(self.root, self.merged_manifests[0][0]) if os.path.isfile(self.merged_manifests[0][0]) else self.merged_manifests[0][0], src))]
        out = []
        if self.cordova_xml:
            m = re.search(r'name="android-%sVersion"\s+value="(\d+)"' % key, self.cordova_xml)
            if m:
                out.append((int(m.group(1)), m.group(1), "config.xml (Cordova preference)"))
        if self.unity_settings and key in ("targetSdk", "minSdk"):
            m = re.search(r"Android%sVersion:\s*(\d+)" % ("TargetSdk" if key == "targetSdk" else "MinSdk"), self.unity_settings)
            if m and m.group(1) != "0":
                out.append((int(m.group(1)), m.group(1), "ProjectSettings/ProjectSettings.asset"))
            elif m:
                out.append((None, "Unity automatic (highest installed)", "ProjectSettings/ProjectSettings.asset"))
        rx = re.compile(r"\b%s(?:Version)?\s*(?:=|\(|\s)\s*([A-Za-z0-9_.()\[\]\"' ]+?)\s*(?:\)|;|\}|$|//)" % key, re.M)
        for path, text in self.gradle_files + self.build_logic_files():
            if "settings.gradle" in path:
                continue
            for m in rx.finditer(text):
                if re.search(r"(?:testOptions|lint)\.\s*$", text[max(0, m.start() - 20):m.start()]):
                    continue   # test / lint target, not the app's
                raw = m.group(1).strip().strip("\"'")
                if raw.lower().startswith(("version", "set")):
                    continue
                val, raw = self.resolve_number(raw)
                out.append((val, raw, "%s:%d" % (rel(self.root, path), line_of(text, m.start()))))
        return out

    def build_logic_files(self):
        """Kotlin/Java sources of Gradle convention plugins (buildSrc/, build-logic/), where many
        projects set compileSdk, minSdk and targetSdk instead of in build.gradle(.kts)."""
        out = []
        for path, text in self.code_files:
            parts = os.path.normpath(rel(self.root, path)).split(os.sep)
            if any(d in ("buildSrc", "build-logic") for d in parts[:-1]) and path.endswith((".kt", ".java")):
                out.append((path, text))
        return out

    def agp_version(self):
        text = self.gradle_all()
        m = re.search(r"com\.android\.tools\.build:gradle:([\d.]+)", text)
        if m:
            return m.group(1)
        m = re.search(r"""id\s*\(?\s*["']com\.android\.(?:application|library)["']\s*\)?\s*version\s*["']([\d.]+)""", text)
        if m:
            return m.group(1)
        m = re.search(r"""^\s*(?:agp|androidGradlePlugin|android-gradle-plugin|androidGradle)\s*=\s*["']([\d.]+)""", self.toml_text, re.M)
        if m:
            return m.group(1)
        return None

    def billing_version(self):
        for _, mroot in self.merged_manifests:
            for el in mroot.iter("meta-data"):
                if el.get(ANDROID_NS + "name") == "com.google.android.play.billingclient.version":
                    return el.get(ANDROID_NS + "value")
        if self.artifact:
            for lib, ver in self.artifact["versions"].items():
                if lib.startswith("com.android.billingclient_billing"):
                    return ver
        text = self.gradle_all()
        m = re.search(r"com\.android\.billingclient:billing(?:-ktx)?:([\d.]+)", text)
        if m:
            return m.group(1)
        m = re.search(r"""^\s*(?:billing|billingclient|playBilling|billing-ktx)\s*=\s*["']([\d.]+)""", self.toml_text, re.M)
        if m:
            return m.group(1)
        return None

    def billing_evidence(self):
        if self.manifest_source in ("merged", "artifact"):
            return ["%s manifest: com.google.android.play.billingclient.version" % self.manifest_source]
        return self.grep(r"billingclient|billing-ktx|^\s*(?:billing|billingclient|playBilling)\s*=", self.gradle_files + self.toml_files, re.M, 3)

    def ndk_version(self):
        m = re.search(r"""ndkVersion\s*=?\s*["']([\d.]+)""", self.gradle_all())
        return m.group(1) if m else None

    def form_factor(self):
        for _, mroot in self.manifests:
            txt = ET.tostring(mroot, encoding="unicode")
            if "android.intent.category.LAUNCHER" in txt and "android.hardware.type.watch" not in txt \
                    and "android.software.leanback" not in txt:
                return "phone"
        for _, mroot in self.manifests:
            for el in mroot.iter("uses-feature"):
                n = el.get(ANDROID_NS + "name") or ""
                if n == "android.hardware.type.watch":
                    return "wear"
                if n == "android.software.leanback" and el.get(ANDROID_NS + "required") != "false":
                    return "tv"
        return "phone"


# --------------------------------------------------------------------------- checks

class Auditor:
    def __init__(self, project, data, as_of, soon_days):
        self.p = project
        self.d = data
        self.as_of = as_of
        self.soon_days = soon_days
        self.findings = []

    def add(self, *a, **kw):
        f = Finding(*a, **kw)
        for old in self.findings:
            if old.id == f.id and old.title == f.title:
                for e in f.evidence:
                    if e not in old.evidence:
                        old.evidence.append(e)
                return
        self.findings.append(f)

    def timing_for(self, date_str):
        date = parse_date(date_str)
        if date <= self.as_of:
            return "now"
        if (date - self.as_of).days <= self.soon_days:
            return "soon"
        return "later"

    def perm(self, name):
        return self.p.permissions.get(name) or self.p.permissions.get("android.permission." + name)

    # ---------------------------------------------------- target SDK
    def check_target_sdk(self):
        ff = self.p.form_factor()
        reqs = self.d["target_sdk"].get(ff, self.d["target_sdk"]["phone"])
        targets = self.p.sdk_values("targetSdk")
        if not targets:
            if self.p.kind == "expo":
                self.add("TSDK-UNKNOWN", "Target SDK not set in the repo (Expo managed)", "Target API level",
                         "now", "medium", "check",
                         "Expo sets targetSdkVersion from the SDK version you build with.",
                         "Run `npx expo config --type prebuild` or check `expo-build-properties`; make sure the build targets API %d+." % self._required_now(reqs),
                         POLICY["target"])
            elif self.p.manifests or self.p.gradle_files:
                self.add("TSDK-UNKNOWN", "Could not find targetSdk", "Target API level", "now", "medium", "check",
                         "No targetSdk/targetSdkVersion found in Gradle files.",
                         "Set targetSdk explicitly in the app module's build.gradle(.kts).", POLICY["target"])
            return
        required_now = self._required_now(reqs)
        for val, raw, ev in targets:
            if val is None:
                hint = ""
                if "flutter" in raw.lower():
                    hint = " Flutter's default `flutter.targetSdkVersion` depends on your Flutter SDK version."
                self.add("TSDK-UNRESOLVED", "targetSdk is a variable (%s) - confirm its value" % raw, "Target API level",
                         "now", "medium", "check",
                         "The scanner could not resolve the value." + hint,
                         "Confirm the built app targets API %d or higher (e.g. `./gradlew :app:dependencies` is not enough - check the merged manifest or set it explicitly)." % required_now,
                         POLICY["target"], [ev])
                continue
            if val < required_now:
                vis = self.d["target_sdk"]["existing_app_visibility_min"].get(ff, 35)
                extra = ""
                if val < vis:
                    extra = " It is also below API %d, so the live app is already hidden from new users on newer Android versions." % vis
                self.add("TSDK-BELOW-REQUIRED", "targetSdk %d is below the required API %d" % (val, required_now),
                         "Target API level", "now", "critical", "confirmed",
                         "Google Play rejects new apps and updates that target below API %d (%s devices)." % (required_now, ff) + extra,
                         "Raise compileSdk and targetSdk to %d, then test the behaviour changes for each API level you skip." % required_now,
                         POLICY["target"], [ev])
            for r in reqs:
                if r["min"] > val and parse_date(r["extension"]) > self.as_of:
                    timing = self.timing_for(r["deadline"])
                    if timing == "now":
                        timing = "soon"
                    self.add("TSDK-NEXT-%d" % r["min"], "Next target SDK requirement: API %d by %s" % (r["min"], r["deadline"]),
                             "Target API level", timing, "high", "likely" if "expected" in r["status"] else "confirmed",
                             "Play's yearly target API bump (%s). Status: %s." % (ff, r["status"]),
                             "Plan the API %d migration early: read the Android behaviour changes for that version." % r["min"],
                             POLICY["target"], [ev], r["deadline"])
                    break

    def _required_now(self, reqs):
        req = 0
        for r in reqs:
            if parse_date(r["extension"]) <= self.as_of:
                req = max(req, r["min"])
            elif parse_date(r["deadline"]) <= self.as_of:
                req = max(req, r["min"])  # past deadline, only an extension keeps it alive
        return req or reqs[0]["min"]

    # ---------------------------------------------------- build hygiene
    def check_build(self):
        g = self.p.gradle_all()
        m = re.search(r"debuggable\s*(?:=\s*)?true", g)
        if m and re.search(r"release\s*\{[^}]*debuggable\s*(?:=\s*)?true", g, re.S):
            self.add("BUILD-DEBUGGABLE", "Release build is debuggable", "Build", "now", "critical", "confirmed",
                     "Play Console refuses debuggable APKs/AABs.",
                     "Remove `debuggable true` from the release buildType.", POLICY["device_abuse"])
        for path, mroot in self.p.manifests:
            app = mroot.find("application")
            if app is not None and app.get(ANDROID_NS + "debuggable") == "true":
                self.add("MANIFEST-DEBUGGABLE", "android:debuggable=\"true\" in the manifest", "Build", "now", "critical",
                         "confirmed", "Play Console refuses debuggable builds.",
                         "Remove android:debuggable from the manifest; let the build type control it.",
                         POLICY["device_abuse"], [rel(self.p.root, path)])
            if app is not None and app.get(ANDROID_NS + "usesCleartextTraffic") == "true":
                self.add("NET-CLEARTEXT", "Cleartext (HTTP) traffic allowed app-wide", "Security / Data safety",
                         "now", "low", "confirmed",
                         "The Data safety form asks whether data is encrypted in transit; app-wide cleartext makes 'yes' hard to claim.",
                         "Remove usesCleartextTraffic or limit it with a network_security_config domain list.",
                         POLICY["data_safety"], [rel(self.p.root, path)])
        # R8 / minify
        if re.search(r"(isMinifyEnabled|minifyEnabled)\s*=?\s*false", g) and not re.search(r"(isMinifyEnabled|minifyEnabled)\s*=?\s*true", g):
            item = self._policy_item("dex-optimization")
            self.add("BUILD-NO-R8", "R8 minify is off for all build types", "Technical quality",
                     self.timing_for(item["date"]), "medium", "check",
                     "From %s apps with more than 10 MB of DEX code (games 50 MB) must meet Play's optimization, shrinking and obfuscation thresholds." % item["date"],
                     "Enable `isMinifyEnabled = true` and `isShrinkResources = true` for release, add keep rules, and test the release build.",
                     POLICY["deadlines"], self.p.grep(r"(isMinifyEnabled|minifyEnabled)", [(p, t) for p, t in self.p.gradle_files]),
                     item["date"])

    def _policy_item(self, pid):
        for it in self.d["policy_changes"]["items"]:
            if it["id"] == pid:
                return it
        raise KeyError(pid)

    # ---------------------------------------------------- 16 KB pages
    def check_page_size(self):
        info = dict(self.d["page_size_16kb"])
        ff_date = (info.get("by_form_factor", {}).get(self.p.form_factor()) or {}).get("date")
        if ff_date:
            info["updates_blocked_from"] = ff_date
        has_native = bool(self.p.so_files or self.p.native_build or (self.p.artifact and self.p.artifact["libs"]))
        bad_so = []
        for so in self.p.so_files:
            align = elf_min_load_align(so)
            if align is not None and align < 16384 and ("arm64" in so or "x86_64" in so):
                bad_so.append("%s (LOAD align %d)" % (rel(self.p.root, so), align))
        timing = self.timing_for(info["updates_blocked_from"])
        if bad_so:
            self.add("16KB-UNALIGNED-SO", "Native libraries are not 16 KB aligned", "16 KB page size", timing,
                     "critical" if timing == "now" else "high", "confirmed",
                     "From %s, updates of apps targeting API 35+ that don't support 16 KB pages can't be released." % info["updates_blocked_from"],
                     "Rebuild with NDK r28+ (or add -Wl,-z,max-page-size=16384) and update prebuilt SDKs; verify with `zipalign -c -P 16 -v 4 app.apk`.",
                     POLICY["page_size"], bad_so[:8], info["updates_blocked_from"])
        agp = self.p.agp_version()
        if has_native or self.p.kind in ("flutter", "react-native"):
            if agp and version_tuple(agp) < version_tuple(info["min_agp"]):
                self.add("16KB-OLD-AGP", "AGP %s is older than %s (16 KB packaging)" % (agp, info["min_agp"]), "16 KB page size",
                         timing, "high", "likely",
                         "AGP below %s does not zip-align uncompressed native libraries to 16 KB." % info["min_agp"],
                         "Upgrade the Android Gradle Plugin to %s or later." % info["min_agp"], POLICY["page_size"], [], info["updates_blocked_from"])
            ndk = self.p.ndk_version()
            if self.p.native_build and ndk and version_tuple(ndk)[:1] < (info["min_ndk_major"],):
                self.add("16KB-OLD-NDK", "NDK %s compiles 4 KB-aligned libraries by default" % ndk, "16 KB page size", timing, "high",
                         "likely", "NDK r28+ aligns to 16 KB by default.",
                         "Use NDK r28+ or add `-Wl,-z,max-page-size=16384` to your linker flags.", POLICY["page_size"], [], info["updates_blocked_from"])
            if not bad_so and not self.p.artifact:
                self.add("16KB-VERIFY", "Verify 16 KB page-size support of the final bundle", "16 KB page size", timing, "medium", "check",
                         "The project builds or bundles native code (%s); third-party SDK .so files only appear in the built app." % self.p.kind,
                         "Build the release AAB/APK and check it with Android Studio's APK Analyzer or `zipalign -c -P 16 -v 4`. Upgrade any SDK whose libraries show as unaligned.",
                         POLICY["page_size"], [], info["updates_blocked_from"])

    # ---------------------------------------------------- billing
    def check_billing(self):
        versions = self.d["play_billing_library"]["versions"]
        ver = self.p.billing_version()
        if ver:
            major = version_tuple(ver)[0]
            for v in versions:
                if v["major"] == major or major < v["major"]:
                    if major > v["major"]:
                        continue
                    timing = self.timing_for(v["unsupported"])
                    if major <= v["major"]:
                        if timing == "now":
                            self.add("BILLING-OLD-PBL", "Play Billing Library %s is no longer accepted" % ver, "Payments",
                                     "now", "critical", "confirmed",
                                     "New apps and updates must use a supported Play Billing Library; v%d stopped being accepted on %s (extension %s)." % (v["major"], v["unsupported"], v["extension"]),
                                     "Upgrade to the latest Play Billing Library major version and re-test purchase flows.",
                                     POLICY["billing_deprecation"], self.p.billing_evidence())
                        else:
                            self.add("BILLING-PBL-DEPRECATION", "Play Billing Library %s stops being accepted on %s" % (ver, v["unsupported"]),
                                     "Payments", timing, "high", "confirmed",
                                     "Each Play Billing Library major version has a fixed end date (extension to %s)." % v["extension"],
                                     "Plan the upgrade to the next major version before %s." % v["unsupported"],
                                     POLICY["billing_deprecation"], self.p.billing_evidence(), v["unsupported"])
                        break
        wrappers = [w for w in ("in_app_purchase", "purchases_flutter", "react-native-iap", "react-native-purchases",
                                "com.revenuecat.purchases", "expo-in-app-purchases", "flutter_inapp_purchase", "qonversion")
                    if self.p.has_dep(w)]
        if wrappers and not ver:
            self.add("BILLING-WRAPPER", "In-app purchases through %s - confirm the bundled Play Billing version" % ", ".join(wrappers),
                     "Payments", "now", "medium", "check",
                     "Wrapper SDKs bundle a Play Billing Library version; old wrapper versions bundle deprecated ones.",
                     "Check the wrapper's changelog and use a version that ships Play Billing Library 8 or later.",
                     POLICY["billing_deprecation"])
        # third-party payment SDKs: digital goods must use Play Billing
        third = [w for w in ("com.stripe", "stripe", "paypal", "braintree", "razorpay", "paystack", "flutterwave",
                             "jazzcash", "easypaisa", "paytm", "checkout.com", "adyen", "com.squareup.sdk")
                 if self.p.has_dep(w)]
        third = sorted(set(self.p.has_dep(w) for w in third))
        if third:
            self.add("PAY-THIRD-PARTY", "Third-party payment SDK found (%s)" % ", ".join(third), "Payments",
                     "now", "high", "check",
                     "Digital goods and services (premium features, subscriptions, coins, content) must be sold through Google Play Billing unless the app is in an approved alternative/external billing program. Physical goods and real-world services may use other processors.",
                     "Confirm the SDK is only used for physical goods/services; otherwise move digital purchases to Play Billing.",
                     POLICY["payments"], third[:3])

    # ---------------------------------------------------- permissions
    def check_permissions(self):
        P = self.perm
        sms_perms = ["READ_SMS", "RECEIVE_SMS", "SEND_SMS", "WRITE_SMS", "RECEIVE_WAP_PUSH", "RECEIVE_MMS",
                     "READ_CALL_LOG", "WRITE_CALL_LOG", "PROCESS_OUTGOING_CALLS"]
        found = [s for s in sms_perms if P(s)]
        if found:
            default_handler = self._is_default_sms_or_dialer()
            self.add("PERM-SMS-CALLLOG", "SMS / Call Log permissions: %s" % ", ".join(found), "Restricted permissions",
                     "now", "medium" if default_handler else "critical", "check" if default_handler else "likely",
                     "Only apps that are the user's default SMS, Phone or Assistant handler (or a listed exception) may use these, and only after Google approves the Permissions Declaration Form. Most apps that request them are rejected.",
                     "Remove them. For OTP use the SMS Retriever or SMS User Consent API; for phone verification use the Digital Credentials API." +
                     ("" if not default_handler else " The manifest looks like a default SMS/dialer app: keep the declaration accurate."),
                     POLICY["sms"], sum((P(s) for s in found), [])[:4])
            if P("READ_CALL_LOG"):
                it = self._policy_item("call-log-verification")
                self.add("PERM-CALLLOG-VERIFY", "READ_CALL_LOG for phone verification ends %s" % it["date"], "Restricted permissions",
                         self.timing_for(it["date"]), "high", "check", it["title"] + ".",
                         "Switch phone-number verification to the Digital Credentials API or SMS Retriever API.",
                         POLICY["deadlines"], P("READ_CALL_LOG"), it["date"])

        if P("ACCESS_BACKGROUND_LOCATION"):
            self.add("PERM-BG-LOCATION", "Background location (ACCESS_BACKGROUND_LOCATION)", "Location",
                     "now", "high", "check",
                     "Needs a core feature that truly needs location while the app is closed, a Play Console declaration with a video, and an in-app prominent disclosure before the runtime prompt. Ads/analytics are never a valid reason.",
                     "Remove it if foreground location is enough; otherwise add the prominent disclosure screen and prepare the declaration video.",
                     POLICY["location"], P("ACCESS_BACKGROUND_LOCATION"))
        if P("ACCESS_FINE_LOCATION"):
            it = self._policy_item("location-button")
            tvals = [v for v, _, _ in self.p.sdk_values("targetSdk") if v]
            targets37 = bool(tvals) and max(tvals) >= 37
            self.add("PERM-LOCATION-BUTTON", "Precise location: location button rules for API 37+", "Location",
                     self.timing_for(it["date"]) if targets37 else "later", "medium", "check",
                     "From %s, apps targeting API 37+ must use the Android location button for one-time or infrequent precise location; broader ACCESS_FINE_LOCATION needs a declaration. This bites when you move to targetSdk 37 (expected by Aug 2027)." % it["date"],
                     "Check whether coarse location or the location button covers your use; plan it with the API 37 migration.",
                     POLICY["deadlines"], P("ACCESS_FINE_LOCATION"), it["date"] if targets37 else "with targetSdk 37 (expected 2027-08-31)")
        geo = self.p.grep(r"GeofencingClient|addGeofences|Geofence\.Builder|geofence", flags=re.I)
        if geo and (P("FOREGROUND_SERVICE_LOCATION") or self._fgs_types().get("location")):
            it = self._policy_item("fgs-geofencing")
            self.add("FGS-GEOFENCING", "Location foreground service used alongside geofencing", "Foreground services",
                     self.timing_for(it["date"]), "high", "check", it["title"] + " (%s)." % it["date"],
                     "Use the Geofence API's own callbacks instead of a location foreground service for geofencing.",
                     POLICY["deadlines"], geo, it["date"])

        if P("QUERY_ALL_PACKAGES"):
            self.add("PERM-QUERY-ALL-PACKAGES", "QUERY_ALL_PACKAGES (see every installed app)", "Restricted permissions",
                     "now", "high", "check",
                     "Allowed only when the app's core purpose needs to see all apps (launchers, antivirus, device management, etc.) and a Play Console declaration is approved.",
                     "Replace with a targeted <queries> block for the packages or intents you need.",
                     POLICY["qap"], P("QUERY_ALL_PACKAGES"))
        if P("MANAGE_EXTERNAL_STORAGE"):
            self.add("PERM-ALL-FILES", "MANAGE_EXTERNAL_STORAGE (All files access)", "Storage",
                     "now", "high", "check",
                     "Only file managers, backup, antivirus, document managers and similar core use cases pass the access review.",
                     "Use the Storage Access Framework, MediaStore or app-specific storage instead.",
                     POLICY["storage"], P("MANAGE_EXTERNAL_STORAGE"))
        media = [m for m in ("READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO") if P(m)]
        if media:
            self.add("PERM-PHOTO-VIDEO", "Broad photo/video access: %s" % ", ".join(media), "Storage",
                     "now", "high", "check",
                     "Only apps whose core function needs broad media access (e.g. gallery, photo editor managing the library) may keep these, with a Play Console declaration. Others must use the Android Photo Picker.",
                     "Switch to the Photo Picker (PickVisualMedia) and remove these permissions.",
                     POLICY["media"], sum((P(m) for m in media), [])[:3])
        if P("READ_EXTERNAL_STORAGE") and not any("maxSdkVersion" in e for e in P("READ_EXTERNAL_STORAGE")):
            self.add("PERM-READ-EXT-STORAGE", "READ_EXTERNAL_STORAGE without maxSdkVersion", "Storage", "now", "low", "confirmed",
                     "It does nothing on Android 13+ and reviewers read it as a broad-storage request.",
                     "Add android:maxSdkVersion=\"32\" or remove it.", POLICY["storage"], P("READ_EXTERNAL_STORAGE"))
        if P("REQUEST_INSTALL_PACKAGES"):
            self.add("PERM-INSTALL-PACKAGES", "REQUEST_INSTALL_PACKAGES", "Restricted permissions", "now", "high", "check",
                     "Allowed only when installing other apps is core (browsers, file managers, enterprise, companion apps). Never for self-updates.",
                     "Remove it unless installing user-chosen packages is the app's core purpose.", POLICY["install"],
                     P("REQUEST_INSTALL_PACKAGES"))
        if P("USE_EXACT_ALARM"):
            self.add("PERM-USE-EXACT-ALARM", "USE_EXACT_ALARM", "Alarms", "now", "high", "check",
                     "Restricted to alarm clock, timer and calendar apps that show event notifications.",
                     "Use SCHEDULE_EXACT_ALARM (user-granted) or inexact alarms / WorkManager unless you are an alarm, timer or calendar app.",
                     POLICY["exact_alarm"], P("USE_EXACT_ALARM"))
        if P("SCHEDULE_EXACT_ALARM"):
            self.add("PERM-SCHEDULE-EXACT-ALARM", "SCHEDULE_EXACT_ALARM", "Alarms", "now", "low", "check",
                     "Denied by default on newer Android; the app must check canScheduleExactAlarms() and still work without it.",
                     "Guard exact alarms with canScheduleExactAlarms() and fall back to inexact scheduling.",
                     POLICY["exact_alarm"], P("SCHEDULE_EXACT_ALARM"))
        if P("USE_FULL_SCREEN_INTENT"):
            self.add("PERM-FULL-SCREEN-INTENT", "USE_FULL_SCREEN_INTENT", "Foreground services", "now", "medium", "check",
                     "Needs a Play Console declaration. Only calling and alarm apps get it by default on Android 14+; others must ask the user and degrade gracefully.",
                     "Fill the declaration honestly; if you aren't a calling/alarm app, check NotificationManager.canUseFullScreenIntent().",
                     POLICY["fgs"], P("USE_FULL_SCREEN_INTENT"))
        if P("READ_CONTACTS"):
            it = self._policy_item("contacts-picker")
            self.add("PERM-CONTACTS", "READ_CONTACTS (broad contacts access)", "Contacts",
                     self.timing_for(it["date"]), "high", "check",
                     "%s (%s). Only apps that need broad contacts access as core functionality may keep it." % (it["title"], it["date"]),
                     "Use the Android Contact Picker for picking a few contacts and remove READ_CONTACTS.",
                     POLICY["deadlines"], P("READ_CONTACTS"), it["date"])
        if P("WRITE_CONTACTS"):
            it = self._policy_item("manage-contacts")
            self.add("PERM-WRITE-CONTACTS", "WRITE_CONTACTS (manage contacts)", "Contacts", self.timing_for(it["date"]),
                     "medium", "check", "%s (%s)." % (it["title"], it["date"]),
                     "Use the system insert/edit contact intents instead.", POLICY["deadlines"], P("WRITE_CONTACTS"), it["date"])
        localnet = self.p.grep(r"NsdManager|MulticastLock|createMulticastLock|ACCESS_LOCAL_NETWORK")
        if localnet or P("ACCESS_LOCAL_NETWORK") or P("NEARBY_WIFI_DEVICES"):
            it = self._policy_item("local-network")
            self.add("PERM-LOCAL-NETWORK", "Local network access", "Restricted permissions", self.timing_for(it["date"]),
                     "medium", "check", "%s (%s)." % (it["title"], it["date"]),
                     "Prefer system device pickers; prepare a declaration if local network access is core.",
                     POLICY["deadlines"], (localnet or []) + (P("NEARBY_WIFI_DEVICES") or []), it["date"])
        health = [p for p in self.p.permissions if p.startswith("android.permission.health.")] + [b for b in ("BODY_SENSORS", "BODY_SENSORS_BACKGROUND") if P(b)]
        if health:
            health_ev = []
            for h in health:
                health_ev += ["%s (%s)" % (e, h.split(".")[-1]) for e in (P(h) or [h])]
            self.add("PERM-HEALTH", "Health Connect / body sensor permissions (%d)" % len(health), "Health", "verify", "high", "check",
                     "Health Connect data needs an approved declaration, a privacy policy, and must follow the Health apps policy (no ads use, no selling data).",
                     "Request only the data types you use and complete the Health Connect declaration and Health apps declaration.",
                     POLICY["health"], health_ev[:5])
        for name, fid, why in [
            ("SYSTEM_ALERT_WINDOW", "PERM-OVERLAY", "Overlays that cover other apps are a common Device and Network Abuse / deceptive behaviour finding."),
            ("PACKAGE_USAGE_STATS", "PERM-USAGE-STATS", "Usage access is personal and sensitive data; it needs a clear core use, prominent disclosure and a Data safety entry."),
            ("REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", "PERM-BATTERY-OPT", "Play only allows asking to ignore battery optimizations when Doze breaks the app's core function."),
            ("BIND_DEVICE_ADMIN", "PERM-DEVICE-ADMIN", "Device admin APIs are heavily reviewed; misuse leads to removal."),
            ("READ_PHONE_NUMBERS", "PERM-PHONE-NUMBERS", "Phone numbers are personal data; disclose in Data safety and justify the need."),
        ]:
            if P(name):
                self.add(fid, name, "Restricted permissions", "now", "medium", "check", why,
                         "Remove it if it isn't essential; otherwise document the core use and add a prominent disclosure.",
                         POLICY["permissions"], P(name))
        if P("READ_PHONE_STATE"):
            self.add("PERM-PHONE-STATE", "READ_PHONE_STATE", "User data", "now", "low", "check",
                     "Often pulled in by old SDKs; reviewers ask why. Device identifiers can't be used for ads/analytics.",
                     "Remove it (or add maxSdkVersion) if nothing needs call state.", POLICY["user_data"], P("READ_PHONE_STATE"))

    def _is_default_sms_or_dialer(self):
        for _, mroot in self.p.manifests:
            txt = ET.tostring(mroot, encoding="unicode")
            if "android.provider.Telephony.SMS_DELIVER" in txt or "android.intent.action.DIAL" in txt and "android.telecom.InCallService" in txt:
                return True
        return False

    def _fgs_types(self):
        types = {}
        for path, mroot in self.p.manifests:
            for svc in mroot.iter("service"):
                t = svc.get(ANDROID_NS + "foregroundServiceType")
                if t:
                    for part in t.split("|"):
                        types.setdefault(part, []).append("%s (%s)" % (rel(self.p.root, path), svc.get(ANDROID_NS + "name")))
        return types

    # ---------------------------------------------------- services
    def check_services(self):
        types = self._fgs_types()
        fgs_perms = [p for p in self.p.permissions if "FOREGROUND_SERVICE_" in p]
        if types or fgs_perms:
            ev = sum(types.values(), []) or fgs_perms
            self.add("FGS-DECLARATION", "Foreground service types: %s" % (", ".join(sorted(types)) or ", ".join(fgs_perms)),
                     "Foreground services", "now", "medium", "check",
                     "Apps targeting Android 14+ must declare every foreground service type in Play Console with a description, user impact and a video showing the user starting the feature.",
                     "Make sure each type matches a real user-started task; use WorkManager for deferrable work. Prepare the declaration videos.",
                     POLICY["fgs"], ev[:5])
            if "specialUse" in types:
                self.add("FGS-SPECIAL-USE", "specialUse foreground service", "Foreground services", "now", "high", "check",
                         "specialUse is reviewed case by case and often rejected when a standard type fits.",
                         "Use a standard type (dataSync, mediaPlayback, ...) or WorkManager if possible.",
                         POLICY["fgs"], types["specialUse"])
        if self.p.permissions.get("android.permission.FOREGROUND_SERVICE") and not types and self.p.manifests:
            self.add("FGS-NO-TYPE", "FOREGROUND_SERVICE requested but no service declares foregroundServiceType", "Foreground services",
                     "now", "medium", "check",
                     "On targetSdk 34+ starting a foreground service without a type crashes, and Play needs the type to review it. A library may declare the service in the merged manifest.",
                     "Check the merged manifest; add the right foregroundServiceType and FOREGROUND_SERVICE_<TYPE> permission.",
                     POLICY["fgs"], self.p.permissions["android.permission.FOREGROUND_SERVICE"])
        for path, mroot in self.p.manifests:
            txt = ET.tostring(mroot, encoding="unicode")
            if "android.accessibilityservice.AccessibilityService" in txt or "BIND_ACCESSIBILITY_SERVICE" in txt:
                self.add("ACCESSIBILITY-SERVICE", "AccessibilityService declared", "Accessibility API", "now", "high", "check",
                         "The Accessibility API may only be used as documented in the store listing, with prominent disclosure and consent; isAccessibilityTool=true is only for apps built for people with disabilities. Remote call recording, blocking uninstall or changing settings without consent are banned.",
                         "Document the use in the listing, add a disclosure screen, complete the Accessibility declaration, and check the isAccessibilityTool flag.",
                         POLICY["accessibility"], [rel(self.p.root, path)])
            if "android.net.VpnService" in txt or "BIND_VPN_SERVICE" in txt:
                self.add("VPN-SERVICE", "VpnService declared", "Restricted permissions", "now", "high", "check",
                         "VpnService is allowed only when VPN is core (or a listed exception such as parental control or device security), needs a declaration, and must not collect data or redirect traffic for ads.",
                         "Complete the VpnService declaration and disclose any data handling.", POLICY["vpn"], [rel(self.p.root, path)])


    # ---------------------------------------------------- manifest hygiene (release manifest)
    def check_manifest_hygiene(self):
        P = self.perm
        tvals = [v for v, _, _ in self.p.sdk_values("targetSdk") if v]
        target = max(tvals) if tvals else None
        for path, mroot in self.p.release_manifests():
            label = rel(self.p.root, path) if os.path.isfile(path) else path
            app = mroot.find("application")
            if app is not None and app.get(ANDROID_NS + "testOnly") == "true":
                self.add("MANIFEST-TEST-ONLY", "android:testOnly=\"true\" in the release manifest", "Build", "now", "critical",
                         "confirmed", "Play Console rejects uploads marked testOnly (Android Studio adds it when you run from the IDE).",
                         "Build the release bundle with Build > Generate Signed Bundle or `./gradlew bundleRelease`, not from a Run configuration.",
                         POLICY["policy_center"], [label])
            if app is not None and app.get(ANDROID_NS + "debuggable") == "true" and self.p.manifest_source != "source":
                self.add("MANIFEST-DEBUGGABLE", "android:debuggable=\"true\" in the release build", "Build", "now", "critical",
                         "confirmed", "Play Console refuses debuggable builds.",
                         "Build the release variant; never set debuggable in the release build type.", POLICY["device_abuse"], [label])
            if target and target >= 31:
                missing = []
                for tag in ("activity", "activity-alias", "service", "receiver"):
                    for el in mroot.iter(tag):
                        if el.find("intent-filter") is not None and el.get(ANDROID_NS + "exported") is None:
                            missing.append("%s %s" % (tag, el.get(ANDROID_NS + "name")))
                if missing:
                    self.add("MANIFEST-EXPORTED-MISSING", "Components with intent filters lack android:exported", "Build", "now", "high",
                             "likely" if self.p.manifest_source != "source" else "check",
                             "Apps targeting Android 12+ must set android:exported on every component with an intent filter, or the app fails to install and the upload is rejected.",
                             "Add android:exported=\"true\" or \"false\" to each listed component (and update libraries that declare them).",
                             POLICY["target"], [label] + missing[:5])
            if target and target >= 36:
                locked = []
                for el in mroot.iter("activity"):
                    o = el.get(ANDROID_NS + "screenOrientation") or ""
                    if o in ("portrait", "landscape", "sensorPortrait", "sensorLandscape", "userPortrait", "userLandscape",
                             "reversePortrait", "reverseLandscape") or el.get(ANDROID_NS + "resizeableActivity") == "false":
                        locked.append(el.get(ANDROID_NS + "name") or "?")
                if locked:
                    self.add("QUALITY-LARGE-SCREEN", "Orientation or resizing is locked (ignored on large screens from API 36)", "Technical quality",
                             "now", "low", "check",
                             "On Android 16+, apps targeting API 36 can't lock orientation or resizability on tablets and foldables, so locked layouts may break there. Play's large-screen quality checks and visibility use this.",
                             "Test the app in landscape and resizable windows on a tablet or foldable emulator, and fix layouts that break.",
                             "https://developer.android.com/about/versions/16/behavior-changes-16#ignore-orientation", [label] + locked[:4])
        bt_legacy = [n for n in ("BLUETOOTH", "BLUETOOTH_ADMIN") if P(n) and not any("maxSdkVersion" in e for e in P(n))]
        if bt_legacy and target and target >= 31:
            self.add("PERM-BLUETOOTH-LEGACY", "Legacy Bluetooth permissions without maxSdkVersion=30", "Restricted permissions", "now", "low", "confirmed",
                     "On Android 12+ BLUETOOTH and BLUETOOTH_ADMIN do nothing; keeping them for all versions makes the permission list look broader than it is.",
                     "Add android:maxSdkVersion=\"30\" to them and use BLUETOOTH_SCAN / BLUETOOTH_CONNECT for Android 12+.",
                     POLICY["permissions"], sum((P(n) for n in bt_legacy), [])[:3])
        if P("BLUETOOTH_SCAN") and not any("neverForLocation" in e for e in P("BLUETOOTH_SCAN")):
            self.add("PERM-BLUETOOTH-SCAN-LOCATION", "BLUETOOTH_SCAN without neverForLocation", "Location", "now", "low", "check",
                     "Without the neverForLocation flag a Bluetooth scan can derive location, so Play treats the app as accessing location (prominent disclosure and Data safety).",
                     "If you don't use scan results for location, add android:usesPermissionFlags=\"neverForLocation\".",
                     POLICY["location"], P("BLUETOOTH_SCAN"))
        if P("WRITE_EXTERNAL_STORAGE") and not any("maxSdkVersion" in e for e in P("WRITE_EXTERNAL_STORAGE")):
            self.add("PERM-WRITE-EXT-STORAGE", "WRITE_EXTERNAL_STORAGE without maxSdkVersion", "Storage", "now", "low", "confirmed",
                     "It has no effect on Android 11+ and reviewers read it as a broad-storage request.",
                     "Add android:maxSdkVersion=\"28\" (or \"29\" with requestLegacyExternalStorage) or remove it.",
                     POLICY["storage"], P("WRITE_EXTERNAL_STORAGE"))
        ad_id = "com.google.android.gms.permission.AD_ID"
        ad_id_removed = self.p.removed_permissions.get(ad_id)
        if ad_id_removed and not P(ad_id) and not self._ads_sdks():
            # The app removes AD_ID and has no ads SDK: the honest answer in Play Console is "No".
            off = self._adid_collection_off()
            self.add("CONSOLE-AD-ID", "Advertising ID removed: answer 'No' in Play Console", "Ads & Families", "verify", "low", "likely",
                     "AD_ID is removed from the manifest%s, so the app can't read the advertising ID. Play Console's Advertising ID answer and the Data safety form must still match that." % (
                         " and advertising ID collection is turned off" if off else ""),
                     "Answer 'No' in App content > Advertising ID. Keep the tools:node=\"remove\" line%s, and re-check this after adding any ads or attribution SDK." % (
                         "" if off else ", and turn off advertising ID collection in the SDKs (for Firebase: google_analytics_adid_collection_enabled = false)"),
                     POLICY["ad_id"], [ad_id_removed] + off + ["dependency " + d for d in self._ad_id_sdks()][:2])
        elif P(ad_id) or self._ad_id_sdks():
            ev = (P(ad_id) or []) + ["dependency " + d for d in self._ad_id_sdks()]
            self.add("CONSOLE-AD-ID", "Advertising ID: keep the Play Console declaration consistent", "Ads & Families", "verify", "medium", "check",
                     "The app (or an SDK such as AdMob or Firebase Analytics) uses the advertising ID. Play Console's Advertising ID declaration, the Data safety form and the merged manifest must agree; apps for children must not send it.",
                     "Answer 'Yes' in App content > Advertising ID and list the uses. If you don't use it, remove it with <uses-permission android:name=\"com.google.android.gms.permission.AD_ID\" tools:node=\"remove\"/> and disable collection in the SDKs.",
                     POLICY["ad_id"], ev[:4])
        if self.p.stale_merged:
            self.add("MERGED-STALE", "Skipped merged manifests from an old build", "Restricted permissions", "advisory", "info", "confirmed",
                     "These release manifests are older than your source manifests or Gradle files, so they may list permissions or components you have since removed. The audit ignored them.",
                     "Run a fresh release build and re-run the audit, or pass --artifact app-release.aab.",
                     POLICY["permissions"], [rel(self.p.root, x) for x in self.p.stale_merged][:4])
        if not self.p.merged_manifests:
            merged = {}
            for dep, perms in MAY_ADD_PERMISSIONS.items():
                hit = self.p.has_dep(dep)
                if hit:
                    for perm in perms:
                        if perm not in self.p.permissions and perm not in self.p.removed_permissions:
                            merged.setdefault(perm, set()).add(hit)
            if merged:
                self.add("MERGED-PERMISSIONS", "Libraries will add permissions your manifest doesn't show", "Restricted permissions", "now", "info", "likely",
                         "The release manifest is merged from every library. Play reviews the merged result, so declarations and Data safety must cover these too.",
                         "Build once and re-run with the merged manifest (it is read automatically from build/intermediates) or pass --artifact app-release.aab.",
                         POLICY["permissions"], ["%s from %s" % (k, ", ".join(sorted(v))) for k, v in sorted(merged.items())][:6])

    def _ads_sdks(self):
        return [s for s in ADS_SDKS if self.p.has_dep(s)]

    def _adid_collection_off(self):
        """Evidence that advertising ID collection is switched off (Firebase manifest flag)."""
        out = []
        for path, mroot in self.p.manifests:
            mtext = read_text(path)
            for el in mroot.iter("meta-data"):
                if el.get(ANDROID_NS + "name") == "google_analytics_adid_collection_enabled" and \
                        (el.get(ANDROID_NS + "value") or "").lower() == "false":
                    idx = mtext.find("google_analytics_adid_collection_enabled")
                    out.append(rel(self.p.root, path) + (":%d" % line_of(mtext, idx) if idx >= 0 else ""))
        return out

    def _ad_id_sdks(self):
        return sorted({self.p.has_dep(d) for d in ("play-services-ads", "google_mobile_ads", "react-native-google-mobile-ads",
                                                     "play-services-measurement", "firebase-analytics", "firebase_analytics",
                                                     "@react-native-firebase/analytics") if self.p.has_dep(d)})

    # ---------------------------------------------------- 64-bit, size, artifact facts
    def check_native_abis(self):
        abis = set()
        for so in self.p.so_files:
            parts = os.path.normpath(so).split(os.sep)
            for a in ("armeabi-v7a", "armeabi", "x86", "arm64-v8a", "x86_64"):
                if a in parts:
                    abis.add(a)
        art = self.p.artifact
        if art:
            abis |= set(art["abis"])
        has32 = abis & {"armeabi-v7a", "armeabi", "x86"}
        if has32 and "arm64-v8a" not in abis:
            self.add("NATIVE-NO-64BIT", "32-bit native libraries without arm64-v8a", "64-bit requirement", "now", "critical", "confirmed",
                     "Apps with native code must include 64-bit versions; Play rejects bundles that ship only 32-bit libraries.",
                     "Build or obtain arm64-v8a (and x86_64) versions of every .so; for Unity set the target architecture to ARM64.",
                     "https://developer.android.com/google/play/requirements/64-bit", sorted(abis))
        if art:
            ff = self.p.form_factor()
            ps = self.d["page_size_16kb"]
            date = (ps.get("by_form_factor", {}).get(ff) or {}).get("date", ps["updates_blocked_from"])
            bad = ["%s (LOAD align %d)" % (n, al) for n, abi, al, _ in art["libs"]
                   if al is not None and al < 16384 and abi in ("arm64-v8a", "x86_64")]
            if bad:
                timing = self.timing_for(date)
                self.add("16KB-UNALIGNED-SO", "Native libraries are not 16 KB aligned", "16 KB page size", timing,
                         "critical" if timing == "now" else "high", "confirmed",
                         "From %s, updates of apps targeting API 35+ that don't support 16 KB pages can't be released (%s)." % (date, ff),
                         "Rebuild with NDK r28+ (or add -Wl,-z,max-page-size=16384) and update prebuilt SDKs; verify with `zipalign -c -P 16 -v 4 app.apk`.",
                         POLICY["page_size"], bad[:8], date)
            dex_mb = art["dex_bytes"] / 1048576.0
            if dex_mb > 10:
                it = self._policy_item("dex-optimization")
                self.add("QUALITY-DEX-SIZE", "%.1f MB of DEX code: Play's code optimization threshold applies" % dex_mb, "Technical quality",
                         self.timing_for(it["date"]), "medium", "likely",
                         "From %s, apps with more than 10 MB of DEX (games 50 MB) must reach Play's optimization, shrinking and obfuscation coverage." % it["date"],
                         "Enable R8 full mode with isMinifyEnabled and isShrinkResources for release, and remove broad -keep rules.",
                         POLICY["deadlines"], [art["path"]], it["date"])

    # ---------------------------------------------------- secrets
    def check_secrets(self):
        patterns = [
            ("AWS access key", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
            ("Private key", r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
            ("Stripe secret key", r"\b(sk|rk)_live_[0-9a-zA-Z]{16,}"),
            ("Google service account key", r'"type"\s*:\s*"service_account"'),
            ("OpenAI API key", r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{32,}"),
            ("Anthropic API key", r"\bsk-ant-[A-Za-z0-9_\-]{20,}"),
            ("Slack token", r"\bxox[baprs]-[0-9A-Za-z\-]{10,}"),
            ("GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{36,}"),
        ]
        hits = []
        for label, rx in patterns:
            r = re.compile(rx)
            for path, text in self.p.secret_files:
                m = r.search(text)
                if m:
                    hits.append("%s:%d %s (starts '%s…')" % (rel(self.p.root, path), line_of(text, m.start()), label, m.group(0)[:4]))
                    break
        if hits:
            self.add("SECURITY-SECRETS", "Secrets committed in the app's source", "Security", "now", "high", "likely",
                     "Anything in the app bundle can be extracted. Server keys (cloud, payments, AI providers) shipped in an app get abused, and Google's App Security Improvement program flags exposed credentials.",
                     "Revoke and rotate these keys now, move them to your server, and keep only restricted client keys in the app.",
                     "https://developer.android.com/privacy-and-security/risks/hardcoded-cryptographic-secrets", hits[:6])

    # ---------------------------------------------------- misc policy signals
    def check_misc(self):
        p = self.p
        review = p.grep(r"(?i)\b(is_?in_?review|is_?review_?mode|review_?mode|is_?under_?review|hide_?for_?review|google_?review_?mode|is_?reviewer)\b", limit=3)
        if review:
            self.add("DECEPTIVE-REVIEW-MODE", "Code that may change behaviour during Play review", "Deceptive behaviour", "now", "medium", "check",
                     "Play bans hiding or changing functionality to get through review (for example remote flags that switch features on after approval). Apps that do this are removed and accounts can be suspended.",
                     "If this switches features on or off for Play reviewers, remove it: reviewers must see the same app users get. If it is an ordinary feature (for example a flashcard review mode), ignore this item in .play-audit.json with that reason.",
                     "https://support.google.com/googleplay/android-developer/answer/9888077", review)
        donate = p.grep(r"(?i)(patreon\.com|ko-fi\.com|buymeacoffee\.com|paypal\.me/|gumroad\.com|liberapay\.com|opencollective\.com|github\.com/sponsors)",
                        files=p.code_files + p.string_files, limit=3)
        if donate:
            self.add("PAY-DONATION-LINKS", "Links to donation or tip pages", "Payments", "now", "medium", "check",
                     "Play's Payments policy decides when tips and donations must go through Play Billing and when an outside link is allowed (for example donations to verified charities). Developer tip links are a common rejection reason.",
                     "Check the Payments policy for your case. If the link pays you for the app or its content, use Play Billing (for example a 'tip' in-app product) or remove the link from the Play build.",
                     POLICY["payments"], donate)
        wv = p.grep(r"""\.loadUrl\(\s*["']https?://""", limit=2)
        own = [f for f, _ in p.code_files if f.endswith((".kt", ".java"))]
        if wv and p.kind == "native" and len(own) <= 6:
            self.add("QUALITY-WEBVIEW-WRAPPER", "App looks like a WebView wrapper of a website", "Minimum functionality", "now", "medium", "check",
                     "Play's Spam and Minimum Functionality policy rejects apps that only show a website in a WebView without app features.",
                     "Add real app features (offline use, notifications, native screens) or publish the site as a Trusted Web Activity you own.",
                     "https://support.google.com/googleplay/android-developer/answer/9898783", wv)
        signin = p.grep(r"signInWithEmailAndPassword|signInWithCredential|GoogleSignIn|CredentialManager|GetGoogleIdOption|\.auth\.signIn|supabase\.auth|FirebaseAuth|AuthUI|loginWithEmail|\bsignIn\w*\(", limit=3)
        restore = p.grep(r"RestoreCredential|CreateRestoreCredentialRequest|GetRestoreCredentialOption", limit=1)
        is_game = p.kind == "unity" or p.has_dep("com.unity3d") or p.has_dep("flame") or p.has_dep("libgdx") or p.has_dep("gdx")
        if signin and not restore and not is_game:
            it = self._policy_item("restore-credentials")
            self.add("QUALITY-RESTORE-CREDENTIALS", "Sign-in found but no Restore Credentials (zero-tap sign-in)", "Technical quality",
                     self.timing_for(it["date"]), "medium", "likely",
                     "From April 2027 apps with sign-in (optional or required) must restore the user's sign-in on a new device with the Restore Credentials API to keep full publishing and visibility. Games are exempt for now.",
                     "Create a restore key after sign-in with Credential Manager's CreateRestoreCredentialRequest and read it on first launch; see the Restore Credentials guide.",
                     self._policy_item("restore-credentials").get("source", POLICY["deadlines"]), signin, "April 2027")

    # ---------------------------------------------------- store listing limits
    def check_listing(self):
        lim = self.d.get("listing_limits", {})
        for locale, fields in sorted(self.p.listing.items()):
            for key, label in (("title", "Title"), ("short_description", "Short description"), ("full_description", "Full description")):
                if key in fields:
                    path, text = fields[key]
                    n = len(text.strip())
                    if lim.get(key) and n > lim[key]:
                        self.add("META-LENGTH", "%s is too long (%d > %d characters)" % (label, n, lim[key]), "Metadata / impersonation",
                                 "now", "high", "confirmed", "Play Console won't save a listing whose %s is over %d characters." % (label.lower(), lim[key]),
                                 "Shorten it.", POLICY["metadata"], [rel(self.p.root, path)])
            if "title" not in fields and any(k in fields for k in ("short_description", "full_description")):
                self.add("META-MISSING-TITLE", "Listing locale %s has no title" % locale, "Metadata / impersonation", "now", "low", "check",
                         "Each listing language needs a title.", "Add title.txt for this locale.", POLICY["metadata"], [locale])
            shots = fields.get("screenshots")
            if shots is not None and shots < lim.get("min_phone_screenshots", 2):
                self.add("META-SCREENSHOTS", "Only %d phone screenshot(s) for %s" % (shots, locale), "Metadata / impersonation",
                         "now", "medium", "check", "Play needs at least 2 screenshots, and they must show the real app.",
                         "Add more phone screenshots of real app screens.", POLICY["metadata"], [locale])

    # ---------------------------------------------------- code signals
    def check_code(self):
        p = self.p
        dyn = p.grep(r"DexClassLoader|InMemoryDexClassLoader|loadDex\(|dalvik\.system\.PathClassLoader")
        if dyn:
            self.add("CODE-DYNAMIC-LOADING", "Dynamic code loading", "Device and Network Abuse", "now", "high", "check",
                     "Apps may not download and run executable code (dex, jar, .so) from sources other than Google Play.",
                     "Make sure only code shipped inside the app bundle is loaded; use Play Feature Delivery for on-demand modules.",
                     POLICY["device_abuse"], dyn)
        apk = p.grep(r"application/vnd\.android\.package-archive|\.apk[\"']|ACTION_INSTALL_PACKAGE|PackageInstaller")
        if apk:
            self.add("CODE-SELF-UPDATE", "APK install / download code", "Device and Network Abuse", "now", "high", "check",
                     "An app distributed on Play may not update itself by any method other than Google Play.",
                     "Remove self-update/APK install code from the Play build; use the In-App Updates API.",
                     POLICY["device_abuse"], apk)
        su = p.grep(r"""exec\(\s*["']su["']|"/system/xbin/su"|RootBeer|isRooted""")
        if su:
            self.add("CODE-ROOT", "Root / su usage or root detection", "Device and Network Abuse", "now", "low", "check",
                     "Running `su` to change the device is abuse; root detection alone is fine.",
                     "Make sure the app never executes su commands.", POLICY["device_abuse"], su)
        tel_files = [(fp, t) for fp, t in p.code_files if "TelephonyManager" in t or "Build.getSerial" in t]
        ids = p.grep(r"getDeviceId\(|getImei\(|getMeid\(|getSubscriberId\(|Build\.getSerial\(|getSimSerialNumber\(", files=tel_files)
        if ids:
            self.add("CODE-HW-IDS", "Non-resettable device identifiers (IMEI/serial)", "User data", "now", "high", "check",
                     "Persistent hardware IDs may not be linked to personal data or advertising ID, and must be disclosed.",
                     "Use resettable IDs (Firebase installation ID, app-scoped UUID) instead.", POLICY["user_data"], ids)
        jsi = p.grep(r"addJavascriptInterface\(")
        if jsi:
            self.add("CODE-JS-INTERFACE", "WebView addJavascriptInterface", "Security", "now", "low", "check",
                     "Exposes app objects to web content; Play's App Security Improvement program flags unsafe uses.",
                     "Only load trusted HTTPS content in WebViews with JS interfaces.", POLICY["device_abuse"], jsi)

        # account creation vs deletion
        create = p.grep(r"createUserWithEmailAndPassword|\bsignUp\w*\(|\bregister(User|Account|WithEmail)\w*\(|SignUpActivity|SignupScreen|SignUpScreen|RegisterScreen|RegisterActivity|createAccount\w*\(|\.auth\(\)\.signUp|supabase\.auth\.signUp")
        delete = p.grep(r"currentUser\??\.delete\(|deleteAccount|delete_account|deleteUser|DeleteAccount|accountDeletion|delete-account", flags=0)
        delete += p.grep(r"(?i)delete (my |your )?account", files=p.string_files)
        if create and not delete:
            self.add("ACCOUNT-DELETION-MISSING", "Account creation found but no account deletion", "Account deletion", "now", "high", "likely",
                     "Apps that let users create an account from within the app must offer account (and data) deletion inside the app AND through a web link entered in the Data safety form. (Accounts created only on a third-party service the app connects to are out of scope.)",
                     "Add a 'Delete account' option (e.g. in settings) that deletes the account and its data, publish a web deletion page, and enter its URL in Play Console.",
                     POLICY["account_deletion"], create)
        elif create:
            self.add("ACCOUNT-DELETION-VERIFY", "Account creation and deletion code found", "Account deletion", "now", "medium", "check",
                     "The in-app path must actually delete the account and associated data, and a web link must exist too.",
                     "Confirm the delete flow removes server data, and that the Data safety form lists the web deletion URL.",
                     POLICY["account_deletion"], (create[:2] + delete[:2]))

        # SDK-driven data collection
        ads = [s for s in ADS_SDKS if p.has_dep(s)]
        if ads:
            self.add("ADS-SDK", "Ads SDKs: %s" % ", ".join(sorted(set(ads))), "Ads & Families", "now", "medium", "check",
                     "Ads policy bans disruptive/unexpected full-screen ads (e.g. on app launch or exit, during gameplay without a break) and ads that mimic app UI. If children are in your target audience, only Families self-certified ad SDKs are allowed. Ads use must be declared in Play Console and in Data safety.",
                     "Review ad placement, set the 'Contains ads' declaration, check the target audience, and declare advertising ID / data shared with ad networks.",
                     POLICY["ads"], [p.has_dep(s) for s in ads][:4])
            if not self.perm("com.google.android.gms.permission.AD_ID") and self.p.kind != "expo":
                self.add("ADS-AD-ID", "AD_ID permission not in your manifest (ads SDK usually merges it)", "Ads & Families", "now", "low", "check",
                         "Apps targeting Android 13+ that use the advertising ID need the AD_ID permission and must declare it in Play Console.",
                         "Check the merged manifest; keep the Advertising ID declaration consistent with it.", POLICY["ad_id"])
        sdks = [s for s in ("firebase-analytics", "firebase_analytics", "@react-native-firebase/analytics", "crashlytics",
                            "amplitude", "mixpanel", "appsflyer", "adjust", "branch", "onesignal", "sentry", "facebook-android-sdk",
                            "facebook_app_events", "clevertap", "segment", "posthog", "datadog", "bugsnag", "microsoft.clarity", "smartlook")
                if p.has_dep(s)]
        if sdks:
            self.add("DATA-SAFETY-SDKS", "Analytics / crash / attribution SDKs: %s" % ", ".join(sorted(set(sdks))[:8]),
                     "Data safety", "now", "medium", "check",
                     "Data collected by third-party SDKs counts as collected by your app and must appear in the Data safety form. Mismatches are a frequent rejection reason.",
                     "List what each SDK collects (device IDs, crash logs, app interactions, location...) and match the Data safety form.",
                     POLICY["data_safety"], [p.has_dep(s) for s in sdks][:5])
        ai = [s for s in ("generativeai", "firebase-vertexai", "firebase-ai", "firebase_ai", "google_generative_ai",
                          "openai", "dart_openai", "anthropic", "langchain", "@google/generative-ai", "mediapipe.tasks.genai", "litert-lm")
              if p.has_dep(s)]
        ai += p.grep(r"api\.openai\.com|generativelanguage\.googleapis\.com|api\.anthropic\.com", limit=2)
        if ai:
            self.add("AI-GENERATED-CONTENT", "Generative AI features detected", "AI-generated content", "now", "medium", "check",
                     "Apps that generate content with AI must prevent prohibited content and give users an in-app way to report or flag offensive AI output. User Data rules also apply to data sent to third-party AI services.",
                     "Add an in-app report/flag control on AI output, filter prompts and outputs, and disclose data sent to the AI provider in Data safety and the privacy policy.",
                     POLICY["ai_content"], ai[:4])
        # Privacy policy presence
        sensitive = bool(sdks or ads or ai or any(x in self.p.permissions for x in (
            "android.permission.ACCESS_FINE_LOCATION", "android.permission.ACCESS_COARSE_LOCATION", "android.permission.CAMERA",
            "android.permission.RECORD_AUDIO", "android.permission.READ_CONTACTS")))
        pp = p.grep(r"privacy[_\- ]?policy|privacypolicy|/privacy", flags=re.I, limit=1) + \
            p.grep(r"privacy[_\- ]?policy|/privacy", files=p.string_files, flags=re.I, limit=1)
        if sensitive and not pp:
            self.add("PRIVACY-POLICY-IN-APP", "No in-app privacy policy link found", "User data", "now", "medium", "check",
                     "Every app needs a privacy policy URL in Play Console; apps that handle personal or sensitive data should also link it inside the app, and must show a prominent disclosure before collecting sensitive data that users wouldn't expect.",
                     "Add a privacy policy link in settings/about and on sign-up, and make sure the Play Console URL is live.",
                     POLICY["user_data"])
        kids = p.grep(r"tagForChildDirectedTreatment|TAG_FOR_CHILD_DIRECTED_TREATMENT|setTagForUnderAgeOfConsent|isChildDirected", limit=2)
        if kids:
            self.add("FAMILIES", "Child-directed ad settings in code", "Ads & Families", "now", "medium", "check",
                     "Apps that target children must meet the Families policy: only self-certified ad SDKs, no precise location, no AD_ID, appropriate content.",
                     "Check the target audience in Play Console and every SDK against the Families requirements.", POLICY["families"], kids)
        appfn = p.grep(r"androidx\.appfunctions|@AppFunction", limit=2)
        if appfn:
            it = self._policy_item("appfunctions")
            self.add("APPFUNCTIONS", "AppFunctions API used", "AI agents", self.timing_for(it["date"]), "medium", "check",
                     it["title"] + " (%s)." % it["date"],
                     "Make sure functions describe themselves honestly and can't be used to bypass user consent.",
                     POLICY["deadlines"], appfn, it["date"])
        subs = p.grep(r"(?i)student (plan|discount|pricing)|eligib\w+ (discount|offer)", files=p.code_files + p.string_files, limit=2)
        if subs:
            it = self._policy_item("eligibility-subscriptions")
            self.add("SUBS-ELIGIBILITY", "Eligibility-based subscription discount", "Payments", self.timing_for(it["date"]), "medium", "check",
                     it["title"] + " (%s)." % it["date"],
                     "Show eligibility criteria, the verification process and the price after eligibility ends.", POLICY["deadlines"], subs, it["date"])
        mem = self._policy_item("memory-usage")
        self.add("QUALITY-MEMORY", "Memory usage thresholds start %s" % mem["date"], "Technical quality", self.timing_for(mem["date"]),
                 "low", "check", mem["title"] + ".",
                 "Watch Android vitals for memory; fix leaks and large bitmaps before the date.", POLICY["deadlines"],
                 ["applies to every app: measured in Play Console > Android vitals"], mem["date"])

    # ---------------------------------------------------- store listing
    def check_metadata(self):
        if not self.p.metadata_files:
            return
        brands = r"\b(WhatsApp|Instagram|Facebook|TikTok|YouTube|Google|Android|Snapchat|Telegram|Netflix|Spotify|ChatGPT|Gemini|Minecraft|PUBG|Free Fire)\b"
        hits = self.p.grep(brands, files=self.p.metadata_files, limit=4)
        if hits:
            self.add("META-BRANDS", "Store listing mentions other brands", "Metadata / impersonation", "now", "medium", "check",
                     "Using other brands' names or logos can be read as impersonation or keyword spam.",
                     "Keep third-party brand names out of the title and short description; use them in the description only factually.",
                     POLICY["impersonation"], hits)
        claims = self.p.grep(r"(?i)(?<!\w)(#1|no\. ?1|best \w* ?app|top rated|number one|free forever|100% (free|safe|guaranteed))(?!\w)", files=self.p.metadata_files, limit=4)
        if claims:
            self.add("META-CLAIMS", "Ranking / superlative claims in the store listing", "Metadata / impersonation", "now", "medium", "check",
                     "Play's metadata policy bans unverifiable performance or ranking claims and keyword stuffing.",
                     "Remove superlatives such as '#1' or 'best' from the title, icon text and descriptions.", POLICY["metadata"], claims)


# --------------------------------------------------------------------------- ELF alignment

def elf_min_load_align(path):
    """Return the smallest PT_LOAD p_align of a 64-bit ELF, or None."""
    try:
        with open(path, "rb") as f:
            head = f.read(64)
            if len(head) < 64 or head[:4] != b"\x7fELF" or head[4] != 2:
                return None
            endian = "<" if head[5] == 1 else ">"
            e_phoff = struct.unpack(endian + "Q", head[32:40])[0]
            e_phentsize, e_phnum = struct.unpack(endian + "HH", head[54:58])
            f.seek(e_phoff)
            table = f.read(e_phentsize * e_phnum)
        aligns = []
        for i in range(e_phnum):
            ent = table[i * e_phentsize:(i + 1) * e_phentsize]
            if len(ent) < 56:
                break
            p_type = struct.unpack(endian + "I", ent[0:4])[0]
            if p_type == 1:
                aligns.append(struct.unpack(endian + "Q", ent[48:56])[0])
        return min(aligns) if aligns else None
    except (OSError, struct.error):
        return None


# --------------------------------------------------------------------------- output

BUCKETS = [
    ("now", "🔴 Fix now (blocks release or risks removal today)"),
    ("verify", "🔵 Verify now (allowed only with a declaration, disclosure or correct Play Console answers)"),
    ("soon", "🟠 Fix soon (deadline within the next %d days)"),
    ("later", "🟡 Plan for later (known future deadline)"),
    ("advisory", "⚪ Advisory (good practice, low risk)"),
]

PLAY_CONSOLE_CHECKLIST = [
    "Data safety form matches what the app and every SDK collect, share, and whether data is encrypted in transit and deletable",
    "Privacy policy URL is live, names the app/developer, and covers all data in the Data safety form",
    "Account deletion web link is in the Data safety form (if users can create accounts)",
    "App access: reviewer login / demo credentials provided if any feature is behind a login",
    "Content rating questionnaire completed (unrated apps are not allowed)",
    "Target audience & content set correctly; if children are included, Families policy is met",
    "'Contains ads' answer matches the app (ads from any SDK, including house ads, count)",
    "Permission declarations filed for every restricted permission and foreground service type the app keeps",
    "Government, financial, health, news or VPN app declarations completed if they apply",
    "Store listing: no impersonation, no misleading claims, screenshots show the real app",
]


# --------------------------------------------------------------------------- Data safety draft

# (dependency needles, SDK label, [(category, data type, purposes, shared?)])
# Conservative: what these SDKs collect by default, per their own Data safety guidance.
# Every row is a starting point for the developer to confirm, never a final answer.
DS_SDKS = [
    (("firebase-analytics", "firebase_analytics", "@react-native-firebase/analytics", "play-services-measurement"), "Firebase / Google Analytics",
     [("App activity", "App interactions", "Analytics", "No"), ("Device or other IDs", "Device or other IDs", "Analytics", "No"),
      ("App info and performance", "Diagnostics", "Analytics", "No")]),
    (("crashlytics",), "Firebase Crashlytics",
     [("App info and performance", "Crash logs", "Analytics, App functionality", "No"), ("Device or other IDs", "Device or other IDs", "Analytics", "No")]),
    (("sentry", "bugsnag", "datadog", "instabug", "embrace"), "Crash / performance monitoring",
     [("App info and performance", "Crash logs", "Analytics, App functionality", "No"), ("App info and performance", "Diagnostics", "Analytics", "No")]),
    (("play-services-ads", "google_mobile_ads", "react-native-google-mobile-ads", "applovin", "unity3d.ads", "unity-ads", "audience-network",
      "facebook_audience", "ironsource", "mintegral", "vungle", "liftoff", "pangle", "inmobi", "chartboost", "yandex.mobile.ads"), "Ads SDK",
     [("Device or other IDs", "Device or other IDs", "Advertising or marketing, Analytics, Fraud prevention", "Yes"),
      ("App activity", "App interactions", "Advertising or marketing, Analytics", "Yes"),
      ("Location", "Approximate location", "Advertising or marketing", "Yes"),
      ("App info and performance", "Diagnostics", "Analytics", "Yes")]),
    (("appsflyer", "adjust", "branch", "singular", "kochava"), "Attribution SDK",
     [("Device or other IDs", "Device or other IDs", "Analytics, Advertising or marketing", "Yes"), ("App activity", "App interactions", "Analytics", "Yes")]),
    (("facebook-android-sdk", "facebook-core", "facebook_app_events", "react-native-fbsdk"), "Meta (Facebook) SDK",
     [("Device or other IDs", "Device or other IDs", "Analytics, Advertising or marketing", "Yes"), ("App activity", "App interactions", "Analytics", "Yes")]),
    (("amplitude", "mixpanel", "segment", "posthog", "clevertap", "heap", "microsoft.clarity", "smartlook", "uxcam"), "Product analytics",
     [("App activity", "App interactions", "Analytics", "No"), ("Device or other IDs", "Device or other IDs", "Analytics", "No")]),
    (("onesignal", "firebase-messaging", "firebase_messaging", "@react-native-firebase/messaging", "pushwoosh"), "Push notifications",
     [("Device or other IDs", "Device or other IDs", "App functionality", "No")]),
    (("com.android.billingclient", "in_app_purchase", "purchases_flutter", "react-native-iap", "react-native-purchases", "revenuecat"), "Purchases",
     [("Financial info", "Purchase history", "App functionality", "No")]),
    (("stripe", "paypal", "braintree", "razorpay", "paystack", "flutterwave", "adyen"), "Payment processor",
     [("Financial info", "User payment info", "App functionality", "Check"), ("Financial info", "Purchase history", "App functionality", "Check")]),
    (("generativeai", "firebase-vertexai", "firebase-ai", "firebase_ai", "google_generative_ai", "openai", "dart_openai", "anthropic"), "Generative AI service",
     [("App activity", "Other user-generated content", "App functionality", "Check")]),
    (("maps", "mapbox", "google_maps_flutter", "react-native-maps"), "Maps",
     [("Location", "Approximate location", "App functionality", "Check")]),
]

DS_PERMS = [
    ("android.permission.ACCESS_FINE_LOCATION", "Location", "Precise location"),
    ("android.permission.ACCESS_COARSE_LOCATION", "Location", "Approximate location"),
    ("android.permission.READ_CONTACTS", "Contacts", "Contacts"),
    ("android.permission.READ_SMS", "Messages", "SMS or MMS"),
    ("android.permission.READ_CALL_LOG", "Phone", "Call logs"),
    ("android.permission.READ_CALENDAR", "Calendar", "Calendar events"),
    ("android.permission.RECORD_AUDIO", "Audio", "Voice or sound recordings"),
    ("android.permission.CAMERA", "Photos and videos", "Photos / Videos (if you store or upload them)"),
    ("android.permission.READ_MEDIA_IMAGES", "Photos and videos", "Photos"),
    ("android.permission.READ_MEDIA_VIDEO", "Photos and videos", "Videos"),
    ("android.permission.READ_MEDIA_AUDIO", "Audio", "Music files"),
    ("android.permission.GET_ACCOUNTS", "Personal info", "Email address"),
    ("android.permission.PACKAGE_USAGE_STATS", "App activity", "Installed apps / App interactions"),
    ("android.permission.QUERY_ALL_PACKAGES", "App activity", "Installed apps"),
    ("android.permission.BODY_SENSORS", "Health and fitness", "Health info"),
    ("android.permission.ACTIVITY_RECOGNITION", "Health and fitness", "Fitness info"),
]


def data_safety_draft(auditor):
    p = auditor.p
    rows = {}
    def add(cat, dtype, why, purposes, shared):
        r = rows.setdefault((cat, dtype), {"why": [], "purposes": set(), "shared": "No"})
        if why not in r["why"]:
            r["why"].append(why)
        r["purposes"].update(x.strip() for x in purposes.split(","))
        if shared == "Yes" or (shared == "Check" and r["shared"] == "No"):
            r["shared"] = shared
    for needles, label, items in DS_SDKS:
        hits = sorted({p.has_dep(n) for n in needles if p.has_dep(n)})
        if hits:
            for cat, dtype, purposes, shared in items:
                add(cat, dtype, "%s (%s)" % (label, ", ".join(hits[:2])), purposes, shared)
    for perm, cat, dtype in DS_PERMS:
        if perm in p.permissions:
            add(cat, dtype, "permission " + perm.split(".")[-1], "App functionality", "Check")
    for perm in p.permissions:
        if perm.startswith("android.permission.health."):
            add("Health and fitness", "Health info / Fitness info", "Health Connect " + perm.split(".")[-1], "App functionality", "No")
    ids = {f.id for f in auditor.findings}
    accounts = "ACCOUNT-DELETION-MISSING" in ids or "ACCOUNT-DELETION-VERIFY" in ids
    if accounts:
        add("Personal info", "Email address", "account sign-up code", "App functionality, Account management", "No")
        add("Personal info", "User IDs", "account sign-up code", "App functionality, Account management", "No")
    lines = ["# Data safety draft", "",
             "Starting answers for Play Console > App content > Data safety, inferred from code, permissions and SDKs. "
             "**You must confirm every row**: only you know what your server stores and shares. "
             "Data handled only on the device and never sent off it is not 'collected'. Service providers acting for you are not 'sharing'. "
             "Guide: %s" % POLICY["data_safety"], "",
             "## Overview", "",
             "| Question | Draft answer | Based on |", "|---|---|---|",
             "| Does the app collect or share any required data types? | %s | %d data types below |" % ("Yes" if rows else "Check", len(rows)),
             "| Is all collected data encrypted in transit? | %s | %s |" % (("Check" if "NET-CLEARTEXT" in ids else "Yes, if every endpoint is HTTPS"),
                                                                         "cleartext traffic is allowed" if "NET-CLEARTEXT" in ids else "no app-wide cleartext flag found"),
             "| Can users create an account? | %s | sign-up code %s |" % ("Yes" if accounts else "Check", "found" if accounts else "not found"),
             "| Can users request account deletion (web link)? | %s | required when accounts exist |" % ("Required: publish a page and paste its URL" if accounts else "Only if accounts exist"),
             "| In-app account deletion | %s | |" % ("Not found: required" if "ACCOUNT-DELETION-MISSING" in ids else ("Found: confirm it deletes server data" if accounts else "n/a")),
             "", "## Data types", "",
             "| Category | Data type | Shared with third parties? | Likely purposes | Why it is listed |", "|---|---|---|---|---|"]
    for (cat, dtype), r in sorted(rows.items()):
        lines.append("| %s | %s | %s | %s | %s |" % (cat, dtype, r["shared"], ", ".join(sorted(r["purposes"])), "; ".join(r["why"][:3])))
    if not rows:
        lines.append("| — | No data types inferred | | | Check the app manually |")
    lines += ["", "For each data type the form also asks whether collection is required or optional and whether it is processed ephemerally. Answer those per type.", ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- declarations, verdict, SARIF

DECLARATIONS = [
    (("PERM-SMS-CALLLOG", "PERM-CALLLOG-VERIFY"), "Permissions Declaration Form: SMS and Call Log"),
    (("PERM-BG-LOCATION",), "Location permissions declaration (background location, with video)"),
    (("PERM-QUERY-ALL-PACKAGES",), "QUERY_ALL_PACKAGES declaration"),
    (("PERM-ALL-FILES",), "All files access declaration"),
    (("PERM-PHOTO-VIDEO",), "Photo and video permissions declaration"),
    (("PERM-INSTALL-PACKAGES",), "REQUEST_INSTALL_PACKAGES declaration"),
    (("PERM-USE-EXACT-ALARM",), "Exact alarm declaration"),
    (("PERM-FULL-SCREEN-INTENT",), "Full-screen intent declaration"),
    (("FGS-DECLARATION", "FGS-SPECIAL-USE"), "Foreground service declaration (one entry and video per type)"),
    (("PERM-HEALTH",), "Health Connect and Health apps declarations"),
    (("ACCESSIBILITY-SERVICE",), "Accessibility API declaration"),
    (("VPN-SERVICE",), "VpnService declaration"),
    (("CONSOLE-AD-ID", "ADS-AD-ID"), "Advertising ID declaration"),
    (("ADS-SDK",), "'Contains ads' declaration"),
    (("ACCOUNT-DELETION-MISSING", "ACCOUNT-DELETION-VERIFY"), "Data safety: account deletion URL"),
    (("PERM-CONTACTS", "PERM-WRITE-CONTACTS"), "Contacts permission declaration (from the 2027 contacts policy)"),
    (("PERM-LOCAL-NETWORK",), "Local network permission declaration (API 37+)"),
    (("FAMILIES",), "Target audience and content: Families requirements"),
]


def declarations_needed(findings):
    ids = {f.id for f in findings}
    return [name for keys, name in DECLARATIONS if ids & set(keys)]


def verdict(findings):
    now = [f for f in findings if f.bucket == "now"]
    if any(f.risk == "critical" for f in now):
        return "Not ready", "at least one item blocks the upload or breaks a hard rule today"
    if now:
        return "Fixable before submission", "no hard blockers, but %d item(s) in 'Fix now' are likely rejection reasons" % len(now)
    if any(f.bucket == "verify" for f in findings):
        return "Ready after checks", "nothing blocking in the code; confirm the 'Verify now' items and Play Console answers"
    return "Ready", "no blocking findings in the code; still complete the Play Console checklist"


SARIF_LEVEL = {"critical": "error", "high": "error", "medium": "warning", "low": "note", "info": "note"}


def render_sarif(project, findings):
    rules, results = {}, []
    for f in findings:
        rules.setdefault(f.id, {"id": f.id, "name": f.id, "shortDescription": {"text": f.title},
                                "fullDescription": {"text": f.why}, "helpUri": f.policy,
                                "properties": {"area": f.area}})
        locs = []
        for e in f.evidence[:5]:
            m = re.match(r"([^\s:]+\.[A-Za-z0-9]+):(\d+)", e)
            if m and os.path.isfile(os.path.join(project.root, m.group(1))):
                locs.append({"physicalLocation": {"artifactLocation": {"uri": m.group(1).replace(os.sep, "/")},
                                                  "region": {"startLine": int(m.group(2))}}})
            elif e and os.path.isfile(os.path.join(project.root, e.split(" ")[0])):
                locs.append({"physicalLocation": {"artifactLocation": {"uri": e.split(" ")[0].replace(os.sep, "/")}}})
        res = {"ruleId": f.id, "level": SARIF_LEVEL.get(f.risk, "note"),
               "message": {"text": "[%s] %s. %s Fix: %s" % (f.bucket, f.title, f.why, f.fix)},
               "properties": {"bucket": f.bucket, "certainty": f.certainty, "deadline": f.deadline}}
        if locs:
            res["locations"] = locs
        results.append(res)
    return json.dumps({"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
                       "runs": [{"tool": {"driver": {"name": "play-policy-audit", "informationUri": POLICY["policy_center"],
                                                     "rules": list(rules.values())}}, "results": results}]}, indent=2)


def load_config(root, path=None):
    """Optional .play-audit.json in the project root:
    {"ignore": [{"id": "PERM-OVERLAY", "reason": "chat heads are core, declaration approved"}],
     "release_date": "2027-03-01", "soon_days": 180}"""
    cand = path or os.path.join(root, ".play-audit.json")
    if not os.path.isfile(cand):
        return {}
    try:
        with open(cand, encoding="utf-8") as f:
            return json.load(f) or {}
    except (OSError, ValueError) as e:
        print("Warning: could not read %s: %s" % (cand, e), file=sys.stderr)
        return {}


def render_md(project, findings, as_of, soon_days, data, ignored=None, release_date=None):
    counts = {k: 0 for k, _ in BUCKETS}
    for f in findings:
        counts[f.bucket] += 1
    v, why = verdict(findings)
    src = {"source": "source manifests (no merged manifest found: run a release build, or pass --artifact, for exact results)",
           "merged": "merged release manifest from build/intermediates",
           "artifact": "built %s: %s" % ((project.artifact or {}).get("kind", "artifact").upper(),
                                         os.path.basename((project.artifact or {}).get("path", "") or ""))}[project.manifest_source]
    lines = []
    lines.append("# Google Play policy audit report")
    lines.append("")
    lines.append("**Verdict: %s.** %s." % (v, why[0].upper() + why[1:]))
    lines.append("")
    lines.append("- **Project:** `%s` (%s)" % (os.path.basename(project.root) or project.root, project.kind))
    if release_date:
        lines.append("- **Planned release:** %s (deadlines are judged against this date) · rules last verified %s" % (as_of.isoformat(), data["last_verified"]))
    else:
        lines.append("- **Audit date:** %s (rules last verified %s)" % (as_of.isoformat(), data["last_verified"]))
    lines.append("- **Permissions read from:** %s" % src)
    lines.append("- **Manifests scanned:** %d, **Gradle files:** %d, **source files:** %d" % (
        len(project.manifests), len(project.gradle_files), len(project.code_files)))
    lines.append("")
    lines.append("| Bucket | Findings |")
    lines.append("|---|---|")
    for key, label in BUCKETS:
        lines.append("| %s | %d |" % (label.split(" (")[0], counts[key]))
    lines.append("")
    lines.append("> This is an automated pre-check, not a Google review decision. Items marked *check* need a human or AI agent to confirm against the code and Play Console.")
    lines.append("")
    for key, label in BUCKETS:
        group = [f for f in findings if f.bucket == key]
        if not group:
            continue
        lines.append("## " + (label % soon_days if "%d" in label else label))
        lines.append("")
        for f in group:
            dl = " · deadline **%s**" % f.deadline if f.deadline else ""
            lines.append("### %s `%s`" % (f.title, f.id))
            lines.append("")
            lines.append("- **Area:** %s · **Risk:** %s · **Certainty:** %s%s" % (f.area, f.risk, f.certainty, dl))
            if f.evidence:
                lines.append("- **Evidence:** " + ", ".join("`%s`" % e for e in f.evidence if e))
            else:
                lines.append("- **Evidence:** project-wide (no single file)")
            lines.append("- **Why:** " + f.why)
            lines.append("- **Fix:** " + f.fix)
            lines.append("- **Policy:** " + f.policy)
            lines.append("")
    decl = declarations_needed(findings)
    if decl:
        lines.append("## Play Console declarations you'll need")
        lines.append("")
        lines.append("Based on the findings above. File these in Play Console > App content before you submit.")
        lines.append("")
        for d in decl:
            lines.append("- [ ] " + d)
        lines.append("")
    lines.append("## Play Console checks the code can't show")
    lines.append("")
    for item in PLAY_CONSOLE_CHECKLIST:
        lines.append("- [ ] " + item)
    for g in data.get("console_gates", {}).get("items", []):
        lines.append("- [ ] %s%s" % (g.get("title", g.get("id")), (" (%s)" % g["source"]) if g.get("source") else ""))
    lines.append("")
    if ignored:
        lines.append("## Ignored by .play-audit.json or --ignore")
        lines.append("")
        for f, reason in ignored:
            lines.append("- `%s` %s: %s" % (f.id, f.title, reason or "no reason given"))
        lines.append("")
    lines.append("Policy Center: %s · Deadlines: %s" % (POLICY["policy_center"], POLICY["deadlines"]))
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Static Google Play policy pre-check for Android, Flutter, React Native, Expo, Capacitor, Cordova and Unity projects.")
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--format", choices=["md", "json", "sarif"], default="md")
    ap.add_argument("--out")
    ap.add_argument("--as-of", help="Audit date YYYY-MM-DD (default: today)")
    ap.add_argument("--release-date", help="Planned release date YYYY-MM-DD; deadlines are judged against it (overrides --as-of)")
    ap.add_argument("--soon-days", type=int, default=None)
    ap.add_argument("--artifact", help="Built .apk or .aab to read the final merged manifest, native libraries and SDK versions from")
    ap.add_argument("--ignore", action="append", default=[], metavar="ID",
                    help="Finding id to leave out (repeatable). Prefer .play-audit.json with a reason.")
    ap.add_argument("--config", help="Path to a config file (default: <project>/.play-audit.json)")
    ap.add_argument("--data-safety", metavar="OUT.md", help="Also write a Data safety form draft to this file")
    ap.add_argument("--fail-on", choices=["now", "soon", "never"], default="never",
                    help="Exit 1 if findings exist in this bucket or more urgent (for CI)")
    args = ap.parse_args(argv)

    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    cfg = load_config(os.path.abspath(args.project), args.config)
    release = args.release_date or cfg.get("release_date")
    as_of = parse_date(release) if release else (parse_date(args.as_of) if args.as_of else dt.date.today())
    soon_days = args.soon_days if args.soon_days is not None else int(cfg.get("soon_days", 180))

    project = Project(args.project)
    project.load()
    if args.artifact:
        if not os.path.isfile(args.artifact):
            print("Artifact not found: %s" % args.artifact, file=sys.stderr)
            return 2
        a = project.use_artifact(args.artifact)
        if a.get("manifest_error"):
            print("Warning: could not read the manifest in %s: %s" % (args.artifact, a["manifest_error"]), file=sys.stderr)
    if not project.manifests and not project.gradle_files and project.kind not in ("expo", "cordova", "unity") and not project.artifact:
        print("No Android project found under %s (no AndroidManifest.xml or Gradle files)." % project.root, file=sys.stderr)
        return 2

    auditor = Auditor(project, data, as_of, soon_days)
    for check in (auditor.check_target_sdk, auditor.check_build, auditor.check_page_size, auditor.check_native_abis,
                  auditor.check_billing, auditor.check_permissions, auditor.check_manifest_hygiene,
                  auditor.check_services, auditor.check_code, auditor.check_secrets, auditor.check_misc,
                  auditor.check_metadata, auditor.check_listing):
        check()

    ignore = {}
    for item in cfg.get("ignore", []) or []:
        if isinstance(item, str):
            ignore[item] = ""
        elif isinstance(item, dict) and item.get("id"):
            ignore[item["id"]] = item.get("reason", "")
    for i in args.ignore:
        ignore.setdefault(i, "ignored on the command line")
    ignored = [(f, ignore[f.id]) for f in auditor.findings if f.id in ignore]
    kept = [f for f in auditor.findings if f.id not in ignore]

    order = {"now": 0, "verify": 1, "soon": 2, "later": 3, "advisory": 4}
    findings = sorted(kept, key=lambda f: (order[f.bucket], Finding.RISK[f.risk], f.deadline or "", f.id))

    if args.data_safety:
        with open(args.data_safety, "w", encoding="utf-8") as f:
            f.write(data_safety_draft(auditor))
        print("Wrote %s" % args.data_safety, file=sys.stderr)

    if args.format == "json":
        v, why = verdict(findings)
        out = json.dumps({
            "project": project.root, "kind": project.kind, "as_of": as_of.isoformat(), "release_date": bool(release),
            "rules_last_verified": data["last_verified"], "soon_days": soon_days,
            "verdict": v, "verdict_reason": why, "manifest_source": project.manifest_source,
            "permissions": sorted(project.permissions), "declarations_needed": declarations_needed(findings),
            "findings": [f.to_dict() for f in findings],
            "ignored": [{"id": f.id, "reason": r} for f, r in ignored],
        }, indent=2, ensure_ascii=False)
    elif args.format == "sarif":
        out = render_sarif(project, findings)
    else:
        out = render_md(project, findings, as_of, soon_days, data, ignored, bool(release))

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(out)
        print("Wrote %s (%d findings)" % (args.out, len(findings)))
    else:
        sys.stdout.write(out + "\n")

    if dt.date.today() > parse_date(data["last_verified"]) + dt.timedelta(days=90):
        print("Warning: deadlines.json was last verified %s; refresh it from the Play policy deadlines page." % data["last_verified"], file=sys.stderr)

    if args.fail_on != "never":
        limit = {"now": {"now"}, "soon": {"now", "soon"}}[args.fail_on]
        if any(f.bucket in limit for f in findings):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
