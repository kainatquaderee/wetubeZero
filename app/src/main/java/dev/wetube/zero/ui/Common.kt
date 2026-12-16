package dev.wetube.zero.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.wetube.zero.ui.theme.ZeroPalette

/**
 * The handful of shapes the whole app is built from.
 *
 * Every screen in here is a list of [SettingGroup]s, so a new preference is a
 * line of data rather than a new layout.
 */

/** A round-rect plate on the canvas. Used for groups, sheets and the transport. */
@Composable
fun ZeroCard(
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit,
) {
    Column(
        modifier
            .background(ZeroPalette.Elevated, RoundedCornerShape(16.dp))
            .padding(vertical = 4.dp),
        content = { content() },
    )
}

@Composable
fun SettingGroup(
    title: String,
    footer: String? = null,
    content: @Composable () -> Unit,
) {
    Column(Modifier.fillMaxWidth().padding(top = 18.dp)) {
        Text(
            text = title.uppercase(),
            style = MaterialTheme.typography.labelMedium,
            color = ZeroPalette.Dim,
            modifier = Modifier.padding(start = 22.dp, bottom = 8.dp),
        )
        ZeroCard(Modifier.fillMaxWidth().padding(horizontal = 14.dp)) { content() }
        if (footer != null) {
            Text(
                text = footer,
                style = MaterialTheme.typography.labelSmall,
                color = ZeroPalette.Dim,
                modifier = Modifier.padding(start = 22.dp, end = 22.dp, top = 8.dp),
            )
        }
    }
}

/** A row that carries a long-form explanation; the workhorse of Settings. */
@Composable
fun SettingRow(
    title: String,
    subtitle: String? = null,
    onClick: (() -> Unit)? = null,
    trailing: @Composable (() -> Unit)? = null,
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .then(if (onClick != null) Modifier.clickable(onClick = onClick) else Modifier)
            .padding(horizontal = 16.dp, vertical = 13.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text(
                text = title,
                style = MaterialTheme.typography.bodyLarge,
                color = ZeroPalette.Text,
            )
            if (subtitle != null) {
                Text(
                    text = subtitle,
                    style = MaterialTheme.typography.labelMedium,
                    color = ZeroPalette.Muted,
                    modifier = Modifier.padding(top = 2.dp),
                )
            }
        }
        if (trailing != null) {
            Spacer(Modifier.width(12.dp))
            trailing()
        }
    }
}

@Composable
fun ZeroSwitchRow(
    title: String,
    subtitle: String? = null,
    checked: Boolean,
    onChange: (Boolean) -> Unit,
) {
    SettingRow(title = title, subtitle = subtitle, onClick = { onChange(!checked) }) {
        Switch(
            checked = checked,
            onCheckedChange = onChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = ZeroPalette.OnAccent,
                checkedTrackColor = ZeroPalette.Accent,
                uncheckedThumbColor = ZeroPalette.Muted,
                uncheckedTrackColor = ZeroPalette.Raised,
                uncheckedBorderColor = ZeroPalette.Outline,
            ),
        )
    }
}

/** A one-of-N choice drawn as chips; the value is the option key. */
@Composable
fun <T> ChoiceRow(
    options: List<Pair<T, String>>,
    selected: T,
    onSelect: (T) -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier
            .fillMaxWidth()
            .horizontalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        options.forEach { (value, label) ->
            ZeroChip(label = label, selected = value == selected, onClick = { onSelect(value) })
        }
    }
}

/** The same choice, wrapped onto as many lines as it needs. For long lists. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun <T> ChoiceFlow(
    options: List<Pair<T, String>>,
    selected: T,
    onSelect: (T) -> Unit,
    modifier: Modifier = Modifier,
) {
    FlowRow(
        modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 10.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        options.forEach { (value, label) ->
            ZeroChip(label = label, selected = value == selected, onClick = { onSelect(value) })
        }
    }
}

/** A many-of-N choice, for the SponsorBlock categories. */
@Composable
fun MultiChoiceRow(
    options: List<Pair<String, String>>,
    selected: Set<String>,
    onToggle: (String) -> Unit,
) {
    Row(
        Modifier
            .fillMaxWidth()
            .horizontalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        options.forEach { (key, label) ->
            ZeroChip(label = label, selected = key in selected, onClick = { onToggle(key) })
        }
    }
}

