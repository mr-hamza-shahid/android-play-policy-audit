# Google Play policy audit report

**Verdict: Not ready.** At least one item blocks the upload or breaks a hard rule today.

- **Project:** `bad-sample-app` (native)
- **Audit date:** 2026-12-17 (rules last verified 2026-12-17)
- **Permissions read from:** source manifests (no merged manifest found: run a release build, or pass --artifact, for exact results)
- **Manifests scanned:** 1, **Gradle files:** 3, **source files:** 3

| Bucket | Findings |
|---|---|
| 🔴 Fix now | 11 |
| 🔵 Verify now | 7 |
| 🟠 Fix soon | 6 |
| 🟡 Plan for later | 2 |
| ⚪ Advisory | 5 |

> This is an automated pre-check, not a Google review decision. Items marked *check* need a human or AI agent to confirm against the code and Play Console.

## 🔴 Fix now (blocks release or risks removal today)

### Play Billing Library 6.2.1 is no longer accepted `BILLING-OLD-PBL`

- **Area:** Payments · **Risk:** critical · **Certainty:** confirmed
- **Evidence:** `gradle/libs.versions.toml:3`
- **Why:** New apps and updates must use a supported Play Billing Library; v6 stopped being accepted on 2025-08-31 (extension 2025-11-01).
- **Fix:** Upgrade to the latest Play Billing Library major version and re-test purchase flows.
- **Policy:** https://developer.android.com/google/play/billing/deprecation-faq

### SMS / Call Log permissions: READ_SMS, READ_CALL_LOG `PERM-SMS-CALLLOG`

- **Area:** Restricted permissions · **Risk:** critical · **Certainty:** likely
- **Evidence:** `app/src/main/AndroidManifest.xml:4`, `app/src/main/AndroidManifest.xml:5`
- **Why:** Only apps that are the user's default SMS, Phone or Assistant handler (or a listed exception) may use these, and only after Google approves the Permissions Declaration Form. Most apps that request them are rejected.
- **Fix:** Remove them. For OTP use the SMS Retriever or SMS User Consent API; for phone verification use the Digital Credentials API.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10208820

### targetSdk 34 is below the required API 36 `TSDK-BELOW-REQUIRED`

- **Area:** Target API level · **Risk:** critical · **Certainty:** confirmed
- **Evidence:** `app/build.gradle.kts:8`
- **Why:** Google Play rejects new apps and updates that target below API 36 (phone devices). It is also below API 35, so the live app is already hidden from new users on newer Android versions.
- **Fix:** Raise compileSdk and targetSdk to 36, then test the behaviour changes for each API level you skip.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/11926878

### Account creation found but no account deletion `ACCOUNT-DELETION-MISSING`

- **Area:** Account deletion · **Risk:** high · **Certainty:** likely
- **Evidence:** `app/src/main/java/com/example/notes/AuthRepository.kt:6`
- **Why:** Apps that let users create an account from within the app must offer account (and data) deletion inside the app AND through a web link entered in the Data safety form. (Accounts created only on a third-party service the app connects to are out of scope.)
- **Fix:** Add a 'Delete account' option (e.g. in settings) that deletes the account and its data, publish a web deletion page, and enter its URL in Play Console.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/13327111

### APK install / download code `CODE-SELF-UPDATE`

- **Area:** Device and Network Abuse · **Risk:** high · **Certainty:** check
- **Evidence:** `app/src/main/java/com/example/notes/Updater.kt:8`
- **Why:** An app distributed on Play may not update itself by any method other than Google Play.
- **Fix:** Remove self-update/APK install code from the Play build; use the In-App Updates API.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9888379

### Third-party payment SDK found (com.stripe:stripe-android) `PAY-THIRD-PARTY`

- **Area:** Payments · **Risk:** high · **Certainty:** check
- **Evidence:** `com.stripe:stripe-android`
- **Why:** Digital goods and services (premium features, subscriptions, coins, content) must be sold through Google Play Billing unless the app is in an approved alternative/external billing program. Physical goods and real-world services may use other processors.
- **Fix:** Confirm the SDK is only used for physical goods/services; otherwise move digital purchases to Play Billing.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9858738

### Background location (ACCESS_BACKGROUND_LOCATION) `PERM-BG-LOCATION`

- **Area:** Location · **Risk:** high · **Certainty:** check
- **Evidence:** `app/src/main/AndroidManifest.xml:7`
- **Why:** Needs a core feature that truly needs location while the app is closed, a Play Console declaration with a video, and an in-app prominent disclosure before the runtime prompt. Ads/analytics are never a valid reason.
- **Fix:** Remove it if foreground location is enough; otherwise add the prominent disclosure screen and prepare the declaration video.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9799150

