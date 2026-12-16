package dev.wetube.zero.net

import android.net.Uri
import android.util.Log
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import okhttp3.Dns
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.net.Inet6Address
import java.net.URLDecoder
import java.util.concurrent.TimeUnit

/**
 * Stream URLs, asked of YouTube directly because the page cannot hand them over.
 *
 * The page is no help here: YouTube feeds the mobile web player its media
 * through MSE/SABR, so the `<video>` carries a `blob:` and every entry in the
 * page's own `streamingData` is a `signatureCipher` rather than a `url`. There
 * is no address in there for a downloader to fetch or a `MediaPlayer` to open —
 * measured on the test device, not assumed: `formats[0].url` is absent for both
 * the muxed and the adaptive lists.
 *
 * InnerTube's player endpoint does answer with plain URLs, but only to the
 * clients that still ask for them. `IOS` leads, for the same reason it leads in
 * `wetube`: it returns un-ciphered adaptive audio — and, unusually, no muxed
 * progressive track at all. `ANDROID` is the backup that still mints one
 * always-playable 360p file with picture and sound for `video()`.
 *
 * Each call mints fresh URLs, so nothing is cached: a URL read a while ago is
 * not just stale, it is refused.
 */
class StreamResolver(private val client: OkHttpClient = defaultClient()) {

    /** One client identity: what we call ourselves, and what we sound like. */
    private data class Profile(
        /** For the log only. */
        val name: String,
        val userAgent: String,
        /** Numeric id YouTube uses for this client in `X-Youtube-Client-Name`. */
        val id: String,
        val version: String,
        val context: JSONObject,
    )

    private val iosUserAgent = "com.google.ios.youtube/20.10.4 " +
        "(iPhone16,2; U; CPU iOS 18_3_1 like Mac OS X)"

    private val ios = Profile(
        name = "IOS",
        userAgent = iosUserAgent,
        id = "5",
        version = "20.10.4",
        context = clientContext(
            name = "IOS",
            version = "20.10.4",
            extra = mapOf(
                "deviceMake" to "Apple",
                "deviceModel" to "iPhone16,2",
                "osName" to "iPhone",
                "osVersion" to "18.3.1.22D72",
                "userAgent" to iosUserAgent,
            ),
        ),
    )

    private val androidUserAgent = "com.google.android.youtube/21.02.35 (Linux; U; Android 11) gzip"

    private val android = Profile(
        name = "ANDROID",
        userAgent = androidUserAgent,
        id = "3",
        version = "21.02.35",
        context = clientContext(
            name = "ANDROID",
            version = "21.02.35",
            extra = mapOf(
                "androidSdkVersion" to 30,
                "osName" to "Android",
                "osVersion" to "11",
                "userAgent" to androidUserAgent,
            ),
        ),
    )

    /**
     * The muxed progressive track: one file that already carries picture and
     * sound, which is the only thing a download can be without an ffmpeg.
     */
    suspend fun video(videoId: String): String? = resolve(videoId) { muxed(it) }

    /** The best audio-only track, for the fallback player that needs no picture. */
    suspend fun audio(videoId: String): String? = resolve(videoId) { bestAudio(it) }

    /**
     * Whether a URL we kept is still worth opening.
     *
     * Every one of these carries the second it stops working in its `expire`
     * parameter. YouTube hands out hours, so a mint kept from when the video
     * was playing is normally still good — but a dead address is worth nothing
     * to a resume that is already waiting, so it is checked rather than
     * assumed.
     */
    fun fresh(url: String?): Boolean {
        if (url.isNullOrBlank()) return false
        val expire = Uri.parse(url).getQueryParameter("expire")?.toLongOrNull() ?: return true
        return expire * 1000L - System.currentTimeMillis() > 60_000L
    }

