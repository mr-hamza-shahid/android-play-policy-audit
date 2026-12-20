# Google Play policy audit — AntennaPod

**Verdict: Ready after checks.** Nothing in the code blocks a release; confirm the foreground service declarations and the Data safety answers in Play Console.

> Automated pre-check on 2026-12-17 (rules verified 2026-12-17). Not a Google review decision.
> Example of a full agent run (`/play-audit`) on the open-source podcast app [AntennaPod](https://github.com/AntennaPod/AntennaPod), commit `3ba7f7d` (2026-12-16). AntennaPod is live on Google Play.

**Summary:** 0 fix now · 1 verify now · 1 fix soon · 1 plan for later · 4 advisory
**Most urgent:** confirm the two foreground service declarations (mediaPlayback, dataSync) in Play Console.
**Next deadline:** 2027-02-15 — Play's memory-usage thresholds; then targetSdk 37, expected 2027-08-31.

| | |
|---|---|
| Project type | native (Java/Kotlin, multi-module, phone + Wear OS) |
| targetSdk | 36 (`common.gradle:7`, `app-wearos/build.gradle:16`) |
| R8 | enabled for release (`app/build.gradle:37`) |
| Play Billing Library | not used (no in-app purchases found) |
| Permissions read from | source manifests (no release build in this run) |
| Declared permissions | 11 |

## 🔴 Fix now

Nothing found.

## 🔵 Verify now

### Foreground service types: mediaPlayback, dataSync `FGS-DECLARATION`
- **Evidence:** `playback/service/src/main/AndroidManifest.xml:24` (`Media3PlaybackService`, mediaPlayback), `app-wearos/src/main/AndroidManifest.xml:69` (WorkManager's `SystemForegroundService`, dataSync)
- **Why:** Apps targeting Android 14+ must declare every foreground service type in Play Console with a description, the user impact if the system defers it, and a video of the user starting it.
- **Confirmed:** playback is started by the user pressing play, a textbook mediaPlayback case. The Wear OS dataSync service is used for downloads the user starts; keep the declaration video showing that.
- **Fix:** nothing in code. Make sure both types are declared for the phone and Wear OS form factors.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/13392821

## 🟠 Fix soon (before 2027-02-15)

### Memory usage thresholds `QUALITY-MEMORY`
- **Evidence:** applies to every app; measured in Play Console > Android vitals
- **Why:** From 2027-02-15, apps must stay under Play's 90th-percentile thresholds for anonymous RSS, swap and bitmap memory.
- **Fix:** check Android vitals → Memory. Cover art bitmaps (loaded through the `:ui:glide` module) are the likely hotspot.
- **Policy:** https://support.google.com/googleplay/android-developer/table/12921780

## 🟡 Plan for later

### Next target SDK requirement: API 37 by 2027-08-31 `TSDK-NEXT-37`
- **Evidence:** `common.gradle:7`, `app-wearos/build.gradle:16`
- **Why:** Google raises the minimum target every August. API 37 is expected but not announced. Wear OS currently needs 35, which the app already meets.
- **Fix:** schedule the API 37 migration for mid-2027.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/11926878

## ⚪ Advisory

### Cleartext (HTTP) traffic allowed app-wide `NET-CLEARTEXT`
- **Evidence:** `app/src/main/AndroidManifest.xml:38`, `app-wearos/src/main/AndroidManifest.xml:19`
- **Why:** Podcast feeds are often plain HTTP, so this is intentional. It does make "data is encrypted in transit" a question to answer carefully in the Data safety form.
- **Fix:** keep it, and answer the Data safety encryption question accurately.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/10787469

### Legacy Bluetooth permission without maxSdkVersion `PERM-BLUETOOTH-LEGACY`
- **Evidence:** `app/src/main/AndroidManifest.xml:13`, `playback/service/src/main/AndroidManifest.xml:9`
- **Why:** `BLUETOOTH` only matters up to Android 11. Without `android:maxSdkVersion="30"` it stays in the permission list users and reviewers see on newer devices.
- **Fix:** add `android:maxSdkVersion="30"` to both entries.
- **Policy:** https://developer.android.com/develop/connectivity/bluetooth/bt-permissions

### Video player locked to landscape `QUALITY-LARGE-SCREEN`
- **Evidence:** `app/src/main/AndroidManifest.xml:172` (`Media3VideoPlayerActivity`, `sensorLandscape`)
- **Why:** From API 36 Android ignores orientation locks on screens 600dp and wider. For a video player that is harmless; the screen just rotates freely on tablets.
- **Fix:** none needed; test the player once on a tablet emulator.
- **Policy:** https://developer.android.com/about/versions/16/behavior-changes-16#adaptive-layouts

### Account deletion `ACCOUNT-DELETION` (agent review)
- **Evidence:** `GpodderAuthenticationFragment.java`
- **Why:** The app signs in to gpodder.net or Nextcloud for sync but doesn't create accounts itself. Google's account-deletion rule covers accounts created from within the app, so it doesn't apply.
- **Fix:** none.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/13327111

## Needs your input
- None.

## Dismissed
- *(scanner, earlier draft)* An `ACCOUNT-DELETION-MISSING` match on the variable `createAccountWarning`. The variable controls a warning label; the app never creates accounts. The regex was tightened.
- *(scanner, earlier draft)* A `CODE-HW-IDS` match on `SynchronizationCredentials.getDeviceId()`. That is the app's own sync device name, not the telephony IMEI. The scanner now only checks files that use `TelephonyManager`.

## Agent review of areas the scanner can't see
- **Payments:** no billing or payment SDKs and no in-app digital goods.
- **Ads:** none.
- **UGC / AI:** none.
- **Privacy policy:** linked in-app (`ui/preferences/src/main/res/xml/preferences_about.xml:18`).
- **Permissions:** no restricted permissions in the source manifests. Media, notification and boot permissions are normal for a podcast player.

## Play Console checks the code can't show
- [ ] Data safety form matches what the app and every SDK collect and share (no analytics SDK found)
- [ ] Privacy policy URL is live and matches the Data safety form
- [ ] Account deletion web link — not required (no in-app account creation)
- [ ] App access: not needed (no login wall)
- [ ] Content rating questionnaire completed
- [ ] Target audience & content correct
- [ ] Ads declaration: "No ads"
- [ ] Foreground service declarations for mediaPlayback and dataSync
- [ ] Store listing: no impersonation or misleading claims
- [ ] App registered for Android developer verification
