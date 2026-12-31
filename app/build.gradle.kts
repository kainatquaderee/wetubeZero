import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// Signing material is never committed. Locally it comes from keystore.properties
// (git-ignored); in CI it comes from repository secrets exported as environment
// variables. The names match the wetube client so one set of secrets works for both.
val keystoreProperties = Properties().apply {
    val file = rootProject.file("keystore.properties")
    if (file.exists()) file.inputStream().use(::load)
}

fun signingValue(property: String, env: String): String? =
    keystoreProperties.getProperty(property) ?: System.getenv(env)

android {
    namespace = "dev.wetube.zero"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.wetube.zero"
        minSdk = 26
        targetSdk = 35
        versionCode = 15
        versionName = "0.2.11"

        // GeckoView carries native libraries for four ABIs. This app ships one
        // universal APK with no split, so without this the package would keep the
        // 32-bit x86 set too — which no current device or emulator image uses.
        // Restricting here (rather than splitting) keeps the single-artifact
        // promise: one file that installs anywhere that matters.
        ndk {
            abiFilters += listOf("arm64-v8a", "armeabi-v7a", "x86_64")
        }
    }

    // The release key, if there is one. Nothing here fails a build on its own —
    // the decision is made in the release build type below.
    signingConfigs {
        create("release") {
            val storePath = signingValue("storeFile", "WETUBE_KEYSTORE_PATH")
            if (!storePath.isNullOrBlank()) {
                val store = rootProject.file(storePath).takeIf { it.exists() } ?: file(storePath)
                if (store.exists()) {
                    storeFile = store
                    storePassword = signingValue("storePassword", "WETUBE_KEYSTORE_PASSWORD")
                    keyAlias = signingValue("keyAlias", "WETUBE_KEY_ALIAS")
                    keyPassword = signingValue("keyPassword", "WETUBE_KEY_PASSWORD")
                }
            }
        }
    }

    buildTypes {
        debug {
            // Deliberately no applicationIdSuffix and no version-name suffix: a
            // debug install replaces the release install on the same device, which
            // is exactly what deep-link and Share testing needs. The two builds are
            // still distinguishable — the debug one is not signed with the release
            // key, so a package manager refuses to confuse them.
        }
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )

            // Signing is never silently downgraded. With no release key the release
            // build fails while it is packaged, so an unsigned or debug-signed
            // artifact can never be mistaken for a real one. `-PallowDebugSigning=true`
            // is the explicit opt-in for a local test build on a key-less checkout.
            //
            // The failure is raised at packaging time, not while this block is
            // configured, so `assembleDebug`, lint and the unit tests keep working
            // without any signing material.
            val releaseSigning = signingConfigs.getByName("release")
            val debugSigningAllowed = providers.gradleProperty("allowDebugSigning")
                .map { it.equals("true", ignoreCase = true) }
                .getOrElse(false)

            when {
                releaseSigning.storeFile != null -> signingConfig = releaseSigning
                debugSigningAllowed -> signingConfig = signingConfigs.getByName("debug")
                else -> tasks
                    .matching { it.name == "packageRelease" || it.name == "packageReleaseBundle" }
                    .configureEach {
                        doFirst {
                            throw GradleException(
                                "No release signing key was found. Add keystore.properties " +
                                    "(storeFile, storePassword, keyAlias, keyPassword) or set the " +
                                    "WETUBE_KEYSTORE_* environment variables. To sign a local test " +
                                    "release with the debug key instead, pass -PallowDebugSigning=true.",
                            )
                        }
                    }
            }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
        // AboutScreen reads BuildConfig.VERSION_NAME; off by default since AGP 8.
        buildConfig = true
    }

    lint {
        abortOnError = true
        disable += setOf("GradleDependency", "AndroidGradlePluginVersion")
    }

    packaging {
        resources.excludes += setOf(
            "/META-INF/{AL2.0,LGPL2.1}",
            "META-INF/DEPENDENCIES",
            "META-INF/LICENSE*",
            "META-INF/NOTICE*",
        )
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.12.01")
    implementation(composeBom)

    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.7")

    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")

    // The engine: Firefox's GeckoView rendering the real YouTube web app, which
    // is what lets YouTube's own JS mint the PO tokens the native player could
    // not. GeckoView is published by Mozilla and by nobody else, and is pinned to
    // the release whose own dependencies still resolve against compileSdk 35 (it
    // asks for androidx.core 1.16.0; 1.17.0 and later require 36).
    implementation("org.mozilla.geckoview:geckoview:140.0.20250707120347")

    // MediaSessionCompat for the lock-screen / headset controls and the media
    // notification the background-playback service posts.
    implementation("androidx.media:media:1.7.0")

    implementation("com.squareup.okhttp3:okhttp:4.12.0")

    // The fallback player for the one gesture the engine refuses: a real player
    // rather than the framework's MediaPlayer, because the stream it is handed
    // is read from two cursors at once and MediaPlayer's single data source
    // cannot keep up. ExoPlayer opens a connection per reader and buffers.
    implementation("androidx.media3:media3-exoplayer:1.4.1")
    implementation("androidx.media3:media3-datasource-okhttp:1.4.1")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")

    debugImplementation("androidx.compose.ui:ui-tooling")

    testImplementation("junit:junit:4.13.2")
}