    /**
     * One ladder, one requested kind: IOS first, ANDROID only when IOS had no
     * answer of that kind. Asking for what the caller needs rather than for
     * everything keeps the background resume to a single request, which is the
     * difference between a pause feeling instant and feeling stuck.
     *
     * It also makes no request it does not need: the visitor fetch is a whole
     * homepage — 360 KB, measured — and the IOS client answers a bare call with
     * live audio URLs anyway. That id is only asked for when both clients come
     * back empty-handed, which is what a missing id is supposed to look like.
     */
    private suspend fun resolve(videoId: String, pick: (JSONObject) -> String?): String? {
        if (!isPlausibleId(videoId)) return null
        return withContext(Dispatchers.IO) {
            for (profile in listOf(ios, android)) {
                attempt(profile, videoId, visitorCache, pick)?.let { return@withContext it }
            }
            val visitor = visitor()
            if (visitor.isNotBlank()) {
                for (profile in listOf(ios, android)) {
                    attempt(profile, videoId, visitor, pick)?.let { return@withContext it }
                }
            }
            null
        }
    }

    private suspend fun attempt(
        profile: Profile,
        videoId: String,
        visitor: String,
        pick: (JSONObject) -> String?,
    ): String? {
        val answer = try {
            player(profile, videoId, visitor)
        } catch (t: Throwable) {
            Log.w(TAG, "${profile.name} player call failed for $videoId", t)
            return null
        }
        pick(answer)?.let {
            // Which identity answered is not a detail: the CDN refuses a URL
            // fetched under a different one.
            Log.d(TAG, "${profile.name} answered for $videoId: ${Uri.parse(it).host}")
            return it
        }
        Log.w(TAG, "${profile.name} offered no usable track for $videoId: ${status(answer)}")
        return null
    }

    /** YouTube's own verdict on the request, for the log. */
    private fun status(answer: JSONObject) =
        answer.optJSONObject("playabilityStatus")
            ?.optString("status")
            ?.takeIf { it.isNotBlank() }
            ?: "no answer"

