# wetubeZero

An Android YouTube client that runs **the real YouTube web app** inside a bundled
Mozilla **GeckoView** engine, with every feature of the native `wetube` client ported
on top of it and a native, minimal shell around it.

Package `dev.wetube.zero`. One module, one Activity, one Gecko session that is never
destroyed.

wetubeZero is **unofficial**: it is not made by YouTube or Google, not endorsed by
them and not connected to them. Everything it displays — the videos, the account,
the recommendations — is YouTube's own website, drawn by GeckoView, the browser
engine this app bundles and the same engine Firefox ships. On a fresh install the
app says so once, on its first screen, before anything else loads.

---

## Why a web engine

`wetube` drives ExoPlayer against stream URLs it extracts itself. YouTube has been
closing that door: the player response increasingly hands out **SABR-only** streams
and unsigned URLs that answer `403`, so playback breaks in ways no client fix can
stay ahead of.

wetubeZero sidesteps the whole problem by loading `m.youtube.com` in a **GeckoView**
— Mozilla's engine, bundled in the APK rather than borrowed from the phone — and
letting **YouTube's own JavaScript** negotiate the streams. The player gets exactly
the tokens, ciphers and formats a browser gets, because it *is* the browser player.
Our code sits on top — ad blocking, SponsorBlock, dislike counts, the transport bar,
background audio, downloads — instead of underneath, replacing the thing that keeps
breaking.

Bundling the engine costs most of the APK's size and buys the thing the system
`WebView` could not: one engine version on every device, chosen by this app rather
than by whoever shipped the phone.

The cost is that playback state lives in the page, not in Kotlin. Everything in
`WebEngine` exists to make that boundary invisible: the page tells the host what is
playing through a one-way bridge, and the host drives the page through a command bus.

---

## What is where

```
app/src/main/java/dev/wetube/zero/
  ZeroApp.kt               object Zero — the process-wide singletons
  MainActivity.kt          URL routing, deep links, keep-screen-on, permissions
  core/Urls.kt             tab URLs, deep-link + video-id parsing, Shorts detection
  data/Settings.kt         23 settings, SharedPreferences-backed, exposed as a StateFlow
  data/DownloadManager.kt  the saved-file store: names, progress, delete, prune
  net/SponsorBlock.kt      OkHttp + org.json
  net/ReturnYouTubeDislike.kt
  net/StreamResolver.kt    mints the media addresses YouTube's SABR player never names
  net/StreamSaver.kt       the download transfer: range escalation, renew, mux
  play/PlaybackService.kt  mediaPlayback foreground service + MediaSessionCompat
  play/OfflinePlayer.kt    media3 ExoPlayer for a file saved on the device
  web/Bridge.kt            the native end of the bridge: the one GeckoRuntime and the
                           extension's native port
  web/WebEngine.kt         the Gecko session and its view, the command bus, downloads
  ui/App.kt                the shell: surfaces, page screens, overlays, mini chrome
  ui/watch/                WatchOverlay, PlayerSheet, AudioScreen
  ui/                      settings, downloads, offline, about, gestures, theme
app/src/main/assets/
  web_extensions/wetubezero/  the bundled WebExtension: the bridge and the ad blocker
    manifest.json             MV3; the two content scripts, the background script, webRequest
    page.js                   the page half, injected at document start (MAIN world)
    relay.js                  the isolated-world relay between the page and the background
    bg.js                     the background half: the native port and the request-layer ad rules
KFC/                       the flowcharts (see below)
docs/                      the project webpage (static, no build step)
```

### The engine outlives the Activity

The Gecko runtime is built **once**, in `Application.onCreate`, and only in the
process that hosts the UI. The session and its view are created **once**, by
`object Zero`, and are never destroyed or re-created. Compose only moves and resizes
the view. `App.kt` has exactly one `AndroidView`, and it is never added, removed or
replaced — which is why:

- rotating the device does not interrupt playback,
- opening Settings does not unload the video (the engine is parked at `alpha = 0`,
  never detached),
- minimising keeps the *same* element playing, so the stream never restarts.

`MainActivity` is a shell around that engine: it routes URLs, holds the wake lock
and asks for the notification permission. It can die and nothing stops.

### Surfaces and page screens

The shell has a small state machine. `Surface` is where the video lives; `PageScreen`
is a page we handed over to YouTube entirely.

| `Surface` | What it is |
| --- | --- |
| `BROWSE` | the feed, with our top bar and bottom tabs |
| `WATCH` | the watch page with our transport overlay drawn over the picture |
| `MINI` | the page's own player pinned into a corner, with a small native strip; YouTube's related-filter chip bar is hidden |
| `AUDIO` | our own music screen; the page's picture is hidden |
| `FULLSCREEN` | landscape, system bars hidden, the page's picture filling the width |
| `CHANNEL` | YouTube's channel page with our own header bar, subscribe pill and bottom tabs over it |

The page names which of these a document is on (`pageKind()` → `browse`, `watch`,
`channel`, `shorts`) inside every `state` tick. The host cannot infer it: the video id
is sticky, so without that signal a watch screen used to stay on top of a channel the
user had navigated to.

| `PageScreen` | What it is |
| --- | --- |
| `SHORTS` | the vertical Shorts player, action rail and comments — YouTube's, untouched |
| `COMMENTS` | YouTube's own comment sheet, opened by our button |
| `DETAILS` | the video's description and metadata, chrome removed |

A page screen shows one floating **Back** pill as the way back — bottom-left, or
top-left over a Short, where it sits on live picture and is therefore a dim wash with
a hairline edge rather than a solid plate; the Android back gesture leaves it the same
way. This is deliberate: on those screens YouTube's own UI is the feature, so we draw
as little as possible over it.

### Page ↔ host contract

The page posts up through the **bundled WebExtension**, because GeckoView gives an
app neither `evaluateJavascript` nor a Java object to hang in the page — there is no
`@JavascriptInterface` to talk to. The chain is
`page.js` (MAIN world) → `window.postMessage` → `relay.js` (isolated) → `bg.js` →
the native port → `Bridge` → `WebEngine`. A message carried down takes the same path
in reverse, and `Bridge` is deliberately dumb: the encoding of a message is
`WebEngine`'s business, not its own.

The page posts up: `ready`, `state` (with `kind`), `video` (+ a `shorts` flag),
`channel`, `short`, `account`, `accounts`, `google`, `related`, `comments-closed`,
`expand`, `sponsor-skip`, `shorts-stall`, `blocked`, `log`. Two of those are
answers rather than news: the page replies to `target` and `player` with a
`reply` carrying a rectangle the host has to touch.

The host pushes down through `window.__wz.cmd({cmd, arg})`:
`mode`, `settings`, `playpause`, `play`, `pause`, `next`, `prev`, `seek`, `seekBy`,
`speed`, `normalSpeed`, `faster`, `slower`, `quality`, `audioOnly`, `bgAudio`,
`captions`, `theater`/`rotate`, `fullscreen`, `pip`, `sponsor`, `dislikes`,
`related`, `comments`, `open`, `target`, `navigate`, `back`, `forward`, `reload`. The ad-block switch is the one command
that does not reach the page at all: it is marked `ctl` and stops in `bg.js`. `reload` is a page command only for
compatibility — the host's own `WebEngine.reload()` is native-first (`GeckoSession.reload()`, or `loadUri(HOME_URL)`
for a blank address), so it still works when the page bridge is dead.

### Accounts and guest

The app does not touch YouTube's cookies to switch accounts. Tapping the account card
opens Google's own account chooser in the same engine session; the user picks a row and
Google returns to YouTube with `?authuser=N` (`accounts.google.com` and
`accounts.youtube.com` are never rewritten).

