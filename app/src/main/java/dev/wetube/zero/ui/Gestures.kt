package dev.wetube.zero.ui

import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.detectTapGestures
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
 */

/** 2× for as long as the finger is down. */
fun Modifier.holdToTwoX(
    enabled: Boolean,
    onHold: () -> Unit,
    onRelease: () -> Unit,
): Modifier = if (!enabled) {
    this
} else {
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
                    onHold()
                }
            }
            if (held) onRelease()
        }
    }
}

/**
 * Tap toggles the controls; a double tap on the left/right third jumps ∓10s and
 * a double tap in the middle plays/pauses.
 */
fun Modifier.playerGestures(
    enabled: Boolean,
    onTap: () -> Unit,
    onSeekBy: (Double) -> Unit,
    onCentreTap: () -> Unit,
): Modifier = if (!enabled) {
    this
} else {
    pointerInput(Unit) {
        detectTapGestures(
            onTap = { onTap() },
            onDoubleTap = { offset: Offset ->
                val third = size.width / 3f
                when {
                    offset.x < third -> onSeekBy(-10.0)
                    offset.x > third * 2f -> onSeekBy(10.0)
                    else -> onCentreTap()
                }
            },
        )
    }
}

private const val HOLD_MS = 320L
