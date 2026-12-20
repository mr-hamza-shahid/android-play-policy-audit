# 08 · Account deletion

Source: [Understanding Google Play's app account deletion requirements](https://support.google.com/googleplay/android-developer/answer/13327111)

## ACCOUNT-DELETION-MISSING / ACCOUNT-DELETION-VERIFY — NOW (high)
Applies when users can **create an account from within the app** (email/password, phone, social sign-in that creates an app account). Accounts that exist only on a third-party service the app connects to are out of scope.

Required:
1. **In-app path** to request deletion of the account and associated data (easy to find, e.g. Settings → Account → Delete account). Not required for Wear OS / TV only apps.
2. **Web link** where users can request deletion without reinstalling the app; it must mention the app or developer name as on the store listing. Enter it in the Data safety form.
3. Deleting the account **deletes the associated data** on your servers and asks processors to do the same. Data kept for legal/security/fraud reasons must be explained (privacy policy).
4. If users must do something first (e.g. cancel a Play subscription), explain it and provide support.

How to look:
- Creation signals: `createUserWithEmailAndPassword`, `signUp`, `registerUser`, Supabase/Appwrite/Amplify/Cognito sign-up calls, `/register` or `/signup` API calls, `SignUpScreen`, `RegisterActivity`, Google/Apple sign-in that creates a backend user.
- Deletion signals: `FirebaseAuth.currentUser.delete()`, `deleteAccount`, `DELETE /users/me`, "Delete account" strings.
- If deletion only calls `auth.signOut()` or only deletes the auth user but leaves Firestore/DB data, report it.
