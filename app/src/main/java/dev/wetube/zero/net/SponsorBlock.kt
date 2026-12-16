package dev.wetube.zero.net

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder
import java.util.concurrent.TimeUnit

data class SponsorSegment(
    val category: String,
    val start: Float,
    val end: Float,
)

/**
 * SponsorBlock lookups.
 *
 * Fetched here rather than in the page because the page is `m.youtube.com` and
 * a cross-origin `fetch` to `sponsor.ajay.app` would be blocked by CORS. The
 * host is not subject to that.
 *
 * The public API is best-effort by design: **404 is the normal answer** for a
 * video nobody has submitted segments for, so it resolves to an empty list and
 * is never logged as an error.
 */
class SponsorBlock(private val client: OkHttpClient = defaultClient()) {

    private class Entry(val at: Long, val segments: List<SponsorSegment>)

    /** Access-ordered, so the least recently used entry is the first key. */
    private val cache = LinkedHashMap<String, Entry>(16, 0.75f, true)
    private val lock = Any()

    suspend fun segments(videoId: String, categories: Set<String>): List<SponsorSegment> {
        if (!isPlausibleId(videoId)) return emptyList()
        val key = videoId + '|' + categories.sorted().joinToString(",")

        synchronized(lock) {
            cache[key]?.let { if (System.currentTimeMillis() - it.at < TTL_MS) return it.segments }
        }

        val fresh = runCatching { fetch(videoId, categories) }.getOrDefault(emptyList())

        synchronized(lock) {
            cache[key] = Entry(System.currentTimeMillis(), fresh)
            while (cache.size > MAX_ENTRIES) cache.remove(cache.keys.first())
        }
        return fresh
    }

    /** Pushes segments into the page as `[{category,start,end}]`. */
    fun segmentsJson(segments: List<SponsorSegment>): String {
        val arr = JSONArray()
        for (s in segments) {
            arr.put(
                JSONObject()
                    .put("category", s.category)
                    .put("start", s.start.toDouble())
                    .put("end", s.end.toDouble()),
            )
        }
        return arr.toString()
    }

    private suspend fun fetch(videoId: String, categories: Set<String>): List<SponsorSegment> =
        withContext(Dispatchers.IO) {
            val cats = categories.filter { it in KNOWN }.sorted()
            val params = buildString {
                append("videoID=").append(URLEncoder.encode(videoId, "UTF-8"))
                if (cats.isNotEmpty()) {
                    append("&categories=")
                    append(URLEncoder.encode(cats.joinToString(",", "[", "]") { "\"$it\"" }, "UTF-8"))
                }
            }
            val request = Request.Builder()
                .url("$API?$params")
                .header("User-Agent", UA)
                .build()

            client.newCall(request).execute().use { response ->
                // 404 == "no segments for this video". Not an error path.
                if (!response.isSuccessful) return@withContext emptyList()
                val body = response.body?.string().orEmpty()
                if (body.isBlank()) return@withContext emptyList()
                parse(body)
            }
        }

    private fun parse(body: String): List<SponsorSegment> {
        val root = runCatching { JSONArray(body) }.getOrNull() ?: return emptyList()
        val out = ArrayList<SponsorSegment>(root.length())
        for (i in 0 until root.length()) {
            val item = root.optJSONObject(i) ?: continue
            val span = item.optJSONArray("segment") ?: continue
            if (span.length() < 2) continue
            val start = span.optDouble(0, -1.0).toFloat()
            val end = span.optDouble(1, -1.0).toFloat()
            if (start < 0f || end <= start) continue
            val category = item.optString("category").ifEmpty { "sponsor" }
            if (category !in KNOWN) continue
            out += SponsorSegment(category, start, end)
        }
        out.sortBy { it.start }
        return out
    }

    private fun isPlausibleId(id: String) = id.length == 11 && id.all { it.isLetterOrDigit() || it == '-' || it == '_' }

    companion object {
        private const val API = "https://sponsor.ajay.app/api/skipSegments"
        private const val UA = "wetubeZero/0.1 (Android)"
        private const val TTL_MS = 10 * 60 * 1000L
        private const val MAX_ENTRIES = 64

        val KNOWN = setOf(
            "sponsor", "selfpromo", "interaction", "intro", "outro",
            "preview", "music_offtopic", "filler",
        )

        fun defaultClient(): OkHttpClient = OkHttpClient.Builder()
            .connectTimeout(6, TimeUnit.SECONDS)
            .readTimeout(8, TimeUnit.SECONDS)
            .build()
    }
}
