# Data safety draft

Starting answers for Play Console > App content > Data safety, inferred from code, permissions and SDKs. **You must confirm every row**: only you know what your server stores and shares. Data handled only on the device and never sent off it is not 'collected'. Service providers acting for you are not 'sharing'. Guide: https://support.google.com/googleplay/android-developer/answer/10787469

## Overview

| Question | Draft answer | Based on |
|---|---|---|
| Does the app collect or share any required data types? | Yes | 14 data types below |
| Is all collected data encrypted in transit? | Check | cleartext traffic is allowed |
| Can users create an account? | Yes | sign-up code found |
| Can users request account deletion (web link)? | Required: publish a page and paste its URL | required when accounts exist |
| In-app account deletion | Not found: required | |

## Data types

| Category | Data type | Shared with third parties? | Likely purposes | Why it is listed |
|---|---|---|---|---|
| App activity | App interactions | Yes | Advertising or marketing, Analytics | Firebase / Google Analytics (com.google.firebase:firebase-analytics); Ads SDK (com.google.android.gms:play-services-ads) |
| App activity | Installed apps | Check | App functionality | permission QUERY_ALL_PACKAGES |
| App info and performance | Diagnostics | Yes | Analytics | Firebase / Google Analytics (com.google.firebase:firebase-analytics); Ads SDK (com.google.android.gms:play-services-ads) |
| Contacts | Contacts | Check | App functionality | permission READ_CONTACTS |
| Device or other IDs | Device or other IDs | Yes | Advertising or marketing, Analytics, Fraud prevention | Firebase / Google Analytics (com.google.firebase:firebase-analytics); Ads SDK (com.google.android.gms:play-services-ads) |
| Financial info | Purchase history | Check | App functionality | Purchases (com.android.billingclient:billing-ktx); Payment processor (com.stripe:stripe-android) |
| Financial info | User payment info | Check | App functionality | Payment processor (com.stripe:stripe-android) |
| Location | Approximate location | Yes | Advertising or marketing | Ads SDK (com.google.android.gms:play-services-ads) |
| Location | Precise location | Check | App functionality | permission ACCESS_FINE_LOCATION |
| Messages | SMS or MMS | Check | App functionality | permission READ_SMS |
| Personal info | Email address | No | Account management, App functionality | account sign-up code |
| Personal info | User IDs | No | Account management, App functionality | account sign-up code |
| Phone | Call logs | Check | App functionality | permission READ_CALL_LOG |
| Photos and videos | Photos | Check | App functionality | permission READ_MEDIA_IMAGES |

For each data type the form also asks whether collection is required or optional and whether it is processed ephemerally. Answer those per type.
