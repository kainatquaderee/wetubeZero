package dev.wetube.zero.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * The link parsers, which are the only part of the app that reads untrusted
 * input: a URL typed by someone else, or shared text whose shape is whatever the
 * sending app felt like.
 */
class UrlsTest {

    @Test
    fun `reads a watch id`() {
        assertEquals("dQw4w9WgXcQ", videoIdFromUrl("https://www.youtube.com/watch?v=dQw4w9WgXcQ"))
        assertEquals("dQw4w9WgXcQ", videoIdFromUrl("https://m.youtube.com/watch?v=dQw4w9WgXcQ&t=30s"))
    }

    @Test
    fun `reads the other link shapes`() {
        assertEquals("dQw4w9WgXcQ", videoIdFromUrl("https://youtu.be/dQw4w9WgXcQ"))
        assertEquals("dQw4w9WgXcQ", videoIdFromUrl("https://youtu.be/dQw4w9WgXcQ?t=1"))
        assertEquals("dQw4w9WgXcQ", videoIdFromUrl("https://www.youtube.com/shorts/dQw4w9WgXcQ"))
        assertEquals("dQw4w9WgXcQ", videoIdFromUrl("https://www.youtube.com/embed/dQw4w9WgXcQ"))
        assertEquals("dQw4w9WgXcQ", videoIdFromUrl("https://www.youtube.com/live/dQw4w9WgXcQ"))
    }

    @Test
    fun `refuses anything that is not a video`() {
        assertNull(videoIdFromUrl(null))
        assertNull(videoIdFromUrl(""))
        assertNull(videoIdFromUrl("not a url"))
        assertNull(videoIdFromUrl("https://www.youtube.com/feed/subscriptions"))
        assertNull(videoIdFromUrl("https://www.youtube.com/watch?v=short"))
        // The host check is a suffix check, so a lookalike must not pass.
        assertNull(videoIdFromUrl("https://evil-youtu.be.example.com/watch?v=dQw4w9WgXcQ"))
        assertNull(videoIdFromUrl("https://youtube.com.example/watch?v=dQw4w9WgXcQ"))
    }