### REQUEST_INSTALL_PACKAGES `PERM-INSTALL-PACKAGES`

- **Area:** Restricted permissions · **Risk:** high · **Certainty:** check
- **Evidence:** `app/src/main/AndroidManifest.xml:13`
- **Why:** Allowed only when installing other apps is core (browsers, file managers, enterprise, companion apps). Never for self-updates.
- **Fix:** Remove it unless installing user-chosen packages is the app's core purpose.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/12085295

### Broad photo/video access: READ_MEDIA_IMAGES `PERM-PHOTO-VIDEO`

- **Area:** Storage · **Risk:** high · **Certainty:** check
- **Evidence:** `app/src/main/AndroidManifest.xml:9`
- **Why:** Only apps whose core function needs broad media access (e.g. gallery, photo editor managing the library) may keep these, with a Play Console declaration. Others must use the Android Photo Picker.
- **Fix:** Switch to the Photo Picker (PickVisualMedia) and remove these permissions.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/14115180

### QUERY_ALL_PACKAGES (see every installed app) `PERM-QUERY-ALL-PACKAGES`

- **Area:** Restricted permissions · **Risk:** high · **Certainty:** check
- **Evidence:** `app/src/main/AndroidManifest.xml:8`
- **Why:** Allowed only when the app's core purpose needs to see all apps (launchers, antivirus, device management, etc.) and a Play Console declaration is approved.
- **Fix:** Replace with a targeted <queries> block for the packages or intents you need.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10158779

### USE_EXACT_ALARM `PERM-USE-EXACT-ALARM`

- **Area:** Alarms · **Risk:** high · **Certainty:** check
- **Evidence:** `app/src/main/AndroidManifest.xml:12`
- **Why:** Restricted to alarm clock, timer and calendar apps that show event notifications.
- **Fix:** Use SCHEDULE_EXACT_ALARM (user-granted) or inexact alarms / WorkManager unless you are an alarm, timer or calendar app.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9888170

## 🔵 Verify now (allowed only with a declaration, disclosure or correct Play Console answers)

### Ads SDKs: play-services-ads `ADS-SDK`

- **Area:** Ads & Families · **Risk:** medium · **Certainty:** check
- **Evidence:** `com.google.android.gms:play-services-ads`
- **Why:** Ads policy bans disruptive/unexpected full-screen ads (e.g. on app launch or exit, during gameplay without a break) and ads that mimic app UI. If children are in your target audience, only Families self-certified ad SDKs are allowed. Ads use must be declared in Play Console and in Data safety.
- **Fix:** Review ad placement, set the 'Contains ads' declaration, check the target audience, and declare advertising ID / data shared with ad networks.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9857753

### Advertising ID: keep the Play Console declaration consistent `CONSOLE-AD-ID`

- **Area:** Ads & Families · **Risk:** medium · **Certainty:** check
- **Evidence:** `dependency com.google.android.gms:play-services-ads`, `dependency com.google.firebase:firebase-analytics`
- **Why:** The app (or an SDK such as AdMob or Firebase Analytics) uses the advertising ID. Play Console's Advertising ID declaration, the Data safety form and the merged manifest must agree; apps for children must not send it.
- **Fix:** Answer 'Yes' in App content > Advertising ID and list the uses. If you don't use it, remove it with <uses-permission android:name="com.google.android.gms.permission.AD_ID" tools:node="remove"/> and disable collection in the SDKs.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/6048248

### Analytics / crash / attribution SDKs: firebase-analytics `DATA-SAFETY-SDKS`

- **Area:** Data safety · **Risk:** medium · **Certainty:** check
- **Evidence:** `com.google.firebase:firebase-analytics`
- **Why:** Data collected by third-party SDKs counts as collected by your app and must appear in the Data safety form. Mismatches are a frequent rejection reason.
- **Fix:** List what each SDK collects (device IDs, crash logs, app interactions, location...) and match the Data safety form.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10787469

### Foreground service types: location `FGS-DECLARATION`

- **Area:** Foreground services · **Risk:** medium · **Certainty:** check
- **Evidence:** `app/src/main/AndroidManifest.xml (.TrackingService)`
- **Why:** Apps targeting Android 14+ must declare every foreground service type in Play Console with a description, user impact and a video showing the user starting the feature.
- **Fix:** Make sure each type matches a real user-started task; use WorkManager for deferrable work. Prepare the declaration videos.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/13392821

