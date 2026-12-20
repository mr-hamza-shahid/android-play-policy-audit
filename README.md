# Android Play Policy Audit

**Catch Google Play policy problems before Google does.** Add this to any Android, Flutter, React Native, Expo, Capacitor, Cordova or Unity project and ask your AI coding tool (Claude Code, Cursor, Codex, Copilot, Gemini CLI, Windsurf...) to audit the app. You get a verdict and a report that says **what is wrong, where in the code, how to fix it, and when it will hurt**: now, soon, or later.

```
Verdict: Not ready. At least one item blocks the upload or breaks a hard rule today.

🔴 Fix now        targetSdk 34 is below the required API 36           app/build.gradle.kts:8
🔴 Fix now        App bundle was built as testOnly                     app-release.aab
🔵 Verify now     Background location needs a declaration + video      AndroidManifest.xml:7
🟠 Fix soon       READ_CONTACTS restricted from 2027-01-27             AndroidManifest.xml:11
🟠 Fix soon       Sign-in without Restore Credentials (April 2027)     AuthRepository.kt:12
🟡 Plan later     targetSdk 37 expected by 2027-08-31
⚪ Advisory       READ_EXTERNAL_STORAGE without maxSdkVersion

Play Console declarations you'll need: Location permissions · Foreground service · Advertising ID
Data safety draft written to play-data-safety.md
```

It's like the App Store review checkers for iOS, but for Google Play, and it knows the **dates**: run it again next month and items move from "later" to "soon" to "now" on their own.

**It also checks screens.** Give it a screenshot or design of a paywall, purchase screen or a screen with ads, and it tells you whether that screen is a violation, a potential issue or OK, and how to fix it:

```
/play-screen-review paywall.png

Verdict: Violation. The real charge (PKR 4,500 a year) and the auto-renewal are only in faint fine print.

🔴 PW-MONTHLY-BREAKDOWN  A yearly plan is sold by its monthly figure
🔴 PW-TRIAL-EMPHASIS     "FREE" is huge; the charge after the trial is 11 dp, contrast 1.67:1
🔴 PW-FREE-LABEL         The buy button says "Try for FREE" and nothing about the charge
🔴 PW-DISMISS            The close button is barely visible (contrast 1.30:1)
🟠 PW-CANCEL             No word on managing or cancelling the subscription
❓ PW-PRICE-MATCH        Send the Play purchase sheet to confirm the price
```

---

## Install

Pick one. All of them give you the same skill.

**Claude Code plugin** (updates with `/plugin update`):

```
/plugin marketplace add mr-hamza-shahid/android-play-policy-audit
/plugin install play-policy-audit@play-policy-audit
```

This adds both skills, the `/play-audit` and `/play-screen-review` commands and a read-only `play-policy-auditor` subagent.

**Any agent that reads skills folders** (Claude Code, Codex, Cursor, Gemini CLI and others supported by the `skills` CLI):

```bash
npx skills add mr-hamza-shahid/android-play-policy-audit
```

**One-command installer** (also sets up Cursor rules and AGENTS.md). From your app's root folder:

```bash
curl -fsSL https://raw.githubusercontent.com/mr-hamza-shahid/android-play-policy-audit/main/install.sh | PLAY_AUDIT_REPO=mr-hamza-shahid/android-play-policy-audit bash
```

or from a clone: `bash /path/to/clone/install.sh /path/to/your/app`. Add `--global` to install it once for every project in Claude Code (`~/.claude/skills`).

The installer adds:

| Path | For |
|---|---|
| `.claude/skills/play-policy-audit/` | The skill: instructions, rules, scanner, report template, report checker (used by every tool) |
| `.claude/skills/play-screen-review/` | The screen-review skill: checklist, measuring helper, review template, review checker |
| `.claude/commands/play-audit.md`, `play-screen-review.md` | Claude Code `/play-audit` and `/play-screen-review` commands |
| `.cursor/rules/play-policy-audit.mdc`, `play-screen-review.mdc` | Cursor rules |
| `AGENTS.md` (block appended) | Codex, GitHub Copilot, Gemini CLI, Windsurf, Zed and other tools that read AGENTS.md |