    @Test
    fun `finds the link inside shared text`() {
        assertEquals(
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            youtubeUrlInText("Check this out: https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
        )
        // A browser's Share sends the title first, then the link.
        assertEquals(
            "https://youtu.be/dQw4w9WgXcQ",
            youtubeUrlInText("Some Video Title\nhttps://youtu.be/dQw4w9WgXcQ"),
        )
        assertNull(youtubeUrlInText("no link here"))
        assertNull(youtubeUrlInText(null))
        assertNull(youtubeUrlInText("https://example.com/watch?v=dQw4w9WgXcQ"))
    }

    @Test
    fun `builds the urls the app navigates to`() {
        assertEquals("https://m.youtube.com/watch?v=dQw4w9WgXcQ", watchUrl("dQw4w9WgXcQ"))
        assertEquals("https://m.youtube.com/results?search_query=a+b", searchUrl("a b"))
        assertEquals(HOME_URL, startPageUrl("nonsense"))
        assertEquals(SHORTS_URL, startPageUrl("Shorts"))
    }

    @Test
    fun `a short link keeps its shape`() {
        assertTrue(isShortsUrl("https://www.youtube.com/shorts/dQw4w9WgXcQ"))
        assertTrue(isShortsUrl("https://m.youtube.com/shorts/dQw4w9WgXcQ"))
        assertTrue(isShortsUrl("https://youtube.com/shorts/dQw4w9WgXcQ?feature=share"))
        assertFalse(isShortsUrl("https://www.youtube.com/watch?v=dQw4w9WgXcQ"))
        assertFalse(isShortsUrl("https://youtu.be/dQw4w9WgXcQ"))
        assertFalse(isShortsUrl("https://youtube.com.example/shorts/dQw4w9WgXcQ"))
        assertFalse(isShortsUrl(null))

        // The id survives either way; only the routing differs.
        assertEquals(IncomingLink("dQw4w9WgXcQ", true), incomingLink("https://www.youtube.com/shorts/dQw4w9WgXcQ"))
        assertEquals(IncomingLink("dQw4w9WgXcQ", false), incomingLink("https://youtu.be/dQw4w9WgXcQ"))
        assertNull(incomingLink("https://www.youtube.com/feed/subscriptions"))
    }

    @Test
    fun `reads the search a results page is answering`() {
        assertEquals("pup", searchQueryOf("https://m.youtube.com/results?search_query=pup"))
        assertEquals("a b", searchQueryOf("https://m.youtube.com/results?search_query=a+b"))
        assertEquals("a b", searchQueryOf("https://m.youtube.com/results?search_query=a%20b"))
        // The query is not always the only parameter.
        assertEquals("pup", searchQueryOf("https://m.youtube.com/results?sp=EgIQAQ%253D%253D&search_query=pup"))
    }

    @Test
    fun `only a results page has a search`() {
        assertNull(searchQueryOf(null))
        assertNull(searchQueryOf(""))
        assertNull(searchQueryOf("https://m.youtube.com/"))
        assertNull(searchQueryOf("https://m.youtube.com/watch?v=dQw4w9WgXcQ"))
        assertNull(searchQueryOf("https://m.youtube.com/feed/subscriptions"))
        // A results page with nothing asked.
        assertNull(searchQueryOf("https://m.youtube.com/results"))
        assertNull(searchQueryOf("https://m.youtube.com/results?search_query="))
        assertNull(searchQueryOf("https://m.youtube.com/results?search_query=%20"))
        // Suffix host check, as everywhere else: a lookalike is not YouTube.
        assertNull(searchQueryOf("https://youtube.com.example/results?search_query=pup"))
    }

    @Test
    fun `only unknown schemes leave the app`() {
        assertFalse(isExternalUrl("https://m.youtube.com/watch?v=x"))
        assertFalse(isExternalUrl("about:blank"))
        assertTrue(isExternalUrl("intent://foo"))
        assertTrue(isExternalUrl("market://details?id=x"))
    }

    @Test
    fun `puts the chosen account on youtube urls only`() {
        assertEquals(
            "https://m.youtube.com/?pli=1&authuser=1",
            withAuthUser("https://m.youtube.com/?pli=1", 1),
        )
        assertEquals(
            "https://m.youtube.com/feed/you?authuser=2",
            withAuthUser(YOU_URL, 2),
        )
        assertEquals(
            "https://m.youtube.com/watch?v=dQw4w9WgXcQ&authuser=1",
            withAuthUser(watchUrl("dQw4w9WgXcQ"), 1),
        )
        assertEquals(
            "https://m.youtube.com/?authuser=2",
            withAuthUser("https://m.youtube.com/?authuser=1", 2),
        )
        assertEquals(
            "https://www.youtube.com/feed/you?authuser=1",
            withAuthUser("https://www.youtube.com/feed/you", 1),
        )
        assertEquals(
            "https://m.youtube.com/results?search_query=pup&authuser=1#x",
            withAuthUser("https://m.youtube.com/results?search_query=pup#x", 1),
        )
        // Account 0 has no parameter of its own, and an existing one is dropped.
        assertEquals(HOME_URL, withAuthUser("https://m.youtube.com/?authuser=1", 0))
        assertEquals(
            "https://m.youtube.com/?pli=1",
            withAuthUser("https://m.youtube.com/?pli=1&authuser=1", 0),
        )
        // Google's pages, including the SetSID hop, and lookalikes are untouched.
        assertEquals(ACCOUNT_CHOOSER_URL, withAuthUser(ACCOUNT_CHOOSER_URL, 1))
        val setSid = "https://accounts.youtube.com/accounts/SetSID?ssdc=1&sidt=x"
        assertEquals(setSid, withAuthUser(setSid, 1))
        assertEquals(
            "https://youtube.com.example/feed/you",
            withAuthUser("https://youtube.com.example/feed/you", 1),
        )
        assertEquals("https://example.com/?authuser=1", withAuthUser("https://example.com/?authuser=1", 2))
    }

    @Test
    fun `reads the account index off a youtube url`() {
        assertEquals(1, authUserOf("https://m.youtube.com/?pli=1&authuser=1"))
        assertEquals(0, authUserOf("https://m.youtube.com/?authuser=0"))
        assertEquals(2, authUserOf("https://www.youtube.com/feed/you?authuser=2&x=y"))
        assertNull(authUserOf("https://m.youtube.com/"))
        assertNull(authUserOf("https://m.youtube.com/?authuser="))
        assertNull(authUserOf("https://m.youtube.com/?authuser=-1"))
        assertNull(authUserOf("https://accounts.google.com/ServiceLogin?authuser=1"))
        assertNull(authUserOf("https://youtube.com.example/?authuser=1"))
        assertNull(authUserOf(null))
    }
}
