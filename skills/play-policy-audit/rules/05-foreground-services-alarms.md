# 05 · Foreground services, full-screen intents and exact alarms

Sources: [Foreground service and full-screen intent requirements](https://support.google.com/googleplay/android-developer/answer/13392821) · [FGS types (developer docs)](https://developer.android.com/develop/background-work/services/fgs/service-types) · [Permissions policy](https://support.google.com/googleplay/android-developer/answer/9888170)

## FGS-DECLARATION · every foreground service type — VERIFY
- Apps targeting Android 14+ must declare each type (camera, connectedDevice, dataSync, health, location, mediaPlayback, mediaProjection, mediaProcessing, microphone, phoneCall, remoteMessaging, specialUse...) in Play Console with: what the feature does, the user impact if the system defers it, a **video** of the user starting it, and the use case.
- **Confirm:** each `<service android:foregroundServiceType>` (merged manifest too — media, download and location libraries add services) maps to a user-started, user-noticeable task. Background sync, analytics upload or "keep app alive" are not valid; use WorkManager.
- Flutter: `flutter_foreground_task`, `flutter_background_service`, `audio_service`, `just_audio_background`; RN: `react-native-background-actions`, `notifee` foreground service, `react-native-track-player`.

## FGS-SPECIAL-USE — VERIFY (high)
- Reviewed case by case; rejected when a standard type or WorkManager fits.

## FGS-NO-TYPE — VERIFY
- `FOREGROUND_SERVICE` without any typed service: on targetSdk 34+ `startForeground` throws without a type. Check the merged manifest.

## FGS-GEOFENCING — SOON (Jan 27 2027)
- See 03-location.

## PERM-FULL-SCREEN-INTENT · USE_FULL_SCREEN_INTENT — VERIFY
- Requires a Play Console declaration. Only **calling** and **alarm** apps get it by default (Android 14+); other apps must check `NotificationManager.canUseFullScreenIntent()` and degrade gracefully. `flutter_local_notifications` with `fullScreenIntent: true` adds it.

## PERM-USE-EXACT-ALARM · USE_EXACT_ALARM — VERIFY (high)
- Only alarm clock, timer, and calendar apps showing event notifications. Others are rejected.

## PERM-SCHEDULE-EXACT-ALARM · SCHEDULE_EXACT_ALARM — ADVISORY
- User-granted and denied by default on newer Android. Guard with `canScheduleExactAlarms()` and fall back to inexact alarms or WorkManager. Reminders that can be a few minutes late don't need exact alarms.
