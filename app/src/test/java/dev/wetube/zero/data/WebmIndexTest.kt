package dev.wetube.zero.data

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.nio.ByteBuffer

/**
 * The offline-seek fix.
 *
 * A recording is grown as it plays, so what the page's `MediaRecorder` leaves
 * behind is a live stream: the Segment and every Cluster say "I don't know how
 * long I am", there is no Duration, and there is no Cues table. Players read
 * such a file happily front to back but refuse to seek in it — which is exactly
 * what the offline screen did: drag the slider, thumb snaps back to 0:00.
 *
 * [WebmIndex] rewrites that file into the shape `ffmpeg -c copy` would have
 * produced. These tests build a recorder-shaped file byte by byte, run the
 * rewrite, and then read the result back with a second, independent reader:
 * every claim it makes about itself (Segment length, Seek positions, Duration,
 * Cue positions) is checked against where the elements actually landed, and the
 * media payload has to come through untouched.
 */
class WebmIndexTest {

    @get:Rule
    val folder = TemporaryFolder()

    // ------------------------------------------------------------- the source

    private fun id(vararg bytes: Int) = ByteArray(bytes.size) { bytes[it].toByte() }

    /** The shortest variable-length size that fits [value]. */
    private fun vint(value: Long): ByteArray {
        var count = 1
        while (count < 8 && value >= (1L shl (7 * count))) count++
        val out = ByteArray(count)
        for (index in count - 1 downTo 0) out[index] = (value shr (8 * (count - 1 - index))).toByte()
        out[0] = (out[0].toInt() or (1 shl (8 - count))).toByte()
        return out
    }

    private fun uint(value: Long): ByteArray {
        var count = 1
        while (count < 8 && value >= (1L shl (8 * count))) count++
        return ByteArray(count) { index -> (value shr (8 * (count - 1 - index))).toByte() }
    }

    private fun double(value: Double): ByteArray {
        val bits = java.lang.Double.doubleToLongBits(value)
        return ByteArray(8) { index -> (bits shr (8 * (7 - index))).toByte() }
    }

    /** `0x01FFFFFFFFFFFFFF`: the size a live muxer writes when it has no total. */
    private val unknown = ByteArray(8) { 0xFF.toByte() }.also { it[0] = 0x01 }

    private fun el(idBytes: ByteArray, body: ByteArray) = idBytes + vint(body.size.toLong()) + body

    private val EBML = id(0x1A, 0x45, 0xDF, 0xA3)
    private val SEGMENT = id(0x18, 0x53, 0x80, 0x67)
    private val SEEK_HEAD = id(0x11, 0x4D, 0x9B, 0x74)
    private val INFO = id(0x15, 0x49, 0xA9, 0x66)
    private val TRACKS = id(0x16, 0x54, 0xAE, 0x6B)
    private val CLUSTER = id(0x1F, 0x43, 0xB6, 0x75)
    private val CUES = id(0x1C, 0x53, 0xBB, 0x6B)
    private val DOCTYPE = id(0x42, 0x82)
    private val DURATION = id(0x44, 0x89)
    private val TIMECODE_SCALE = id(0x2A, 0xD7, 0xB1)
    private val TRACK_ENTRY = id(0xAE)
    private val TRACK_NUMBER = id(0xD7)
    private val TRACK_TYPE = id(0x83)
    private val CODEC_ID = id(0x86)
    private val TIMECODE = id(0xE7)
    private val SIMPLE_BLOCK = id(0xA3)

    private val ID_SEEK = 0x4DBBL
    private val ID_SEEK_ID = 0x53ABL
    private val ID_SEEK_POSITION = 0x53ACL
    private val ID_CUE_POINT = 0xBBL
    private val ID_CUE_TIME = 0xB3L
    private val ID_CUE_TRACK_POSITIONS = 0xB7L
    private val ID_CUE_TRACK = 0xB8L
    private val ID_CUE_CLUSTER_POSITION = 0xF1L

    private fun frame(letter: Char, size: Int) = ByteArray(size) { letter.code.toByte() }

