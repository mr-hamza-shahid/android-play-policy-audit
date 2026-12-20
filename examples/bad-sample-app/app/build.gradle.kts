plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
android {
    namespace = "com.example.notes"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.example.notes"
        minSdk = 24
        targetSdk = libs.versions.targetSdk.get().toInt()
        versionCode = 3
        versionName = "1.2"
    }
    buildTypes {
        release { isMinifyEnabled = false }
    }
}
dependencies {
    implementation(libs.billing)
    implementation("com.google.android.gms:play-services-ads:23.1.0")
    implementation("com.google.firebase:firebase-analytics:22.0.0")
    implementation("com.google.firebase:firebase-auth:23.0.0")
    implementation("com.stripe:stripe-android:20.48.0")
    implementation("com.google.android.gms:play-services-location:21.3.0")
}
