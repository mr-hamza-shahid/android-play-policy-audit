# Play screen review: fixed "Unlock Pro" paywall (good-paywall.png)

**Verdict: Looks OK.** Price, billing period, renewal, trial terms, cancellation and a clear way out are all on the screen and readable; confirm the trial text changes when Monthly is selected.

> Pre-check of the screenshot against Google Play and AdMob policy. It is not Google's decision, and a single image can't show timing or what a tap does; those items are under "Can't tell from the image".

**Screen:** subscription paywall with a free trial · **Images:** good-paywall.png (1080x2340) · **Children in audience:** unknown

Text read from the image: "Unlock Pro" · "Unlimited notes, cloud sync, no ads" · Yearly "PKR 4,500 billed every year (about PKR 375 a month)" (selected) · Monthly "PKR 450 billed every month" · "3 days free, then PKR 4,500 a year." · "Renews automatically until you cancel." · "Cancel anytime before the trial ends in Google Play > Subscriptions and you won't be charged." · button "Start 3-day free trial / then PKR 4,500/year" · "Not now" · "Terms · Privacy · Restore purchase" · "X" top right.

## 🔴 Violations

None.

## 🟠 Potential issues

None.

## ❓ Can't tell from the image

- `PW-TRIAL-TERMS`: the trial line and button name the yearly price. When Monthly is selected they must switch to "then PKR 450 a month" (or say the trial is yearly only). Send a screenshot with Monthly selected.
- `PW-PRICE-MATCH`: confirm the Play purchase sheet shows the same PKR 4,500/year.
- `PW-ACCIDENTAL`: confirm the previous screen doesn't have a button in the same spot as "Start 3-day free trial".
- `PW-CANCEL` (settings): confirm the app has a "Manage subscription" link.

## ✅ Checked and OK

- `PW-PRICE`: each plan shows the amount and period ("PKR 4,500 billed every year", "PKR 450 billed every month").
- `PW-RENEW`: "Renews automatically until you cancel."
- `PW-MONTHLY-BREAKDOWN`: the billed amount is the main figure; "about PKR 375 a month" is secondary.
- `PW-TRIAL-TERMS`: length, price after, and how to cancel before it converts are stated.
- `PW-TRIAL-EMPHASIS`: the trial terms are 22.8 dp tall at 18.88:1 contrast, as prominent as the prices.
- `PW-FREE-LABEL`: the button states the charge on its second line.
- `PW-DISMISS`: a dark "X" (about 30 dp) and a "Not now" button.
- `PW-CANCEL`: how to cancel is on the screen.
- `PW-LOCALIZED`: PKR and English throughout.
- `PW-INTRO-PRICE`, `PW-ELIGIBILITY`: not used.

## Measurements

```
python3 screen_measure.py --image good-paywall.png --control close=960,110,80,80 --control not_now=440,1720,200,70 \
  --text yearly_price=140,680,700,60 --text trial_terms=180,1160,720,60 --text renew_terms=200,1230,680,50 --main yearly_price
```

- Close 30x30 dp; "Not now" 76x27 dp (text area; give it a 48 dp tap area in code).
- Yearly price and trial terms 22.8 dp, contrast 18.88:1; renewal line 19.0 dp, 12.63:1. No signals.

## Suggested fixed version

No changes needed beyond the Monthly case above.

## Needs your input

None.