    /** A cluster the way the recorder writes one: no size, wait, no nothing. */
    private fun cluster(timecode: Long, payload: ByteArray) =
        CLUSTER + unknown + el(TIMECODE, uint(timecode)) +
            el(SIMPLE_BLOCK, byteArrayOf(0x81.toByte(), 0x00, 0x00, 0x80.toByte()) + payload)

    private fun tracks(video: Boolean) = el(
        TRACKS,
        el(
            TRACK_ENTRY,
            el(TRACK_NUMBER, uint(1L)) +
                el(TRACK_TYPE, uint(if (video) 1L else 2L)) +
                el(CODEC_ID, (if (video) "V_VP8" else "A_OPUS").toByteArray()),
        ),
    )

    private fun recorderFile(
        video: Boolean,
        payloads: List<Pair<Long, ByteArray>>,
        durationFirst: Double? = null,
    ): ByteArray {
        val infoBody = el(TIMECODE_SCALE, byteArrayOf(0x0F, 0x42, 0x40)) +
            (durationFirst?.let { el(DURATION, double(it)) } ?: ByteArray(0))
        var out = el(EBML, el(DOCTYPE, "webm".toByteArray()))
        out += SEGMENT + unknown
        out += el(INFO, infoBody)
        out += tracks(video)
        payloads.forEach { (timecode, payload) -> out += cluster(timecode, payload) }
        return out
    }

    /** Three clusters a second apart, long enough to look like a real file. */
    private fun threeClusters(video: Boolean = true, durationFirst: Double? = null) = recorderFile(
        video = video,
        payloads = listOf(
            0L to frame('A', 400),
            1000L to frame('B', 400),
            2000L to frame('C', 400),
        ),
        durationFirst = durationFirst,
    )

    private fun write(name: String, bytes: ByteArray): File =
        File(folder.root, name).apply { writeBytes(bytes) }

    // ------------------------------------------------------------- the reader

    private class Cur(val bytes: ByteArray) {
        var at = 0

        fun byte(): Int = bytes[at++].toInt() and 0xFF

        fun width(first: Int): Int {
            var mask = 0x80
            var count = 1
            while (first and mask == 0) {
                mask = mask shr 1
                count++
            }
            return count
        }

        fun id(): Long {
            val first = byte()
            var value = first.toLong()
            repeat(width(first) - 1) { value = (value shl 8) or byte().toLong() }
            return value
        }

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

        fun len(from: Int, to: Int) = to - from

        fun uint(count: Int): Long {
            var value = 0L
            repeat(count) { value = (value shl 8) or byte().toLong() }
            return value
        }

        fun double(): Double = ByteBuffer.wrap(bytes, at, 8).also { at += 8 }.double

        fun run(from: Int, size: Int): ByteArray = bytes.copyOfRange(from, from + size)
    }

    private class Element(val id: Long, val start: Int, val dataStart: Int, val end: Int, val open: Boolean)

    private fun walk(cur: Cur, from: Int, to: Int): List<Element> {
        cur.at = from
        val out = mutableListOf<Element>()
        while (cur.at < to) {
            val start = cur.at
            val id = cur.id()
            val declared = cur.size()
            val dataStart = cur.at
            val end = if (declared < 0L) to else dataStart + declared.toInt()
            out += Element(id, start, dataStart, end, declared < 0L)
            cur.at = end
        }
        return out
    }

    private fun ByteArray.u32(): Long {
        var value = 0L
        forEach { value = (value shl 8) or (it.toLong() and 0xFF) }
        return value
    }

    private fun fields(cur: Cur, element: Element) = walk(cur, element.dataStart, element.end)

    // ------------------------------------------------------------------ tests

