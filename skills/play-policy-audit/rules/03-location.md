# 03 · Location

Sources: [Background location](https://support.google.com/googleplay/android-developer/answer/9799150) · [Policy deadlines](https://support.google.com/googleplay/android-developer/table/12921780)

## PERM-BG-LOCATION · ACCESS_BACKGROUND_LOCATION — VERIFY (high)
- Needs: a core feature that clearly needs location while the app is not visible, a **prominent in-app disclosure** shown *before* the runtime prompt (what data, why, that it's used in the background), and a Play Console declaration with a **video** of the feature.
- Never valid: ads, analytics, "better experience", sending location to a server occasionally.
- **Confirm:** find where the permission is requested (`ACCESS_BACKGROUND_LOCATION`, `Permission.locationAlways` in Flutter `permission_handler`, `requestBackgroundPermissionsAsync` in Expo) and check a disclosure screen comes first.
- Flutter: `geolocator`, `background_location`, `flutter_background_geolocation`; RN: `react-native-background-geolocation`, `expo-location` with background mode.

## PERM-LOCATION-BUTTON · precise location on API 37+ — LATER (SOON once you target 37)
- From **Jan 27 2027**, apps targeting **API 37+** must use the Android **location button** for one-time or infrequent precise location. Broader `ACCESS_FINE_LOCATION` needs a declaration explaining why the button or coarse location is not enough.
- **Fix:** if you only need the city/region, request `ACCESS_COARSE_LOCATION` only.

## FGS-GEOFENCING · location foreground service for geofencing — SOON (Jan 27 2027)
- Geofencing is removed as an approved foreground-service use case. Use the Geofence API's broadcast/PendingIntent callbacks instead of keeping a location FGS alive.

## Data safety
- Declare approximate vs precise location correctly (Google added guidance in July 2026), whether it's shared with third parties, and if it's collected in the background.
