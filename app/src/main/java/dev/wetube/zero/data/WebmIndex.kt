package dev.wetube.zero.data

import java.io.BufferedOutputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException
import java.io.OutputStream
import java.io.RandomAccessFile

/**
 * Gives a recorded file the index MediaRecorder never wrote.
 *
 * The page records with `MediaRecorder`, and what comes out of it is a WebM in
 * the shape a live stream needs and nothing else: the Segment and every Cluster
 * say "I don't know how long I am", the Info element carries no Duration, and
 * there is no Cues table anywhere. A player can read that front to back —
 * [dev.wetube.zero.play.OfflinePlayer] did, which is why downloads played — but
 * it cannot *seek*: with no index ExoPlayer declares the file unseekable and
 * quietly drops every `seekTo`, so dragging the slider snapped the thumb back to
 * 0:00 and `+10 s` did nothing.
 *
 * This rewrites one of those files into the shape ffmpeg would have produced:
 * a known Segment size, a SeekHead pointing at Info / Tracks / Cues, a Duration
 * in Info, a known size on every Cluster, and a Cues table at the end. The audio
 * and video payload is copied byte for byte; only element headers and the front
 * matter change. Nothing about the media is re-encoded or re-timed, so the file
 * is exactly as long as it was and every block keeps its own timestamps.
 *
 * It is safe to run on a file that already has an index: a known Segment size is
 * taken as "somebody already did this", so the whole thing is a no-op there.
 *
 * A recording that stopped in the middle of an element — the recorder stops when
 * the page does, which can leave a header stub as the last byte — is indexed up
 * to the last byte that can be read, and the stub is dropped. Losing a byte of a
 * block that was never written costs nothing; refusing to index the whole file
 * costs the seek bar.
 */
internal object WebmIndex {

    /**
     * True when [file] is one of the recorder's files, i.e. one that cannot be
     * seeked. Cheap on purpose — the EBML header and the Segment header are all
     * the answer needs.
     */
    fun needsIndex(file: File): Boolean {
        if (!file.isFile || file.length() < MIN_BYTES) return false
        return try {
            Src(file).use { src ->
                if (src.id() != ID_EBML) return@use false
                val header = src.size()
                if (header < 0L) return@use false
                src.seek(src.position + header)
                if (src.id() != ID_SEGMENT) return@use false
                // A known Segment size means the header was written after the
                // fact by something that knew the total, so the index is there.
                src.size() < 0L
            }
        } catch (t: Throwable) {
            false
        }
    }

    /**
     * Rewrites [file] in place, indexed. False when there was nothing to do or
     * the file could not be parsed. The original is only replaced once the whole
     * rewrite has landed, so a failure leaves a playable file behind.
     */
    fun index(file: File): Boolean {
        if (!needsIndex(file)) return false
        val parent = file.parentFile ?: return false
        val temp = File(parent, ".${file.name}.index")
        try {
            temp.delete()
            val wrote = Src(file).use { src -> rewrite(src, temp) }
            if (!wrote || !temp.isFile() || temp.length() <= 0L) {
                temp.delete()
                return false
            }
            // Same directory, so this is the atomic rename the filesystem
            // already knows how to do.
            if (!temp.renameTo(file)) {
                temp.delete()
                return false
            }
            return true
        } catch (t: Throwable) {
            temp.delete()
            return false
        }
    }

    // ---------------------------------------------------------------- reading

    /**
     * A window over the file. The walk only ever moves forwards, so one sliding
     * buffer is enough; [copyTo] still talks to the file directly and leaves the
     * window where it was, which is fine because nothing in the file changes.
     */
    private class Src(file: File) : AutoCloseable {

        private val raf = RandomAccessFile(file, "r")
        private val window = ByteArray(WINDOW)
        private var windowStart = 0L
        private var windowLength = 0
        private var at = 0

        val length: Long = raf.length()

