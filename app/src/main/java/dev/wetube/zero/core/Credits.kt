package dev.wetube.zero.core

/**
 * Who made this, and where it lives.
 *
 * The values are not typed here: they live in `.SECRETS.env`, which is
 * gitignored, and this file is a template rendered into `Credits.kt`. Render it
 * with:
 *
 *   cd wetubeZero && \
 *   ~/.config/opencode/skills/piim-secrets/scripts/secrets.sh \
 *     sub tools/credits/Credits.kt.tmpl \
 *         app/src/main/java/dev/wetube/zero/core/Credits.kt
 *
 * `.SECRETS.env` keys: GITHUB_USERNAME (the display name), GITHUB_ACCOUNT_NAME
 * (the handle, without `@`), GITHUB_PROFILE (the profile URL).
 */
object Credits {
    /** The person behind wetubeZero. */
    const val AUTHOR = "Kainat Quaderee"

    /** Their GitHub handle, without the leading `@`. */
    const val USERNAME = "kainatquaderee"

    /** Their profile. */
    const val PROFILE = "https://github.com/kainatquaderee"

    /** Where the source lives. */
    const val REPO = "$PROFILE/wetubeZero"
}