### Store listing mentions other brands `META-BRANDS`

- **Area:** Metadata / impersonation · **Risk:** medium · **Certainty:** check
- **Evidence:** `fastlane/metadata/android/en-US/full_description.txt:1`
- **Why:** Using other brands' names or logos can be read as impersonation or keyword spam.
- **Fix:** Keep third-party brand names out of the title and short description; use them in the description only factually.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9888374

### Ranking / superlative claims in the store listing `META-CLAIMS`

- **Area:** Metadata / impersonation · **Risk:** medium · **Certainty:** check
- **Evidence:** `fastlane/metadata/android/en-US/full_description.txt:1`
- **Why:** Play's metadata policy bans unverifiable performance or ranking claims and keyword stuffing.
- **Fix:** Remove superlatives such as '#1' or 'best' from the title, icon text and descriptions.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9898842

### No in-app privacy policy link found `PRIVACY-POLICY-IN-APP`

- **Area:** User data · **Risk:** medium · **Certainty:** check
- **Evidence:** project-wide (no single file)
- **Why:** Every app needs a privacy policy URL in Play Console; apps that handle personal or sensitive data should also link it inside the app, and must show a prominent disclosure before collecting sensitive data that users wouldn't expect.
- **Fix:** Add a privacy policy link in settings/about and on sign-up, and make sure the Play Console URL is live.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10144311

## 🟠 Fix soon (deadline within the next 180 days)

### Location foreground service used alongside geofencing `FGS-GEOFENCING`

- **Area:** Foreground services · **Risk:** high · **Certainty:** check · deadline **2027-01-27**
- **Evidence:** `app/src/main/java/com/example/notes/TrackingService.kt:5`
- **Why:** Geofencing removed as an approved foreground service use case (2027-01-27).
- **Fix:** Use the Geofence API's own callbacks instead of a location foreground service for geofencing.
- **Policy:** https://support.google.com/googleplay/android-developer/table/12921780

### READ_CALL_LOG for phone verification ends 2027-01-27 `PERM-CALLLOG-VERIFY`

- **Area:** Restricted permissions · **Risk:** high · **Certainty:** check · deadline **2027-01-27**
- **Evidence:** `app/src/main/AndroidManifest.xml:5`
- **Why:** READ_CALL_LOG no longer allowed for phone-call account verification.
- **Fix:** Switch phone-number verification to the Digital Credentials API or SMS Retriever API.
- **Policy:** https://support.google.com/googleplay/android-developer/table/12921780

### READ_CONTACTS (broad contacts access) `PERM-CONTACTS`

- **Area:** Contacts · **Risk:** high · **Certainty:** check · deadline **2027-01-27**
- **Evidence:** `app/src/main/AndroidManifest.xml:11`
- **Why:** Broad contacts access restricted; use the Android Contact Picker (2027-01-27). Only apps that need broad contacts access as core functionality may keep it.
- **Fix:** Use the Android Contact Picker for picking a few contacts and remove READ_CONTACTS.
- **Policy:** https://support.google.com/googleplay/android-developer/table/12921780

### R8 minify is off for all build types `BUILD-NO-R8`

- **Area:** Technical quality · **Risk:** medium · **Certainty:** check · deadline **2027-02-15**
- **Evidence:** `app/build.gradle.kts:13`
- **Why:** From 2027-02-15 apps with more than 10 MB of DEX code (games 50 MB) must meet Play's optimization, shrinking and obfuscation thresholds.
- **Fix:** Enable `isMinifyEnabled = true` and `isShrinkResources = true` for release, add keep rules, and test the release build.
- **Policy:** https://support.google.com/googleplay/android-developer/table/12921780

### Sign-in found but no Restore Credentials (zero-tap sign-in) `QUALITY-RESTORE-CREDENTIALS`

- **Area:** Technical quality · **Risk:** medium · **Certainty:** likely · deadline **April 2027**
- **Evidence:** `app/src/main/java/com/example/notes/AuthRepository.kt:3`
- **Why:** From April 2027 apps with sign-in (optional or required) must restore the user's sign-in on a new device with the Restore Credentials API to keep full publishing and visibility. Games are exempt for now.
- **Fix:** Create a restore key after sign-in with Credential Manager's CreateRestoreCredentialRequest and read it on first launch; see the Restore Credentials guide.
- **Policy:** https://android-developers.googleblog.com/2026/08/app-quality-memory-optimization-secure-onboarding.html

### Memory usage thresholds start 2027-02-15 `QUALITY-MEMORY`