        fun seek(position: Long) {
            if (position >= windowStart && position < windowStart + windowLength) {
                at = (position - windowStart).toInt()
                return
            }
            windowStart = position
            at = 0
            raf.seek(position)
            windowLength = raf.read(window).coerceAtLeast(0)
        }

        val position: Long get() = windowStart + at

        private fun fill(): Boolean {
            windowStart += windowLength
            at = 0
            if (windowStart >= length) {
                windowLength = 0
                return false
            }
            raf.seek(windowStart)
            windowLength = raf.read(window).coerceAtLeast(0)
            return windowLength > 0
        }

        fun byte(): Int {
            if (at >= windowLength && !fill()) throw IOException("ran off the end")
            return window[at++].toInt() and 0xFF
        }

        /** How many bytes a variable-length field starting with [first] occupies. */
        fun width(first: Int): Int {
            var mask = 0x80
            var count = 1
            while (first and mask == 0) {
                mask = mask shr 1
                count++
                if (count > 8) throw IOException("not a variable-length field")
            }
            return count
        }

        /** An element id, marker bit and all — the value a `when` compares. */
        fun id(): Long {
            val first = byte()
            var value = first.toLong()
            repeat(width(first) - 1) { value = (value shl 8) or byte().toLong() }
            return value
        }

        /** A size. -1 means every value bit was set: the element is open-ended. */
        fun size(): Long {
            val first = byte()
            val count = width(first)
            val top = (0xFF shr count).toLong()
            var value = first.toLong() and top
            var all = (first.toLong() and top) == top
            repeat(count - 1) {
                val next = byte()
                value = (value shl 8) or next.toLong()
                if (next != 0xFF) all = false
            }
            return if (all) -1L else value
        }

        fun uint(bytes: Long): Long {
            var value = 0L
            repeat(bytes.toInt()) { value = (value shl 8) or byte().toLong() }
            return value
        }

        fun int16(): Int {
            val high = byte()
            val low = byte()
            return ((high shl 8) or low).toShort().toInt()
        }

        fun read(count: Long): ByteArray {
            val out = ByteArray(count.toInt())
            var done = 0
            while (done < out.size) {
                if (at >= windowLength && !fill()) throw IOException("short read")
                val take = minOf(out.size - done, windowLength - at)
                System.arraycopy(window, at, out, done, take)
                at += take
                done += take
            }
            return out
        }

        fun readRange(from: Long, count: Long): ByteArray {
            seek(from)
            return read(count)
        }

        /** Copies a run of the file straight out, without going through the window. */
        fun copyTo(from: Long, count: Long, out: OutputStream) {
            raf.seek(from)
            var left = count
            while (left > 0L) {
                val read = raf.read(window, 0, minOf(window.size.toLong(), left).toInt())
                if (read <= 0) throw IOException("short copy")
                out.write(window, 0, read)
                left -= read.toLong()
            }
            // The scratch buffer no longer holds what the window claims it does,
            // so drop the window rather than hand out bytes from the copy.
            windowLength = 0
        }

        override fun close() = raf.close()
    }

    // ----------------------------------------------------------------- model

    /** A run of the source that gets copied as it stands. */
    private class Piece(val offset: Long, val length: Long)

    private class Cluster(val dataStart: Long, val dataLength: Long, val timecode: Long, val lastRelative: Int)

    private class Front(
        val ebmlLength: Long,
        /** The Info children, minus any Duration — we write the honest one. */
        val info: List<Piece>,
        val tracks: Piece,
        val others: List<Piece>,
        val clusters: List<Cluster>,
        val videoTrack: Long,
    )

    // ------------------------------------------------------------------ scan

    /** An element's id and the size it declares for itself. */
    private class Head(val id: Long, val declared: Long)

