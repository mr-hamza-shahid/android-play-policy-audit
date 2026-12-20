# 07 · User data, privacy policy and Data safety

Sources: [User Data policy](https://support.google.com/googleplay/android-developer/answer/10144311) · [Data safety form](https://support.google.com/googleplay/android-developer/answer/10787469) · [Advertising ID](https://support.google.com/googleplay/android-developer/answer/6048248)

## PRIVACY-POLICY-IN-APP — VERIFY
- Every app needs a privacy policy URL in Play Console (active, public, non-PDF, names the app/developer, covers all data types, retention and deletion). Apps that handle personal or sensitive data should also link it inside the app (settings/about, sign-up).

## Prominent disclosure and consent — VERIFY (high when sensitive data is collected unexpectedly)
- Required when the app collects personal or sensitive data that users wouldn't reasonably expect for the feature they're using (e.g. installed apps list, location in the background, contacts upload, SMS, phone number). Must be shown in normal app use (not only in the privacy policy), describe the data and use, and require an affirmative action. Look for the runtime permission request and check a disclosure screen precedes it.

## DATA-SAFETY-SDKS — VERIFY
- Data collected by SDKs is the app's responsibility. Build an inventory: analytics (Firebase, Amplitude, Mixpanel), crash (Crashlytics, Sentry), attribution (AppsFlyer, Adjust, Branch), ads, push (OneSignal), session replay (Clarity, Smartlook), auth, maps, payments.
- For each: data types (device or other IDs, app interactions, crash logs, diagnostics, location, personal info, financial info), collected vs shared, optional vs required, purpose, encrypted in transit, deletable.
- Mismatches between declared and observed behaviour are a common rejection and removal reason.

## AI services (July 2026 clarification)
- User Data rules also apply to data sent to **third-party AI integrations** (prompts with personal info, images, voice). Disclose it in Data safety and the privacy policy; follow limited use and consent rules.

## CODE-HW-IDS · non-resettable identifiers — VERIFY (high)
- IMEI, MEID, serial, SIM serial must not be linked to personal data or the advertising ID, nor used for ads. Prefer the Firebase installation ID or an app-scoped UUID. `ANDROID_ID` must not be bridged with AD_ID.

## Advertising ID (AD_ID)
- Apps targeting Android 13+ that use the advertising ID need `com.google.android.gms.permission.AD_ID` and the Advertising ID declaration in Play Console. Child-directed apps must not transmit AD_ID.

## NET-CLEARTEXT — ADVISORY
- App-wide cleartext makes "data is encrypted in transit" in Data safety hard to claim. Use `network_security_config` with specific domains if needed.

## Sensitive data
- No selling personal or sensitive data. No collecting data unrelated to the app's features. Financial, health, contacts, SMS and location data have extra rules in their own policies.
