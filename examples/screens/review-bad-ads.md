# Play screen review: news feed with ads (bad-ads.png)

**Verdict: Violation.** The banner covers the last news card, and a feed card that reads like an ad has no "Ad" label.

> Pre-check of the screenshot against Google Play and AdMob policy. It is not Google's decision, and a single image can't show timing or what a tap does; those items are under "Can't tell from the image".

**Screen:** news feed with a banner ad and an in-feed card that looks like a native ad · **Images:** bad-ads.png (1080x2340) · **Children in audience:** unknown (sports news; probably not)

Text read from the image: header "Daily Cricket News"; cards "Pakistan win the toss and bat first", "Five things we learned from the T20 final", "Earn PKR 50,000 a day from home!" (with "Read more"), "Spinner ruled out for the series", "Ground staff ready for a rain-hit day"; yellow banner "MEGA SALE 70% OFF" with a red "INSTALL" button and a small "i"; bottom tabs "Home", "Live", "Saved", "Me".

## 🔴 Violations

### `AD-OVERLAP` The banner sits on top of the news feed
- **Where:** yellow banner (box 0,1830,1080,170) over the feed (box 0,300,1080,1650)
- **What I see:** the fifth card, "Ground staff ready for a rain-hit day", is cut off by the banner; its picture and "min read" line are under the ad.
- **Why:** AdMob says banners "should not float or hover over app content", and Google may disable ad serving for apps that do it. It also causes accidental clicks while scrolling.
- **Fix:** give the banner its own fixed slot and end the feed's scroll area above it (for example a `Column` with the list in `weight(1f)` and the `AdView` below it, or a `ConstraintLayout` with the list constrained to the top of the ad).
- **Policy:** https://support.google.com/admob/answer/6275345

### `AD-LABEL` An in-feed card that reads like an ad has no "Ad" label
- **Where:** third card (box 40,960,1000,300)
- **What I see:** "Earn PKR 50,000 a day from home!" with "Read more", styled exactly like the news cards, with no "Ad", "Sponsored" or AdChoices mark.
- **Why:** if this card is a native ad, AdMob requires a visible "Ad", "Advertisement" or "Sponsored" label (at least 15px) and forbids ads camouflaged as content; Play's deceptive-ads rule says it must be clear which app serves each ad. If it's your own article, this finding doesn't apply, but the headline reads like a get-rich-quick ad.
- **Fix:** add an "Ad" badge at the top left of the card, keep the AdChoices icon visible, and give ad cards a different background or border. Consider blocking the get-rich-quick category in your ad network.
- **Policy:** https://support.google.com/admob/answer/6329638

## 🟠 Potential issues

### `AD-NEAR-CONTROL` The banner touches the bottom tabs
- **Where:** banner bottom edge at y=2000, tab bar from y=2000
- **What I see:** 0 dp between the banner's "INSTALL" area and the "Home / Live / Saved / Me" tabs.
- **Why:** AdMob says banners should not be placed right next to navigation; close proximity is one of the biggest causes of accidental clicks, which can get ads disabled.
- **Fix:** move the banner above the content or leave clear space and a non-clickable border between the banner and the tab bar.
- **Policy:** https://support.google.com/admob/answer/6275345

### `AD-SANDWICH` The banner is between the feed and the bottom menu
- **Where:** banner between the feed and the tab bar
- **What I see:** users reaching for the tabs cross the banner every time.
- **Why:** AdMob calls out banners sandwiched between content and bottom menu buttons as a cause of repeated accidental clicks.
- **Fix:** same as above: a separate slot away from the menu, such as under the header.
- **Policy:** https://support.google.com/admob/answer/6275345

## ❓ Can't tell from the image

- `AD-MOVING`: does the banner stay fixed while the feed scrolls? Send a second screenshot after scrolling.
- `AD-CLICKABLE-SPACE`: on the third card, is the whole card clickable, including empty space?
- `INT-*`: no full-screen ads in this image; if the app shows interstitials when opening an article, send that screen and say when it appears.

## ✅ Checked and OK

- `AD-COVERS-CONTROLS`: the banner touches but doesn't cover the tab bar.
- `AD-ADS-OUTWEIGH`: ads take about 7% of the screen (about 19% counting the third card); content dominates.
- `AD-MIMIC` (banner): the yellow banner looks like an ad and shows an AdChoices-style "i".
- `AD-CONTENT-RATING`: the banner creative ("MEGA SALE 70% OFF") is fine for a general audience.

## Measurements

```
python3 screen_measure.py --image bad-ads.png --ad banner=0,1830,1080,170 --content feed=0,300,1080,1650 --control bottom_nav=0,2000,1080,200
```

- Banner: 411x65 dp, 7.3% of the screen; covers 7.3% of the feed area; gap to the tab bar 0 dp.

## Suggested fixed version

- Feed scrolls in the area between the header and the banner; banner pinned in its own slot with 8 dp or more of space and a thin divider above the tab bar, or moved under the header.
- Native ad card: "Ad" badge top left, AdChoices icon visible, light tinted background, "Sponsored by <advertiser>" line.

## Needs your input

- Is the third card a native ad from your ad network, or your own content?
