plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "ru.virtualmonitor.extended"
    compileSdk = 35
    defaultConfig {
        applicationId = "ru.virtualmonitor.extended"
        minSdk = 26
        targetSdk = 29
        versionCode = 2
        versionName = "2.0.0"
    }
}