Options: `--tools claude,cursor,agents` (pick some), `--dir <path>`, `--force` (skip the project check), `--global`. Running it again updates the files in place.

Requirements: Python 3.8+ (standard library only). Nothing else is installed, nothing is uploaded, and no Android SDK tools are needed.

## Use

| Tool | What to type |
|---|---|
| Claude Code | `/play-audit` (or "audit this app for Google Play policy"). `/play-audit --release-date 2027-03-01` plans against your launch date. |
| Cursor | "Audit this app for Google Play policy issues" (or `@play-policy-audit.mdc`) |
| Codex / Copilot / Gemini / others | "Audit this app for Google Play policy issues using AGENTS.md" |
| Got rejected? | Paste the email from Google: `/play-audit <paste>` or "why did Play reject this?" |
| Check a paywall or ad screen | Attach or name the image: `/play-screen-review paywall.png` or "is this paywall OK for Google Play?" |
| No AI, just the scanner | `python3 .claude/skills/play-policy-audit/scanner/play_audit.py .` |

The agent:

1. runs the scanner (manifests, the merged release manifest or your built AAB/APK, Gradle, version catalogs, code, native `.so` files, Flutter, React Native, Expo, Capacitor, Cordova and Unity config, Fastlane listing);
2. confirms or dismisses each finding by reading the code and the matching rule, and tries to disprove every critical or high one before keeping it;
3. reviews what a script can't judge: account deletion, what is sold and how, permission disclosures, ad placement, UGC and AI features, review-mode flags, reviewer access, the store listing;
4. checks the Data safety draft against the code;
5. writes `play-policy-report.md` with a verdict, file:line evidence, fixes, official links, the declarations you need and a Play Console checklist, then checks the report's shape;
6. offers to fix the safe items, and only changes code after you choose.

## Check a paywall, purchase or ad screen

Give the agent one or more screenshots, mock-ups or design exports (PNG, JPEG, WebP; a Figma export works). For a flow, give the screens in order. Add anything the image can't show: when the screen appears, whether the app is for children, which country.

The `play-screen-review` skill:

1. reads every price, period, trial, renewal, cancel and button text off the image, and finds every ad;
2. measures what a call depends on with `screen_measure.py`: how much an ad covers content, the gap between an ad and your buttons, the size and contrast of the close button, and whether renewal terms are fine print (text height and contrast, read from the pixels when Pillow is installed);
3. goes through a 47-check list built from Google's own pages: the Play Subscriptions, Payments, Ads and Families policies, AdMob's banner, interstitial and native ad rules, and the Families ad SDK rules;
4. marks each check **Violation**, **Potential issue**, **OK** or **Can't tell from the image** (timing, what a tap does, the next screen), and tries to disprove each violation first;
5. writes `play-screen-review.md` with a verdict, quoted text from the screen, the policy link, a fix with ready-to-use wording, and a corrected version of the screen.

| Screen | What it checks |
|---|---|
| Subscription paywall, free trial | price and billing period shown, auto-renewal stated, yearly plans sold by a monthly figure, "FREE" emphasised over the charge, intro prices, "Try for free" buttons, visible close or skip, how to cancel, hard paywalls, accidental taps across a flow, localisation, fake discounts, student and other eligibility discounts (from 2027-01-27) |
| Store, one-time purchase, checkout | price and contents, links or buttons to pay outside Google Play for digital goods, loot box odds, virtual currency, manipulative wording |
| Banner and native ads | ads covering content or controls, ads touching buttons and tab bars, ads between content and the bottom menu, ads on gameplay screens, ads that look like app UI, missing "Ad" label, clickable white space, minimum sizes, ad content vs your app's rating, screens with more ads than content |
| Full-screen, app-open, rewarded ads | no or fake close button, can't close after 15 seconds, ads on launch, on exit or mid-task, ads after every tap or back to back, ads where the user was about to tap, rewarded ads that aren't opt-in, lock screen ads |
| Apps for children | ad content, ads on launch, close within 5 seconds, ads that look like content, manipulative tactics, certified ad SDKs |

