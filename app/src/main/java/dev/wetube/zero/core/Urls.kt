package dev.wetube.zero.core

import java.net.URL
import java.net.URLDecoder
import java.net.URLEncoder

/**
 * Where each chrome tab points. The app is a frame around the real YouTube web
 * app, so every "screen" the user browses is a plain URL.
 */
const val HOME_URL = "https://m.youtube.com/"
const val SHORTS_URL = "https://m.youtube.com/shorts"
const val SUBS_URL = "https://m.youtube.com/feed/subscriptions"
const val LIBRARY_URL = "https://m.youtube.com/feed/library"
const val YOU_URL = "https://m.youtube.com/feed/you"

/**
 * Google's own multi-account pages, opened inside the one session.
 *
 * The accounts are Google's, not ours: signing in happens on Google's own
 * HTTPS page, so nothing here touches cookies and nothing has to be kept in
 * step with Google rotating its session tokens. `AccountChooser` is the
 * server-rendered list of the accounts already signed in — the page reads it
 * and the app draws the rows natively — and `AddSession` is the sign-in form
 * that adds one more. Both come back to `/` when they are done.
 */
const val ACCOUNT_CHOOSER_URL =
    "https://accounts.google.com/AccountChooser?continue=https%3A%2F%2Fm.youtube.com%2F"
const val ADD_ACCOUNT_URL =
    "https://accounts.google.com/AddSession?continue=https%3A%2F%2Fm.youtube.com%2F"

/** The tab a `startPage` setting names. Unknown values fall back to Home. */
fun startPageUrl(page: String): String = when (page.lowercase()) {
    "shorts" -> SHORTS_URL
    "subscriptions" -> SUBS_URL
    "library" -> LIBRARY_URL
    "you" -> YOU_URL
    else -> HOME_URL
}

private val VIDEO_ID = Regex("^[A-Za-z0-9_-]{11}$")

/** A YouTube-shaped id: 11 chars of the URL-safe alphabet. */
fun isValidVideoId(id: String?): Boolean = id != null && VIDEO_ID.matches(id)

fun watchUrl(id: String): String = "https://m.youtube.com/watch?v=$id"

fun shortsUrl(id: String): String = "https://m.youtube.com/shorts/$id"

fun channelUrl(id: String): String = "https://m.youtube.com/channel/$id"

fun searchUrl(query: String): String =
    "https://m.youtube.com/results?search_query=" + URLEncoder.encode(query.trim(), "UTF-8")

/**
 * The words a results page is answering, or null when the page is not one.
 *
 * The shell's header is a frame around a page it did not draw, so it cannot ask
 * the page what it is — and after a search it went on saying "Home", which is a
 * lie the user can see. The address is the only thing that says a search
 * happened, so the header reads it here: [searchUrl] writes this page and this
 * function reads it back.
 */
fun searchQueryOf(url: String?): String? {
    if (url.isNullOrBlank()) return null
    val parsed = runCatching { URL(url) }.getOrNull() ?: return null
    val host = parsed.host?.lowercase()?.removePrefix("www.") ?: return null
    if (!(host.endsWith("youtube.com") || host.endsWith("youtube-nocookie.com"))) return null
    if (!parsed.path.orEmpty().startsWith("/results")) return null
    return queryValue(parsed.query, "search_query")?.trim()?.takeIf { it.isNotEmpty() }
}

/**
 * The video id carried by any watch / Shorts / live / embed link, or null.
 *
 * The host check is a real suffix check (`evil-youtu.be.example` must not match)
 * and the id is validated, because it is later pasted into `watch?v=`.
 */
fun videoIdFromUrl(url: String?): String? {
    if (url.isNullOrBlank()) return null
    val parsed = runCatching { URL(url) }.getOrNull() ?: return null
    val host = parsed.host?.lowercase()?.removePrefix("www.") ?: return null
    val path = parsed.path.orEmpty()
    val candidate: String? = when {
        host == "youtu.be" -> path.trim('/').substringBefore('/')
        host.endsWith("youtube.com") || host.endsWith("youtube-nocookie.com") -> when {
            path.startsWith("/shorts/") -> path.removePrefix("/shorts/").substringBefore('/')
            path.startsWith("/embed/") -> path.removePrefix("/embed/").substringBefore('/')
            path.startsWith("/live/") -> path.removePrefix("/live/").substringBefore('/')
            else -> queryValue(parsed.query, "v")
        }
        else -> null
    }
    return candidate?.takeIf(::isValidVideoId)
}

/**
 * True when a link is a Short.
 *
 * A Short is not a video: its player is vertical and its action rail, comments
 * and swipe feed only exist on the `/shorts/` page. A link that arrives from
 * another app has to keep that shape, or a shared Short opens letterboxed in
 * 16:9 with everything that makes it a Short stripped away.
 */
