package dev.wetube.zero.data

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
import java.io.BufferedOutputStream
import java.io.File

enum class DownloadKind { VIDEO, AUDIO }

enum class DownloadStatus { QUEUED, RUNNING, DONE, FAILED, CANCELLED }

data class DownloadItem(
    val videoId: String,
    val title: String,
    val kind: DownloadKind,
    val status: DownloadStatus = DownloadStatus.QUEUED,
    val bytes: Long = 0L,
    val total: Long = 0L,
    /** How far into the video the recording is, or -1 when there is nothing to measure. */
    val progress: Float = -1f,
    val path: String = "",
    val error: String = "",
) {
    val fraction: Float
        get() = when {
            progress >= 0f -> progress.coerceIn(0f, 1f)
            total > 0L -> (bytes.toFloat() / total.toFloat()).coerceIn(0f, 1f)
            else -> 0f
        }

    val fileName: String get() = File(path).name
}

/**
 * The file half of a download.
 *
 * There is no downloader here any more. The desktop prototype shelled out to
 * `yt-dlp` + `ffmpeg`, and the first Android version pulled the URLs
 * [dev.wetube.zero.net.StreamResolver] asked YouTube for — but googlevideo
 * refuses those without a proof-of-origin token the page alone can mint, and
 * YouTube's mobile player gets its media through SABR, so it names no address at
 * all. The only thing that certainly has the media is the page's own playing
 * element, so [dev.wetube.zero.web.WebEngine] records it and feeds the bytes
 * here, one chunk at a time.
 *
 * That makes this a plain sink: open a file, take bytes, close it. One download
 * at a time, because a second recorder would have to share the one playing
 * element.
 */