    /**
     * The next element's header, or null at the point where the file stops being
     * readable. A recording ends when the page does, which can be in the middle
     * of an element — the last byte of one recording really is a lone
     * `A3`, a SimpleBlock id with its body missing. Refusing to read that stub
     * back is right; refusing the whole recording is not, so every walk in here
     * treats it as the end of the data instead of an error.
     */
    private fun readHead(src: Src): Head? = try {
        Head(src.id(), src.size())
    } catch (t: IOException) {
        null
    }

    /**
     * Walks the file the way any Matroska reader would: one pass, honouring the
     * sizes it is given, and treating a Cluster id at an element boundary as the
     * start of the next cluster. That matters — an open-ended cluster ends where
     * the next top-level element begins — and it means the map built here is the
     * same map the player will build, whatever the media bytes happen to contain.
     */
    private fun scan(src: Src): Front {
        src.seek(0L)
        if (src.id() != ID_EBML) throw IOException("not an EBML file")
        val ebmlSize = src.size()
        if (ebmlSize < 0L) throw IOException("open-ended EBML header")
        val ebmlLength = src.position + ebmlSize

        src.seek(ebmlLength)
        if (src.id() != ID_SEGMENT) throw IOException("no Segment")
        src.size()

        val info = mutableListOf<Piece>()
        var tracks: Piece? = null
        val others = mutableListOf<Piece>()
        val clusters = mutableListOf<Cluster>()
        var videoTrack = 0L

        while (src.position < src.length) {
            val start = src.position
            val head = readHead(src) ?: break
            val id = head.id
            val declared = head.declared
            val dataStart = src.position

            if (declared < 0L && id != ID_CLUSTER) break
            // An element that claims more bytes than the file still has cannot
            // be part of it, so the file ends in front of it either way.
            if (declared >= 0L && dataStart + declared > src.length) break
            val bound = if (declared < 0L) src.length else dataStart + declared

            when (id) {
                ID_CLUSTER -> {
                    val end = walkCluster(src, dataStart, bound)
                    val timecode = end.timecode
                    val last = end.lastRelative
                    clusters += Cluster(dataStart, end.end - dataStart, timecode, last)
                    src.seek(end.end)
                }

                ID_INFO -> {
                    walkInfo(src, dataStart, bound, info)
                    src.seek(bound)
                }

                ID_TRACKS -> {
                    tracks = Piece(start, bound - start)
                    videoTrack = readVideoTrack(src, dataStart, bound)
                    src.seek(bound)
                }

                else -> {
                    others += Piece(start, bound - start)
                    src.seek(bound)
                }
            }
        }

        return Front(
            ebmlLength = ebmlLength,
            info = info,
            tracks = tracks ?: throw IOException("no Tracks"),
            others = others,
            clusters = clusters,
            videoTrack = if (videoTrack > 0L) videoTrack else 1L,
        )
    }

    private class ClusterEnd(val end: Long, val timecode: Long, val lastRelative: Int)

    /**
     * One cluster's children, up to the point where the next top-level element
     * starts. Only two things are wanted from the walk: the cluster's Timecode
     * and the largest block time inside it, which together say how long the
     * recording ran.
     */
    private fun walkCluster(src: Src, from: Long, bound: Long): ClusterEnd {
        var at = from
        var timecode = 0L
        var last = 0
        while (at < bound) {
            src.seek(at)
            val head = readHead(src) ?: break
            val id = head.id
            val size = head.declared
            if (size < 0L) break
            val dataStart = src.position
            if (dataStart + size > bound) break
            try {
                val relative = when (id) {
                    ID_TIMECODE -> {
                        src.seek(dataStart)
                        timecode = src.uint(size)
                        0
                    }

                    ID_SIMPLE_BLOCK -> blockRelative(src, dataStart, size)

                    ID_BLOCK_GROUP -> groupRelative(src, dataStart, dataStart + size)

                    else -> if (isSegmentLevel(id)) break else 0
                }
                if (relative > last) last = relative
            } catch (t: IOException) {
                break
            }
            at = dataStart + size
        }
        return ClusterEnd(at, timecode, last)
    }