Run the measuring helper on its own:

```bash
python3 .claude/skills/play-screen-review/scripts/screen_measure.py --image feed.png \
  --ad banner=0,1830,1080,170 --content feed=0,300,1080,1650 --control bottom_nav=0,2000,1080,200
# [VIOLATION] AD-OVERLAP: Ad 'banner' covers 7.3% of content 'feed'.
# [POTENTIAL ISSUE] AD-NEAR-CONTROL: Ad 'banner' is 0.0dp from control 'bottom_nav'.
```

Samples in [`examples/screens/`](examples/screens/): a [paywall that breaks the rules](examples/screens/review-bad-paywall.md), the [same paywall fixed](examples/screens/review-good-paywall.md), and a [news feed with a floating banner and an unlabelled native ad](examples/screens/review-bad-ads.md), each with its image.

A screenshot shows one moment. Timing (when an interstitial appears, when the close button shows), what a tap does and whether a banner moves on scroll need a second screenshot, a short description, or the code; the review lists these under "Can't tell from the image" instead of guessing. If your project is open, the agent can settle them from the code.

## What you get

**A verdict:** *Not ready* (a hard blocker), *Fixable before submission* (likely rejection reasons, no hard blocker), *Ready after checks* (confirm the Verify items and Console answers) or *Ready*.

**Findings grouped by when they hurt:**

| Bucket | Meaning | Examples |
|---|---|---|
| 🔴 **Fix now** | Play rejects the release or can remove the app today | targetSdk < 36, Play Billing Library < 8, testOnly or debuggable build, missing 64-bit libraries, SMS/Call Log permissions, self-updating APK code, account creation without deletion, server keys in the app, listing over the length limits |
| 🔵 **Verify now** | Allowed only with a declaration, disclosure or correct Play Console answers | foreground service types, background location, Data safety vs SDKs, ads and AD_ID, donation links, review-mode flags, WebView-only apps, large-screen orientation locks |
| 🟠 **Fix soon** | Dated requirement within 180 days (configurable) | contacts picker and READ_CALL_LOG verification (2027-01-27), 16 KB page size (2027-02-01), R8/DEX and memory (2027-02-15), Restore Credentials (April 2027), AppFunctions (2027-04-14) |
| 🟡 **Plan for later** | Known or expected requirement further out | targetSdk 37 (expected 2027-08-31), local network and WRITE_CONTACTS (2027-08-25), Play Billing Library 8 end of support |
| ⚪ **Advisory** | Low risk, good practice | cleartext traffic, `READ_EXTERNAL_STORAGE` without `maxSdkVersion` |

Each finding carries `risk` (critical → info) and `certainty` (`confirmed`, `likely`, `check`), so you can tell a hard fact from "a human should look".

**The Play Console declarations you'll need**, worked out from the findings (permissions, foreground services, Advertising ID, account deletion URL and more).

**A Data safety draft** (`--data-safety play-data-safety.md`): data types inferred from about 70 common SDKs (analytics, ads, attribution, crash reporting, push, payments, AI, maps) and your permissions, with likely purposes and whether they are shared, plus the encryption, account and deletion answers. You confirm every row; only you know what your server keeps.

**Samples** (screen reviews are listed above):
- [`examples/sample-report-antennapod.md`](examples/sample-report-antennapod.md): full agent report on AntennaPod, a live Play app
- [`examples/sample-report-bad-sample-app.md`](examples/sample-report-bad-sample-app.md) and [`examples/sample-data-safety-bad-sample-app.md`](examples/sample-data-safety-bad-sample-app.md): scanner output on [`examples/bad-sample-app`](examples/bad-sample-app), a deliberately broken app
- [`examples/scanner-output-flutter-gallery.md`](examples/scanner-output-flutter-gallery.md): scanner output on the Flutter Gallery app

## Exact results from your real build

Libraries add permissions, services and SDK versions that your source manifest doesn't show. The scanner uses the real release manifest when it can:

