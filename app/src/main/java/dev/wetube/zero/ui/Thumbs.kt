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
import dev.wetube.zero.Zero
import dev.wetube.zero.ui.theme.ZeroPalette
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Deferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicLong

/**
 * Thumbnails for the native "Up next" rail.
 *
 * Deliberately not an image library: the app draws exactly one shape of remote
 * image (a public `i.ytimg.com` JPEG, no auth, no transforms, no GIF), so a
 * small OkHttp pair of caches is less code than a dependency and keeps the
 * number of network stacks in the app at two — the engine's and this one.
 *
 * Two cache levels, because they answer different questions. The [LruCache] is
 * this screen's own memory and dies with the process; the file cache under
 * `cacheDir/thumbs` is what makes the rail paint instantly on the *next* start,
 * which is the whole point of the "preload" work. Decoded bitmaps are never
 * written: the JPEG on disk is the source of truth, so there is no re-encode
 * loss and no format to keep in sync.
 */
object Thumbs {

    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .build()

    /** Decoded at most 480 px wide, so a full rail is a few megabytes, not tens. */
    private const val TARGET_WIDTH = 480

    /** Room for several rails' worth of rows without evicting what is on screen. */
    private const val MEMORY_ENTRIES = 96

    /**
     * Bounded on purpose: this directory lives in the app's own cache dir, which
     * Android may clear at will, so a cap only has to stop it growing without
     * limit between those clears.
     */
    private const val DISK_MAX_BYTES = 16L * 1024 * 1024

    /** How many rows of the rail are worth warming; the rest load as they scroll in. */
    private const val PREFETCH_ROWS = 12

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val tempSeq = AtomicLong()

    /**
     * One download per URL, shared by everyone who asks for it at the same time.
     * The rail's rows and the warm-up both want the same first few images, and
     * without this they would race and fetch each twice.
     */
    private val inFlight = ConcurrentHashMap<String, Deferred<ImageBitmap?>>()

    private val cache = object : LruCache<String, ImageBitmap>(MEMORY_ENTRIES) {
        override fun sizeOf(key: String, value: ImageBitmap): Int = 1
    }

    /**
     * Null until [Zero.init] has run. Every caller is UI, so in practice it is
     * always there — but a thumbnail is not worth crashing the process over.
     */
    private val disk: File?
        get() = if (Zero.started) File(Zero.app.cacheDir, "thumbs") else null

    suspend fun load(url: String): ImageBitmap? {
        if (url.isEmpty()) return null
        cache.get(url)?.let { return it }
        return withContext(Dispatchers.IO) {
            cache.get(url) ?: fetch(url)
        }
    }

    /**
     * Warm the head of the rail so it paints from disk the moment it is opened.
     * Fire-and-forget by design: nothing on screen waits for it, and a URL that
     * is already in memory is not worth a request at all.
     */
    fun prefetch(urls: List<String>) {
        urls.asSequence()
            .filter { it.isNotEmpty() }
            .distinct()
            .take(PREFETCH_ROWS)
            .filter { cache.get(it) == null }
            .forEach { url -> scope.launch { load(url) } }
    }

    private suspend fun fetch(url: String): ImageBitmap? {
        val job = inFlight.computeIfAbsent(url) { key ->
            scope.async {
                try {
                    fromDisk(key) ?: fromNetwork(key)?.also { cache.put(key, it) }
                } finally {
                    inFlight.remove(key)
                }
            }
        }
        return job.await()
    }

    // ------------------------------------------------------------------ disk

    private fun diskFile(url: String): File? {
        val dir = disk ?: return null
        return File(dir, sha256(url) + ".img")
    }

    private fun fromDisk(url: String): ImageBitmap? {
        val file = diskFile(url) ?: return null
        if (!file.isFile || file.length() == 0L) return null
        val bytes = runCatching { file.readBytes() }.getOrNull()
        val image = bytes?.takeIf { it.isNotEmpty() }?.let { decode(it) }
        if (image == null) {
            // Truncated by a kill mid-write, or no longer a JPEG. Either way it
            // can never become an image, so it must not be read again.
            file.delete()
            return null
        }
        // Touched so the size-based prune drops the coldest rows, not the
        // alphabetically first ones.
        file.setLastModified(System.currentTimeMillis())
        return image
    }

    private fun fromNetwork(url: String): ImageBitmap? {
        var bytes = fetchBytes(url)
        // Older uploads have no hq720 still; the 4:3 hqdefault is cropped to
        // 16:9 by the card, so it still fills the frame.
        if (bytes == null && url.endsWith("/hq720.jpg")) {
            bytes = fetchBytes(url.removeSuffix("/hq720.jpg") + "/hqdefault.jpg")
        }
        if (bytes == null || bytes.isEmpty()) return null
        val image = decode(bytes) ?: return null
        store(url, bytes)
        return image
    }

    private fun fetchBytes(url: String): ByteArray? = try {
        client.newCall(Request.Builder().url(url).build()).execute().use { response ->
            if (!response.isSuccessful) null else response.body?.bytes()
        }
    } catch (_: Exception) {
        null
    }

    private fun store(url: String, bytes: ByteArray) {
        val target = diskFile(url) ?: return
        runCatching {
            target.parentFile?.mkdirs()
            // A unique temp name per writer: two writers racing on one URL must
            // not interleave into the same file, and rename is atomic.
            val temp = File(target.parentFile, target.name + ".part" + tempSeq.incrementAndGet())
            temp.writeBytes(bytes)
            if (!temp.renameTo(target)) temp.delete()
            prune(target.parentFile)
        }
    }

    /** Keeps the directory under [DISK_MAX_BYTES] by dropping the coldest files. */
    private fun prune(dir: File?) {
        val files = dir?.listFiles() ?: return
        var total = 0L
        val images = ArrayList<File>(files.size)
        val now = System.currentTimeMillis()
        for (file in files) {
            if (!file.isFile) continue
            if (file.name.contains(".part")) {
                // A leftover from a process that died mid-write. Fresh ones may
                // belong to a writer running right now, so only old ones go.
                if (now - file.lastModified() > 60_000L) file.delete()
                continue
            }
            total += file.length()
            images.add(file)
        }
        if (total <= DISK_MAX_BYTES) return
        images.sortBy { it.lastModified() }
        for (file in images) {
            if (total <= DISK_MAX_BYTES) break
            val size = file.length()
            if (file.delete()) total -= size
        }
    }

    // ---------------------------------------------------------------- decode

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

    private fun sha256(value: String): String {
        val digest = MessageDigest.getInstance("SHA-256").digest(value.toByteArray())
        val out = StringBuilder(digest.size * 2)
        for (byte in digest) out.append("%02x".format(byte))
        return out.toString()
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
