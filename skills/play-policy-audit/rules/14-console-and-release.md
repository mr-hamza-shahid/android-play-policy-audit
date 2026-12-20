# 14 · Play Console, release builds and launch gates

Things that stop a release even when the policy side is clean. Most live in Play Console, so the code can only hint at them.

## Release build hygiene — NOW

| Check | Finding id | Look for | Fix |
|---|---|---|---|
| Test-only build | `MANIFEST-TEST-ONLY` | `android:testOnly="true"` in the built manifest (Android Studio "Run" builds set it) | Upload a build from `bundleRelease` / `flutter build appbundle`, never from Run |
| Debuggable release | `BUILD-DEBUGGABLE`, `MANIFEST-DEBUGGABLE` | `debuggable true` in a release build type, or `android:debuggable="true"` | Remove it; Play rejects debuggable uploads |
| Missing `android:exported` | `MANIFEST-EXPORTED-MISSING` | Activity/service/receiver with an intent filter and no `exported` (target 31+) | Add `android:exported="true"` or `"false"`; the build fails to install otherwise |
| No 64-bit code | `NATIVE-NO-64BIT` | `.so` files only in `armeabi-v7a` / `x86` | Ship `arm64-v8a` (and `x86_64`) too; Play requires 64-bit since 2019, TV since Aug 2026 |
| Secrets in the app | `SECURITY-SECRETS` | Server keys (cloud, payments, AI providers), private keys, service-account JSON | Rotate the key, move it to your server |

How to confirm: pass the built bundle with `--artifact app/build/outputs/bundle/release/app-release.aab`, or run a release build once so `build/intermediates/merged_manifest*/release/` exists. The scanner then reads exactly what Play will see.

## Large screens — VERIFY

`QUALITY-LARGE-SCREEN`: from Android 16 (API 36) the system ignores orientation locks and `resizeableActivity="false"` on screens 600dp and wider. An app locked to portrait will be stretched or letterboxed on tablets and foldables. Test on a tablet emulator and remove the locks, or keep them only for games (games are exempt). Source: https://developer.android.com/about/versions/16/behavior-changes-16#adaptive-layouts

## Account and app gates — CHECK IN PLAY CONSOLE

- **Production access for new personal accounts.** Accounts created after 13 Nov 2023 must run a closed test with at least 12 testers opted in for 14 days in a row before they can apply for production. Plan this two weeks before launch. https://support.google.com/googleplay/android-developer/answer/14151465
- **Android developer verification.** Google is rolling out developer verification for apps installed on certified Android devices; register your package name and signing key in Play Console. https://developer.android.com/developer-verification
- **App access.** If any part of the app is behind a login, a paywall or a location, give reviewers working demo credentials and steps in App content > App access. Missing access is one of the most common rejection reasons.
- **Advertising ID declaration.** Every app answers it. If you target API 33+ and use the ad ID (most ads and attribution SDKs do), the `AD_ID` permission must be in the merged manifest (`CONSOLE-AD-ID`, `ADS-AD-ID`).
- **Data safety, content rating, target audience, ads declaration, government/financial/health/news declarations** — see rules 07, 10 and 11.

## Deceptive behaviour during review — VERIFY

`DECEPTIVE-REVIEW-MODE` fires on names like `isReviewMode` or `is_in_review`. Play removes apps that show reviewers something different from what users get (for example a remote flag that hides a paywall or a feature until approval). If the name is an ordinary feature (a flashcard "review mode"), ignore the finding in `.play-audit.json` with that reason. https://support.google.com/googleplay/android-developer/answer/9888077

## Sign-in restore — SOON (April 2027)

`QUALITY-RESTORE-CREDENTIALS`: apps with sign-in (optional or required) must restore the user's sign-in on a new device with Credential Manager's Restore Credentials API, or lose full publishing and visibility. Games are exempt for now. Add `CreateRestoreCredentialRequest` after sign-in and `GetRestoreCredentialOption` on first launch. https://developer.android.com/identity/sign-in/restore-credentials

## Store listing limits — NOW

`META-LENGTH`, `META-MISSING-TITLE`, `META-SCREENSHOTS`: title ≤ 30 characters, short description ≤ 80, full description ≤ 4000, at least 2 phone screenshots. The scanner reads `fastlane/metadata/android/<locale>/`. https://support.google.com/googleplay/android-developer/answer/9859152

## Minimum functionality — VERIFY

`QUALITY-WEBVIEW-WRAPPER`: a small native app that only loads a website in a WebView is rejected under Spam and Minimum Functionality. Add real app features, or publish a Trusted Web Activity for a site you own. https://support.google.com/googleplay/android-developer/answer/9898783
