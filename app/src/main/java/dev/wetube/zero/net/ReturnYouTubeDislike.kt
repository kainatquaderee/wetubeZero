package dev.wetube.zero.net

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject
import java.net.URLEncoder
import java.util.concurrent.TimeUnit

data class DislikeVotes(
    val likes: Long,
    val dislikes: Long,
    val rating: Float,
)

/**
 * Return YouTube Dislike counts.
 *
 * The numbers are an extrapolation from extension users, not YouTube's own
 * figure, so a failure is not worth surfacing: the widget simply keeps whatever
 * YouTube shipped. Cached per video because the count barely moves.
 */
class ReturnYouTubeDislike(private val client: OkHttpClient = SponsorBlock.defaultClient()) {

    private class Entry(val at: Long, val votes: DislikeVotes)

    private val cache = LinkedHashMap<String, Entry>(16, 0.75f, true)
    private val lock = Any()

    suspend fun votes(videoId: String): DislikeVotes? {
        if (videoId.length != 11) return null

        synchronized(lock) {
            cache[videoId]?.let { if (System.currentTimeMillis() - it.at < TTL_MS) return it.votes }
        }

        val fresh = runCatching { fetch(videoId) }.getOrNull() ?: return null

        synchronized(lock) {
            cache[videoId] = Entry(System.currentTimeMillis(), fresh)
            while (cache.size > MAX_ENTRIES) cache.remove(cache.keys.first())
        }
        return fresh
    }

    private suspend fun fetch(videoId: String): DislikeVotes? = withContext(Dispatchers.IO) {
        val request = Request.Builder()
            .url("$API?videoId=" + URLEncoder.encode(videoId, "UTF-8"))
            .header("User-Agent", UA)
            .build()

        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) return@withContext null
            val body = response.body?.string().orEmpty()
            if (body.isBlank()) return@withContext null
            val o = runCatching { JSONObject(body) }.getOrNull() ?: return@withContext null
            DislikeVotes(
                likes = o.optLong("likes", 0L),
                dislikes = o.optLong("dislikes", 0L),
                rating = o.optDouble("rating", 0.0).toFloat(),
            )
        }
    }

    companion object {
        private const val API = "https://returnyoutubedislikeapi.com/votes"
        private const val UA = "wetubeZero/0.1 (Android)"
        private const val TTL_MS = 30 * 60 * 1000L
        private const val MAX_ENTRIES = 64
    }
}