- `WebEngine.noteAuthUser(url)` watches `onPageStart`/`onLocationChange`: it reads an
  explicit `authuser=N`, and treats a YouTube landing right after a Google host with no
  parameter as row 0. The chosen index is persisted as `AppSettings.authUser`
  (`wetubezero`/`auth_user`) and pushed to the page inside the settings JSON.
- `Urls.withAuthUser(url, index)` / `WebEngine.accountUrl(url)` put `authuser=N` on every
  host load (Home, deep links, refresh, reload-after-crash) when `index > 0`, strip it
  for account 0 and leave Google/lookalike hosts alone.
- Page-initiated navigation keeps it too: `page.js`'s `withAccount(href)` (used by
  `openVideo()`'s full-load fallback and `cmd('navigate')`) plus a patch of
  `History.prototype.pushState`/`replaceState`, so YouTube's router cannot persist a
  stripped URL as a history entry. `onLoadRequest` re-issues a mismatched YouTube
  navigation through `accountUrl()` as a second guard.
- **Guest** is a cookie door, not a second profile: `setGuest(true)` flips the cookie rule
  to `ACCEPT_NONE` and reloads `HOME_URL` with no `authuser`; leaving guest restores the
  signed-in cookie rule and `accountUrl(HOME_URL)`. The single session and view are never
  detached.
- Google's account hosts get a truthful **Firefox Android User-Agent** instead of the
  Chrome UA YouTube uses: `bg.js` rewrites the `User-Agent` request header on
  `accounts.google.com` / `accounts.youtube.com` via `webRequest.onBeforeSendHeaders`,
  and `page.js` mirrors the same value in `navigator.userAgent` on `accounts.google.com`.
  Otherwise Google rejects the mismatch between a Chrome UA and Gecko's JS surface
  ("Couldn't sign you in — This browser or app may not be secure").

The bridge is **top-frame only**: both `relay.js` and the page script post only when
they are the top frame, the page stamps each message `top=1`, and `WebEngine` rejects
anything without it (the one exception is the ad-block counter, which the extension
mints rather than the page). Without that guard the
embedded player frames answer too, and YouTube treats the resulting cross-talk as a
bad request.

Display modes are CSS classes the host sets on `<html>`: `.wz-browse`, `.wz-watch`,
`.wz-mini`, `.wz-audio`, `.wz-shorts`, plus `html.wz-native` to hide YouTube's own
transport when ours is on screen.

### Password managers and autofill

Page fields are first-class Android autofill targets. GeckoView exposes YouTube's and
Google's email and password inputs as virtual nodes, and the Activity shares the engine's
process-wide `AutofillManager`, so a password manager's suggestion can unlock its vault
and fill the page's own sign-in form directly — including on Google's account screen.

Two details make it work:

- `WebEngine.createView()` marks the GeckoView `IMPORTANT_FOR_AUTOFILL_YES`, so Android
  offers autofill on page fields.
- `MainActivity.getSystemService("autofill")` returns `Zero.app`'s manager, so the
  Activity and the engine share one autofill session from suggestion to fill.

Guest mode is unaffected: this fills the page's own sign-in form and never touches a
cookie.

### Blank-page recovery

A blank page or dead page bridge is recovered from the shell, not the page:

- **Refresh** lives in the overflow `⋮` menu (every browse tab), as a header icon on feed and channel
  screens, and as **Reload page** in the watch player sheet's Page group.
- The action calls native `WebEngine.reload()`: `GeckoSession.reload()` for a live session, or
  `loadUri(HOME_URL)` when the session has no usable address. It never relies on `page.js`.
- A content-process `onCrash`/`onKill` gets up to two automatic reloads, at least 8 s apart; the
  streak resets when the page reports `ready`. After that the host waits for a manual Refresh
  instead of looping. A kill while backgrounded waits for the next foreground.

### Background playback

