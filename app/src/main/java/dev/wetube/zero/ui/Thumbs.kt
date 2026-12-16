package dev.wetube.zero.ui

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import dev.wetube.zero.ui.theme.ZeroPalette
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.util.concurrent.TimeUnit

/**
 * Thumbnails for the native "Up next" rail.
 *
 * Deliberately not an image library: the app draws exactly one shape of remote
 * image (a public `i.ytimg.com` JPEG, no auth, no transforms, no GIF), so a
 * small OkHttp + [LruCache] pair is less code than a dependency and keeps the
 * number of network stacks in the app at two — Chromium's and this one.
 */
object Thumbs {

    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .build()

    /** Decoded at most 480 px wide, so a full rail is a few megabytes, not tens. */
    private const val TARGET_WIDTH = 480

    private val cache = object : LruCache<String, ImageBitmap>(48) {
        override fun sizeOf(key: String, value: ImageBitmap): Int = 1
    }

    suspend fun load(url: String): ImageBitmap? {
        if (url.isEmpty()) return null
        cache.get(url)?.let { return it }
        return withContext(Dispatchers.IO) {
            cache.get(url) ?: fetch(url)?.also { cache.put(url, it) }
        }
    }

    private fun fetch(url: String): ImageBitmap? = try {
        client.newCall(Request.Builder().url(url).build()).execute().use { response ->
            if (!response.isSuccessful) {
                null
            } else {
                val bytes = response.body?.bytes()
                if (bytes == null || bytes.isEmpty()) null else decode(bytes)
            }
        }
    } catch (_: Exception) {
        null
    }

    private fun decode(bytes: ByteArray): ImageBitmap? {
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size, bounds)
        if (bounds.outWidth <= 0) return null
        var sample = 1
        while (bounds.outWidth / (sample * 2) >= TARGET_WIDTH) sample *= 2
        val options = BitmapFactory.Options().apply {
            inSampleSize = sample
            inPreferredConfig = Bitmap.Config.RGB_565
        }
        val bitmap: Bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options) ?: return null
        return bitmap.asImageBitmap()
    }
}

/** A remote thumbnail with a flat plate in its place until it arrives. */
@Composable
fun Thumb(url: String, modifier: Modifier = Modifier, contentDescription: String? = null) {
    var bitmap by remember(url) { mutableStateOf<ImageBitmap?>(null) }

    LaunchedEffect(url) {
        if (bitmap == null) bitmap = Thumbs.load(url)
    }

    val image = bitmap
    if (image == null) {
        Box(modifier.background(ZeroPalette.Raised))
    } else {
        Image(
            bitmap = image,
            contentDescription = contentDescription,
            modifier = modifier,
            contentScale = ContentScale.Crop,
        )
    }
}