- `--artifact app/build/outputs/bundle/release/app-release.aab` (or an `.apk`) reads the compiled manifest, native libraries, DEX size and library versions straight from the file, with no Android tools;
- otherwise it picks up `build/intermediates/merged_manifest*/release/` from your last release build;
- otherwise it reads source manifests, honours `tools:node="remove"`, and lists the libraries that will add permissions.

The report says which one it used.

## Configure

`.play-audit.json` in your project root, committed with the code:

```json
{
  "release_date": "2027-03-01",
  "soon_days": 120,
  "ignore": [
    { "id": "PERM-QUERY-ALL-PACKAGES", "reason": "Launcher app; declaration approved 2026-10" },
    { "id": "DECEPTIVE-REVIEW-MODE", "reason": "reviewMode is our flashcard feature" }
  ]
}
```

Ignored items still show at the end of the report with your reason, so nothing disappears silently.

Scanner flags: `--format md|json|sarif`, `--out FILE`, `--artifact FILE`, `--release-date` or `--as-of YYYY-MM-DD`, `--soon-days N`, `--ignore ID`, `--config FILE`, `--data-safety FILE`, `--fail-on now|soon|never`.

## CI

Fail a pull request when something is in "Fix now", and show findings in GitHub's code scanning:

```yaml
# .github/workflows/play-policy.yml
name: Play policy pre-check
on: [pull_request]
permissions: { contents: read, security-events: write }
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: python3 .claude/skills/play-policy-audit/scanner/play_audit.py . --format sarif --out play-policy.sarif
      - uses: github/codeql-action/upload-sarif@v3
        with: { sarif_file: play-policy.sarif }
      - run: python3 .claude/skills/play-policy-audit/scanner/play_audit.py . --fail-on now --out play-policy-report.md
      - if: always()
        uses: actions/upload-artifact@v4
        with: { name: play-policy-report, path: play-policy-report.md }
```

## What it covers

| Area | Rule file |
|---|---|
| Target API level, 16 KB page size, Play Billing Library version, debuggable builds, R8/DEX, memory | [01](skills/play-policy-audit/rules/01-target-sdk-and-platform.md) |
| SMS & Call Log, QUERY_ALL_PACKAGES, REQUEST_INSTALL_PACKAGES, overlays, battery optimization, device admin, VPN, Health Connect, Bluetooth | [02](skills/play-policy-audit/rules/02-restricted-permissions.md) |
| Background location, location button (API 37+), geofencing FGS | [03](skills/play-policy-audit/rules/03-location.md) |
| All files access, photo & video permissions, contacts picker, WRITE_CONTACTS, local network | [04](skills/play-policy-audit/rules/04-storage-media-contacts.md) |
| Foreground service types, full-screen intents, exact alarms | [05](skills/play-policy-audit/rules/05-foreground-services-alarms.md) |
| Accessibility API, dynamic code loading, self-updates, root, AppFunctions | [06](skills/play-policy-audit/rules/06-accessibility-and-device-abuse.md) |
| Privacy policy, prominent disclosure, Data safety, device IDs, SDK data, AI services | [07](skills/play-policy-audit/rules/07-user-data-privacy-data-safety.md) |
| Account deletion (in-app + web) | [08](skills/play-policy-audit/rules/08-account-deletion.md) |
| Play Billing for digital goods, subscriptions, eligibility discounts, tip links | [09](skills/play-policy-audit/rules/09-payments-billing.md) |
| Disruptive ads, AD_ID, Families | [10](skills/play-policy-audit/rules/10-ads-and-families.md) |
| UGC, chat, AI-generated content, health, loans, gambling, content rating | [11](skills/play-policy-audit/rules/11-content-ugc-ai.md) |
| Impersonation, misleading claims | [12](skills/play-policy-audit/rules/12-store-listing-and-metadata.md) |
| Flutter, React Native, Expo, Capacitor, Cordova and Unity specifics | [13](skills/play-policy-audit/rules/13-framework-notes.md) |
| testOnly, exported, 64-bit, secrets, large screens, production access, developer verification, App access, review-mode tricks, Restore Credentials, listing limits | [14](skills/play-policy-audit/rules/14-console-and-release.md) |
| Diagnosing a rejection email | [playbook](skills/play-policy-audit/rules/rejection-playbook.md) |
| Paywall, purchase and ad screenshots (47 checks) | [screen checklist](skills/play-screen-review/rules/checklist.md) |

