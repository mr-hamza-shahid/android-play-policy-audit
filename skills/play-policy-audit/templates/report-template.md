# Google Play policy audit — {{APP_NAME}}

**Verdict: {{Not ready | Fixable before submission | Ready after checks | Ready}}.** {{one-line reason}}

> Automated pre-check on {{DATE}} (rules verified {{RULES_DATE}}). Not a Google review decision.

**Summary:** {{N_NOW}} fix now · {{N_VERIFY}} verify now · {{N_SOON}} fix soon · {{N_LATER}} plan for later · {{N_ADVISORY}} advisory
**Most urgent:** {{ONE_LINE}}
**Next deadline:** {{DATE}} — {{WHAT}}

| | |
|---|---|
| Project type | {{native / flutter / react-native / expo / capacitor / cordova / unity}} |
| targetSdk / minSdk / compileSdk | {{}} |
| AGP / Play Billing Library | {{}} |
| Permissions read from | {{built AAB/APK · merged release manifest · source manifests only}} |
| Declared permissions | {{count}} |

## 🔴 Fix now
<!-- Blocks a release or risks removal today. -->

### {{Title}} `{{ID}}`
- **Evidence:** `path/to/file:line`
- **Why:** …
- **Fix:** …
- **Policy:** {{link}}

## 🔵 Verify now
<!-- Allowed only with a Play Console declaration, prominent disclosure or correct answers. -->

## 🟠 Fix soon (before {{date}})

## 🟡 Plan for later

## ⚪ Advisory

## Play Console declarations you'll need
- [ ] {{e.g. Location permissions declaration (background location, with video)}}

## Data safety
Draft in `play-data-safety.md`. Confirm every row before you copy it into Play Console.

## Needs your input
- {{question only the app owner can answer, e.g. "Is broad photo access core (gallery app)?"}}

## Dismissed
- `{{ID}}` — {{why it's a false positive}}

## Ignored (from .play-audit.json)
- `{{ID}}` — {{reason the team gave}}

## Play Console checks the code can't show
- [ ] Data safety form matches what the app and every SDK collect and share
- [ ] Privacy policy URL is live and matches the Data safety form
- [ ] Account deletion web link entered (if users can create accounts)
- [ ] App access: reviewer login / demo credentials provided
- [ ] Content rating questionnaire completed
- [ ] Target audience & content correct; Families policy met if children are included
- [ ] 'Contains ads' and Advertising ID declarations correct
- [ ] Permission and foreground service declarations filed for everything kept
- [ ] Sensitive-category declarations (health, financial, news, government, VPN) if they apply
- [ ] Store listing: no impersonation or misleading claims; screenshots show the real app
- [ ] App registered for Android developer verification
- [ ] New personal developer accounts: closed test with 12+ testers for 14 days before production
