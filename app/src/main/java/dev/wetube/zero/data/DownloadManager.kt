package dev.wetube.zero.data

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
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
    val path: String = "",
    val error: String = "",
) {
    /** How full the row's bar is. An unknown total is an empty bar, not a lie. */
    val fraction: Float
        get() = if (total > 0L) (bytes.toFloat() / total.toFloat()).coerceIn(0f, 1f) else 0f

    val fileName: String get() = File(path).name
}

/**
 * The file half of a download: one row, one path, and where the bytes stand.
 *
 * There is no downloader here and no recorder either. It was a recorder until
 * the engine could not encode captured frames at all — measured on the test
 * device, every video path a live `<video>` offers produced zero frames — and
 * what replaced it fetches the files YouTube mints instead. That fetch lives
 * with the rest of the network code, in [dev.wetube.zero.net.StreamSaver]; this
 * is the bookkeeping the UI reads: a row that fills up, and the file it lands
 * in.
 *
 * One download at a time, so there is one [current] row and one target path.
 * The bytes themselves are written by the caller into its own part files and
 * handed over on completion, which keeps cleanup with the thing that created
 * them.
 */
class DownloadManager(
    private val context: Context,
    private val settings: SettingsStore,
) {

    private val _items = MutableStateFlow<List<DownloadItem>>(emptyList())
    val items: StateFlow<List<DownloadItem>> = _items.asStateFlow()

    /** The row being written to, or null when nothing is running. */
    private var current: DownloadItem? = null

    /** Where the finished file will be, once [begin] has named it. */
    private var target: File? = null

    var isRunning: Boolean = false
        private set

    val directory: File
        get() = File(context.getExternalFilesDir(null), "downloads").apply { mkdirs() }

    /** Names the file and opens the row. False when one is already running. */
    fun begin(videoId: String, title: String, kind: DownloadKind): Boolean {
        if (isRunning) return false
        val safeTitle = sanitize(title)
        val file = File(directory, "$videoId — $safeTitle.${extension(kind)}")
        val item = DownloadItem(
            videoId = videoId,
            title = safeTitle,
            kind = kind,
            status = DownloadStatus.RUNNING,
            path = file.absolutePath,
        )
        add(item)
        current = item
        target = file
        isRunning = true
        return true
    }

    /** Reports how much has landed, and how much the server says there is. */
    fun progress(bytes: Long, total: Long) {
        val item = current ?: return
        update(item) { it.copy(bytes = bytes, total = maxOf(total, bytes)) }
    }

    /**
     * What one download may write, in bytes, or 0 when it may take any size.
     *
     * The number belongs to the setting, but the budget is only real where the
     * bytes are: [dev.wetube.zero.net.StreamSaver] is handed it per file and
     * stops the transfer the moment it is crossed, so a limit does not merely
     * paint the row red while the rest of the file keeps arriving.
     */
    val limitBytes: Long
        get() = settings.current.downloadLimitMb.toLong() * 1024L * 1024L

    /**
     * Moves [file] into place and marks the row done.
     *
     * The file is the whole download, so an empty one is a failure rather than
     * a very short video.
     */
    fun complete(file: File) {
        val item = current ?: return
        val destination = target
        try {
            if (destination == null) error("no destination")
            destination.delete()
            move(file, destination)
            val size = destination.length()
            if (size <= 0L) error("The download came back empty")
            update(item) { it.copy(status = DownloadStatus.DONE, bytes = size, total = size) }
        } catch (t: Throwable) {
            destination?.delete()
            update(item) {
                it.copy(status = DownloadStatus.FAILED, error = t.message ?: "Could not finish the file")
            }
        }
        current = null
        target = null
        isRunning = false
    }

    /** Gives up on the current run. The part files belong to the caller. */
    fun fail(message: String) {
        val item = current ?: return
        update(item) { it.copy(status = DownloadStatus.FAILED, error = message) }
        current = null
        target = null
        isRunning = false
    }

    /** The user stopped it: the part files go, and so would the target. */
    fun cancelCurrent() {
        val item = current ?: return
        target?.delete()
        update(item) { it.copy(status = DownloadStatus.CANCELLED) }
        current = null
        target = null
        isRunning = false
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
        // Files an older build recorded have no index and cannot be seeked.
        // Fixing that is a whole extra pass over each one, so it happens on the
        // IO pool instead of in the caller's frame — and only for the WebM the
        // recorder wrote, because an MP4 is already seekable.
        withContext(Dispatchers.IO) {
            directory.listFiles()
                ?.filter { it.isFile && it.extension == "webm" }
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

    /** A rename when the two are on one filesystem, a copy when they are not. */
    private fun move(from: File, to: File) {
        if (from.renameTo(to)) return
        from.inputStream().use { input -> to.outputStream().use { output -> input.copyTo(output) } }
        from.delete()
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

    private fun extension(kind: DownloadKind) = if (kind == DownloadKind.AUDIO) "m4a" else "mp4"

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
