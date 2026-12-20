# 01 · Target SDK and platform requirements

Sources: [Target API level requirements](https://support.google.com/googleplay/android-developer/answer/11926878) · [16 KB page sizes](https://developer.android.com/guide/practices/page-sizes) · [Play Billing deprecation FAQ](https://developer.android.com/google/play/billing/deprecation-faq) · [Policy deadlines](https://support.google.com/googleplay/android-developer/table/12921780)

## TSDK-BELOW-REQUIRED · targetSdk below the current minimum — NOW (critical)
- **Look in:** `targetSdk` / `targetSdkVersion` in every app module's `build.gradle(.kts)`, version catalogs (`gradle/libs.versions.toml`), `gradle.properties`, root `ext {}` blocks. Flutter: `android/app/build.gradle(.kts)` (`flutter.targetSdkVersion` means "whatever this Flutter SDK defaults to"). Expo: `expo-build-properties` plugin in `app.json`, or the Expo SDK default.
- **Rule (as of Dec 2026):** phone apps must target **API 36** for new apps and updates (deadline Aug 31 2026, extension Nov 1 2026, now passed). Wear OS / Automotive 35, TV 34, XR 34.
- **Existing apps:** below API 35 (phone) the live app is hidden from new users on newer Android versions.
- **Confirm:** if the value is a variable, resolve it; for Flutter run `flutter --version` and check the default, or hard-code `targetSdk = 36`.
- **Fix:** raise `compileSdk` and `targetSdk`; walk through each skipped version's behaviour changes (edge-to-edge, predictive back, FGS types, exact alarms, photo picker, etc.).

## TSDK-NEXT · next yearly bump — LATER/SOON
- Google raises the minimum every **August 31** (extension to Nov 1). API 37 is **expected** for Aug 31 2027 but not yet announced. Treat as LATER until it is within 180 days.

## 16KB-* · 16 KB memory page size — SOON (Feb 1 2027)
- From **Feb 1 2027**, updates of apps targeting API 35+ that don't support 16 KB pages can't be released.
- **Look in:** `.so` files under `jniLibs/` or `libs/`, `CMakeLists.txt` / `Android.mk`, `ndkVersion`, AGP version (`com.android.application` plugin version or `agp` in the version catalog). Flutter and React Native apps always ship native code.
- **Confirm:** the scanner reads the ELF `PT_LOAD` alignment of `.so` files in the repo (needs ≥ 16384). Third-party SDK libraries only appear in the built app: build the release AAB/APK and run `zipalign -c -P 16 -v 4 app.apk` or Android Studio's APK Analyzer.
- **Fix:** AGP ≥ 8.5.1, NDK ≥ r28 (or `-Wl,-z,max-page-size=16384`), update every SDK with native code (ads, camera, ML, payment, video, Flutter/RN plugins).

## BILLING-OLD-PBL / BILLING-PBL-DEPRECATION · Play Billing Library version — NOW / LATER
- **Look in:** `com.android.billingclient:billing(-ktx)` version, version catalog `billing`. Wrappers: `in_app_purchase` (Flutter), `purchases_flutter` / `react-native-purchases` (RevenueCat), `react-native-iap`, `expo-in-app-purchases`, `flutter_inapp_purchase`.
- **Rule:** PBL 7 stopped being accepted Aug 31 2026 (extension Nov 1 2026) → **PBL 8+ required now**. PBL 8 ends Aug 31 2027 (extension Nov 1 2027).
- **Fix:** upgrade, re-test purchase, restore and subscription flows.

## BUILD-DEBUGGABLE · debuggable release — NOW (critical)
- `debuggable true` in the release buildType or `android:debuggable="true"` in the manifest. Play Console refuses the upload.

## BUILD-NO-R8 · DEX optimization — SOON (Feb 15 2027)
- Apps with > 10 MB of DEX code (games > 50 MB) must meet Play's optimization, shrinking and obfuscation thresholds. Enable `isMinifyEnabled = true` (+ `isShrinkResources`) for release and keep rules.

## QUALITY-MEMORY · memory thresholds — SOON (Feb 15 2027)
- Apps must stay under Play's 90th-percentile thresholds for anonymous RSS, swap and bitmap memory. Check Android vitals; look for large bitmaps, leaks, unbounded caches.

## Also check (advisory)
- `compileSdk` ≥ `targetSdk`; AGP and Kotlin versions that support the target.
- Android developer verification: apps must be registered by a verified developer (Play Console Home). Deadline Sep 30 2026 has passed; unregistered apps risk global removal.