fun isShortsUrl(url: String?): Boolean {
    if (url.isNullOrBlank()) return false
    val parsed = runCatching { URL(url) }.getOrNull() ?: return false
    val host = parsed.host?.lowercase()?.removePrefix("www.") ?: return false
    if (!(host.endsWith("youtube.com") || host.endsWith("youtube-nocookie.com"))) return false
    return parsed.path.orEmpty().startsWith("/shorts/")
}

/**
 * A YouTube link that arrived from outside the app, resolved to what it points
 * at: the id, and whether the page it came from was a Short.
 */
data class IncomingLink(val videoId: String, val shorts: Boolean)

/** Resolves a URL to an [IncomingLink], or null when it names no video. */
fun incomingLink(url: String?): IncomingLink? =
    videoIdFromUrl(url)?.let { IncomingLink(it, isShortsUrl(url)) }

/**
 * The first YouTube link inside arbitrary shared text.
 *
 * Android hands a shared link over as free text — a browser's "Share" sends
 * `"<title>\n<url>"`, messengers add their own decoration — so the URL has to be
 * fished out rather than parsed. Null when the text carries no YouTube link, in
 * which case the app just opens on Home.
 */
fun youtubeUrlInText(text: String?): String? {
    if (text.isNullOrBlank()) return null
    return text.split(Regex("\\s+")).firstOrNull { token ->
        val lower = token.lowercase()
        (lower.startsWith("http://") || lower.startsWith("https://")) &&
            (lower.contains("youtube.com/") || lower.contains("youtu.be/"))
    }
}

private fun queryValue(query: String?, key: String): String? =
    query.orEmpty().split('&').firstNotNullOfOrNull { pair ->
        val eq = pair.indexOf('=')
        if (eq <= 0) return@firstNotNullOfOrNull null
        if (pair.substring(0, eq) != key) return@firstNotNullOfOrNull null
        runCatching { URLDecoder.decode(pair.substring(eq + 1), "UTF-8") }.getOrNull()
    }

/** The YouTube app hosts that accept Google's `authuser` account index. */
private fun isYoutubeAppUrl(parsed: URL): Boolean {
    if (parsed.protocol != "https" && parsed.protocol != "http") return false
    val host = parsed.host?.lowercase()?.removePrefix("www.") ?: return false
    return host == "youtube.com" || host == "m.youtube.com"
}

/** The account index a YouTube address names, or null when it names none. */
fun authUserOf(url: String?): Int? {
    if (url.isNullOrBlank()) return null
    val parsed = runCatching { URL(url) }.getOrNull() ?: return null
    if (!isYoutubeAppUrl(parsed)) return null
    return queryValue(parsed.query, "authuser")?.toIntOrNull()?.takeIf { it >= 0 }
}

/**
 * Puts Google's chosen account index on a YouTube address.
 *
 * Google's chooser returns to `m.youtube.com/?authuser=N`, and YouTube honours
 * that index only for the request carrying it: a later load without it falls
 * straight back to account 0. The host therefore keeps the index and restores
 * it on every YouTube address it loads. Account 0 has no parameter of its own —
 * Google's own return for row 0 drops it — so 0 strips it, and Google's pages
 * (including `accounts.youtube.com`) are never rewritten.
 */
fun withAuthUser(url: String, index: Int): String {
    val parsed = runCatching { URL(url) }.getOrNull() ?: return url
    if (!isYoutubeAppUrl(parsed)) return url
    val hashAt = url.indexOf('#')
    val fragment = if (hashAt >= 0) url.substring(hashAt) else ""
    val beforeHash = if (hashAt >= 0) url.substring(0, hashAt) else url
    val queryAt = beforeHash.indexOf('?')
    val base = if (queryAt >= 0) beforeHash.substring(0, queryAt) else beforeHash
    val query = if (queryAt >= 0) beforeHash.substring(queryAt + 1) else ""
    val kept = query.split('&').filter { it.isNotEmpty() && it.substringBefore('=') != "authuser" }
    val pairs = if (index > 0) kept + "authuser=$index" else kept
    val queryString = if (pairs.isEmpty()) "" else "?" + pairs.joinToString("&")
    return base + queryString + fragment
}

/**
 * Schemes that belong to some other app. Everything http(s) stays inside the
 * browser so the browse session (and its PO tokens) is never handed off.
 */
fun isExternalUrl(url: String): Boolean {
    val scheme = url.substringBefore(':', "").lowercase()
    if (scheme.isEmpty()) return false
    return scheme !in setOf("http", "https", "about", "javascript", "data", "blob", "ws", "wss")
}