    @Test
    fun `gives the file the index it never had`() {
        val file = write("v.webm", threeClusters())
        assertTrue("a recorder file should be seen as unseekable", WebmIndex.needsIndex(file))
        assertTrue(WebmIndex.index(file))
        assertFalse("once indexed there is nothing left to do", WebmIndex.needsIndex(file))

        val bytes = file.readBytes()
        val cur = Cur(bytes)

        // The header is copied verbatim, DocType and all.
        val top = walk(cur, 0, bytes.size)
        assertEquals(2, top.size)
        assertEquals(0x1A45DFA3L, top[0].id)
        val doctype = walk(cur, top[0].dataStart, top[0].end).first { it.id == 0x4282L }
        assertEquals("webm", String(bytes, doctype.dataStart, doctype.end - doctype.dataStart))

        val segment = top[1]
        assertEquals(0x18538067L, segment.id)
        assertFalse("the Segment size has to be known now", segment.open)
        assertEquals("and it has to cover everything that follows", bytes.size, segment.end)

        val kids = walk(cur, segment.dataStart, segment.end)
        assertEquals(
            "SeekHead, Info, Tracks, three Clusters, Cues",
            listOf(SEEK_HEAD.u32(), INFO.u32(), TRACKS.u32(), CLUSTER.u32(), CLUSTER.u32(), CLUSTER.u32(), CUES.u32()),
            kids.map { it.id },
        )
        kids.filter { it.id == CLUSTER.u32() }.forEach {
            assertFalse("every Cluster is sized now", it.open)
        }

        // The Duration is the moment the last block lands on.
        val durations = fields(cur, kids[1]).filter { it.id == DURATION.u32() }
        assertEquals(1, durations.size)
        cur.at = durations[0].dataStart
        assertEquals(2000.0, cur.double(), 0.0001)

        // Every Seek points where it says it does.
        val seeks = fields(cur, kids[0]).filter { it.id == ID_SEEK }
        assertEquals(3, seeks.size)
        val pointers = seeks.associate { seek ->
            val parts = fields(cur, seek)
            val seekId = parts.first { it.id == ID_SEEK_ID }
            val position = parts.first { it.id == ID_SEEK_POSITION }
            cur.at = seekId.dataStart
            val kind = cur.id()
            cur.at = position.dataStart
            kind to cur.uint(position.end - position.dataStart)
        }
        assertEquals(
            mapOf(
                INFO.u32() to (kids[1].start - segment.dataStart).toLong(),
                TRACKS.u32() to (kids[2].start - segment.dataStart).toLong(),
                CUES.u32() to (kids[6].start - segment.dataStart).toLong(),
            ),
            pointers,
        )

        // A cue per cluster, timed at the cluster, pointing at the cluster.
        val points = fields(cur, kids[6]).filter { it.id == ID_CUE_POINT }
        assertEquals(3, points.size)
        val times = listOf(0L, 1000L, 2000L)
        points.forEachIndexed { index, point ->
            val parts = fields(cur, point)
            val cueTime = parts.first { it.id == ID_CUE_TIME }
            cur.at = cueTime.dataStart
            assertEquals(times[index], cur.uint(cueTime.end - cueTime.dataStart))

            val trackPositions = parts.first { it.id == ID_CUE_TRACK_POSITIONS }
            val inner = fields(cur, trackPositions)
            val track = inner.first { it.id == ID_CUE_TRACK }
            cur.at = track.dataStart
            assertEquals("cues point at the picture", 1L, cur.uint(track.end - track.dataStart))

            val clusterPosition = inner.first { it.id == ID_CUE_CLUSTER_POSITION }
            cur.at = clusterPosition.dataStart
            val cluster = kids[3 + index]
            assertEquals(
                cluster.start - segment.dataStart,
                cur.uint(clusterPosition.end - clusterPosition.dataStart).toInt(),
            )
        }

        // And not one byte of the media moved.
        val payloads = kids.filter { it.id == CLUSTER.u32() }.map { cluster ->
            val block = fields(cur, cluster).first { it.id == SIMPLE_BLOCK.u32() }
            // Track number, two bytes of offset, one of flags, then the frame.
            cur.run(block.dataStart + 4, block.end - block.dataStart - 4)
        }
        assertArrayEquals(frame('A', 400), payloads[0])
        assertArrayEquals(frame('B', 400), payloads[1])
        assertArrayEquals(frame('C', 400), payloads[2])
    }

