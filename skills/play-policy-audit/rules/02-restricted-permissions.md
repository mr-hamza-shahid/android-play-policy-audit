# 02 · Restricted permissions

Sources: [Permissions and APIs that access sensitive information](https://support.google.com/googleplay/android-developer/answer/9888170) · [SMS and Call Log](https://support.google.com/googleplay/android-developer/answer/10208820) · [QUERY_ALL_PACKAGES](https://support.google.com/googleplay/android-developer/answer/10158779) · [REQUEST_INSTALL_PACKAGES](https://support.google.com/googleplay/android-developer/answer/12085295)

Always check the **merged manifest** (`app/build/intermediates/merged_manifests/...` or Android Studio's *Merged Manifest* tab, or `./gradlew :app:processReleaseMainManifest`). Libraries add permissions you never typed. Remove unwanted ones with `tools:node="remove"`.

## PERM-SMS-CALLLOG · READ_SMS, RECEIVE_SMS, SEND_SMS, WRITE_SMS, RECEIVE_MMS, RECEIVE_WAP_PUSH, READ_CALL_LOG, WRITE_CALL_LOG, PROCESS_OUTGOING_CALLS — NOW (critical unless default handler)
- Only the user's **default SMS, Phone or Assistant handler** (plus a short list of exceptions) may use them, after the Permissions Declaration Form is approved.
- **Common false need:** OTP reading → use the **SMS Retriever API** or **SMS User Consent API**; phone verification → **Digital Credentials API**.
- Flutter packages that add these: `telephony`, `another_telephony`, `sms_advanced`, `flutter_sms_inbox`, `call_log`. RN: `react-native-get-sms-android`, `react-native-call-log`.
- **SOON (Jan 27 2027):** `READ_CALL_LOG` for account verification by phone call is no longer an allowed use.

## PERM-QUERY-ALL-PACKAGES — VERIFY (high)
- Allowed only when seeing all installed apps is the core purpose (launcher, antivirus, device management, accessibility, browser...). Needs a Play Console declaration.
- **Fix:** targeted `<queries>` with `<package>` or `<intent>` elements. Flutter packages: `device_apps`, `installed_apps`, `external_app_launcher` (check their manifests).

## PERM-INSTALL-PACKAGES · REQUEST_INSTALL_PACKAGES — VERIFY (high)
- Only for apps whose core function is installing user-chosen packages (browsers, file managers, enterprise, companion apps). **Never for self-updates** (see 06).

## PERM-OVERLAY · SYSTEM_ALERT_WINDOW — VERIFY
- Overlays must not obscure other apps, mimic system UI, or show ads over other apps.

## PERM-BATTERY-OPT · REQUEST_IGNORE_BATTERY_OPTIMIZATIONS — VERIFY
- Allowed only when Doze/App Standby breaks the app's core function (e.g. VoIP, device companion). Otherwise send users to the settings screen without the direct-request intent, or don't ask.

## PERM-DEVICE-ADMIN · BIND_DEVICE_ADMIN / DeviceAdminReceiver — VERIFY (high)
- Must not prevent uninstall or be used for anything beyond the documented enterprise / security use.

## VPN-SERVICE · VpnService — VERIFY (high)
- Only when VPN is core functionality (or listed exceptions: parental control, enterprise, app usage tracking, device security, network tools, web browsing, carrier apps). No collecting personal data without disclosure and consent, no redirecting traffic for ads. Needs a declaration.

## PERM-PHONE-STATE / PERM-PHONE-NUMBERS — ADVISORY / VERIFY
- Often added by old SDKs. Remove if unused; never use call state or numbers for ads/analytics.

## Health Connect / BODY_SENSORS — VERIFY (high)
- `android.permission.health.*` needs the Health Connect declaration for approved use cases, a privacy policy, and the Health apps policy (no ads use or sale of health data). Request only the data types you use.
