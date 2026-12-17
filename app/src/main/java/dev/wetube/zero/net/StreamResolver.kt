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
     * One media file: where it is, what it holds, and the identity it was
     * minted for.
     *
     * [userAgent] is not a detail. The CDN is answering a client, and a URL
     * fetched under another name is refused often enough that every fetch
     * carries the same one the URL was minted with.
     */
    data class Track(val url: String, val mime: String, val userAgent: String = "")

    /**
     * The muxed progressive track: one file that already carries picture and
     * sound, which is the fallback when no pair can be joined.
     *
     * It is the fallback rather than the first choice because the ANDROID
     * client offers exactly one of them, at 360p.
     */
    suspend fun muxed(videoId: String): Track? = resolve(videoId) { muxedTrack(it) }

    /**
     * The picture on its own, at the best quality a phone screen can show.
     *
     * Nothing above 1080p: it costs several hundred megabytes for detail this
     * display cannot draw, and a download is a file on a phone.
     */
    suspend fun picture(videoId: String): Track? = resolve(videoId) { pictureTrack(it) }

    /** The sound on its own, for the download that only wants the track. */
    suspend fun sound(videoId: String): Track? = resolve(videoId) { soundTrack(it) }

    /**
     * One ladder, one requested kind: IOS first, ANDROID only when IOS had no
     * answer of that kind.
     *
     * It also makes no request it does not need: the visitor fetch is a whole
     * homepage — 360 KB, measured — and the IOS client answers a bare call with
     * live media URLs anyway. That id is only asked for when both clients come
     * back empty-handed, which is what a missing id is supposed to look like.
     */
    private suspend fun resolve(videoId: String, pick: (JSONObject) -> Track?): Track? {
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
        pick: (JSONObject) -> Track?,
    ): Track? {
        val answer = try {
            player(profile, videoId, visitor)
        } catch (t: Throwable) {
            Log.w(TAG, "${profile.name} player call failed for $videoId", t)
            return null
        }
        pick(answer)?.let {
            // Which identity answered is not a detail: the CDN refuses a URL
            // fetched under a different one.
            Log.d(TAG, "${profile.name} answered for $videoId: ${Uri.parse(it.url).host} ${it.mime}")
            return it.copy(userAgent = profile.userAgent)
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
    private fun muxedTrack(answer: JSONObject): Track? {
        val formats = answer.optJSONObject("streamingData")?.optJSONArray("formats") ?: return null
        var best: JSONObject? = null
        for (i in 0 until formats.length()) {
            val format = formats.optJSONObject(i) ?: continue
            if (format.optString("url").isBlank()) continue
            if (best == null || format.optInt("height") > best.optInt("height")) best = format
        }
        return best?.let { track(it) }
    }

    /**
     * The best H.264 picture at or below 1080p.
     *
     * H.264 and nothing else: AV1 and VP9 are offered here in the same MP4 and
     * WebM wrappers, but a phone that has to play the result back is safest
     * with the one codec every decoder in it has, and a join with AAC is only a
     * sample copy when the picture is already AVC.
     */
    private fun pictureTrack(answer: JSONObject): Track? {
        val formats = answer.optJSONObject("streamingData")?.optJSONArray("adaptiveFormats")
            ?: return null
        var best: JSONObject? = null
        for (i in 0 until formats.length()) {
            val format = formats.optJSONObject(i) ?: continue
            val mime = format.optString("mimeType")
            if (!mime.startsWith("video/mp4") || !mime.contains("avc1")) continue
            if (format.optString("url").isBlank()) continue
            val height = format.optInt("height")
            if (height > MAX_HEIGHT) continue
            if (best == null || height > best.optInt("height")) best = format
        }
        return best?.let { track(it) }
    }

    /** The best un-ciphered `audio/` track, where "best" is [beats]. */
    private fun soundTrack(answer: JSONObject): Track? {
        val formats = answer.optJSONObject("streamingData")?.optJSONArray("adaptiveFormats")
            ?: return null
        var best: JSONObject? = null
        for (i in 0 until formats.length()) {
            val format = formats.optJSONObject(i) ?: continue
            if (!format.optString("mimeType").startsWith("audio/")) continue
            if (format.optString("url").isBlank()) continue
            if (best == null || beats(format, best)) best = format
        }
        return best?.let { track(it) }
    }

    private fun track(format: JSONObject): Track? {
        val url = format.optString("url").takeIf { it.isNotBlank() } ?: return null
        return Track(url, format.optString("mimeType"))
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

        /** The tallest picture a download will ask for: full HD. */
        private const val MAX_HEIGHT = 1080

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
