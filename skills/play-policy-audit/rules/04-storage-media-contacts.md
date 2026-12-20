# 04 · Storage, media, contacts and local network

Sources: [All files access](https://support.google.com/googleplay/android-developer/answer/10467955) · [Photo and video permissions](https://support.google.com/googleplay/android-developer/answer/14115180) · [Policy deadlines](https://support.google.com/googleplay/android-developer/table/12921780)

## PERM-ALL-FILES · MANAGE_EXTERNAL_STORAGE — VERIFY (high)
- Passes review only for core use cases such as file managers, backup/restore, antivirus, document management, on-device search. Everyone else: Storage Access Framework (`ACTION_OPEN_DOCUMENT`), MediaStore, app-specific storage.

## PERM-PHOTO-VIDEO · READ_MEDIA_IMAGES / READ_MEDIA_VIDEO — VERIFY (high)
- Only apps whose **core** function needs broad access to the photo library (gallery, photo management/editing of the whole library) may keep them, with a Play Console declaration. Full compliance was due **May 28 2025**; non-compliant apps can be removed.
- Everyone else: **Android Photo Picker** (`ActivityResultContracts.PickVisualMedia`). Flutter `image_picker` uses the picker on recent versions; `photo_manager`, `wechat_assets_picker` request broad access. RN/Expo: `expo-image-picker` uses the picker; `expo-media-library` requests broad access.
- `READ_MEDIA_VISUAL_USER_SELECTED` (partial access) is fine to declare alongside if you keep broad access.

## PERM-READ-EXT-STORAGE · READ/WRITE_EXTERNAL_STORAGE — ADVISORY
- No effect on Android 13+ (read) / 10+ (write). Add `android:maxSdkVersion="32"` (read) or `"28"` (write) so reviewers don't read it as broad access.

## PERM-CONTACTS · READ_CONTACTS — SOON (Jan 27 2027)
- Broad contacts access becomes restricted to apps that need it for core functionality. Others must use the **Android Contact Picker**. Flutter `flutter_contacts`, `contacts_service`; RN `react-native-contacts`, `expo-contacts`.

## PERM-WRITE-CONTACTS · WRITE_CONTACTS — LATER (Aug 25 2027)
- Restricted; needs a Play Console declaration. Use system insert/edit contact intents instead.

## PERM-LOCAL-NETWORK · local network access — LATER (Aug 25 2027)
- Local network permission becomes restricted to core use when system device pickers are not enough; apps targeting API 37+ need a declaration. Look for `NsdManager`, multicast locks, mDNS/SSDP/Chromecast discovery libraries.