    @Test
    fun `replaces a duration rather than adding a second one`() {
        val file = write("d.webm", threeClusters(durationFirst = 1.0))
        assertTrue(WebmIndex.index(file))

        val bytes = file.readBytes()
        val cur = Cur(bytes)
        val top = walk(cur, 0, bytes.size)
        val kids = walk(cur, top[1].dataStart, top[1].end)
        val durations = fields(cur, kids[1]).filter { it.id == DURATION.u32() }
        assertEquals(1, durations.size)
        cur.at = durations[0].dataStart
        assertEquals(2000.0, cur.double(), 0.0001)
    }

    @Test
    fun `an audio-only recording still gets cues on its track`() {
        val file = write("a.webm", threeClusters(video = false))
        assertTrue(WebmIndex.index(file))

        val bytes = file.readBytes()
        val cur = Cur(bytes)
        val top = walk(cur, 0, bytes.size)
        val cues = walk(cur, top[1].dataStart, top[1].end).first { it.id == CUES.u32() }
        val point = fields(cur, cues).first { it.id == ID_CUE_POINT }
        val positions = fields(cur, point).first { it.id == ID_CUE_TRACK_POSITIONS }
        val track = fields(cur, positions).first { it.id == ID_CUE_TRACK }
        cur.at = track.dataStart
        assertEquals(1L, cur.uint(track.end - track.dataStart))
    }

    @Test
    fun `a recording cut off mid-element is indexed up to its last whole block`() {
        // The recorder stops when the page does, and the page can stop in the
        // middle of an element. This is the real shape of it: a lone SimpleBlock
        // id with its body missing.
        val file = write("cut.webm", threeClusters() + byteArrayOf(0xA3.toByte()))
        assertTrue(WebmIndex.needsIndex(file))
        assertTrue("the readable part is the recording", WebmIndex.index(file))

        val bytes = file.readBytes()
        val cur = Cur(bytes)
        val top = walk(cur, 0, bytes.size)
        assertFalse("the stub is dropped, so the Segment size is still honest", top[1].open)
        assertEquals("nothing dangles past the Segment", bytes.size, top[1].end)

        val kids = walk(cur, top[1].dataStart, top[1].end)
        assertEquals(
            "SeekHead, Info, Tracks, three Clusters, Cues",
            listOf(SEEK_HEAD.u32(), INFO.u32(), TRACKS.u32(), CLUSTER.u32(), CLUSTER.u32(), CLUSTER.u32(), CUES.u32()),
            kids.map { it.id },
        )
        assertEquals(3, fields(cur, kids[6]).count { it.id == ID_CUE_POINT })
        // And the last whole block is still there, byte for byte.
        val last = fields(cur, kids[5]).first { it.id == SIMPLE_BLOCK.u32() }
        assertArrayEquals(frame('C', 400), cur.run(last.dataStart + 4, last.end - last.dataStart - 4))
    }

    @Test
    fun `a second pass leaves the file exactly as it was`() {
        val file = write("v.webm", threeClusters())
        assertTrue(WebmIndex.index(file))
        val once = file.readBytes()
        assertFalse("already indexed", WebmIndex.index(file))
        assertArrayEquals(once, file.readBytes())
    }

    @Test
    fun `files nobody recorded are left alone`() {
        // A segment whose size was always known came from a real muxer.
        val body = el(INFO, el(TIMECODE_SCALE, byteArrayOf(0x0F, 0x42, 0x40))) +
            tracks(true) + cluster(0L, frame('A', 400))
        val sized = write("sized.webm", el(EBML, el(DOCTYPE, "webm".toByteArray())) + SEGMENT + vint(body.size.toLong()) + body)
        assertFalse(WebmIndex.needsIndex(sized))
        assertFalse(WebmIndex.index(sized))

        // Not EBML at all.
        val junk = write("junk.webm", ByteArray(4096) { 'j'.code.toByte() })
        assertFalse(WebmIndex.needsIndex(junk))
        assertFalse(WebmIndex.index(junk))

        // Too small to be a recording.
        val stub = write("stub.webm", ByteArray(512))
        assertFalse(WebmIndex.needsIndex(stub))
    }
}
