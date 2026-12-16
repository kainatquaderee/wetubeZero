package dev.wetube.zero.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/**
 * The whole visual language, in one object.
 *
 * One accent, generously rounded, dark by default — the id is "a player with a
 * feed attached", not "a browser window". Every colour the app draws comes from
 * here so the chrome, the watch overlay and the page's injected CSS agree.
 */
object ZeroPalette {
    /** Behind everything. Matches the page's own background so seams vanish. */
    val Canvas = Color(0xFF0B0B0F)
    /** Cards, sheets, the native watch panel. */
    val Elevated = Color(0xFF15151B)
    /** Chips, pressed states. */
    val Raised = Color(0xFF1D1D25)
    val Outline = Color(0xFF26262F)
    val Accent = Color(0xFFFF2B4E)
    val OnAccent = Color(0xFFFFFFFF)
    val Text = Color(0xFFF2F2F5)
    val Muted = Color(0xFF9A9AA5)
    val Dim = Color(0xFF6C6C78)
    val Good = Color(0xFF35D07F)
    /** Translucent plate for controls that float over the video. */
    val Scrim = Color(0xB30B0B0F)
    val ScrimSoft = Color(0x800B0B0F)
}

private val Scheme = darkColorScheme(
    primary = ZeroPalette.Accent,
    onPrimary = ZeroPalette.OnAccent,
    primaryContainer = ZeroPalette.Accent,
    onPrimaryContainer = ZeroPalette.OnAccent,
    secondary = ZeroPalette.Muted,
    onSecondary = ZeroPalette.Canvas,
    background = ZeroPalette.Canvas,
    onBackground = ZeroPalette.Text,
    surface = ZeroPalette.Canvas,
    onSurface = ZeroPalette.Text,
    surfaceVariant = ZeroPalette.Elevated,
    onSurfaceVariant = ZeroPalette.Muted,
    outline = ZeroPalette.Outline,
    outlineVariant = ZeroPalette.Outline,
    error = ZeroPalette.Accent,
    onError = ZeroPalette.OnAccent,
)

private val Type = Typography(
    headlineMedium = TextStyle(
        fontSize = 26.sp,
        lineHeight = 32.sp,
        fontWeight = FontWeight.SemiBold,
        letterSpacing = (-0.4).sp,
    ),
    titleLarge = TextStyle(fontSize = 20.sp, lineHeight = 26.sp, fontWeight = FontWeight.SemiBold),
    titleMedium = TextStyle(fontSize = 16.sp, lineHeight = 22.sp, fontWeight = FontWeight.SemiBold),
    titleSmall = TextStyle(fontSize = 14.sp, lineHeight = 19.sp, fontWeight = FontWeight.SemiBold),
    bodyLarge = TextStyle(fontSize = 15.sp, lineHeight = 21.sp),
    bodyMedium = TextStyle(fontSize = 13.5.sp, lineHeight = 19.sp),
    labelLarge = TextStyle(fontSize = 13.sp, lineHeight = 17.sp, fontWeight = FontWeight.Medium),
    labelMedium = TextStyle(
        fontSize = 12.sp,
        lineHeight = 15.sp,
        fontWeight = FontWeight.Medium,
        letterSpacing = 0.2.sp,
    ),
    labelSmall = TextStyle(fontSize = 11.sp, lineHeight = 14.sp, fontWeight = FontWeight.Medium),
)

@Composable
fun ZeroTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = Scheme, typography = Type, content = content)
}
