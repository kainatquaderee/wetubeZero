package dev.wetube.zero.net

import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import android.media.MediaMuxer
import android.util.Log
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.ResponseBody
import java.io.BufferedOutputStream
import java.io.File
import java.io.IOException
import java.io.OutputStream
import java.nio.ByteBuffer
import kotlin.coroutines.coroutineContext

/**
 * Fetches a minted stream file, and joins a picture to a sound.
 *
 * The addresses come from [StreamResolver], and they are only valid with the
 * user agent of the client that minted them — the CDN is checking who is
 * asking, not just where from. Both halves are already encoded files, so a
 * download is a copy: no transcode, no recording, no waiting for the video to
 * play.
 *
 * A picture and a sound arrive as two separate files because YouTube stopped
 * muxing anything above 360p. [join] puts them back together by copying the
 * samples of each into one container, which is what a phone's own decoders
 * then play as easily as they play YouTube itself.
 */
object StreamSaver {

    private const val TAG = "wetubeZero"

    /** What the CDN was measured to require alongside the user agent. */
    private const val REFERER = "https://www.youtube.com/"

    /** The size of one read, and of the buffer in front of the file. */
    private const val BUFFER = 256 * 1024

    /** The first size a closed range is asked for at, when a part is needed. */
    private const val CHUNK = 8L * 1024 * 1024

    /** The smallest a range is narrowed to before the address is replaced. */
    private const val MIN_SPAN = 256L * 1024

    /** How many addresses a single file may be spread over before giving up. */
    private const val MAX_MINTS = 12

    /** How many fresh addresses in a row may arrive without a single new byte. */
    private const val DRY_MINTS = 2

    /**
     * The CDN stopped serving a file partway through.
     *
     * Not every video is handed out in full: measured on the test device,
     * YouTube serves the first sixty seconds of a 1080p picture for some videos
     * and refuses every byte after that, from every address, at every range
     * size. The bytes that did arrive are real and complete, but a piece of a
     * video is not worth keeping, so the caller throws them away and says so
     * rather than passing off a short file as the whole thing.
     */
    class Truncated(val have: Long, val total: Long) : IOException(
        "YouTube stopped serving this file after $have of $total bytes",
    )

    /**
     * Writes [track] into [target], reporting progress as it goes.
     *
     * [onProgress] is told how much has landed and, when the server states it,
     * how much there will be — `-1` when it does not. Cancelling the calling
     * job cancels the transfer: the socket is closed underneath it and whatever
     * was written stays written, for the caller to delete or keep.
     *
     * [renew] mints a fresh address for the same file. It is needed because an
     * address is only good for so much: measured on the test device, one
     * address served 84 MB in a single answer and another stopped answering
     * after about 16 MB no matter how small the range was asked for. A new
     * address is the only way past that, and every byte already written is
     * kept, so the work is picked up rather than repeated.
     */
    suspend fun fetch(
        client: OkHttpClient,
        track: StreamResolver.Track,
        target: File,
        limitBytes: Long = 0L,
        renew: (suspend () -> StreamResolver.Track?)? = null,
        onProgress: (written: Long, total: Long) -> Unit = { _, _ -> },
    ): Long = withContext(Dispatchers.IO) {
        BufferedOutputStream(target.outputStream(), BUFFER).use { out ->
            pull(client, track, out, limitBytes, renew, onProgress)
        }
    }

    /**
     * The file, asked for in whichever shape the CDN is willing to answer.
     *
     * Wide open first — from the current byte to the end, in one answer — since
     * that is a single request for the whole file when the address allows it.
     * A refusal narrows the ask to a closed range, and shrinks that range each
     * time it is refused again, down to [MIN_SPAN]. When the address will not
     * answer even the smallest range, [renew] replaces it and the tap opens
     * wide again. Nothing already written is asked for twice.
     */
    private suspend fun pull(
        client: OkHttpClient,
        first: StreamResolver.Track,
        out: OutputStream,
        limitBytes: Long,
        renew: (suspend () -> StreamResolver.Track?)?,
        onProgress: (Long, Long) -> Unit,
    ): Long {
        var track = first
        var have = 0L
        var total = -1L
        var span = CHUNK
        var open = true
        var mints = 0
        var dry = 0
        while (total < 0L || have < total) {
            val range = if (open) "bytes=$have-" else "bytes=$have-${have + span - 1}"
            val call = client.newCall(request(track, range))
            coroutineContext[Job]?.invokeOnCompletion { call.cancel() }
            val response = call.execute()
            val code = response.code
            if (code !in 200..299) {
                response.close()
                Log.d(TAG, "the CDN answered $code to $range")
                if (code != 403 && code != 416) error("YouTube refused the file ($code)")
                // A refusal is about the shape of the ask, or about the address
                // itself. Neither is a reason to abandon the file.
                if (open) {
                    open = false
                    continue
                }
                if (span > MIN_SPAN) {
                    span = (span / 4).coerceAtLeast(MIN_SPAN)
                    continue
                }
                if (mints >= MAX_MINTS || dry >= DRY_MINTS) throw Truncated(have, total)
                val fresh = renew?.invoke()
                    ?: if (have > 0L) throw Truncated(have, total)
                    else error("YouTube refused the file ($code)")
                if (fresh.mime != first.mime) {
                    error("YouTube offered a different stream for the rest of the file")
                }
                mints += 1
                dry += 1
                Log.d(TAG, "the address for this file is spent; minted another ($mints)")
                track = fresh
                span = CHUNK
                open = true
                continue
            }
            val body = response.body
            if (body == null) {
                response.close()
                error("YouTube answered with nothing")
            }
            totalOf(response.header("Content-Range"))?.let { total = it }
            val before = have
            // The count has to be kept as the bytes land, not when the answer
            // ends: a connection that dies halfway throws out of `drop`, and
            // what it had already written is still on disk and worth keeping.
            var landed = before
            try {
                have = drop(body, out, before, limitBytes, total) { written, all ->
                    landed = written
                    onProgress(written, all)
                }
            } catch (io: IOException) {
                have = landed
                if (have <= before) throw io
                Log.d(TAG, "the answer broke off at $have; asking for the rest")
            } catch (t: Throwable) {
                have = landed
                throw t
            } finally {
                response.close()
            }
            if (have <= before) error("The file stopped arriving")
            // A fresh address earned its keep: the next refusal is a new fact.
            dry = 0
        }
        Log.d(TAG, "the file arrived, $have bytes over ${mints + 1} address(es)")
        return have
    }

