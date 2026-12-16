# wetubeZero

An Android YouTube client that runs **the real YouTube web app** inside the system
`WebView`, with every feature of the native `wetube` client ported on top of it and
a native, minimal shell around it.

Package `dev.wetube.zero`. One module, one Activity, one WebView that is never
destroyed.

---

## Why a web engine

`wetube` drives ExoPlayer against stream URLs it extracts itself. YouTube has been
closing that door: the player response increasingly hands out **SABR-only** streams
and unsigned URLs that answer `403`, so playback breaks in ways no client fix can
stay ahead of.

wetubeZero sidesteps the whole problem by loading `m.youtube.com` in a `WebView` and
letting **YouTube's own JavaScript** negotiate the streams. The player gets exactly
the tokens, ciphers and formats a browser gets, because it *is* the browser player.
Our code sits on top — ad blocking, SponsorBlock, dislike counts, the transport bar,
background audio, downloads — instead of underneath, replacing the thing that keeps
breaking.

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
  data/Settings.kt         20 settings, SharedPreferences-backed, exposed as a StateFlow
  data/DownloadManager.kt  the chunk sink: writes the page's recording to disk
  net/SponsorBlock.kt      OkHttp + org.json
  net/ReturnYouTubeDislike.kt
  net/StreamResolver.kt    the last-resort audio URL for the native background fallback
  play/PlaybackService.kt  mediaPlayback foreground service + MediaSessionCompat
  play/NativeAudio.kt      the fallback player used when the page cannot keep playing
  play/OfflinePlayer.kt    media3 ExoPlayer for a file saved on the device
  web/AdBlocker.kt         request-layer blocking
  web/WebBridge.kt         the @JavascriptInterface the page talks to
  web/WebEngine.kt         the WebView itself, the command bus, the recorder protocol
  ui/App.kt                the shell: surfaces, page screens, overlays, mini chrome
  ui/watch/                WatchOverlay, PlayerSheet, AudioScreen
  ui/                      settings, downloads, offline, about, gestures, theme
app/src/main/assets/
  wetubezero.js            the script injected at document start
  adblock_hosts.txt