    /**
     * A block's timecode, relative to the cluster's. Both SimpleBlock and the
     * Block inside a BlockGroup start with the track number, then a signed
     * 16-bit offset — reading it costs one small seek and never touches the
     * payload.
     */
    private fun blockRelative(src: Src, from: Long, size: Long): Int {
        if (size < 3L) return 0
        return try {
            src.seek(from)
            val track = src.width(src.byte())
            if (size < track + 2L) return 0
            src.seek(from + track)
            src.int16()
        } catch (t: IOException) {
            0
        }
    }

    private fun groupRelative(src: Src, from: Long, bound: Long): Int {
        var at = from
        while (at < bound) {
            src.seek(at)
            val head = readHead(src) ?: break
            val id = head.id
            val size = head.declared
            if (size < 0L) break
            val dataStart = src.position
            if (id == ID_BLOCK) return blockRelative(src, dataStart, size)
            at = dataStart + size
        }
        return 0
    }

    private fun walkInfo(src: Src, from: Long, bound: Long, out: MutableList<Piece>) {
        var at = from
        while (at < bound) {
            src.seek(at)
            val head = readHead(src) ?: break
            val id = head.id
            val size = head.declared
            if (size < 0L) break
            val dataStart = src.position
            if (id != ID_DURATION) out += Piece(at, dataStart + size - at)
            at = dataStart + size
        }
    }

    /** The number of the video track, so the cues point at the picture. */
    private fun readVideoTrack(src: Src, from: Long, bound: Long): Long {
        var at = from
        while (at < bound) {
            src.seek(at)
            val head = readHead(src) ?: break
            val id = head.id
            val size = head.declared
            if (size < 0L) break
            val dataStart = src.position
            if (id == ID_TRACK_ENTRY) {
                var number = 0L
                var type = 0L
                var inner = dataStart
                val innerEnd = dataStart + size
                while (inner < innerEnd) {
                    src.seek(inner)
                    val child = readHead(src) ?: break
                    val childId = child.id
                    val childSize = child.declared
                    if (childSize < 0L) break
                    val childStart = src.position
                    when (childId) {
                        ID_TRACK_NUMBER -> {
                            src.seek(childStart)
                            number = src.uint(childSize)
                        }

                        ID_TRACK_TYPE -> {
                            src.seek(childStart)
                            type = src.uint(childSize)
                        }
                    }
                    inner = childStart + childSize
                }
                if (type == TRACK_TYPE_VIDEO && number > 0L) return number
            }
            at = dataStart + size
        }
        return 0L
    }

    /** True for ids that only ever live directly under the Segment. */
    private fun isSegmentLevel(id: Long): Boolean = when (id) {
        ID_SEGMENT, ID_SEEK_HEAD, ID_INFO, ID_TRACKS, ID_CLUSTER, ID_CUES,
        ID_TAGS, ID_CHAPTERS, ID_ATTACHMENTS, ID_EBML,
        -> true

        else -> false
    }

    // ----------------------------------------------------------------- write

