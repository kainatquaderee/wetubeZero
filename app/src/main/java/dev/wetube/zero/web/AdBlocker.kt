package dev.wetube.zero.web

import android.content.Context
import android.webkit.WebResourceResponse
import java.io.ByteArrayInputStream

/**
 * Request-layer ad blocking.
 *
 * Two kinds of rule, because YouTube's ads have two shapes:
 *
 *  - third-party ad/tracking hosts, from `assets/adblock_hosts.txt`
 *  - YouTube's own ad endpoints, which live on `youtube.com` itself and can
 *    therefore only be matched by path
 *
 * A blocked request returns an *empty 200*, never `null`. `null` means "WebView,
 * go and do the real request"; an empty 200 means the page sees a resolved,
 * empty answer and carries on. Getting this backwards does nothing at all,
 * which is the classic way a WebView ad blocker silently fails.
 */
class AdBlocker(private val context: Context) {

    private val hosts: Set<String> by lazy { loadHosts() }

    /** Hosts are matched exactly or as a parent domain (`a.b.com` matches `b.com`). */
    private fun loadHosts(): Set<String> = runCatching {
        context.assets.open(FILE).bufferedReader().useLines { lines ->
            lines.map { it.substringBefore('#').trim().lowercase() }
                .filter { it.isNotEmpty() && it.contains('.') }
                .toSet()
        }
    }.getOrDefault(emptySet())

    fun isHostBlocked(host: String?): Boolean {
        val h = host?.lowercase() ?: return false
        if (hosts.isEmpty()) return false
        var candidate = h
        while (true) {
            if (candidate in hosts) return true
            val dot = candidate.indexOf('.')
            if (dot < 0) return false
            candidate = candidate.substring(dot + 1)
            if (!candidate.contains('.')) return false
        }
    }

    /**
     * YouTube serves its own mid-roll and pre-roll ad machinery from the main
     * domain, so these have to be path rules. They are deliberately narrow:
     * every one of them is an endpoint that only ever answers ad questions.
     */
    fun isAdPath(url: String): Boolean {
        val path = url.substringAfter("://").substringAfter('/', "")
        val lower = url.lowercase()
        if (!isYouTubeHost(lower) && !isGoogleHost(lower)) return false
        return AD_PATHS.any { lower.contains(it) } || path.startsWith("pagead/")
    }

    fun shouldBlock(url: String?): Boolean {
        if (url.isNullOrBlank()) return false
        val lower = url.lowercase()
        if (!lower.startsWith("http")) return false
        val host = lower.substringAfter("://").substringBefore('/').substringBefore(':')
        return isHostBlocked(host) || isAdPath(url)
    }

    /**
     * A successful, empty answer — and successful is the whole point.
     *
     * The page has to be able to *read* this response, or the block turns into
     * a network error rather than a silence, and whatever asked gives up on its
     * feature instead of carrying on without the ad. YouTube's ad module is
     * exactly that caller: it fetches its ad id with `credentials: 'include'`,
     * and a browser refuses `Access-Control-Allow-Origin: *` on a credentialed
     * request — so the wildcard that looked generous produced
     * `Failed to fetch`, the ad module threw, and the video that had just
     * resumed out of its ad break landed on "Something went wrong."
     *
     * Echoing the caller's own `Origin` is therefore not a nicety: it is the
     * difference between a blocked ad and a broken player. `*` stays as the
     * fallback for requests that carry no origin at all — they are not subject
     * to the check, so the value never matters to them.
     */
    fun blockedResponse(origin: String? = null): WebResourceResponse {
        val headers = mutableMapOf(
            "Access-Control-Allow-Headers" to "*",
            "Access-Control-Allow-Methods" to "GET, POST, OPTIONS",
        )
        if (origin.isNullOrBlank() || origin == "null") {
            headers["Access-Control-Allow-Origin"] = "*"
        } else {
            headers["Access-Control-Allow-Origin"] = origin
            headers["Access-Control-Allow-Credentials"] = "true"
        }
        return WebResourceResponse(
            "text/plain",
            "utf-8",
            200,
            "OK",
            headers,
            ByteArrayInputStream(EMPTY),
        )
    }

    private fun isYouTubeHost(url: String): Boolean {
        val host = url.substringAfter("://").substringBefore('/').substringBefore(':')
        return host == "youtube.com" || host.endsWith(".youtube.com") ||
            host.endsWith("youtube-nocookie.com")
    }

    private fun isGoogleHost(url: String): Boolean {
        val host = url.substringAfter("://").substringBefore('/').substringBefore(':')
        return host == "google.com" || host.endsWith(".google.com")
    }

    companion object {
        private const val FILE = "adblock_hosts.txt"
        private val EMPTY = ByteArray(0)

        /**
         * Path fragments that only ad traffic uses on youtube.com / google.com.
         * `videoplayback` is deliberately absent: that is the media itself.
         */
        private val AD_PATHS = listOf(
            "/pagead/",
            "/ptracking",
            "/api/stats/ads",
            "/get_midroll_info",
            "ad_break=",
            "adformat=",
            "/pcs/activeview",
        )
    }
}