KFC/                       the flowcharts (see below)
docs/                      the project webpage (static, no build step)
```

### The engine outlives the Activity

The `WebView` is created **once**, by `object Zero`, and is never destroyed or
re-created. Compose only moves and resizes it. `App.kt` has exactly one
`AndroidView`, and it is never added, removed or replaced — which is why:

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
| `MINI` | the page's own player pinned into a corner, with a small native strip |
| `AUDIO` | our own music screen; the page's picture is hidden |
| `FULLSCREEN` | landscape, system bars hidden, the page's picture filling the width |

| `PageScreen` | What it is |
| --- | --- |
| `SHORTS` | the vertical Shorts player, action rail and comments — YouTube's, untouched |
| `COMMENTS` | YouTube's own comment sheet, opened by our button |
| `DETAILS` | the video's description and metadata, chrome removed |

A page screen shows one floating **Player** pill (bottom-left) as the way back; the
Android back gesture leaves it the same way. This is deliberate: on those screens
YouTube's own UI is the feature, so we draw as little as possible over it.

### Page ↔ host contract

The page posts up through `@JavascriptInterface` (`WeTubeZero.post(json)`):
`ready`, `state`, `video` (+ a `shorts` flag), `related`, `comments-closed`,
`expand`, `sponsor-skip`, `log`, and the recorder messages
`record-chunk` / `record-idle` / `record-done` / `record-error`.

The host pushes down through `window.__wz.cmd({cmd, arg})`:
`mode`, `settings`, `playpause`, `play`, `pause`, `next`, `prev`, `seek`, `seekBy`,
`speed`, `normalSpeed`, `faster`, `slower`, `quality`, `audioOnly`, `bgAudio`,
`captions`, `theater`/`rotate`, `fullscreen`, `pip`, `sponsor`, `dislikes`,
`related`, `comments`, `navigate`, `back`, `forward`, `reload`, and
`recordStart` / `recordStop` / `recordPull`.

The bridge is **top-frame only**: the page script posts only when it is the top
frame and stamps each message `top=1`, and `WebBridge` rejects anything without it.
Without that guard the embedded player frames answer too, and YouTube treats the
resulting cross-talk as a bad request.

Display modes are CSS classes the host sets on `<html>`: `.wz-browse`, `.wz-watch`,
`.wz-mini`, `.wz-audio`, `.wz-shorts`, plus `html.wz-native` to hide YouTube's own
transport when ours is on screen.

### Background playback

YouTube pauses playback when the page is hidden, so three things run at once:

1. the Page Visibility API **and** `document.hasFocus()` are spoofed inside the page,
2. `webView.onPause()` is never called, and `resumeTimers()` is called instead,
3. a `mediaPlayback` foreground service with a `MediaSessionCompat` holds the process
   (and the `WebView`) alive off-screen.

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
in `wetubezero.js`). Only the two chrome-bearing surfaces inset by our bars.

### The activation tap

A native overlay sits over the picture on WATCH, so a tap on the video never reaches
YouTube and, critically, **never grants the user activation** the page needs to start
playback. When the host asks the page to play and the page is not playing, the engine
dispatches a synthetic tap at the centre of the player and then a forced `play` — the
only way to satisfy the gesture requirement from outside the page. On MINI the page
arms a short **tap guard** in the same evaluation that reads the player rect, so the
page's own capture-phase click handler cannot mistake that tap for a request to
expand.

---

## Feature port

| `wetube` feature | wetubeZero |
| --- | --- |
| Ad blocking | Request layer (host list + YouTube's own ad paths, answered with an empty `200`, never `null`) plus cosmetic CSS |
| SponsorBlock | Fetched in Kotlin, segments pushed into the page, which skips them |
| Return YouTube Dislike | Fetched in Kotlin, drawn by our transport bar; YouTube's own bar is hidden |
| Background playback | Foreground service + visibility spoof + `resumeTimers()` |
| Audio-only mode | Page hides the picture, host draws a music screen |
| Audio-only **in background** | Same, and the picture stays down when the screen goes off |
| Fullscreen | Landscape, system bars hidden, picture filling the width |
| Playback speed | Player sheet (0.25×–2×) plus hold-the-picture-for-2× |
| Quality picker | Pushed into the page's own player |
| Captions | Toggle, pushed into the page |
| Mini player | The page's own player pinned into a corner, with our strip under it |
| Shorts | A first-class screen: vertical player, action rail, comments, untouched |
| Comments | YouTube's own sheet, opened from our (context-aware) comment button |
| Details | Description and metadata with the page's chrome removed |
| Theme | A palette pushed into the page's CSS plus the Compose palette |
| Hide Shorts / mature content | Injected CSS |
| Deep links | `/watch`, `/shorts` and `youtu.be` are offered to the app on tap; **Share → wetubeZero** works from any app |
| Settings + backup | 20 settings, JSON export/import via the clipboard |
| Downloads | The page records its own player (`captureStream` + `MediaRecorder`); Kotlin collects the chunks and writes a WebM |
| Offline playback | A saved file plays in a native media3 player, with no network |
| Casting / DLNA | **not ported** |
| Invidious / Piped backends | **not ported** — a web engine has no need for them |
| Watch history / playlist sync | **not ported** — nothing leaves the device |
| Subscription import | **not ported** — sign in to YouTube inside the app |

The gap list is deliberate: the last four are either impossible without a server (the
old sync engine, alternate backends) or replaced by a better mechanism (signing in to
YouTube answers subscriptions, history and playlists natively).

### Downloads, honestly

YouTube no longer hands out a downloadable file. A minted InnerTube URL needs a PO
token we cannot produce; the `ANDROID` client answers with no `formats` at all, the
`IOS` client's audio track `403`s, and SABR replay would mean writing a second
protocol client. So a download here is a **recording of the video as it plays**:

- the page runs `video.captureStream()` into a `MediaRecorder`;
- the host pulls chunks with `recordPull` (a demand loop — the page never floods the
  bridge), the `DownloadManager` writes them through a buffered stream;
- the result is WebM: `… .audio.webm` (Opus) or `… .video.webm` (VP8/Opus).

The consequences are stated in the app too: a download takes as long as the video
runs, and it lands as WebM rather than MP4. In exchange, playback is uninterrupted,
the file is real, and it plays back in the built-in offline player. A download that
cannot be played is not a feature, which is why the offline player exists at all.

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
ABI split. `assembleDebug`, `lintDebug` and the unit tests need no signing material at
all.

Release builds are signed or they do not happen. `assembleRelease` reads
`keystore.properties` (git-ignored) or the `WETUBE_KEYSTORE_PATH` /
`WETUBE_KEYSTORE_PASSWORD` / `WETUBE_KEY_ALIAS` / `WETUBE_KEY_PASSWORD` environment
variables, and **fails at packaging** when neither is present, so an unsigned or
debug-signed artifact can never be mistaken for a real one.
`-PallowDebugSigning=true` is the explicit opt-in for a local test build on a key-less
checkout.

`.github/workflows/android.yml` runs lint, the unit tests, and both APK builds, then
asserts the packaged manifest against the workflow's `WETUBE_VERSION_*` values, the
16 KB page alignment and the signature before anything is uploaded. A `v*` tag publishes
the signed APK to Releases. Nothing is published from this repo yet.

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

## History

The first wetubeZero was an **Electron** app — the same YouTube web app in a
`<webview>`, which is where the ad blocking, SponsorBlock, dislike and download logic
was first proven end-to-end. That prototype is parked in `../wetubeZero-electron/` as
the port source; the Android app in this directory is the real wetubeZero.
