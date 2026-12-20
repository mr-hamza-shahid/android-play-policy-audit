# Screen review checklist: paywalls, purchases and ads

Each check has an id, **what to look for in the image**, the **level** it gets when it fails, the fix, and the source. Levels:

- **VIOLATION**: Google's policy text says this is not allowed. Play can reject the update or remove the app, or AdMob can limit or disable ad serving.
- **POTENTIAL ISSUE**: discouraged by Google, risky, or only a violation in some contexts (for example accidental clicks that AdMob counts as invalid traffic).
- **OK**: you looked and the screen meets the check.
- **CAN'T TELL**: a single image can't show it (timing, what a tap does, the previous screen). Say what the owner must confirm or which extra screenshot would settle it.

Never upgrade a POTENTIAL ISSUE to VIOLATION on your own impression. Use the measuring helper (`../scripts/screen_measure.py`) when the call depends on overlap, distance, contrast or size.

Sources (checked December 2026, re-check if a rule matters):

- [S1] Play Subscriptions policy: https://support.google.com/googleplay/android-developer/answer/9900533
- [S2] Play Payments policy: https://support.google.com/googleplay/android-developer/answer/9858738
- [S3] Play Ads policy (deceptive, disruptive, Better Ads, lockscreen, inappropriate ads): https://support.google.com/googleplay/android-developer/answer/9857753
- [S4] Play Families policies: https://support.google.com/googleplay/android-developer/answer/9893335
- [S5] AdMob banner placement (overlap, near interactive elements): https://support.google.com/admob/answer/6275345 and https://support.google.com/admob/answer/6128877
- [S6] AdMob interstitial guidance: https://support.google.com/admob/answer/6201362
- [S7] AdMob native ads policy: https://support.google.com/admob/answer/6329638
- [S8] Families Self-Certified Ads SDK policy: https://support.google.com/googleplay/android-developer/answer/12918983

---

## 1. Subscription paywalls and free trials (PW)