    /** What the server says the whole file weighs, from its `Content-Range`. */
    private fun totalOf(header: String?): Long? =
        header?.substringAfterLast('/')?.trim()?.toLongOrNull()?.takeIf { it > 0L }

    /** Copies one answer into [out], counting on from [start] as it goes. */
    private suspend fun drop(
        body: ResponseBody,
        out: OutputStream,
        start: Long,
        limitBytes: Long,
        total: Long,
        onProgress: (Long, Long) -> Unit,
    ): Long {
        var written = start
        body.byteStream().use { input ->
            val buffer = ByteArray(BUFFER)
            while (true) {
                coroutineContext.ensureActive()
                val read = input.read(buffer)
                if (read < 0) break
                if (read == 0) continue
                out.write(buffer, 0, read)
                written += read
                if (limitBytes > 0L && written > limitBytes) error("Download limit reached")
                onProgress(written, total)
            }
        }
        return written
    }

    /**
     * One fetch, told which bytes are wanted.
     *
     * The `Referer` is part of the answer, not a courtesy: this is the same set
     * of headers the fallback player sends, and it is the set the CDN was
     * measured to answer.
     */
    private fun request(track: StreamResolver.Track, range: String) =
        Request.Builder()
            .url(track.url)
            .header("User-Agent", track.userAgent)
            .header("Referer", REFERER)
            .header("Range", range)
            .build()

    /**
     * Joins one video-only file and one audio-only file into a single MP4.
     *
     * Both arrive with their own track already encoded, so this copies samples
     * and nothing else: the result is the original quality, at a fraction of
     * the time a re-encode would take. It fails loudly rather than writing a
     * broken file — a caller that cannot join has a muxed fallback.
     */
    suspend fun join(
        picture: File,
        sound: File,
        target: File,
        onProgress: (Long) -> Unit = {},
    ) = withContext(Dispatchers.IO) {
        val video = MediaExtractor()
        val audio = MediaExtractor()
        val muxer = MediaMuxer(target.absolutePath, MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4)
        try {
            video.setDataSource(picture.absolutePath)
            audio.setDataSource(sound.absolutePath)
            val videoTrack = trackOf(video, "video/")
            val audioTrack = trackOf(audio, "audio/")
            if (videoTrack < 0 || audioTrack < 0) {
                error("The files do not hold a picture and a sound")
            }
            video.selectTrack(videoTrack)
            audio.selectTrack(audioTrack)
            val videoOut = muxer.addTrack(video.getTrackFormat(videoTrack))
            val audioOut = muxer.addTrack(audio.getTrackFormat(audioTrack))
            muxer.start()
            copy(video, videoOut, muxer, onProgress)
            copy(audio, audioOut, muxer, onProgress)
            muxer.stop()
        } finally {
            runCatching { muxer.release() }
            runCatching { video.release() }
            runCatching { audio.release() }
        }
    }

    /** The first track of [source] whose MIME type starts with [prefix]. */
    private fun trackOf(source: MediaExtractor, prefix: String): Int {
        for (i in 0 until source.trackCount) {
            val mime = source.getTrackFormat(i).getString(MediaFormat.KEY_MIME) ?: continue
            if (mime.startsWith(prefix)) return i
        }
        return -1
    }

    /** Copies every sample of the selected track, timestamps included. */
    private fun copy(
        source: MediaExtractor,
        outTrack: Int,
        muxer: MediaMuxer,
        onProgress: (Long) -> Unit,
    ) {
        val buffer = ByteBuffer.allocateDirect(2 * 1024 * 1024)
        val info = MediaCodec.BufferInfo()
        var samples = 0L
        while (true) {
            val size = source.readSampleData(buffer, 0)
            if (size < 0) break
            // The two APIs number their flags differently even though both call
            // the low bit "sync", so the extractor's flags are translated rather
            // than passed through: an untranslated 2 or 4 would mark a sample as
            // codec config or end-of-stream in the middle of the file.
            val flags = if (source.sampleFlags and MediaExtractor.SAMPLE_FLAG_SYNC != 0) {
                MediaCodec.BUFFER_FLAG_KEY_FRAME
            } else {
                0
            }
            info.set(0, size, source.sampleTime, flags)
            muxer.writeSampleData(outTrack, buffer, info)
            samples += 1
            if (samples % 64L == 0L) onProgress(samples)
            source.advance()
        }
    }
}