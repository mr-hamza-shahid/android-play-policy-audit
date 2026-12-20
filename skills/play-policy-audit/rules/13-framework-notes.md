# 13 · Framework notes (Flutter, React Native, Expo)

## Flutter
- Android project: `android/app/build.gradle(.kts)`, `android/app/src/main/AndroidManifest.xml`, `android/build.gradle`, `android/settings.gradle` (AGP version).
- `flutter.targetSdkVersion` / `flutter.compileSdkVersion` come from the installed Flutter SDK. Resolve them (`flutter --version`, Flutter's `flutter.groovy`/`FlutterExtension`) or set explicit numbers.
- Plugins add permissions through their own manifests. Check `pubspec.yaml`/`pubspec.lock` for: `geolocator`, `location`, `permission_handler` (adds nothing by itself), `photo_manager`, `telephony`, `call_log`, `flutter_contacts`, `flutter_local_notifications` (exact alarms, full-screen intent), `flutter_foreground_task`, `flutter_background_service`, `device_apps`/`installed_apps` (QUERY_ALL_PACKAGES), `ota_update` (REQUEST_INSTALL_PACKAGES), `google_mobile_ads`, `in_app_purchase`, `purchases_flutter`.
- Best truth: build once (`flutter build appbundle`) and read `build/app/intermediates/merged_manifests/release/.../AndroidManifest.xml` or the bundle's manifest via `bundletool dump manifest`.

## React Native (bare)
- `android/` folder works like native. Check `node_modules/<lib>/android/src/main/AndroidManifest.xml` for libraries that add permissions or services (react-native-permissions does not add any; `react-native-geolocation-service`, `react-native-background-geolocation`, `react-native-contacts`, `react-native-get-sms-android`, `@notifee/react-native`, `react-native-track-player`).
- CodePush / OTA: allowed only for JS/asset changes that don't change the app's purpose or add policy-violating features.

## Expo (managed)
- No `android/` folder: permissions are in `app.json` → `expo.android.permissions` and are added by config plugins (`expo-location`, `expo-media-library`, `expo-contacts`, `expo-notifications`). Use `npx expo prebuild --no-install` or `npx expo config --type introspect` to see the generated manifest.
- Target SDK comes from the Expo SDK version or `expo-build-properties` (`android.targetSdkVersion`).
- `expo.android.blockedPermissions` removes unwanted permissions.

## Capacitor (Ionic)

- Native project is in `android/`; the scanner reads it like a native app. Web code is in `src/` and `www/`.
- Plugins add permissions through their own manifests: check `node_modules/@capacitor/*/android/src/main/AndroidManifest.xml` and the merged manifest.
- `capacitor.config.*` with `server.url` pointing at a live website makes the app a WebView wrapper (rule 14) and loads code from outside the bundle (rule 06).
- `android.allowMixedContent: true` allows cleartext content.

## Cordova

- `config.xml` holds `<preference name="android-targetSdkVersion">`, `android-minSdkVersion` and `<edit-config>` blocks that inject permissions. The scanner reads the target SDK from there.
- Old plugins often add `READ_EXTERNAL_STORAGE`, `READ_PHONE_STATE` or `REQUEST_INSTALL_PACKAGES`; check `platforms/android/app/src/main/AndroidManifest.xml` after `cordova build android --release`.

## Unity

- `ProjectSettings/ProjectSettings.asset`: `AndroidTargetSdkVersion` (0 means "automatic", the highest installed SDK), `AndroidMinSdkVersion`, and `AndroidTargetArchitectures` (must include ARM64).
- Permissions come from `Assets/Plugins/Android/AndroidManifest.xml` and every SDK in `Assets/Plugins/Android` (ads mediation adapters add many). Export the Gradle project or pass the built AAB with `--artifact` to see the real list.
- Games are exempt from Restore Credentials for now but not from Families, ads or Data safety rules.
