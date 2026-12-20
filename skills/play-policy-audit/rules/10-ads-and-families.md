# 10 · Ads and Families

Sources: [Ads policy](https://support.google.com/googleplay/android-developer/answer/9857753) · [Families policies](https://support.google.com/googleplay/android-developer/answer/9893335) · [Advertising ID](https://support.google.com/googleplay/android-developer/answer/6048248)

## ADS-SDK — VERIFY
- Disruptive ads are banned: full-screen ads that appear unexpectedly (on app launch before content, on exit, during gameplay/task without a natural break), ads that can't be closed after a few seconds, ads that mimic app UI or system notifications, ads outside the app (lock screen, overlays).
- Interstitials between levels or at natural breaks are fine. Check ad frequency caps and `onResume`/`App Open` ad logic.
- Declare "Contains ads" and ad networks' data collection in Data safety.

## ADS-AD-ID
- Keep the AD_ID permission and the Play Console Advertising ID declaration consistent with the merged manifest.

## FAMILIES — VERIFY (high when children are in the target audience)
- If the target audience includes children (Play Console → Target audience and content): only **Families self-certified ad SDKs**, no interest-based ads to children, no AD_ID / precise location / persistent IDs from children, appropriate content, a privacy policy covering children's data, COPPA/GDPR-K compliance.
- Anonymous or random chat apps may not target children (July 2026 update).
- Signals: child-directed ad flags (`tagForChildDirectedTreatment`), kid-themed assets, "kids" in package or listing.

## Reviewing a screenshot
- To check an ad placement from a screenshot or design (overlap, ads near buttons, labels, close buttons, interstitial timing), use the `play-screen-review` skill and its checklist (`../../play-screen-review/rules/checklist.md`, sections 3 to 5).