    private fun rewrite(src: Src, target: File): Boolean {
        val front = scan(src)
        if (front.clusters.isEmpty()) return false

        // The recording's length is the last moment any block lands on, which is
        // what the Duration element is measured in: timecode units.
        val duration = front.clusters.maxOf { it.timecode + it.lastRelative }

        val info = buildInfo(src, front, duration)
        val tracksLength = front.tracks.length
        val othersLength = front.others.sumOf { it.length }
        val clustersLength = front.clusters.sumOf { CLUSTER_HEADER + it.dataLength }

        // The SeekHead goes first and points at everything else, so its own size
        // has to be known before the offsets can be written into it. Positions
        // are always 8 bytes wide, so the placeholder pass measures the same
        // structure the real one produces.
        val measured = seekHead(listOf(ID_INFO to 0L, ID_TRACKS to 0L, ID_CUES to 0L)).size
        val infoAt = measured.toLong()
        val tracksAt = infoAt + info.size
        val cuesAt = tracksAt + tracksLength + othersLength + clustersLength
        val head = seekHead(listOf(ID_INFO to infoAt, ID_TRACKS to tracksAt, ID_CUES to cuesAt))
        if (head.size != measured) throw IOException("the seek head changed size")

        val cues = buildCues(front, tracksAt + tracksLength + othersLength)
        val segmentLength = measured.toLong() + info.size + tracksLength + othersLength +
            clustersLength + cues.size

        BufferedOutputStream(target.outputStream(), WINDOW).use { out ->
            out.write(src.readRange(0L, front.ebmlLength))
            out.write(ID_SEGMENT_BYTES)
            out.write(vint(segmentLength))
            out.write(head)
            out.write(info)
            src.copyTo(front.tracks.offset, tracksLength, out)
            front.others.forEach { src.copyTo(it.offset, it.length, out) }
            front.clusters.forEach { cluster ->
                out.write(ID_CLUSTER_BYTES)
                // Always the full eight bytes: a Cluster header that changed
                // width would move every Cue position computed above.
                out.write(vint8(cluster.dataLength))
                src.copyTo(cluster.dataStart, cluster.dataLength, out)
            }
            out.write(cues)
        }
        return true
    }

    /** The original Info, plus the Duration it never had. */
    private fun buildInfo(src: Src, front: Front, duration: Long): ByteArray {
        val body = ByteArrayOutputStream()
        front.info.forEach { body.write(src.readRange(it.offset, it.length)) }
        body.write(float(ID_DURATION, duration.toDouble()))
        return element(ID_INFO, body.toByteArray())
    }

    /**
     * One cue point per cluster, which is where the recorder already put them —
     * Chrome opens a new cluster about every second, so this is a seek point a
     * second at no extra cost.
     */
    private fun buildCues(front: Front, firstAt: Long): ByteArray {
        val body = ByteArrayOutputStream()
        var position = firstAt
        front.clusters.forEach { cluster ->
            val tracks = ByteArrayOutputStream()
            tracks.write(uint(ID_CUE_TRACK, front.videoTrack))
            tracks.write(uint(ID_CUE_CLUSTER_POSITION, position))
            val point = ByteArrayOutputStream()
            point.write(uint(ID_CUE_TIME, cluster.timecode))
            point.write(element(ID_CUE_TRACK_POSITIONS, tracks.toByteArray()))
            body.write(element(ID_CUE_POINT, point.toByteArray()))
            position += CLUSTER_HEADER + cluster.dataLength
        }
        return element(ID_CUES, body.toByteArray())
    }

    private fun seekHead(entries: List<Pair<Long, Long>>): ByteArray {
        val out = ByteArrayOutputStream()
        val at = mutableListOf<Int>()
        out.write(idBytes(ID_SEEK_HEAD))
        out.write(vint((entries.size * SEEK_LENGTH).toLong()))
        entries.forEach { (id, _) ->
            out.write(idBytes(ID_SEEK))
            out.write(vint((SEEK_LENGTH - 3).toLong()))
            out.write(idBytes(ID_SEEK_ID))
            out.write(vint(4L))
            out.write(idBytes(id))
            out.write(idBytes(ID_SEEK_POSITION))
            out.write(vint(8L))
            at += out.size()
            out.write(ByteArray(8))
        }
        val bytes = out.toByteArray()
        entries.forEachIndexed { index, (_, position) ->
            val start = at[index]
            repeat(8) { offset -> bytes[start + offset] = (position shr (8 * (7 - offset))).toByte() }
        }
        return bytes
    }

    // ------------------------------------------------------------- EBML bits

    private fun idBytes(id: Long): ByteArray {
        var count = 1
        while (count < 8 && (id shr (8 * count)) != 0L) count++
        return ByteArray(count) { index -> (id shr (8 * (count - 1 - index))).toByte() }
    }

