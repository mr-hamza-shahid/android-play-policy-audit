# 11 · Content, UGC, AI and sensitive app categories

Sources: [AI-generated content](https://support.google.com/googleplay/android-developer/answer/14094294) · [Developer Program Policy](https://play.google/developer-content-policy/)

These are mostly not detectable from manifests; the agent should read the feature code and UI strings.

## AI-GENERATED-CONTENT — VERIFY
- Apps that generate content with AI (text, images, voice, video) must prevent prohibited content (sexual content, CSAM, violence, deceptive deepfakes, etc.) and offer an **in-app way to report or flag** offensive AI output. Look for a report button near generated results.
- Data sent to the AI provider falls under User Data / Data safety (see 07).

## User-generated content (UGC) and chat
- Apps with UGC (posts, comments, profiles, chat) need: terms users accept before posting, content moderation, in-app reporting of content and users, and blocking. Anonymous/random chat apps have extra requirements and may not target children.

## Health
- Health and medical apps: Health apps declaration, no misleading medical claims, medical-device features need regulatory clearance. Health Connect (see 02).

## Financial services
- Personal loan apps: country-specific licensing, APR and repayment disclosures, no access to contacts/photos. Earned-wage-access apps follow the same rules (July 2026 clarification). Crypto exchanges/wallets need licensing in regulated markets.

## Gambling, real-money games, contests
- Need approval and licensing per country; social casino rules differ.

## Other restricted content
- Sexual content, hate speech, violence, dangerous products, illegal activities, misinformation (especially health/elections), government impersonation, VPN/news/government declarations.

## Content rating
- Unrated apps are not allowed on Google Play. Complete the IARC questionnaire honestly; it must match the actual content (including UGC and AI features).
