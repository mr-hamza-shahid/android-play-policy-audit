# 06 · Accessibility API and Device & Network Abuse

Sources: [Accessibility API](https://support.google.com/googleplay/android-developer/answer/10964491) · [Device and Network Abuse](https://support.google.com/googleplay/android-developer/answer/9888379) · [Policy deadlines](https://support.google.com/googleplay/android-developer/table/12921780)

## ACCESSIBILITY-SERVICE — VERIFY (high)
- Any `AccessibilityService` needs: the use documented in the store listing, a prominent disclosure and consent screen before enabling, and the Play Console accessibility declaration.
- `android:isAccessibilityTool="true"` (in the service's XML config) only for apps built primarily for people with disabilities.
- Banned: changing settings without consent, blocking uninstall or disabling, bypassing privacy controls, deceptive UI, **remote call recording**.

## CODE-DYNAMIC-LOADING — NOW (high, confirm)
- Apps must not download executable code (dex, jar, .so) from anywhere other than Google Play. Look for `DexClassLoader`, `InMemoryDexClassLoader`, `System.load` of downloaded files, JS bundles that change native behaviour beyond what's reviewed. OTA JS updates (CodePush/Expo Updates) are tolerated only if they don't change the app's purpose or add policy-violating features — say so in the report.

## CODE-SELF-UPDATE — NOW (high, confirm)
- No self-updating outside Play: APK download + `application/vnd.android.package-archive` intents, `PackageInstaller` sessions in the Play build. Use the **In-App Updates API**. Flutter: `ota_update`, `app_installer`, `r_upgrade`; RN: `react-native-apk-installer`, `rn-update-apk`.

## CODE-ROOT — ADVISORY
- Root *detection* is fine; executing `su` to change the device is abuse.

## Interference
- No changing other apps' behaviour, no disabling security features, no unauthorized SMS/calls, no proxying traffic for others without consent, no crypto mining on device.

## APPFUNCTIONS — SOON/LATER (Apr 14 2027)
- Apps exposing AppFunctions (`androidx.appfunctions`, `@AppFunction`) must not deceive or manipulate AI agents, bypass security controls, or interfere with other apps.

## CODE-JS-INTERFACE — ADVISORY
- `addJavascriptInterface` on WebViews that load untrusted content is flagged by Play's App Security Improvement program.
