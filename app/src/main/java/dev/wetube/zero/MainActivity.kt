package dev.wetube.zero

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import dev.wetube.zero.core.IncomingLink
import dev.wetube.zero.core.incomingLink
import dev.wetube.zero.core.startPageUrl
import dev.wetube.zero.core.youtubeUrlInText
import dev.wetube.zero.ui.ZeroRoot
import dev.wetube.zero.ui.theme.ZeroTheme
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

/**
 * The one Activity.
 *
 * It owns no player and no navigation graph: the engine belongs to [Zero] and
 * outlives this Activity, so all this class does is hand the engine a URL, keep
 * the screen awake when the user asked for it, and pass deep links inward.
 */
class MainActivity : ComponentActivity() {

    /** A link that arrived from outside the app, for Compose to route. */
    private val deepLink = MutableStateFlow<IncomingLink?>(null)

    val deepLinks: StateFlow<IncomingLink?> get() = deepLink
    private val askNotifications =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { }

    /**
     * Share the process-wide [android.view.autofill.AutofillManager] with
     * GeckoView, which is built from the Application context and keeps it
     * forever. An Activity-owned manager has its own session table, so an
     * autofill provider's authentication result (delivered through the
     * Activity) would hit "sessionId not active" and never fill the page.
     */
    override fun getSystemService(name: String): Any? =
        if (name == "autofill") {
            Zero.app.getSystemService(name)
        } else {
            super.getSystemService(name)
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        deepLink.value = deepLinkFor(intent)
        askForNotifications()
        keepScreenOn()

        // The engine already exists, so loading before the first frame costs
        // nothing and the page is warming up while Compose lays out.
        Zero.engine.load(startPageUrl(Zero.settings.current.startPage))

        setContent {
            ZeroTheme {
                ZeroRoot(
                    engine = Zero.engine,
                    settings = Zero.settings,
                    downloads = Zero.downloads,
                    offline = Zero.offline,
                    deepLinks = deepLinks,
                )
            }
        }
    }

    /** `singleTask`, so a second YouTube link arrives here rather than restacking. */
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        deepLinkFor(intent)?.let { deepLink.value = it }
    }

    /**
     * The link a launched intent is pointing at, from either shape a link can
     * arrive in.
     *
     * `VIEW` carries the URL in the intent data. `SEND` — a browser's or a
     * messenger's *Share* — carries it as text, and on modern Android that is
     * the route that always works, because a link tapped inside some other app
     * is resolved by the system (where the default browser usually wins) rather
     * than offered to us.
     */
    private fun deepLinkFor(intent: Intent?): IncomingLink? {
        if (intent == null) return null
        if (intent.action == Intent.ACTION_SEND) {
            return incomingLink(youtubeUrlInText(intent.getStringExtra(Intent.EXTRA_TEXT)))
        }
        return incomingLink(intent.dataString)
    }

    override fun onStart() {
        super.onStart()
        Zero.engine.onHostStarted()
    }

    override fun onStop() {
        // Decides whether audio survives leaving the app; see WebEngine.
        Zero.engine.onHostStopped()
        super.onStop()
    }

    override fun onDestroy() {
        if (isFinishing) Zero.engine.onHostDestroyed()
        super.onDestroy()
    }

    private fun keepScreenOn() {
        lifecycleScope.launch {
            Zero.settings.state.collect { s ->
                if (s.keepScreenOn) {
                    window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                } else {
                    window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                }
            }
        }
    }

    private fun askForNotifications() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return
        val granted = ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.POST_NOTIFICATIONS,
        ) == PackageManager.PERMISSION_GRANTED
        if (!granted) askNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
    }
}