- **Area:** Technical quality · **Risk:** low · **Certainty:** check · deadline **2027-02-15**
- **Evidence:** `applies to every app: measured in Play Console > Android vitals`
- **Why:** Memory usage must stay below Play's 90th-percentile thresholds.
- **Fix:** Watch Android vitals for memory; fix leaks and large bitmaps before the date.
- **Policy:** https://support.google.com/googleplay/android-developer/table/12921780

## 🟡 Plan for later (known future deadline)

### Next target SDK requirement: API 37 by 2027-08-31 `TSDK-NEXT-37`

- **Area:** Target API level · **Risk:** high · **Certainty:** likely · deadline **2027-08-31**
- **Evidence:** `app/build.gradle.kts:8`
- **Why:** Play's yearly target API bump (phone). Status: expected (Google raises it every August; not announced yet).
- **Fix:** Plan the API 37 migration early: read the Android behaviour changes for that version.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/11926878

### Precise location: location button rules for API 37+ `PERM-LOCATION-BUTTON`

- **Area:** Location · **Risk:** medium · **Certainty:** check · deadline **with targetSdk 37 (expected 2027-08-31)**
- **Evidence:** `app/src/main/AndroidManifest.xml:6`
- **Why:** From 2027-01-27, apps targeting API 37+ must use the Android location button for one-time or infrequent precise location; broader ACCESS_FINE_LOCATION needs a declaration. This bites when you move to targetSdk 37 (expected by Aug 2027).
- **Fix:** Check whether coarse location or the location button covers your use; plan it with the API 37 migration.
- **Policy:** https://support.google.com/googleplay/android-developer/table/12921780

## ⚪ Advisory (good practice, low risk)

### AD_ID permission not in your manifest (ads SDK usually merges it) `ADS-AD-ID`

- **Area:** Ads & Families · **Risk:** low · **Certainty:** check
- **Evidence:** project-wide (no single file)
- **Why:** Apps targeting Android 13+ that use the advertising ID need the AD_ID permission and must declare it in Play Console.
- **Fix:** Check the merged manifest; keep the Advertising ID declaration consistent with it.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/6048248

### Listing locale en-US has no title `META-MISSING-TITLE`

- **Area:** Metadata / impersonation · **Risk:** low · **Certainty:** check
- **Evidence:** `en-US`
- **Why:** Each listing language needs a title.
- **Fix:** Add title.txt for this locale.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9898842

### Cleartext (HTTP) traffic allowed app-wide `NET-CLEARTEXT`

- **Area:** Security / Data safety · **Risk:** low · **Certainty:** confirmed
- **Evidence:** `app/src/main/AndroidManifest.xml`
- **Why:** The Data safety form asks whether data is encrypted in transit; app-wide cleartext makes 'yes' hard to claim.
- **Fix:** Remove usesCleartextTraffic or limit it with a network_security_config domain list.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10787469

### READ_EXTERNAL_STORAGE without maxSdkVersion `PERM-READ-EXT-STORAGE`

- **Area:** Storage · **Risk:** low · **Certainty:** confirmed
- **Evidence:** `app/src/main/AndroidManifest.xml:10`
- **Why:** It does nothing on Android 13+ and reviewers read it as a broad-storage request.
- **Fix:** Add android:maxSdkVersion="32" or remove it.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10467955

### Libraries will add permissions your manifest doesn't show `MERGED-PERMISSIONS`

- **Area:** Restricted permissions · **Risk:** info · **Certainty:** likely
- **Evidence:** `android.permission.ACCESS_NETWORK_STATE from com.google.android.gms:play-services-ads`, `com.google.android.gms.permission.AD_ID from com.google.android.gms:play-services-ads, com.google.firebase:firebase-analytics`
- **Why:** The release manifest is merged from every library. Play reviews the merged result, so declarations and Data safety must cover these too.
- **Fix:** Build once and re-run with the merged manifest (it is read automatically from build/intermediates) or pass --artifact app-release.aab.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9888170

## Play Console declarations you'll need

Based on the findings above. File these in Play Console > App content before you submit.

- [ ] Permissions Declaration Form: SMS and Call Log
- [ ] Location permissions declaration (background location, with video)
- [ ] QUERY_ALL_PACKAGES declaration
- [ ] Photo and video permissions declaration
- [ ] REQUEST_INSTALL_PACKAGES declaration
- [ ] Exact alarm declaration
- [ ] Foreground service declaration (one entry and video per type)
- [ ] Advertising ID declaration and 'Contains ads'
- [ ] Data safety: account deletion URL
- [ ] Contacts permission declaration (from the 2027 contacts policy)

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