    private suspend fun player(profile: Profile, videoId: String, visitor: String): JSONObject {
        val context = JSONObject(profile.context.toString())
        if (visitor.isNotBlank()) context.getJSONObject("client").put("visitorData", visitor)

        val body = JSONObject()
            .put("context", context)
            .put("videoId", videoId)
            .put("contentCheckOk", true)
            .put("racyCheckOk", true)

        val request = Request.Builder()
            .url("$ENDPOINT/player?prettyPrint=false")
            .post(body.toString().toRequestBody(JSON))
            .header("User-Agent", profile.userAgent)
            .header("X-Goog-Api-Format-Version", "2")
            .header("X-Youtube-Client-Name", profile.id)
            .header("X-Youtube-Client-Version", profile.version)
            .header("Origin", "https://www.youtube.com")
            .apply { if (visitor.isNotBlank()) header("X-Goog-Visitor-Id", visitor) }
            .build()

        val text = client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) {
                Log.w(TAG, "${profile.name} player answered ${response.code} for $videoId")
                return@use ""
            }
            response.body?.string().orEmpty()
        }
        val answer = runCatching { JSONObject(text) }.getOrNull() ?: run {
            Log.w(TAG, "${profile.name} player sent ${text.length} bytes of non-JSON for $videoId")
            return JSONObject()
        }
        answer.optJSONObject("responseContext")
            ?.optString("visitorData")
            ?.takeIf { it.isNotBlank() }
            ?.let { visitorCache = it }
        return answer
    }

    /**
     * YouTube binds freshness to a visitor id, and every successful player
     * answer carries a fresh one, so this is normally filled for free. The
     * homepage, which hands one out, is only asked when both clients turned up
     * nothing — see [resolve].
     */
    @Volatile
    private var visitorCache: String = ""

    private val visitorLock = Mutex()

    private suspend fun visitor(): String {
        visitorCache.takeIf { it.isNotBlank() }?.let { return it }
        return visitorLock.withLock {
            visitorCache.takeIf { it.isNotBlank() } ?: run {
                runCatching {
                    val request = Request.Builder()
                        .url("https://www.youtube.com/")
                        .header("User-Agent", WEB_USER_AGENT)
                        .header("Accept-Language", "en-US,en;q=0.9")
                        .build()
                    client.newCall(request).execute().use { response ->
                        if (!response.isSuccessful) return@use null
                        Regex("\"visitorData\":\"([^\"]+)\"")
                            .find(response.body?.string().orEmpty())
                            ?.groupValues
                            ?.get(1)
                            ?.let { URLDecoder.decode(it, "UTF-8") }
                    }
                }.getOrNull().orEmpty().also { visitorCache = it }
            }
        }
    }

    /** The tallest `streamingData.formats` entry that is not ciphered, if any. */
    private fun muxed(answer: JSONObject): String? {
        val formats = answer.optJSONObject("streamingData")?.optJSONArray("formats") ?: return null
        var best: JSONObject? = null
        for (i in 0 until formats.length()) {
            val format = formats.optJSONObject(i) ?: continue
            if (format.optString("url").isBlank()) continue
            if (best == null || format.optInt("height") > best.optInt("height")) best = format
        }
        return best?.optString("url")?.takeIf { it.isNotBlank() }
    }

    /** The best un-ciphered `audio/` track, where "best" is [beats]. */
    private fun bestAudio(answer: JSONObject): String? {
        val formats = answer.optJSONObject("streamingData")?.optJSONArray("adaptiveFormats")
            ?: return null
        var best: JSONObject? = null
        for (i in 0 until formats.length()) {
            val format = formats.optJSONObject(i) ?: continue
            if (!format.optString("mimeType").startsWith("audio/")) continue
            if (format.optString("url").isBlank()) continue
            if (best == null || beats(format, best)) best = format
        }
        return best?.optString("url")?.takeIf { it.isNotBlank() }
    }

    /**
     * AAC in MP4 first, because every hardware decoder plays it; a higher
     * bitrate only breaks the tie inside one container.
     */
    private fun beats(candidate: JSONObject, kept: JSONObject): Boolean {
        val mp4 = candidate.optString("mimeType").startsWith("audio/mp4")
        val keptMp4 = kept.optString("mimeType").startsWith("audio/mp4")
        if (mp4 != keptMp4) return mp4
        return candidate.optLong("bitrate") > kept.optLong("bitrate")
    }

    private fun clientContext(name: String, version: String, extra: Map<String, Any>): JSONObject =
        JSONObject().put(
            "client",
            JSONObject()
                .put("clientName", name)
                .put("clientVersion", version)
                .put("hl", "en")
                .put("gl", "US")
                .apply { extra.forEach { (key, value) -> put(key, value) } },
        )

    private fun isPlausibleId(id: String) =
        id.length == 11 && id.all { it.isLetterOrDigit() || it == '-' || it == '_' }

    companion object {
        private const val TAG = "wetubeZero"

        private const val ENDPOINT = "https://www.youtube.com/youtubei/v1"

        private val JSON = "application/json; charset=utf-8".toMediaType()

        private const val WEB_USER_AGENT =
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 " +
                "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

        fun defaultClient(): OkHttpClient = OkHttpClient.Builder()
            .connectTimeout(6, TimeUnit.SECONDS)
            .readTimeout(8, TimeUnit.SECONDS)
            // This device advertises global IPv6 addresses over an interface
            // with no IPv6 route, and OkHttp — unlike Chrome, which races both
            // — takes the first address DNS gives it. So every first connection
            // paid a whole connect timeout (6s, measured twice over) before it
            // fell back to IPv4 and answered in milliseconds. Asking for the
            // IPv4 addresses first is the whole fix.
            .dns(
                object : Dns {
                    override fun lookup(hostname: String) =
                        Dns.SYSTEM.lookup(hostname).sortedBy { it is Inet6Address }
                },
            )
            .build()
    }
}