## Keeping it current

All dates live in [`skills/play-policy-audit/data/deadlines.json`](skills/play-policy-audit/data/deadlines.json) with a `last_verified` date and the official source for each one. When Google announces a change, update that file and every rule follows. The scanner warns when the file is more than 3 months old, and `scripts/check_deadlines.py` runs weekly in CI to flag "expected" dates that have passed or are close.

Sources of truth: [Play Policy Center](https://play.google/developer-content-policy/) · [Policy deadlines](https://support.google.com/googleplay/android-developer/table/12921780) · [Target API requirements](https://support.google.com/googleplay/android-developer/answer/11926878) · [Play policy updates](https://developer.android.com/distribute/play-policies).

## How it compares

Before this release I read the public Play policy tools and skills on GitHub and took their best ideas. Thanks to their authors.

| | This repo | Google [play-policy-insights](https://github.com/android/skills) | [play-store-review-skill](https://github.com/sunvali/play-store-review-skill) | [play-compliance-kit](https://github.com/Alamnzr123/play-compliance-kit) | [gpc preflight](https://github.com/yasserstudio/gpc) |
|---|---|---|---|---|---|
| Works as an AI skill | ✓ | ✓ | ✓ | – | – |
| Deterministic scanner, also in CI | ✓ | – | partly | ✓ | ✓ |
| Dated now / soon / later buckets | ✓ | – | – | – | – |
| Reads built AAB/APK without Android tools | ✓ | – | needs aapt2 | – | ✓ |
| Data safety draft | ✓ | guidance | – | ✓ | – |
| Rejection email diagnosis | ✓ | – | ✓ | – | – |
| Flutter, RN, Expo, Capacitor, Cordova, Unity | ✓ | – | some | some | – |
| Cursor rule, AGENTS.md, plugin, subagent | ✓ | – | ✓ | – | – |
| SARIF for code scanning | ✓ | – | – | – | – |

Ideas adopted: reading the merged manifest and built artifacts, verdict wording, the rejection playbook, "try to disprove" for high findings, review-mode and secret checks (sunvali, gpc, motivexintelligence); Data safety drafts, permission hygiene and ignore rules with reasons (play-compliance-kit); the read-only subagent (enesbytmr/store-guideline-checker); release-date planning and stale-rule warnings (zydeno/selnoveth, mjmirza/app-store-compliance). No code was copied.

Google's skill and Android Studio's Play Policy Insights lint are good second opinions; you can use them alongside this one.

## Privacy

Everything runs on your machine. The scanner reads files and prints a report; it makes no network calls, sends nothing anywhere and never prints a full secret (only its first four characters). Your AI tool sees what it normally sees when you ask it about your code.

## Limits

- It is a pre-check, not Google's decision. Google reviews the built app, your Play Console answers and the store listing.
- It can't see your Play Console. The report ends with a checklist for that.
- The Data safety draft is a starting point; your server code decides the real answers.
- Policies change. Check `last_verified` in `deadlines.json`.
- Screen reviews judge what the image shows. The measuring helper's thresholds for gaps, touch size and fine print are rules of thumb (Google publishes no numbers for them), so they support a "potential issue", never a "violation" on their own.

## Development

```bash
python3 -m unittest discover -s tests          # 47 tests, including synthetic APK and AAB files and the screen tools
python3 examples/screens/make_sample_screens.py # redraw the sample screens (needs Pillow)
python3 skills/play-policy-audit/scanner/play_audit.py examples/bad-sample-app
python3 scripts/check_deadlines.py
```

Contributions: add or update a rule in `skills/play-policy-audit/rules/`, a date in `data/deadlines.json`, a check in `scanner/play_audit.py`, and a test in `tests/`. Link the official Google source for every rule.

## License

MIT. See [LICENSE](LICENSE). Not affiliated with Google. "Google Play" and "Android" are trademarks of Google LLC.