class DownloadManager(
    private val context: Context,
    private val settings: SettingsStore,
) {

    private val _items = MutableStateFlow<List<DownloadItem>>(emptyList())
    val items: StateFlow<List<DownloadItem>> = _items.asStateFlow()

    /** The row being written to, or null when nothing is recording. */
    var current: DownloadItem? = null
        private set

    val isRunning: Boolean get() = current != null

    /** How much of the current recording has landed on disk. */
    val bytesWritten: Long get() = written

    private var out: BufferedOutputStream? = null
    private var temp: File? = null
    private var target: File? = null
    private var written = 0L
    private var limitBytes = 0L

    val directory: File
        get() = File(context.getExternalFilesDir(null), "downloads").apply { mkdirs() }

    /** Starts a row and opens its file. False when one is already running. */
    fun begin(videoId: String, title: String, kind: DownloadKind): Boolean {
        if (current != null) return false
        val tag = if (kind == DownloadKind.AUDIO) "audio" else "video"
        val safeTitle = sanitize(title)
        val target = File(directory, "$videoId — $safeTitle.$tag.webm")
        val temp = File(directory, ".$videoId.$tag.part")
        runCatching { temp.delete() }

        val item = DownloadItem(
            videoId = videoId,
            title = safeTitle,
            kind = kind,
            status = DownloadStatus.RUNNING,
            path = target.absolutePath,
        )
        add(item)

        return try {
            out = BufferedOutputStream(temp.outputStream(), 256 * 1024)
            this.temp = temp
            this.target = target
            written = 0L
            limitBytes = settings.current.downloadLimitMb.toLong() * 1024L * 1024L
            current = item
            true
        } catch (t: Throwable) {
            temp.delete()
            update(item) { it.copy(status = DownloadStatus.FAILED, error = t.message ?: "Could not open a file") }
            false
        }
    }

    /** Adds one batch of recorded bytes. False means the run is over. */
    fun append(bytes: ByteArray, fraction: Float): Boolean {
        if (bytes.isEmpty()) return current != null
        val item = current ?: return false
        val stream = out ?: return false
        return try {
            stream.write(bytes)
            written += bytes.size
            if (limitBytes > 0L && written > limitBytes) {
                fail("Download limit reached")
                return false
            }
            update(item) { it.copy(bytes = written, progress = fraction) }
            true
        } catch (t: Throwable) {
            fail(t.message ?: "Could not write the file")
            false
        }
    }

    /**
     * Closes the file and keeps it.
     *
     * The recorder stops when the video does or when the user says so, and what
     * arrived is what there is: a short recording is a short video, not a
     * failure. Only an empty one is.
     */
    fun complete() {
        val item = current ?: return
        closeOut()
        val file = temp
        if (written == 0L || file == null) {
            file?.delete()
            update(item) {
                it.copy(status = DownloadStatus.FAILED, error = "The recorder captured nothing")
            }
            current = null
            return
        }
        val target = target
        if (target != null && file.renameTo(target)) {
            // The recorder writes a stream, not a file: no index, no Duration,
            // so a player reads it but cannot seek it. Give it one before the
            // row is allowed to say it is done.
            runCatching { WebmIndex.index(target) }
            val done = target.length()
            update(item) { it.copy(status = DownloadStatus.DONE, bytes = done, total = done, progress = 1f) }
        } else {
            file.delete()
            update(item) { it.copy(status = DownloadStatus.FAILED, error = "Could not finish the file") }
        }
        current = null
    }

    /** Gives up on the current run and deletes the partial file. */
    fun fail(message: String) {
        val item = current ?: return
        closeOut()
        temp?.delete()
        update(item) { it.copy(status = DownloadStatus.FAILED, error = message) }
        current = null
    }

    /** The user stopped it: the partial file goes too. */
    fun cancelCurrent() {
        val item = current ?: return
        closeOut()
        temp?.delete()
        update(item) { it.copy(status = DownloadStatus.CANCELLED) }
        current = null
    }

    /** Records a refusal (nothing was opened) so the user can see why. */
    fun reject(videoId: String, title: String, kind: DownloadKind, message: String) {
        add(
            DownloadItem(
                videoId = videoId,
                title = sanitize(title),
                kind = kind,
                status = DownloadStatus.FAILED,
                error = message,
            ),
        )
    }

    /** Reads back whatever previous runs left in the downloads folder. */
    suspend fun refreshFromDisk() {
        // Anything the recorder wrote before this build has no index and cannot
        // be seeked. Fixing that is a whole extra pass over each file, so it
        // happens on the IO pool instead of in the caller's frame.
        withContext(Dispatchers.IO) {
            directory.listFiles()
                ?.filter { it.isFile && it.extension in EXTENSIONS }
                ?.forEach { file -> runCatching { WebmIndex.index(file) } }
        }
        val found = directory.listFiles()
            ?.filter { it.isFile && it.extension in EXTENSIONS }
            ?.map { file ->
                val stem = file.nameWithoutExtension
                val kind = if (stem.endsWith(".audio") || file.extension == "m4a") {
                    DownloadKind.AUDIO
                } else {
                    DownloadKind.VIDEO
                }
                val name = if (stem.endsWith(".audio") || stem.endsWith(".video")) {
                    stem.substringBeforeLast('.')
                } else {
                    stem
                }
                val (id, title) = splitName(name)
                DownloadItem(
                    videoId = id,
                    title = title,
                    kind = kind,
                    status = DownloadStatus.DONE,
                    bytes = file.length(),
                    total = file.length(),
                    progress = 1f,
                    path = file.absolutePath,
                )
            }
            ?.sortedBy { it.title.lowercase() }
            .orEmpty()

        val live = _items.value.filter { it.status != DownloadStatus.DONE }
        _items.value = found + live
    }

    fun delete(item: DownloadItem) {
        if (item.path.isNotEmpty()) runCatching { File(item.path).delete() }
        _items.value = _items.value.filterNot { it.videoId == item.videoId && it.path == item.path }
    }

    private fun closeOut() {
        runCatching { out?.flush() }
        runCatching { out?.close() }
        out = null
    }

    private fun add(item: DownloadItem) {
        _items.value = _items.value + item
    }

    private fun update(id: DownloadItem, block: (DownloadItem) -> DownloadItem) {
        var replacement: DownloadItem? = null
        _items.value = _items.value.map {
            if (it === id) block(it).also { next -> replacement = next } else it
        }
        if (current === id) current = replacement
    }

    private fun splitName(name: String): Pair<String, String> {
        val parts = name.split(" — ", limit = 2)
        return if (parts.size == 2) parts[0] to parts[1] else "" to name
    }

    private fun sanitize(name: String): String =
        (name.ifBlank { "video" })
            .replace(Regex("[\\\\/:*?\"<>|]+"), "_")
            .replace(Regex("\\s+"), " ")
            .trim()
            .take(120)

    companion object {
        /** What this app can write, plus what older builds left behind. */
        private val EXTENSIONS = setOf("webm", "mp4", "m4a")
    }
}
