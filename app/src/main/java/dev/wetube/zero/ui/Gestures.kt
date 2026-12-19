package dev.wetube.zero.ui

import android.util.Log
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.pointer.pointerInput

/**
 * Hold-to-2× and double-tap-to-seek, ported from the phone app so the muscle
 * memory carries over.
 *
 * These are two separate pointer-input nodes on purpose. The hold detector never
 * consumes anything, so the tap detector stays subscribed and a long press does
 * not swallow the taps around it.
 *
 * Both nodes keep their gesture state for the life of the screen, so every
 * callback is read through [rememberUpdatedState]: a lamda captured once would
 * keep the player position and pause state from the moment the video opened.
 */

/** 2× for as long as the finger is down. */
@Composable
fun Modifier.holdToTwoX(
    enabled: Boolean,
    onHold: () -> Unit,
    onRelease: () -> Unit,
): Modifier = if (!enabled) {
    this
} else {
    val hold by rememberUpdatedState(onHold)
    val release by rememberUpdatedState(onRelease)
    pointerInput(Unit) {
        awaitEachGesture {
            val down = awaitFirstDown(requireUnconsumed = false)
            var held = false
            while (true) {
                val event = awaitPointerEvent()
                val change = event.changes.firstOrNull { it.id == down.id } ?: break
                if (!change.pressed) break
                if (!held && change.uptimeMillis - down.uptimeMillis >= HOLD_MS) {
                    held = true
                    hold()
                }
            }
            if (held) release()
        }
    }
}

/**
 * Tap toggles the controls; a double tap on the left/right third jumps ∓10s and
 * a double tap in the middle plays/pauses.
 */
@Composable
fun Modifier.playerGestures(
    enabled: Boolean,
    onTap: () -> Unit,
    onSeekBy: (Double) -> Unit,
    onCentreTap: () -> Unit,
): Modifier = if (!enabled) {
    this
} else {
    val tap by rememberUpdatedState(onTap)
    val seekBy by rememberUpdatedState(onSeekBy)
    val centre by rememberUpdatedState(onCentreTap)
    pointerInput(Unit) {
        detectTapGestures(
            onTap = { tap() },
            onDoubleTap = { offset: Offset ->
                val third = size.width / 3f
                val delta = when {
                    offset.x < third -> -10.0
                    offset.x > third * 2f -> 10.0
                    else -> 0.0
                }
                Log.d(
                    "wetubeZero",
                    "[gesture] doubleTap x=${offset.x.toInt()} w=${size.width.toInt()} " +
                        "where=${if (delta < 0) "left" else if (delta > 0) "right" else "centre"} " +
                        "delta=$delta",
                )
                if (delta != 0.0) seekBy(delta) else centre()
            },
        )
    }
}

private const val HOLD_MS = 320L
