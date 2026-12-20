# 09 · Payments, billing and subscriptions

Sources: [Payments policy](https://support.google.com/googleplay/android-developer/answer/9858738) · [Play Billing deprecation FAQ](https://developer.android.com/google/play/billing/deprecation-faq) · [Policy deadlines](https://support.google.com/googleplay/android-developer/table/12921780)

## PAY-THIRD-PARTY — VERIFY (high)
- **Digital goods and services** consumed in the app (premium features, subscriptions, virtual currency, content, ad removal, tips that unlock things) must use **Google Play Billing**, unless the app is enrolled in an approved alternative/external billing program for the user's region.
- Third-party processors are fine for **physical goods**, real-world services (rides, food, tickets), peer-to-peer payments, and some exempt categories.
- Look for: `com.stripe`, `flutter_stripe`, `@stripe/stripe-react-native`, PayPal, Braintree, Razorpay, Paystack, Flutterwave, JazzCash, Easypaisa, web checkout links (`Uri.parse("https://.../checkout")`, `launchUrl` to a payment page) for unlocking features.
- Also banned: steering users to pay outside Play for digital goods (buttons/links/text) unless allowed by a program.

## BILLING-* — see 01
- PBL 8+ is required now; PBL 8 support ends Aug 31 2027.

## Subscriptions
- Clear disclosure of price, billing period, free-trial terms and how to cancel in the purchase UI. No misleading "free" buttons that start paid subscriptions.
- **SOON (Jan 27 2027):** subscriptions with ongoing **eligibility-based discounts** (student plans, etc.) must disclose eligibility criteria, the verification process and post-eligibility pricing.

## Loot boxes / randomized items
- Disclose the odds before purchase.

## Reviewing a screenshot
- To check a paywall, trial or store screen from a screenshot or design, use the `play-screen-review` skill and its checklist (`../../play-screen-review/rules/checklist.md`, sections 1 and 2).