@Composable
fun ZeroChip(
    label: String,
    selected: Boolean,
    onClick: () -> Unit,
    leading: ImageVector? = null,
) {
    FilterChip(
        selected = selected,
        onClick = onClick,
        label = { Text(label, style = MaterialTheme.typography.labelMedium) },
        leadingIcon = leading?.let {
            { Icon(it, contentDescription = null, modifier = Modifier.size(16.dp)) }
        },
        shape = RoundedCornerShape(999.dp),
        colors = FilterChipDefaults.filterChipColors(
            containerColor = ZeroPalette.Raised,
            labelColor = ZeroPalette.Muted,
            selectedContainerColor = ZeroPalette.Accent,
            selectedLabelColor = ZeroPalette.OnAccent,
            selectedLeadingIconColor = ZeroPalette.OnAccent,
            iconColor = ZeroPalette.Muted,
        ),
        border = null,
    )
}

@Composable
fun SliderRow(
    title: String,
    valueText: String,
    value: Float,
    range: ClosedFloatingPointRange<Float>,
    steps: Int = 0,
    onChange: (Float) -> Unit,
) {
    Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                text = title,
                style = MaterialTheme.typography.bodyLarge,
                color = ZeroPalette.Text,
                modifier = Modifier.weight(1f),
            )
            Text(
                text = valueText,
                style = MaterialTheme.typography.labelLarge,
                color = ZeroPalette.Accent,
            )
        }
        Slider(
            value = value,
            onValueChange = onChange,
            valueRange = range,
            steps = steps,
            colors = SliderDefaults.colors(
                thumbColor = ZeroPalette.Accent,
                activeTrackColor = ZeroPalette.Accent,
                inactiveTrackColor = ZeroPalette.Raised,
            ),
        )
    }
}

@Composable
fun RowDivider() {
    HorizontalDivider(
        modifier = Modifier.padding(start = 16.dp),
        thickness = 1.dp,
        color = ZeroPalette.Outline,
    )
}

/** A small pill for counters: blocked requests, skipped segments, ad state. */
@Composable
fun Pill(
    text: String,
    tint: androidx.compose.ui.graphics.Color = ZeroPalette.Muted,
    icon: ImageVector? = null,
) {
    Row(
        modifier = Modifier
            .background(ZeroPalette.Raised, RoundedCornerShape(999.dp))
            .padding(horizontal = 10.dp, vertical = 5.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (icon != null) {
            Icon(icon, contentDescription = null, tint = tint, modifier = Modifier.size(13.dp))
            Spacer(Modifier.width(5.dp))
        }
        Text(
            text = text,
            style = MaterialTheme.typography.labelSmall,
            color = tint,
            fontWeight = FontWeight.Medium,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

/** The page's own subscribe control, mirrored: white pill when unsubscribed. */
@Composable
fun SubscribePill(subscribed: Boolean, onClick: () -> Unit) {
    val container = if (subscribed) ZeroPalette.Raised else ZeroPalette.Text
    val content = if (subscribed) ZeroPalette.Muted else ZeroPalette.Canvas
    Box(
        Modifier
            .clip(RoundedCornerShape(999.dp))
            .background(container)
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 8.dp),
    ) {
        Text(
            text = if (subscribed) "Subscribed" else "Subscribe",
            style = MaterialTheme.typography.labelLarge,
            fontWeight = FontWeight.SemiBold,
            color = content,
            maxLines = 1,
        )
    }
}

/** `12:04` / `1:02:44`. */
fun formatTime(ms: Long): String {
    if (ms <= 0L) return "0:00"
    val total = ms / 1000L
    val hours = total / 3600L
    val minutes = (total % 3600L) / 60L
    val seconds = total % 60L
    return if (hours > 0L) {
        "%d:%02d:%02d".format(hours, minutes, seconds)
    } else {
        "%d:%02d".format(minutes, seconds)
    }
}

/** Every speed the player offers, in display order. */
val SPEEDS = listOf(0.25f, 0.5f, 0.75f, 1f, 1.25f, 1.5f, 1.75f, 2f)

/** Every quality, keyed by pixel height; `0` is YouTube's own automatic pick. */
val QUALITIES = listOf(
    0 to "Auto",
    144 to "144p",
    240 to "240p",
    360 to "360p",
    480 to "480p",
    720 to "720p",
    1080 to "1080p",
    1440 to "1440p",
    2160 to "4K",
)

/** `1×`, `1.5×` — the multiplier as the page reports it back. */
fun formatSpeed(value: Float): String =
    if (value == value.toInt().toFloat()) "${value.toInt()}×" else "${value}×"

/** `4.7K`, `1.2M` — YouTube's own convention. */
fun formatCount(value: Long): String = when {
    value >= 1_000_000L -> "%.1fM".format(value / 1_000_000.0)
    value >= 1_000L -> "%.1fK".format(value / 1_000.0)
    else -> value.toString()
}

@Composable
fun SpacerHeight(dp: Int) = Spacer(Modifier.height(dp.dp))