YouTube pauses playback when the page is hidden, so three things run at once:

1. the Page Visibility API **and** `document.hasFocus()` are spoofed inside the page,
2. the Gecko session is never taken away from the page while something is playing:
   `setFocused(false)` when the window leaves the front, but `setActive(true)` stays,
   because a deactivated session stops running the page altogether,
3. a `mediaPlayback` foreground service with a `MediaSessionCompat` holds the process
   (and the Gecko session) alive off-screen.

The notification is a real MediaStyle notification with play/pause, next/prev and
seek, wired through the media session back into the engine. Next and Previous are
**page-first**: the host asks the page to change track and only falls back to the
native player if the page has not moved within a couple of seconds — so a background
skip is the same stream YouTube would have served, never a re-resolved one.

### Why the window is never resized to the picture

YouTube's watch page pauses playback whenever its viewport collapses under roughly
260 CSS px — which is exactly what a fixed 16:9 slot for the whole window does, since
the video would then be the entire viewport. So the engine keeps the window on every
surface and the **page letterboxes the picture itself** (`html.wz-watch #movie_player`
in `page.js`). Only the two chrome-bearing surfaces inset by our bars.

### The activation tap

A native overlay sits over the picture on WATCH, so a tap on the video never reaches
YouTube and, critically, **never grants the user activation** the page needs to start
playback. When the host asks the page to play and the page is not playing, the engine
dispatches a synthetic tap at the centre of the player and then a forced `play` — the
only way to satisfy the gesture requirement from outside the page. The tap is a real
`ACTION_DOWN`/`ACTION_UP` handed to `GeckoView.dispatchTouchEvent`, never a JavaScript
`.click()`, because a click carries no gesture and the engine refuses it. On MINI the
page arms a short **tap guard** in the same evaluation that reads the player rect, so
the page's own capture-phase click handler cannot mistake that tap for a request to
expand.

### The rail hop, and why thumbnails are cached

Tapping a video in the Up-next rail used to be a full `loadUrl` — a whole YouTube boot.
It is now a **hop inside the document**: the host sends `cmd('open', id)`, the page
clicks its *own* rail anchor for that id, and the document, its router and its
`<video>` all survive. A synthetic `anchor.click()` is untrusted, which is exactly
right here: the engine gates *activation* (the POST behind a like or a subscribe) on a real
gesture, but an anchor's own navigation handler has no such check. It does **not**
autoplay, so the host remembers the id (`pendingPlayId`) and makes the activation tap
itself once the page reports the new video. The host falls back to a plain `loadUrl`
when there is nothing to hop through — a cold start, a Shorts feed, a channel page, or
a page that is not `ready` yet.

`ui/Thumbs.kt` caches rail thumbnails on disk — a memory `LruCache` over
`cacheDir/thumbs/<sha256(url)>.img` (16 MB, pruned oldest-first by `lastModified`),
with in-flight de-duplication and a `prefetch` that warms the first dozen rail images
as soon as the list arrives. Original JPEG bytes are written through untouched.

### A control YouTube owns — the borrow, and a real touch

The subscribe pill, the like/dislike buttons and the watch actions in our overlay are
**ours**, but the effect has to be YouTube's, and YouTube refuses a JavaScript click
on its own controls — a trusted touch opens its subscribe sheet, `.click()` does
nothing at all. So the page answers `cmd('target', name)` (`TARGETS` includes
`subscribe`, `channel`, `like`, `dislike`, `share`, `more` and the `shorts-*`
variants) with the control's centre and the CSS width; `WebEngine.tap` scales the
coordinate by `view.width / cssWidth` and dispatches a real `ACTION_DOWN`/`ACTION_UP`
through the Gecko view.

Our overlay stands where YouTube's own controls live, so a tap at the control's real
position would land on whatever is painted over it. When a control is covered — or
hidden — the page **borrows** it first: the element is moved into an invisible
(`opacity: 0`, still hit-testable) fixed host, the rect is measured, the host taps, and
a 1.5 s timer puts it back where it came from. Nothing is ever hidden with `display`,
because the rect has to stay measurable.

