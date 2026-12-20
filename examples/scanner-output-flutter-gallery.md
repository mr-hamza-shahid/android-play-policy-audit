# Google Play policy audit report

**Verdict: Ready after checks.** Nothing blocking in the code; confirm the 'Verify now' items and Play Console answers.

- **Project:** `gallery` (flutter)
- **Audit date:** 2026-12-17 (rules last verified 2026-12-17)
- **Permissions read from:** source manifests (no merged manifest found: run a release build, or pass --artifact, for exact results)
- **Manifests scanned:** 3, **Gradle files:** 4, **source files:** 192

| Bucket | Findings |
|---|---|
| 🔴 Fix now | 0 |
| 🔵 Verify now | 4 |
| 🟠 Fix soon | 3 |
| 🟡 Plan for later | 0 |
| ⚪ Advisory | 0 |

> This is an automated pre-check, not a Google review decision. Items marked *check* need a human or AI agent to confirm against the code and Play Console.

## 🔵 Verify now (allowed only with a declaration, disclosure or correct Play Console answers)

### Analytics / crash / attribution SDKs: crashlytics `DATA-SAFETY-SDKS`

- **Area:** Data safety · **Risk:** medium · **Certainty:** check
- **Evidence:** `com.google.firebase:firebase-crashlytics-gradle`
- **Why:** Data collected by third-party SDKs counts as collected by your app and must appear in the Data safety form. Mismatches are a frequent rejection reason.
- **Fix:** List what each SDK collects (device IDs, crash logs, app interactions, location...) and match the Data safety form.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10787469

### Store listing mentions other brands `META-BRANDS`

- **Area:** Metadata / impersonation · **Risk:** medium · **Certainty:** check
- **Evidence:** `android/fastlane/metadata/android/en-US/full_description.txt:3`
- **Why:** Using other brands' names or logos can be read as impersonation or keyword spam.
- **Fix:** Keep third-party brand names out of the title and short description; use them in the description only factually.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9888374

### No in-app privacy policy link found `PRIVACY-POLICY-IN-APP`

- **Area:** User data · **Risk:** medium · **Certainty:** check
- **Evidence:** project-wide (no single file)
- **Why:** Every app needs a privacy policy URL in Play Console; apps that handle personal or sensitive data should also link it inside the app, and must show a prominent disclosure before collecting sensitive data that users wouldn't expect.
- **Fix:** Add a privacy policy link in settings/about and on sign-up, and make sure the Play Console URL is live.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10144311

### targetSdk is a variable (flutter.targetSdkVersion) - confirm its value `TSDK-UNRESOLVED`

- **Area:** Target API level · **Risk:** medium · **Certainty:** check
- **Evidence:** `android/app/build.gradle:54`
- **Why:** The scanner could not resolve the value. Flutter's default `flutter.targetSdkVersion` depends on your Flutter SDK version.
- **Fix:** Confirm the built app targets API 36 or higher (e.g. `./gradlew :app:dependencies` is not enough - check the merged manifest or set it explicitly).
- **Policy:** https://support.google.com/googleplay/android-developer/answer/11926878

## 🟠 Fix soon (deadline within the next 180 days)

### AGP 7.4.2 is older than 8.5.1 (16 KB packaging) `16KB-OLD-AGP`

- **Area:** 16 KB page size · **Risk:** high · **Certainty:** likely · deadline **2027-02-01**
- **Evidence:** project-wide (no single file)
- **Why:** AGP below 8.5.1 does not zip-align uncompressed native libraries to 16 KB.
- **Fix:** Upgrade the Android Gradle Plugin to 8.5.1 or later.
- **Policy:** https://developer.android.com/guide/practices/page-sizes

### Verify 16 KB page-size support of the final bundle `16KB-VERIFY`

- **Area:** 16 KB page size · **Risk:** medium · **Certainty:** check · deadline **2027-02-01**
- **Evidence:** project-wide (no single file)
- **Why:** The project builds or bundles native code (flutter); third-party SDK .so files only appear in the built app.
- **Fix:** Build the release AAB/APK and check it with Android Studio's APK Analyzer or `zipalign -c -P 16 -v 4`. Upgrade any SDK whose libraries show as unaligned.
- **Policy:** https://developer.android.com/guide/practices/page-sizes

### Memory usage thresholds start 2027-02-15 `QUALITY-MEMORY`

- **Area:** Technical quality · **Risk:** low · **Certainty:** check · deadline **2027-02-15**
- **Evidence:** `applies to every app: measured in Play Console > Android vitals`
- **Why:** Memory usage must stay below Play's 90th-percentile thresholds.
- **Fix:** Watch Android vitals for memory; fix leaks and large bitmaps before the date.
- **Policy:** https://support.google.com/googleplay/android-developer/table/12921780

## Play Console checks the code can't show

- [ ] Data safety form matches what the app and every SDK collect, share, and whether data is encrypted in transit and deletable
- [ ] Privacy policy URL is live, names the app/developer, and covers all data in the Data safety form
- [ ] Account deletion web link is in the Data safety form (if users can create accounts)
- [ ] App access: reviewer login / demo credentials provided if any feature is behind a login
- [ ] Content rating questionnaire completed (unrated apps are not allowed)
- [ ] Target audience & content set correctly; if children are included, Families policy is met
- [ ] 'Contains ads' answer matches the app (ads from any SDK, including house ads, count)
- [ ] Permission declarations filed for every restricted permission and foreground service type the app keeps
- [ ] Government, financial, health, news or VPN app declarations completed if they apply
- [ ] Store listing: no impersonation, no misleading claims, screenshots show the real app
- [ ] Personal developer accounts created after 2023-11-13 need a closed test with at least 12 testers opted in for 14 days in a row before applying for production (https://support.google.com/googleplay/android-developer/answer/14151465)
- [ ] Every app must complete the Advertising ID declaration; apps targeting API 33+ that use the ad ID need the AD_ID permission (https://support.google.com/googleplay/android-developer/answer/6048248)
- [ ] Register the app's package name and signing key for Android developer verification (https://developer.android.com/developer-verification)

Policy Center: https://play.google/developer-content-policy/ · Deadlines: https://support.google.com/googleplay/android-developer/table/12921780