    private fun vint(value: Long): ByteArray {
        var count = 1
        while (count < 8 && value >= (1L shl (7 * count))) count++
        val out = ByteArray(count)
        for (index in count - 1 downTo 0) out[index] = (value shr (8 * (count - 1 - index))).toByte()
        out[0] = (out[0].toInt() or (1 shl (8 - count))).toByte()
        return out
    }

    /** The same size in exactly eight bytes, so element padding never shifts. */
    private fun vint8(value: Long): ByteArray {
        val out = ByteArray(8) { index -> (value shr (8 * (7 - index))).toByte() }
        out[0] = (out[0].toInt() or 0x01).toByte()
        return out
    }

    private fun element(id: Long, body: ByteArray): ByteArray {
        val out = ByteArrayOutputStream()
        out.write(idBytes(id))
        out.write(vint(body.size.toLong()))
        out.write(body)
        return out.toByteArray()
    }

    private fun uint(id: Long, value: Long): ByteArray {
        var count = 1
        while (count < 8 && value >= (1L shl (8 * count))) count++
        val body = ByteArray(count) { index -> (value shr (8 * (count - 1 - index))).toByte() }
        return element(id, body)
    }

    private fun float(id: Long, value: Double): ByteArray {
        val bits = java.lang.Double.doubleToLongBits(value)
        val body = ByteArray(8) { index -> (bits shr (8 * (7 - index))).toByte() }
        return element(id, body)
    }

    // ---------------------------------------------------------------- smells

    private const val ID_EBML = 0x1A45DFA3L
    private const val ID_SEGMENT = 0x18538067L
    private const val ID_SEEK_HEAD = 0x114D9B74L
    private const val ID_SEEK = 0x4DBBL
    private const val ID_SEEK_ID = 0x53ABL
    private const val ID_SEEK_POSITION = 0x53ACL
    private const val ID_INFO = 0x1549A966L
    private const val ID_DURATION = 0x4489L
    private const val ID_TRACKS = 0x1654AE6BL
    private const val ID_TRACK_ENTRY = 0xAEL
    private const val ID_TRACK_NUMBER = 0xD7L
    private const val ID_TRACK_TYPE = 0x83L
    private const val ID_CLUSTER = 0x1F43B675L
    private const val ID_TIMECODE = 0xE7L
    private const val ID_SIMPLE_BLOCK = 0xA3L
    private const val ID_BLOCK_GROUP = 0xA0L
    private const val ID_BLOCK = 0xA1L
    private const val ID_CUES = 0x1C53BB6BL
    private const val ID_CUE_POINT = 0xBBL
    private const val ID_CUE_TIME = 0xB3L
    private const val ID_CUE_TRACK_POSITIONS = 0xB7L
    private const val ID_CUE_TRACK = 0xB8L
    private const val ID_CUE_CLUSTER_POSITION = 0xF1L
    private const val ID_TAGS = 0x1254C367L
    private const val ID_CHAPTERS = 0x1043A770L
    private const val ID_ATTACHMENTS = 0x1941A469L

    private const val TRACK_TYPE_VIDEO = 1L

    private val ID_SEGMENT_BYTES = byteArrayOf(0x18, 0x53, 0x80.toByte(), 0x67)
    private val ID_CLUSTER_BYTES = byteArrayOf(0x1F, 0x43, 0xB6.toByte(), 0x75)

    /** A Seek element: header, SeekID, and an 8-byte SeekPosition. */
    private const val SEEK_LENGTH = 3 + 7 + 11

    /** A cluster header as this writer emits it: the id and an 8-byte size. */
    private const val CLUSTER_HEADER = 4 + 8

    private const val WINDOW = 1 shl 18

    /** Below this there is no header to speak of. */
    private const val MIN_BYTES = 1024L
}