| Id | Look for | Fails as | Fix | Source |
|---|---|---|---|---|
| PW-PRICE | The real charge (amount + currency) and billing period are on this screen, readable, without another tap. | VIOLATION | Show "PKR 2,900 / year" (or the local equivalent) next to each plan, using the formatted price from Play's `ProductDetails`. | S1, S2 |
| PW-RENEW | Text says the plan renews automatically and charges every period until cancelled. | VIOLATION | Add "Renews automatically every month at PKR 450 until you cancel." near the buy button. | S1 (named example) |
| PW-MONTHLY-BREAKDOWN | An annual or multi-month plan shows a per-month figure prominently while the amount actually charged is missing, smaller or fainter. | VIOLATION | Make the billed amount ("PKR 2,900 billed yearly") the main price; the per-month figure can be secondary. | S1 (named example) |
| PW-TRIAL-TERMS | For a trial: its length, what it converts to, the price after, when the first charge happens, and how to cancel before it. | VIOLATION when length or price-after is missing; POTENTIAL ISSUE when only the cancel-before-conversion note is missing | "7 days free, then PKR 450/month. Cancel anytime before Mar 8 in Google Play to avoid being charged." | S1 |
| PW-TRIAL-EMPHASIS | "Free" is large and bold while the charge after the trial is small, faint or below the fold. Measure contrast and text height. | VIOLATION when the charge is hidden or hard to read; POTENTIAL ISSUE when it's merely de-emphasised | Put the after-trial price on the button or directly under it, at least body-text size and normal contrast. | S1 (illustrated example) |
| PW-INTRO-PRICE | An introductory price is shown without the regular price that follows. | VIOLATION | "PKR 99 for the first month, then PKR 450/month." | S1 (illustrated example) |
| PW-FREE-LABEL | A button or plan called "Free", "Free trial" or "Try for free" starts an auto-renewing paid plan and the charge isn't stated beside it. | VIOLATION | Label the action "Start free trial" and state the charge on or next to the button. | S1 (named example) |
| PW-DISMISS | A visible way to close or skip the paywall (X, "Not now", back). Missing, tiny, low-contrast, or delayed. | VIOLATION when missing or not clearly visible (Google's own example; measured contrast under 3:1 or drawn under 24dp supports this); POTENTIAL ISSUE when visible but small or delayed | Show a clear close control from the first frame, at least 48dp touch target, normal contrast. | S1 (illustrated example) |
| PW-CANCEL | How to cancel or manage the subscription is stated, or a link to Play's subscription centre is given. | POTENTIAL ISSUE on the paywall (it may be explained elsewhere); VIOLATION if the app has no manage/cancel link anywhere | Add "Cancel anytime in Google Play > Subscriptions" and a "Manage subscription" link in settings. | S1 (named example) |
| PW-REQUIRED | A hard paywall (no way into the app) doesn't say a subscription is required to use the app. | POTENTIAL ISSUE | Say plainly that a subscription is needed, also in the store listing. | S1, S2 |
| PW-ACCIDENTAL | In a flow, the subscribe button sits where the user just tapped "Continue" on the previous screen, so repeated taps subscribe. | VIOLATION (needs the flow screenshots, else CAN'T TELL) | Move or delay the buy button; don't reuse the same tap target across steps. | S1 (named example) |
| PW-LOCALIZED | Price, currency or terms are in a different language or currency from the rest of the screen or the user's country. | POTENTIAL ISSUE (VIOLATION if the terms are unreadable to the user) | Use `ProductDetails` formatted prices and translate the terms text. | S1 (named example) |
| PW-BENEFITS | Benefit claims look untrue or inflated: a "was" price never charged, fake countdowns, a one-time item (e.g. a coin bundle) sold as a subscription. | POTENTIAL ISSUE; VIOLATION for one-time benefits sold as a subscription | Keep claims accurate; sell one-time items as in-app products. | S1 |
| PW-ELIGIBILITY | A student, senior or other eligibility discount doesn't state who qualifies, how it's verified, and what the price becomes after. | SOON: required from 2027-01-27 | Add the three disclosures under the plan. | S1 |
| PW-PRICE-MATCH | The price on the paywall should match the Play purchase sheet. | CAN'T TELL unless both screenshots are given; VIOLATION if they differ | Read prices from `ProductDetails`, never hard-code them. | S2 |

## 2. One-time purchases, stores and checkout (IAP)

| Id | Look for | Fails as | Fix | Source |
|---|---|---|---|---|
| IAP-PRICE | Each item shows what you get and the real price before purchase. | VIOLATION | Show price and contents on the item. | S2 |
| IAP-STEERING | Buttons, links, banners or text that send users to pay outside Google Play for **digital** goods (web checkout, "cheaper on our website", card form, PayPal/JazzCash/Easypaisa/Stripe for premium features). | VIOLATION, unless the app is enrolled in an alternative-billing or external-offers program for that region, or the item is physical goods or a real-world service | Use Play Billing for digital items, or enroll in the program and follow its screens. | S2 |
| IAP-ODDS | Loot boxes, gacha, mystery boxes or random rewards bought with money or paid currency, without the odds shown before and close to the purchase. | VIOLATION | Show the odds on the purchase screen or one tap away from it. | S2 |
| IAP-CURRENCY | Paid virtual currency is confusing: real-money price of bundles unclear, or (Families) no clear line between game coins and real money. | POTENTIAL ISSUE (VIOLATION in apps for children) | Show the real price on each bundle; label coins clearly. | S2, S4 |
| IAP-PRESSURE | Manipulative wording or design: shaming decline buttons ("No, I like paying more"), fake timers, guilt messages. | POTENTIAL ISSUE (VIOLATION in apps for children: "shocking or emotionally manipulative tactics") | Neutral "No thanks"; real deadlines only. | S1, S4 |

## 3. Banners and native ads in a screen (AD)

| Id | Look for | Fails as | Fix | Source |
|---|---|---|---|---|
| AD-OVERLAP | A banner or ad floats or hovers over app content (text, list, game board, map), or app content overlaps a native ad. Measure it. | VIOLATION (AdMob can disable ad serving) | Give the ad its own fixed space; shrink the content area instead of covering it. | S5, S7 |
| AD-COVERS-CONTROLS | An ad covers or hides a button, input, tab bar or the system navigation. | VIOLATION | Move the ad; keep controls fully visible. | S3, S5 |
| AD-NEAR-CONTROL | An ad sits right next to buttons, tabs, inputs, chat boxes or gallery items with no gap or border. Measure the gap. | POTENTIAL ISSUE (accidental clicks are invalid traffic and can get ads disabled) | Add clear space or a non-clickable border between the ad and controls. | S5 |
| AD-SANDWICH | An ad placed between content the user taps and the bottom menu, so they keep crossing it. | POTENTIAL ISSUE | Put the banner above the content area or in a separate fixed slot away from the menu. | S5 |
| AD-GAMEPLAY | A banner on a gameplay screen where the user taps constantly. | POTENTIAL ISSUE | Show banners on menus or result screens instead. | S5 |
| AD-MIMIC | The ad looks like app UI: a fake button, a "?" help icon, a system notification, a feature tile, a list item without a label. | VIOLATION | Style ads differently from app controls and label them. | S3, S7 |
| AD-LABEL | A native or in-feed ad has no "Ad", "Advertisement" or "Sponsored" label, or the label or AdChoices icon is hidden or camouflaged. (Native ads: badge at least 15px.) | VIOLATION | Add a visible label and keep the AdChoices icon clear. | S7 |
| AD-CLICKABLE-SPACE | The native ad's background or white space is clickable (look for an ad card with no clear CTA filling a large area). | POTENTIAL ISSUE (CAN'T TELL from one image) | Make only the ad's assets clickable. | S7 |
| AD-TOO-SMALL | A native ad smaller than 32x32dp, or a video MediaView under 120x120dp. | POTENTIAL ISSUE (it won't serve) | Use the minimum sizes. | S7 |
| AD-CONTENT-RATING | The ad creative shown is unsuitable for the app's content rating (alcohol, dating, gambling, violence in a general or kids app). | VIOLATION | Set the ad network's maximum content rating to match the app; block categories. Note creatives rotate, so one screenshot shows one sample. | S3, S4 |
| AD-MOVING | A banner that moves when the user scrolls. | VIOLATION (CAN'T TELL from one image; ask for two frames or a description) | Pin the banner to a fixed slot. | S5 |
| AD-ADS-OUTWEIGH | The screen is mostly ads with little real content (several banners, ads in place of content). | POTENTIAL ISSUE | Fewer ad slots; content first. | S3 ("Made for Ads"), S5 |

## 4. Full-screen, app-open and rewarded ads (INT)

| Id | Look for | Fails as | Fix | Source |
|---|---|---|---|---|
| INT-NO-DISMISS | A full-screen ad with no close button, or a close button that is fake or opens another ad. | VIOLATION | Show a real close button; never trigger an ad from a dismiss. | S3 |
| INT-CLOSE-TIME | The ad can't be closed after 15 seconds (5 seconds in apps for children). A visible countdown longer than that is evidence. | VIOLATION (otherwise CAN'T TELL) | Allow close within 15s (5s for Families). Opt-in rewarded ads are exempt from the 15s rule. | S3, S4 |
| INT-LAUNCH | A full-screen ad on app launch, before the splash or loading screen, or before the first content. | VIOLATION | Show interstitials only at natural breaks after the user has used the app. | S3, S4, S6 |
| INT-EXIT | An ad triggered by the back button on exit, the home button, or closing the app. | VIOLATION | Remove exit ads. | S3, S6 |
| INT-UNEXPECTED | An interstitial in the middle of a task: while reading, typing a form, at the start of a level or video. | VIOLATION | Move it to a natural break (after a level's score screen, after finishing an article). | S3, S6 |
| INT-FREQUENCY | Interstitials after every click, back to back, or more than one per two user actions. | VIOLATION | Cap frequency; never show two in a row. | S3 ("Made for Ads"), S6 |
| INT-TAP-ZONE | A full-screen ad appears where the user was about to tap an in-app control. | VIOLATION (needs the flow, else CAN'T TELL) | Preload; show only after a pause or a clear transition. | S3, S6 |
| RW-OPT-IN | A rewarded ad offer doesn't say what you get, or the ad starts without the user choosing it, or declining is hidden. | POTENTIAL ISSUE (VIOLATION if the ad isn't opt-in yet claims the 15s exemption) | Clear "Watch an ad to get 50 coins" with a visible "No thanks". | S3 |
| AD-OUTSIDE-APP | Ads on the lock screen, home screen, notifications or over other apps. | VIOLATION (lockscreen apps excepted) | Show ads only inside your app's own screens. | S3 |

## 5. Extra checks when children are in the target audience (FAM)

Ask or infer from the screen (cartoon style, "kids" branding). If the app targets children, also check:

| Id | Look for | Fails as | Source |
|---|---|---|---|
| FAM-AD-CONTENT | Ad content not suitable for children. | VIOLATION | S4 |
| FAM-LAUNCH | Interstitial or monetization shown immediately on launch. | VIOLATION | S4 |
| FAM-CLOSE-5 | Ad that interferes with use and can't be closed after 5 seconds, or a close button that moves away from the finger. | VIOLATION | S4 |
| FAM-DISTINGUISH | Ads or offers not clearly distinguishable from app content (offerwalls, immersive ads). | VIOLATION | S4 |
| FAM-MANIPULATIVE | Shocking or emotionally manipulative tactics to push ad views or purchases. | VIOLATION | S4 |
| FAM-SDK | Ads must come from a Families self-certified ads SDK, with no interest-based ads. | CAN'T TELL from the image; check the code (the audit skill's ADS-SDK and FAMILIES checks) | S8 |

## 6. Ask when the image can't tell you

Group these as "Needs your input" in the report, only for checks that matter to the verdict:

- When does this screen appear: on launch, after which action, how often?
- How long until the close button appears? Does the ad play sound or video?
- Is the app in the Families program or does its target audience include children?
- Which country or region is it for, and is the app enrolled in an alternative billing or external offers program?
- Is the price read from Play's `ProductDetails`, and does the Play purchase sheet show the same price?
- What happens when the user taps each button? Is there a previous or next screen in the flow?
- Does the banner stay fixed when the content scrolls?
