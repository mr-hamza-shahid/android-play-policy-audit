# Rules catalogue

One file per policy area. Each rule says **what to look for**, **when it hurts** (now / soon / later), **how to confirm it** and **how to fix it**, with the official Google link.

| File | Area |
|---|---|
| [01-target-sdk-and-platform.md](01-target-sdk-and-platform.md) | Target API level, 16 KB page size, Play Billing Library version, debuggable builds, R8/DEX, memory |
| [02-restricted-permissions.md](02-restricted-permissions.md) | SMS & Call Log, QUERY_ALL_PACKAGES, REQUEST_INSTALL_PACKAGES, overlays, battery, device admin, VPN |
| [03-location.md](03-location.md) | Foreground/background location, location button (API 37+), geofencing FGS |
| [04-storage-media-contacts.md](04-storage-media-contacts.md) | All files access, photo & video permissions, contacts picker, WRITE_CONTACTS, local network |
| [05-foreground-services-alarms.md](05-foreground-services-alarms.md) | FGS types and declarations, full-screen intents, exact alarms |
| [06-accessibility-and-device-abuse.md](06-accessibility-and-device-abuse.md) | Accessibility API, dynamic code loading, self-updates, root, interfering with other apps, AppFunctions |
| [07-user-data-privacy-data-safety.md](07-user-data-privacy-data-safety.md) | Privacy policy, prominent disclosure, Data safety form, device IDs, SDK data, AI services |
| [08-account-deletion.md](08-account-deletion.md) | In-app and web account deletion |
| [09-payments-billing.md](09-payments-billing.md) | Play Billing for digital goods, subscriptions, eligibility discounts |
| [10-ads-and-families.md](10-ads-and-families.md) | Disruptive ads, AD_ID, Families / children |
| [11-content-ugc-ai.md](11-content-ugc-ai.md) | UGC, chat apps, AI-generated content, health, financial, gambling, sensitive categories |
| [12-store-listing-and-metadata.md](12-store-listing-and-metadata.md) | Impersonation, misleading claims, keyword spam, reviewer access |
| [13-framework-notes.md](13-framework-notes.md) | Where to look in Flutter, React Native, Expo, Capacitor, Cordova and Unity projects |
| [14-console-and-release.md](14-console-and-release.md) | Release build hygiene (testOnly, exported, 64-bit, secrets), large screens, production access, developer verification, app access, review-mode tricks, Restore Credentials, listing limits |
| [rejection-playbook.md](rejection-playbook.md) | How to diagnose a rejection or removal email and answer it |

**Timing labels** used everywhere:

- **NOW** – Play rejects the release or may remove the app today.
- **VERIFY** – allowed only with a declaration, disclosure or correct Play Console answer; confirm it.
- **SOON** – a dated requirement within ~180 days of the audit date.
- **LATER** – a known or expected requirement further out.
- **ADVISORY** – good practice; low risk.

Dates come from [`../data/deadlines.json`](../data/deadlines.json). Always prefer the date there (and the live Google page) over any date written in prose.
