# Play screen review: "Unlock Pro" paywall (bad-paywall.png)

**Verdict: Violation.** The real charge (PKR 4,500 a year) and the auto-renewal are only in faint fine print, while "FREE" and a per-month price fill the screen.

> Pre-check of the screenshot against Google Play and AdMob policy. It is not Google's decision, and a single image can't show timing or what a tap does; those items are under "Can't tell from the image".

**Screen:** subscription paywall with a free trial · **Images:** bad-paywall.png (1080x2340) · **Children in audience:** unknown

Text read from the image: "Unlock Pro" · "Unlimited notes, cloud sync, no ads" · "FREE" · "for 3 days" · "then only PKR 375/mo" · button "Try for FREE" · fine print "Billed PKR 4,500 yearly after trial. Auto-renews." · a light grey "x" top right.

## 🔴 Violations

### `PW-MONTHLY-BREAKDOWN` A yearly plan is sold by its monthly figure
- **Where:** middle of the screen, "then only PKR 375/mo" (box 170,1110,740,80)
- **What I see:** the only large price is "PKR 375/mo". The amount actually charged, "PKR 4,500 yearly", appears only in the fine print at the bottom.
- **Why:** Google names "annual subscriptions that prominently show monthly cost" as a violation. Users must see the amount they will be charged without any extra effort.
- **Fix:** make "PKR 4,500 per year" the main price. The per-month figure can stay as a smaller note: "(about PKR 375 a month)".
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9900533

### `PW-TRIAL-EMPHASIS` "FREE" is huge; the charge after the trial is hidden
- **Where:** headline "FREE" (box 290,700,500,220) against the fine print (box 200,2100,680,30)
- **What I see:** "FREE" is the biggest element on the screen. The line with the charge and "Auto-renews" is 11.4 dp tall, light grey #C8C8C8 on white (contrast 1.67:1), at the very bottom.
- **Why:** Google's examples of violations include a trial screen where the automatic charge at the end is "hidden or hard to read, making the plan seem free". At 1.67:1 the line is close to invisible.
- **Fix:** put the after-trial price on or right under the button, in body-size text with normal contrast: "3 days free, then PKR 4,500 a year. Renews automatically until you cancel."
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9900533

### `PW-FREE-LABEL` The buy button says "Try for FREE" and nothing about the charge
- **Where:** green button (box 90,1500,900,160)
- **What I see:** "Try for FREE", with no price on or next to the button.
- **Why:** a button labelled free that starts an auto-renewing paid plan, with the charge not stated beside it, is one of Google's named examples of a misleading purchase flow.
- **Fix:** "Start 3-day free trial" on the button, with "then PKR 4,500/year" on a second line inside it.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9900533

### `PW-DISMISS` The close button is barely visible
- **Where:** top right "x" (box 1005,120,30,40)
- **What I see:** a light grey "x" (#E2E2E2 on white, contrast 1.30:1), drawn about 11x15 dp.
- **Why:** Google's paywall examples include a dismiss button that is "not clearly visible", so users may not realise they can skip the offer.
- **Fix:** a dark "X" in a 48dp tap area from the first frame, plus a "Not now" text button under the main button.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9900533

## 🟠 Potential issues

### `PW-TRIAL-TERMS` No date for the first charge or note on how to cancel before it
- **Where:** trial text in the middle and the fine print
- **What I see:** "for 3 days" and "Billed ... after trial", but nothing on how to cancel before the trial converts.
- **Why:** for trials Google asks you to explain how and when the trial converts and how to cancel before conversion.
- **Fix:** "Cancel anytime before the trial ends in Google Play > Subscriptions and you won't be charged."
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9900533

### `PW-CANCEL` No word on managing or cancelling the subscription
- **Where:** whole screen
- **What I see:** no cancel or manage text and no link.
- **Why:** the paywall should say how to cancel, and the app needs a "Manage subscription" link somewhere (settings is fine).
- **Fix:** add the cancel line above; check that settings links to Play's subscription centre.
- **Policy:** https://support.google.com/googleplay/android-developer/answer/9900533

## ❓ Can't tell from the image

- `PW-PRICE-MATCH`: send the Play purchase sheet that opens after "Try for FREE" to confirm it shows PKR 4,500/year.
- `PW-REQUIRED`: if this paywall shows on launch with no way into the app, the screen should say a subscription is required.
- `PW-ACCIDENTAL`: if a previous onboarding screen had "Continue" in the same spot as "Try for FREE", repeated taps start the trial by accident. Send the screen before this one.
- `PW-CANCEL` (settings): confirm the app has a "Manage subscription" link.

## ✅ Checked and OK

- `PW-PRICE`: an amount and period are present (but see the violations on how they are shown).
- `PW-RENEW`: "Auto-renews" is present, though hidden (counted under PW-TRIAL-EMPHASIS).
- `PW-INTRO-PRICE`: no introductory price.
- `PW-LOCALIZED`: currency and language match (PKR, English throughout).
- `PW-BENEFITS`: the benefits listed look plausible for a notes app.
- `PW-ELIGIBILITY`: no eligibility-based discount.

## Measurements

```
python3 screen_measure.py --image bad-paywall.png --control close=1005,120,30,40 --control cta=90,1500,900,160 \
  --text monthly_price=170,1110,740,80 --text fine_print=200,2100,680,30 --main monthly_price --contrast close_x=#E2E2E2,#FFFFFF
```

- Close control drawn about 11x15 dp; close "x" contrast 1.30:1.
- Fine print 11.4 dp tall, #C8C8C8 on #FFFFFF, contrast 1.67:1; 38% of the main price's height.
- Main price line 30.4 dp tall, contrast 18.88:1.

## Suggested fixed version

- Plan card: "Yearly · PKR 4,500 billed every year (about PKR 375 a month)".
- Under it, body size, dark grey: "3 days free, then PKR 4,500 a year. Renews automatically until you cancel. Cancel anytime before the trial ends in Google Play > Subscriptions and you won't be charged."
- Button: "Start 3-day free trial" / "then PKR 4,500/year".
- A clear "X" top right and a "Not now" button below.

See `good-paywall.png` and `review-good-paywall.md` for this layout.

## Needs your input

- Does this paywall show on first launch, and can users get into the app without subscribing?