### Channel, subscribe and the Short's native chrome

`Surface.CHANNEL` is native chrome over the real channel page: our own back bar, header
(avatar, name, `@handle`, subscriber and video counts), a native **Subscribe** pill, and
the shared bottom tabs. The header comes from `channelPageInfo()` — the DOM header
first, then `ytInitialData.header.pageHeaderRenderer` for whatever the DOM left out
(the avatar `<img>` is filled in by the page's lazy loader, which our CSS then hides,
so the data model is the fallback for every missing field). The page's own tab row is
kept and only recoloured, and a grid tap goes back through `engine.tap` like every
other page-owned control. Back is a history step, not a fixed screen: the page's next
`kind` tick says where the user landed, so the channel screen only ever has to go back.

A Short gets the same treatment: its reel channel bar is the Short's whole identity
(there is no watch metadata and no owner block on a Short), and the Short screen draws
the title, channel, avatar and subscribe from it.

### A parked Short

YouTube finishes a Short-carousel handover only while the document holds a *fresh*
gesture. Once that gesture has expired, a swipe still moves the URL and the carousel
item fills the window, but the player is left parked off-viewport and the item shows a
still frame. There is no element to aim at while parked, so the **host** makes the
touch: the page reports `shorts-stall` while the player is parked (`shortsParked()`),
and `WebEngine.unstickShort` answers with exactly one centre touch, throttled to one
per Short (`SHORTS_STALL_COOLDOWN_MS = 3 s`, reset when the id changes) so a late
second tap cannot be read as "pause the Short I just started".

---

## Feature port

| `wetube` feature | wetubeZero |
| --- | --- |
| Ad blocking | Request layer (`bg.js` cancels the request outright — host list + YouTube's own ad paths) plus cosmetic CSS and auto-skip in the page |
| SponsorBlock | Fetched in Kotlin, segments pushed into the page, which skips them |
| Return YouTube Dislike | Fetched in Kotlin, drawn by our transport bar; YouTube's own bar is hidden |
| Background playback | Foreground service + visibility spoof + the Gecko session kept active |
| Audio-only mode | Page hides the picture, host draws a music screen |
| Audio-only **in background** | Same, and the picture stays down when the screen goes off |
| Fullscreen | Landscape, system bars hidden, picture filling the width |
| Playback speed | Player sheet (0.25×–2×) plus hold-the-picture-for-2× |
| Quality picker | Pushed into the page's own player |
| Captions | Toggle, pushed into the page |
| Mini player | The page's own player pinned into a corner, with our strip under it |
| Shorts | A first-class screen: vertical player, action rail, comments, untouched |
| Channel pages | YouTube's page under our own header bar, subscribe pill and bottom tabs |
| Subscribe / like / share from our UI | YouTube's own control, reached by a real touch (see the borrow) |
| Password managers | Android autofill sees GeckoView's page fields; one shared `AutofillManager` lets a locked vault unlock and fill the sign-in form |
| Channel page avatar/name | Parsed from the page header, with `ytInitialData` as the fallback |
| Comments | YouTube's own sheet, opened from our (context-aware) comment button |
| Details | Description and metadata with the page's chrome removed |
| Theme | A palette pushed into the page's CSS plus the Compose palette |
| Hide Shorts / mature content | Injected CSS |
| Deep links | `/watch`, `/shorts` and `youtu.be` are offered to the app on tap; **Share → wetubeZero** works from any app |
| Settings + backup | 23 settings, JSON export/import via the clipboard |
| Downloads | YouTube's own mints are fetched straight to disk and muxed into one `MP4`, or the sound alone as `M4A` |
| Offline playback | A saved file plays in a native media3 player, with no network |
| Casting / DLNA | **not ported** |
| Invidious / Piped backends | **not ported** — a web engine has no need for them |
| Watch history / playlist sync | **not ported** — nothing leaves the device |
| Subscription import | **not ported** — sign in to YouTube inside the app |

The gap list is deliberate: the last four are either impossible without a server (the
old sync engine, alternate backends) or replaced by a better mechanism (signing in to
YouTube answers subscriptions, history and playlists natively).

### Downloads, honestly

The `<video>` on the page carries a `blob:` (SABR/MSE), so there is no address in the
document to fetch. Instead the app mints addresses itself through InnerTube and fetches
them with ordinary ranged `GET`s:

- `StreamResolver` asks the `IOS` client for the picture and the sound as two adaptive
  files (the `ANDROID` client mints the one muxed 360p progressive file used when no
  pair can be joined);
- `StreamSaver` pulls each file straight to disk, resuming with closed byte ranges and
  re-minting a fresh address when the CDN stops answering one;
- `StreamSaver.join` copies the two files' samples into one `MP4` — a sample copy, no
  re-encode;
- the result is `… .mp4` (picture + sound) or `… .m4a` (sound alone).

Consequences, stated in the app too: the ceiling is 1080p, and **some videos stop
partway through** — measured on the test device, YouTube serves the first stretch of a
file and then `403`s every offset from every freshly minted address. That is a limit of
YouTube's, not a bug here, so a truncated transfer is refused rather than written: the
row says how far it got and the parts are deleted. Downloads are also always made
signed out, because GeckoView 140 exposes no cookie store to read.

The offline picture is a **`TextureView`**, not a `SurfaceView`: a `SurfaceView` lives
in a separate layer behind the opaque Compose window and there is no punch-hole for it,
so the plate renders black. The surface is attached only from `AndroidView`'s `update`
callback, which Compose runs before any `DisposableEffect`.

---

## Opening links from other apps

Android hands `youtube.com` links to the **default browser** unless the declaring app
has passed App Links verification — which needs `assetlinks.json` on the domain, and
only Google can publish that. So two routes exist, and both work:

- **Share** — the browser's (or any app's) share sheet, picking wetubeZero. It needs no
  setup at all, and is what the `SEND` intent filter is for.
- **Tapped links** — wetubeZero appears in the chooser alongside the browser for
  `youtube.com/watch…`, `youtube.com/shorts/…` and `youtu.be/…`. Choosing it and
  tapping *Always* makes it the handler. Without a chooser (the browser already set as
  default):

  ```sh
  adb shell pm set-app-links-user-selection --user 0 --package dev.wetube.zero \
      true youtube.com www.youtube.com m.youtube.com youtu.be
  ```

  or on-device: Settings → Apps → wetubeZero → *Open by default* → add the links.

A Short arrives as a Short: it opens on the vertical player rather than being
letterboxed into 16:9, because a Short is not a video.

---

## Build

```sh
./gradlew :app:assembleDebug      # app/build/outputs/apk/debug/app-debug.apk
./gradlew :app:lintDebug          # abortOnError = true
./gradlew :app:testDebugUnitTest  # unit tests only; no instrumented tests
```

Min SDK 26, target/compile SDK 35, JDK 17. A single, universal debug APK — there is no
ABI split. Bundling the engine is why that APK is around half a gigabyte; the engine is
`org.mozilla.geckoview:geckoview:140.0.20250707120347`, fetched only from
`https://maven.mozilla.org/maven2/`. `assembleDebug`, `lintDebug` and the unit tests need
no signing material at all.

Release builds are signed or they do not happen. `assembleRelease` reads
`keystore.properties` (git-ignored) or the `WETUBE_KEYSTORE_PATH` /
`WETUBE_KEYSTORE_PASSWORD` / `WETUBE_KEY_ALIAS` / `WETUBE_KEY_PASSWORD` environment
variables, and **fails at packaging** when neither is present, so an unsigned or
debug-signed artifact can never be mistaken for a real one.
`-PallowDebugSigning=true` is the explicit opt-in for a local test build on a key-less
checkout.

`.github/workflows/android.yml` runs lint, the unit tests, and both APK builds, then
asserts the packaged manifest against the workflow's `WETUBE_VERSION_*` values, the
16 KB page alignment and the signature before anything is uploaded.

## Releases

Pushing a `v*` tag is the whole release:

```sh
git tag v0.2.11 && git push origin v0.2.11
```

The `android` job builds and verifies both APKs; the `publish` job (the only job with
`contents: write`) attaches `wetubeZero-<tag>.apk` and `SHA256SUMS.txt` to a GitHub
Release, with the notes generated from the commits since the last tag.

The release key is **not** in this repository. It lives in the repository secrets —
`WETUBE_KEYSTORE_BASE64` (the PKCS#12 keystore, base64), `WETUBE_KEYSTORE_PASSWORD`,
`WETUBE_KEY_ALIAS` and `WETUBE_KEY_PASSWORD` — where `Configure release signing` decodes
it to `$RUNNER_TEMP` for the build and nothing else ever sees it. `publish` is gated on
the `android` job reporting that signing material was present, so tagging a fork without
the secrets skips the release instead of failing on a missing artifact.

Android will not install an update signed with a different key, so the keystore is the
one thing that must never be lost: back it up, and keep it out of git. It is also why a
device carrying a debug build has to uninstall (`adb uninstall dev.wetube.zero`, which
also deletes the app's downloads) before the first release APK goes on, and why every
release after that installs straight over the last. A local command line signs with the
same identity through `keystore.properties`.

---

## Webpage

`docs/` is the project site: `index.html`, `style.css`, `favicon.svg` and `img/*.jpg`.
It is static — no build step, no framework, no external requests — so the folder can be
served directly (`python3 -m http.server` inside `docs/`) or published with GitHub Pages.
The colours and type mirror `ui/theme/Theme.kt`, and the screenshots were taken from the
debug build on a 1080×2400 handset. The image files are progressive JPEG; keep new ones
that way (`magick … -interlace Plane -quality 84`) so the page stays small.

---

## KFC flowcharts

`KFC/` holds one `.kfc` per source file, named by path with `/`→`_` and `.kt`→`.kfc`,
plus `00_INDEX.kfc`. `.kfc` is plain, uncompressed draw.io XML — the same format as
`.drawio`, just renamed. The diagrams are generated, not hand-edited:

```sh
python3 KFC/tools/gen.py          # rewrite every .kfc from KFC/tools/specs/*.py
```

Edit a spec, regenerate, and the pictures follow the code. `KFC/.hashs` is a local
`sha256  mtime  path` manifest used to notice which diagrams changed.

---

## Credits

wetubeZero is written and maintained by one person; the About screen names them,
links their GitHub profile and links the source. Those values are not typed into the
source tree — they live in `.SECRETS.env` (gitignored) and are rendered into
`core/Credits.kt` by a template at build time:

```sh
~/.config/opencode/skills/piim-secrets/scripts/secrets.sh \
  sub tools/credits/Credits.kt.tmpl \
      app/src/main/java/dev/wetube/zero/core/Credits.kt
```

`.SECRETS.env` keys: `GITHUB_USERNAME` (display name), `GITHUB_ACCOUNT_NAME` (handle,
no `@`), `GITHUB_PROFILE` (profile URL). The rendered `Credits.kt` is committed, so
local, CI and release builds all show the same names.

---

## History

The first wetubeZero was an **Electron** app — the same YouTube web app in a
`<webview>`, which is where the ad blocking, SponsorBlock, dislike and download logic
was first proven end-to-end. That prototype is parked in `../wetubeZero-electron/` as
the port source; the Android app in this directory is the real wetubeZero.
