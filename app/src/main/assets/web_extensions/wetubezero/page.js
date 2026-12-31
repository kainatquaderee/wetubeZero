/*
 * wetubeZero — the page half.
 *
 * Injected at document start into every frame of m.youtube.com, before a single
 * line of YouTube's own JavaScript runs. Two things depend on that timing and
 * nothing else in this file does:
 *
 *   1. the Page Visibility spoof — YouTube pauses non-Premium playback the
 *      moment it believes the tab is hidden, so the properties have to be
 *      already lying before the player object is constructed;
 *   2. the feature state, so the very first video plays at the user's speed and
 *      quality instead of YouTube's defaults.
 *
 * Everything else waits for DOMContentLoaded. The script blocks page load while
 * it executes (that is how document-start scripts work), so the early part is
 * deliberately kept small.
 *
 * Talks to the host through the WebExtension the app bundles, because GeckoView
 * offers an app neither `evaluateJavascript` nor a Java object in the page:
 *
 *   page -> host : post(obj)  ->  window.postMessage  ->  relay.js -> bg.js -> app
 *   host -> page : a {cmd, argJson} port message -> cmd({cmd, arg})
 *
 * Ported from the Electron prototype's src/webview-preload.js; the feature list
 * and the selectors are the same, the transport is the only thing that changed.
 */
(function () {
  'use strict';

  if (window.__wz && window.__wz.version === 1) {
    // The same document twice (a re-injected content script). Refresh state
    // rather than install a second set of listeners.
    try { window.__wz.refresh(); } catch (_) {}
    return;
  }

  var IS_YT = /(^|\.)youtube(-nocookie)?\.com$/.test(location.hostname) ||
    location.hostname === 'youtu.be';

  /*
   * The document-start script is installed in every frame, but only the top
   * document is the app. YouTube keeps a hidden `accounts.google.com`
   * passive-login frame alive, and Google answers that frame with a bare
   * "Error 401 (Bad Request)!!1" page: it has its own `document.title` and no
   * player, so anything it posts would overwrite the real video's title and
   * drag the position back to zero once a second. Nothing outside the top
   * frame is allowed near the bridge.
   */
  var IS_TOP = (function () {
    try { return window.top === window; } catch (_) { return false; }
  })();

  /*
   * Google's own account pages, loaded in this same engine on purpose.
   *
   * The accounts belong to Google, so adding and switching them happens on
   * Google's own HTTPS page rather than by copying cookies around: Google
   * rotates its session cookies every few minutes and keeps half the account
   * state outside the cookie jar, so a snapshot-and-restore would be wrong the
   * moment it was taken. None of YouTube's treatment belongs on those pages —
   * no `wz-*` classes, no player, no `ready` — but the one thing the host does
   * want from them is the list of accounts Google is already signed in with,
   * which is scraped from Google's own server-rendered rows.
   */
  var IS_GOOGLE = /(^|\.)accounts\.google\.com$/.test(location.hostname);

  /*
   * Google refuses to sign in an engine that claims to be Chrome but lacks
   * Chrome's client hints and JS surface ("This browser or app may not be
   * secure"). The network layer sends a truthful Firefox Android User-Agent on
   * Google's account hosts (see `bg.js`); mirror it in `navigator.userAgent` so
   * the page's own script sees one consistent browser.
   */
  var FIREFOX_UA =
    'Mozilla/5.0 (Android 14; Mobile; rv:140.0) Gecko/140.0 Firefox/140.0';
  if (IS_GOOGLE) {
    try {
      Object.defineProperty(Navigator.prototype, 'userAgent', {
        get: function () { return FIREFOX_UA; },
        configurable: true
      });
    } catch (_) {}
  }

  /*
   * How long a click inside the mini box is ignored after the host has aimed a
   * real touch at the player. It mirrors the host's own window, `TAP_GUARD_MS`.
   */
  var TAP_GUARD_MS = 1500;

  var state = {
    mode: 'BROWSE',
    // Fullscreen is a *host* surface, not a page mode: WATCH is the same page
    // in both. The page still wants to know which one it is, because inline
    // WATCH is a 16:9 box at the top of a portrait window while fullscreen is
    // the whole window — and a portrait video fills a portrait window and is
    // pillarboxed by the 16:9 box.
    full: false,
    audioOnly: false,
    // Driven by the host, not by the page: we lie about visibility, so the page
    // can never work out for itself that the app went to the background.
    bgAudioOnly: false,
    audioOnlyInBackground: true,
    // Our controls replace YouTube's on the watch screen.
    nativeControls: true,
    sponsorBlock: true,
    backgroundPlayback: true,
    sponsorCategories: ['sponsor', 'selfpromo', 'interaction'],
    sponsorSegments: [],
    lastSegmentIdx: -1,
    showDislikes: true,
    hideShorts: false,
    captions: false,
    speed: 1,
    quality: 0,
    adSkip: true,
    // A deadline, in `Date.now()` terms, before which a click inside the mini
    // box must be ignored. The host sets it just before it dispatches the
    // activation tap for `play`, because that tap lands on the very element
    // whose click expands the box — so without this, resuming from the mini
    // strip would throw the user back to the watch screen instead of playing.
    tapGuardUntil: 0,
    // Whether the pause the player is showing is *ours*.
    //
    // Playback that has stopped is sometimes the answer the user asked for, and
    // the host watches this page for a stopped picture it should revive — so the
    // one thing it must never do is argue with a pause. The command that asks
    // for one is the host's own, so the host's own pause is what sets this; the
    // user's tap on the page's player clears it again, as does a new video.
    held: false,
  };

  // ---------------------------------------------------------------- transport

  /*
   * The page half of the bridge. `relay.js`, in the isolated world, is the
   * other half: it forwards everything here up to the extension's background
   * and everything the app sends back down again. It announces itself with a
   * `hello`, and nothing is sent before that hello — a `postMessage` that
   * arrives before the relay has installed its listener is simply lost, and the
   * `ready` that starts the session is posted exactly once.
   */
  var linked = false;
  var outbox = [];

  function rawSend(m) {
    try { window.postMessage({ __wz: 'up', m: m }, '*'); } catch (_) {}
  }

  function post(obj) {
    if (!IS_TOP) return;
    // The host refuses anything without this, so a frame that somehow reaches
    // the bridge still cannot poison the state.
    obj.top = 1;
    if (linked) rawSend(obj);
    else outbox.push(obj);
  }

  function flushOutbox() {
    if (!outbox.length) return;
    var held = outbox;
    outbox = [];
    for (var i = 0; i < held.length; i++) rawSend(held[i]);
  }

  function log(message) {
    post({ type: 'log', message: String(message) });
  }

  /*
   * The settings the host last pushed.
   *
   * The host sends them as a command rather than answering a call, so this is a
   * cache of the most recent one: it is read at document start to pick up speed,
   * quality and the rest before the first video exists. It is null until the
   * host's first push lands, so for a moment the feature state is YouTube's own.
   */
  function readSettings() {
    var raw = window.__wzSettings;
    if (typeof raw !== 'string') return null;
    try { return JSON.parse(raw); } catch (_) { return null; }
  }

  function argOf(m) {
    if (typeof m.argJson !== 'string') return m.argJson === undefined ? null : m.argJson;
    try { return JSON.parse(m.argJson); } catch (_) { return null; }
  }

  /*
   * Keeps the selected Google account on a navigation the page starts itself.
   *
   * YouTube honours `authuser=N` only on the request that carries it, so a full
   * navigation to `/watch?v=...` from an account-1 page would quietly land on
   * account 0. The value comes from this page's address when it is there, and
   * from the host's last settings push when YouTube's router has already
   * rewritten the address without it.
   */
  function withAccount(href) {
    try {
      var target = new URL(href, location.href);
      if (!/(^|\.)youtube\.com$/.test(target.hostname)) return href;
      var here = /[?&]authuser=(\d+)/.exec(location.search || '');
      var settings = readSettings();
      var n = here ? Number(here[1]) : (settings && Number(settings.authUser)) || 0;
      target.searchParams.delete('authuser');
      if (n > 0) target.searchParams.set('authuser', String(n));
      return target.pathname + target.search + target.hash;
    } catch (_) {
      return href;
    }
  }

  /*
   * Keeps the account in the address bar, and therefore in history.
   *
   * YouTube's router rewrites the address without `authuser` as soon as a page
   * boots. That is harmless while the same document stays alive, but a later
   * full-page history step (back out of a deep-linked video) would reload the
   * stripped address and quietly land on account 0. Patching the two History
   * methods YouTube uses is what makes the saved entry keep the chosen account.
   */
  (function () {
    if (!IS_YT || typeof History === 'undefined') return;
    ['pushState', 'replaceState'].forEach(function (name) {
      var original = History.prototype[name];
      if (typeof original !== 'function') return;
      History.prototype[name] = function (data, title, url) {
        var next = typeof url === 'string' ? withAccount(url) : url;
        if (typeof next === 'string') return original.call(this, data, title, next);
        return original.call(this, data, title);
      };
    });
  })();

  /*
   * Down messages: the relay's `hello`, a command, or a reply to one. Installed
   * before anything can be sent, so no reply is ever missed.
   */
  window.addEventListener('message', function (e) {
    if (e.source !== window) return;
    var d = e.data;
    if (!d || d.__wz !== 'down') return;
    var m = d.m;
    if (!m || typeof m !== 'object') return;
    if (m.type === 'hello') {
      if (!linked) { linked = true; flushOutbox(); }
      return;
    }
    if (m.cmd === 'settings' && typeof m.argJson === 'string') window.__wzSettings = m.argJson;
    var result = null;
    try { result = cmd({ cmd: m.cmd, arg: argOf(m) }); } catch (_) {}
    if (m.id != null) post({ type: 'reply', id: m.id, result: result });
  }, false);

  // ------------------------------------------------------------------- helpers

  function video() {
    return document.querySelector('video');
  }

  // TEMP seek/position instrumentation. Logs every <video> and the player API
  // so logcat shows which element the host is talking to.
  function videoInfo(el, idx) {
    try {
      var p = player();
      var inPlayer = !!(p && p.contains(el));
      var r = el.getBoundingClientRect();
      var src = el.currentSrc || el.src || '';
      return '#' + idx + (inPlayer ? '[P]' : '[OUT]') +
        ' id=' + (el.id || '-') +
        ' cls=' + String(el.className || '-').slice(0, 40) +
        ' t=' + (el.currentTime || 0).toFixed(2) +
        ' d=' + (isFinite(el.duration) ? el.duration.toFixed(2) : el.duration) +
        ' p=' + (el.paused ? 1 : 0) +
        ' rs=' + el.readyState +
        ' sk=' + (el.seeking ? 1 : 0) +
        ' r=' + (el.playbackRate || 1) +
        ' ' + (el.videoWidth || 0) + 'x' + (el.videoHeight || 0) +
        ' rc=' + Math.round(r.left) + ',' + Math.round(r.top) + ',' + Math.round(r.width) + 'x' + Math.round(r.height) +
        ' src=' + src.slice(0, 60);
    } catch (e) { return '#' + idx + ' err=' + e; }
  }

  function videoTrace(tag) {
    try {
      var p = document.getElementById('movie_player');
      var vs = document.querySelectorAll('video');
      var parts = [];
      for (var i = 0; i < vs.length && i < 4; i++) parts.push(videoInfo(vs[i], i));
      var api = 'none';
      if (p) {
        api = 'id=' + (p.id || '-') +
          ' cts=' + (typeof p.getCurrentTime === 'function' ? Number(p.getCurrentTime()).toFixed(2) : 'na') +
          ' dur=' + (typeof p.getDuration === 'function' ? Number(p.getDuration()).toFixed(2) : 'na') +
          ' st=' + (typeof p.getPlayerState === 'function' ? p.getPlayerState() : 'na') +
          ' ad=' + (p.classList.contains('ad-showing') ? 1 : 0) +
          ' seekTo=' + (typeof p.seekTo === 'function' ? 1 : 0);
      }
      log('[trace ' + tag + '] path=' + location.pathname +
        ' n=' + vs.length +
        ' player{' + api + '}' +
        ' vids{' + parts.join(' | ') + '}');
    } catch (_) {}
  }

  function currentVideoId() {
    try {
      var u = new URL(location.href);
      if (u.pathname.indexOf('/shorts/') === 0) return u.pathname.split('/')[2] || '';
      return u.searchParams.get('v') || '';
    } catch (_) { return ''; }
  }

  /** The id of the short being watched, or '' — a short is not a video. */
  function shortsId() {
    var m = /^\/shorts\/([A-Za-z0-9_-]{5,})/.exec(location.pathname);
    return m ? m[1] : '';
  }

  /** Channel-page URL shapes: /@handle, /channel/ID, /c/name, /user/name. */
  function isChannelPage() {
    return /^\/(?:@|channel\/|c\/|user\/)/.test(location.pathname);
  }

  /**
   * The "You" tab's own page. It is not a channel and not browse chrome: its
   * header is the signed-in account, which the native You screen renders.
   */
  function isYouPage() {
    return /^\/feed\/you/.test(location.pathname);
  }

  /**
   * Which of our screens this document is.
   *
   * The host cannot tell from the video id alone: a channel page has no `v=`,
   * and the id is sticky, so a watch screen used to stay on top of a channel the
   * user had navigated to. This is the signal that takes it down.
   */
  function pageKind() {
    if (shortsId()) return 'shorts';
    if (/^\/watch/.test(location.pathname)) return 'watch';
    if (isChannelPage()) return 'channel';
    return 'browse';
  }

  /**
   * Whether the Short on screen is parked rather than playing.
   *
   * A swipe slides the carousel and moves the URL onto the next item, but the
   * handover only finishes while the document has a recent gesture of its own:
   * past that the player is left off the viewport, so the item that fills the
   * window shows a still frame and the touch that fixes it can come from
   * anywhere. There is no element to aim at while it is parked — the player's
   * own rect is the one that moved — which is why the host, not this side,
   * makes the touch.
   */
  function shortsParked() {
    if (!shortsId()) return false;
    var p = player();
    if (p && p.getPlayerState && p.getPlayerState() === 1) return false;
    var v = document.querySelector('video');
    if (!v) return false;
    var r = v.getBoundingClientRect();
    return r.bottom < 120 || r.top > window.innerHeight - 120;
  }

  /**
   * Whether the picture on a watch page has stopped and cannot come back.
   *
   * This is the shape the app used to die in: YouTube gives up on a stream
   * (its own "Something went wrong. Refresh or try again later.", which is a
   * rejected playback session rather than anything this side did), the player
   * goes to `unstarted`, and the `<video>` is parked wherever a player that
   * never started puts it — above the viewport, inside an `unstarted-mode`
   * player. The reason it never recovers on its own is the interesting part:
   * The engine will not let a document start playback until it has felt a real user
   * gesture, and the *replacement* document has felt nothing — so YouTube's own
   * "try again" (a reload) arrives with no activation and sits there, dead,
   * however many times it is pressed. Somewhere a real touch has to happen, and
   * only the host can make one. That is why this is a question the page answers
   * rather than a thing the page fixes.
   *
   * Two shapes are reported. The loud one is YouTube's own error card, or the
   * error code it was drawn from: the player has stopped for good and the card
   * is in the way. The quiet one is a picture that is simply not there — the
   * media is loaded, the player is unstarted, and the element is off the
   * viewport, so the screen is empty while nothing is buffering and nothing is
   * playing. `kind` is the page's own idea of which screen this is, so a Short,
   * a channel or a feed is never affected.
   *
   * A pause the host asked for is not a stall (`state.held`), and neither is an
   * advert's own churn.
   */
  function playbackStalled(v, p, kind) {
    if (kind !== 'watch' || !v || state.held || v.ended) return false;
    if (p && (p.classList.contains('ad-showing') ||
      p.classList.contains('ad-interrupting'))) return false;
    // YouTube has given up: it draws its own card, and only a fresh start moves
    // the player again. Present-but-empty is a template, not a message.
    var card = document.querySelector('yt-playability-error-supported-renderers');
    if (card && (card.offsetHeight > 0 || (card.textContent || '').trim())) return true;
    try {
      if (p && p.getVideoData && p.getVideoData().errorCode) return true;
    } catch (_) {}
    // The quiet one: media in hand, player unstarted, element parked off the
    // window. A real buffer is excluded — that one is still on its way.
    if (!v.paused) return false;
    if (!(v.duration > 0) || v.readyState < 2) return false;
    var st = p ? p.getPlayerState() : -1;
    if (st !== -1 && st !== 5) return false;
    var r = v.getBoundingClientRect();
    return !(r.bottom > 0 && r.top < window.innerHeight &&
      r.right > 0 && r.left < window.innerWidth);
  }

  // -------------------------------------------------------------------- owner

  /** The channel bar the watch page draws under its picture. */
  function channelBar() {
    return document.querySelector('yt-channel-bar-header-view-model') ||
      document.querySelector('yt-compact-channel-bar-view-model') ||
      document.querySelector('ytm-slim-video-information-renderer');
  }

  function subscribeButton() {
    return document.querySelector('yt-subscribe-button-view-model button') ||
      document.querySelector('button[aria-label^="Subscribe to" i]') ||
      document.querySelector('button[aria-label*="ubscribe" i]');
  }

  /** True when the page's own subscribe control is in its "subscribed" state. */
  function subscribedState() {
    var b = subscribeButton();
    if (!b) return false;
    var label = String(b.getAttribute('aria-label') || '').toLowerCase();
    var text = String(b.textContent || '').trim().toLowerCase();
    return /unsubscribe/.test(label) || text === 'subscribed' || /unsubscribe/.test(text);
  }

  /**
   * Who owns the video: name, subscriber count and avatar.
   *
   * All three come out of the channel bar's `aria-label` and its avatar image.
   * The old selectors (`#owner #channel-name a`) are legacy desktop markup the
   * mobile watch page no longer ships, which is why our panel used to show no
   * channel at all.
   */
  function owner() {
    var bar = channelBar();
    if (!bar) return null;
    var label = String(bar.getAttribute('aria-label') || '').trim();
    var name = label;
    var subs = '';
    var m = /^(.*?)\s+([\d.,]+[KMB]?)\s+subscribers?/i.exec(label);
    if (m) { name = m[1].trim(); subs = m[2]; }
    var img = bar.querySelector('img[src]');
    return {
      name: name,
      subscribers: subs,
      avatar: (img && img.getAttribute('src')) || '',
      subscribed: subscribedState(),
    };
  }

  /** The first control whose aria-label matches, scoped when a root is given. */
  function buttonByLabel(re, root) {
    var scope = root || document;
    var bs = scope.querySelectorAll('button[aria-label], [role="button"][aria-label]');
    for (var i = 0; i < bs.length; i++) {
      if (re.test(String(bs[i].getAttribute('aria-label') || ''))) return bs[i];
    }
    return null;
  }

  /** The watch page's own like / dislike / share / more controls. */
  function actionButtons(root) {
    var out = { like: null, dislike: null, share: null, more: null };
    var bs = (root || document).querySelectorAll('button[aria-label], [role="button"][aria-label]');
    for (var i = 0; i < bs.length; i++) {
      var b = bs[i];
      var l = String(b.getAttribute('aria-label') || '').toLowerCase();
      if (!out.like && /^(like this video|remove like|unlike)/.test(l)) out.like = b;
      else if (!out.dislike && /^(dislike this video|remove dislike)/.test(l)) out.dislike = b;
      else if (!out.share && /^share/.test(l)) out.share = b;
      else if (!out.more && /^(more actions|more)$/.test(l)) out.more = b;
    }
    return out;
  }

  function likeState() {
    var a = actionButtons();
    var l = a.like ? String(a.like.getAttribute('aria-label') || '').toLowerCase() : '';
    var d = a.dislike ? String(a.dislike.getAttribute('aria-label') || '').toLowerCase() : '';
    var count = 0;
    var m = /along with ([\d,]+)/.exec(l);
    if (m) count = parseInt(m[1].replace(/,/g, ''), 10) || 0;
    function on(b) {
      if (!b) return false;
      var cls = String(b.className || '');
      return b.getAttribute('aria-pressed') === 'true' ||
        /--toggled|--activated|--selected/.test(cls);
    }
    return {
      likes: count,
      liked: on(a.like) || /^(remove like|unlike)/.test(l),
      disliked: on(a.dislike) || /^remove dislike/.test(d),
    };
  }

  /**
   * The centre of a named control, in CSS px, for the host to tap for real.
   *
   * A JavaScript `.click()` is not a user gesture, so YouTube's handlers refuse
   * it — a trusted tap opens the comment sheet, `.click()` does nothing. The
   * measured rect therefore travels back to the host, which dispatches a real
   * touch through the engine. Returns "<x>,<y>,<innerWidth>", or ''.
   *
   * Everything is hidden with `visibility`, never `display`, so the rects are
   * still measurable while our own layer is the only thing on screen.
   */
  var TARGETS = {
    channel: function () { return channelBar(); },
    subscribe: function () { return subscribeButton(); },
    like: function () { return actionButtons().like; },
    dislike: function () { return actionButtons().dislike; },
    share: function () { return actionButtons().share; },
    more: function () { return actionButtons().more; },
    'ad-skip': function () { return adSkipButton(); },
    'shorts-channel': function () {
      return document.querySelector('yt-reel-channel-bar-view-model a') ||
        document.querySelector('yt-reel-channel-bar-view-model');
    },
    'shorts-subscribe': function () {
      return document.querySelector(
        'yt-reel-channel-bar-view-model yt-subscribe-button-view-model button'
      ) || subscribeButton();
    },
    'shorts-comments': function () {
      var rail = document.querySelector('reel-action-bar-view-model');
      return buttonByLabel(/^comments?\b|open comments/i, rail || document);
    },
  };

  function rectOf(el) {
    if (!el) return '';
    var r = el.getBoundingClientRect();
    if (!r.width || !r.height) return '';
    return Math.round(r.left + r.width / 2) + ',' +
      Math.round(r.top + r.height / 2) + ',' + window.innerWidth;
  }

  var borrowed = null;
  var borrowTimer = 0;

  /** Put a borrowed control back where it came from. Safe to call any time. */
  function unborrow() {
    if (borrowTimer) { clearTimeout(borrowTimer); borrowTimer = 0; }
    var b = borrowed;
    borrowed = null;
    if (!b) return;
    try {
      if (b.next && b.next.parentNode === b.parent) b.parent.insertBefore(b.el, b.next);
      else b.parent.appendChild(b.el);
      b.el.style.pointerEvents = '';
    } catch (_) {}
    var host = document.getElementById('__wz_borrow');
    if (host && host.parentNode) host.parentNode.removeChild(host);
  }

  /**
   * The centre of a control, borrowed into the open when it cannot be reached
   * where it lives.
   *
   * Our own layer stands exactly where YouTube's controls live: the watch page's
   * like / dislike / share row sits behind the native panel, and `wz-channel`
   * hides the channel header. A tap aimed at the control's real position
   * therefore lands on whatever is painted over it — the "ambient topbar", the
   * panel — and is lost. `visibility:hidden` controls are not hit-testable at
   * all. JavaScript `.click()` is refused by YouTube (it is not a user gesture),
   * so the control itself is moved into an invisible fixed host for the second it
   * takes the host to aim and tap, then moved back untouched.
   *
   * `opacity:0` is the one state that is invisible *and* still hit-testable; the
   * host takes no pointer events of its own, so nothing else is blocked.
   */
  function aimedAt(el) {
    if (!el) return '';
    var r = el.getBoundingClientRect();
    var top = document.elementFromPoint(
      Math.round(r.left + r.width / 2), Math.round(r.top + r.height / 2));
    if (r.width && r.height && top && (top === el || el.contains(top))) {
      return rectOf(el);
    }
    unborrow();
    var host = document.createElement('div');
    host.id = '__wz_borrow';
    host.setAttribute('aria-hidden', 'true');
    host.style.cssText = 'position:fixed;left:0;top:0;width:' + window.innerWidth +
      'px;height:120px;opacity:0;pointer-events:none;z-index:2147483647;';
    borrowed = { el: el, parent: el.parentNode, next: el.nextSibling };
    el.style.pointerEvents = 'auto';
    host.appendChild(el);
    document.body.appendChild(host);
    var out = rectOf(el);
    if (!out) { unborrow(); return ''; }
    // The host taps within a few milliseconds; this is only a safety net for a
    // control left out of place by a document that changed under us.
    borrowTimer = setTimeout(unborrow, 1500);
    return out;
  }

  function targetRect(name) {
    var pick = TARGETS[String(name)];
    return pick ? aimedAt(pick()) : '';
  }

  /**
   * Everything the native channel screen needs from the page's own header.
   *
   * Only leaf nodes count. The mobile header nests each metadata row inside
   * itself (the "@handle" span contains a span, `...more` repeats three times),
   * so walking every node double-counts. The header also has no subscriber row
   * — m.youtube.com shows "@handle" and "N videos" — so `subscribers` stays ''
   * unless a leaf actually carries one (`yt-attribution-view-model` is NO good:
   * the only one on a channel page is the description attribution).
   */
  /**
   * `ytInitialData`'s own copy of the channel header.
   *
   * The DOM copy is not always complete: the avatar `<img>` is filled in by the
   * page's lazy loader once the header is on screen, and `wz-channel` hides it,
   * which leaves an empty `src` forever. The data model has the same URL from the
   * start, so it is the fallback for every field the DOM did not give.
   */
  function headerModel() {
    try {
      var r = window.ytInitialData && window.ytInitialData.header &&
        window.ytInitialData.header.pageHeaderRenderer;
      var c = r && r.content;
      return (c && c.pageHeaderViewModel) || null;
    } catch (_) { return null; }
  }

  /**
   * The header both the channel page and `/feed/you` draw. The two pages carry
   * the same `yt-page-header-*` markup — only the metadata differs (a channel
   * shows "@handle / N videos", the You page shows just the account name and
   * avatar) — so one scrape serves both and each caller gates the URL shape.
   */
  function pageHeaderInfo() {
    var root = document.querySelector('yt-page-header-renderer') ||
      document.querySelector('yt-page-header-portal') || document;
    var h1 = root.querySelector('h1.dynamicTextViewModelH1') || root.querySelector('h1');
    var name = ((h1 && (h1.getAttribute('aria-label') || h1.textContent)) || '').trim();
    name = name.replace(/,\s*verified\s*$/i, '').trim();
    var handle = '';
    var videos = '';
    var subscribers = '';
    var seen = {};
    var leaves = root.querySelectorAll('span, h2, h3');
    for (var i = 0; i < leaves.length; i++) {
      var el = leaves[i];
      if (el.children.length) continue;
      var t = (el.textContent || '').trim();
      if (!t || seen[t]) continue;
      seen[t] = 1;
      if (!handle && t.charAt(0) === '@') handle = t;
      else if (!videos && /^(?:\d[\d.,]*|[A-Za-z]+)\s+videos?$/i.test(t)) videos = t;
      else if (!subscribers && /subscribers?$/i.test(t)) subscribers = t;
    }
    if (!handle) {
      var a = root.querySelector('a[href^="/@"]');
      if (a) handle = String(a.getAttribute('href') || '').replace(/^\//, '');
    }
    var img = root.querySelector('yt-avatar-shape img[src]') ||
      root.querySelector('img[src*="yt3"]');
    var avatar = (img && img.getAttribute('src')) || '';
    // The data model fills in whatever the hidden header could not, and its
    // avatar list runs smallest first (s72, s120, s160), so the last is sharpest.
    var m = headerModel();
    if (m) {
      try {
        if (!name) name = String(dig(m, 'title', 'dynamicTextViewModel', 'text', 'content') || '').trim();
      } catch (_) {}
      try {
        var rows = dig(m, 'metadata', 'contentMetadataViewModel', 'metadataRows') || [];
        for (var ri = 0; ri < rows.length; ri++) {
          var parts = rows[ri].metadataParts || [];
          for (var pi = 0; pi < parts.length; pi++) {
            var ct = String(dig(parts[pi], 'text', 'content') || '').trim();
            if (!ct || seen[ct]) continue;
            seen[ct] = 1;
            if (!handle && ct.charAt(0) === '@') handle = ct;
            else if (!videos && /^(?:\d[\d.,]*|[A-Za-z]+)\s+videos?$/i.test(ct)) videos = ct;
            else if (!subscribers && /subscribers?$/i.test(ct)) subscribers = ct;
          }
        }
      } catch (_) {}
      if (!avatar) {
        try {
          var srcs = dig(m, 'image', 'decoratedAvatarViewModel', 'avatar',
            'avatarViewModel', 'image', 'sources') || [];
          if (srcs.length) avatar = String(srcs[srcs.length - 1].url || '');
        } catch (_) {}
      }
    }
    return {
      name: name,
      handle: handle,
      subscribers: subscribers,
      videos: videos,
      avatar: avatar,
      subscribed: subscribedState(),
    };
  }

  function channelPageInfo() {
    return isChannelPage() ? pageHeaderInfo() : null;
  }

  /** The signed-in account's own header, for the native You screen. */
  function youPageInfo() {
    return isYouPage() ? pageHeaderInfo() : null;
  }

  // ----------------------------------------------------------------- accounts

  /**
   * The accounts Google is already signed in with, read off its own chooser.
   *
   * Nothing is taken from the cookie jar: Google rotates its session cookies
   * every few minutes and keeps a good part of the account state outside them,
   * so a copy of the jar would be wrong within the half hour. The chooser is
   * the one page where Google itself lists the accounts, and it is the page
   * that knows which one is current, so the rows are read here and the host
   * draws them natively. Switching is a *real touch* on Google's own row (see
   * the host's `tapAt`), because the switch is Google's own POST with its own
   * token — not something this side can forge.
   *
   * Each row carries the centre of its own rect in CSS pixels, which is what
   * the host needs to place that touch.
   *
   * "Use another account" is deliberately not scraped: adding one is our own
   * row, which loads Google's sign-in form directly, so there is no reason to
   * depend on Google keeping that row where it is.
   */
  function accountsInfo() {
    var rows = [];
    var cards = document.querySelectorAll('[data-identifier]');
    for (var i = 0; i < cards.length; i++) {
      var el = cards[i];
      var email = String(el.getAttribute('data-identifier') || '');
      if (!email) continue;
      var label = el.querySelector('[jsname="V1ur5d"]') || el.querySelector('[data-email]');
      var img = el.querySelector('img[src]');
      var r = el.getBoundingClientRect();
      rows.push({
        name: ((label && label.textContent) || email).trim(),
        email: email,
        avatar: (img && img.getAttribute('src')) || '',
        x: r.left + r.width / 2,
        y: r.top + r.height / 2,
        cssWidth: window.innerWidth || 0,
      });
    }
    return rows;
  }

  var lastAccounts = '';

  /**
   * Posts the account rows whenever they change.
   *
   * Polled rather than reported once: Google renders the chooser after its own
   * bootstrap, so the first look is usually an empty document. The signature
   * check is what keeps the poll quiet — it only speaks when a row appears,
   * moves or goes away.
   */
  function reportAccounts() {
    var rows = accountsInfo();
    var signature = JSON.stringify(rows);
    if (signature === lastAccounts) return;
    lastAccounts = signature;
    post({ type: 'accounts', rows: rows });
  }

  /**
   * A nested value, or undefined, without a try/catch at every step.
   *
   * The header model is deep and every level is optional, depending on which
   * shape of channel page it is.
   */
  function dig(o) {
    for (var i = 1; i < arguments.length && o != null; i++) o = o[arguments[i]];
    return o;
  }

  /** Everything the native short screen needs: title, channel, subscribe. */
  function shortsInfo() {
    if (!shortsId()) return null;
    var bar = document.querySelector('yt-reel-channel-bar-view-model');
    var titleEl = document.querySelector('yt-shorts-video-title-view-model');
    var label = bar ? bar.querySelector('yt-core-attributed-string, span') : null;
    var img = bar ? bar.querySelector('img[src]') : null;
    return {
      videoId: shortsId(),
      title: ((titleEl && titleEl.textContent) || '').trim(),
      channel: ((label && label.textContent) || '').trim(),
      avatar: (img && img.getAttribute('src')) || '',
      subscribed: subscribedState(),
    };
  }

  function title() {
    var el = document.querySelector(
      'h1.ytd-watch-metadata yt-formatted-string, #title h1, .ytp-title-link, ' +
      'ytm-slim-video-information-renderer h2, h2.slim-video-information-title'
    );
    var t = ((el && el.textContent) || document.title || '').trim();
    return t.replace(/\s*-\s*YouTube\s*$/, '');
  }

  function channel() {
    var el = document.querySelector(
      'ytm-slim-video-information-renderer a.yt-core-attributed-string--link-inherit-color, ' +
      '#owner #channel-name a, ytd-channel-name a'
    );
    return ((el && el.textContent) || '').trim();
  }

  function player() {
    return document.getElementById('movie_player');
  }

  /**
   * Starting playback is not `video.play()`.
   *
   * The element is fed by MSE, and YouTube's player ignores a bare element play
   * — it sits at `paused` with the stream buffered and never advances, because
   * the player's own state machine was never told. Its wrapper moves that state
   * machine, so the wrapper is asked first; the element is the fallback for a
   * page that has a video but no player yet. Both are silent on failure: a
   * `play()` without a user gesture rejects, and the host is the one that knows
   * how to fix that (it sends the page a real touch).
   */
  function startPlay() {
    var p = player();
    if (p && typeof p.playVideo === 'function') {
      try { p.playVideo(); } catch (_) {}
    }
    var v = video();
    if (!v || !v.paused) return;
    try {
      var out = v.play();
      if (out && out.catch) out.catch(function () {});
    } catch (_) {}
  }

  function stopPlay() {
    var p = player();
    if (p && typeof p.pauseVideo === 'function') {
      try { p.pauseVideo(); } catch (_) {}
    }
    var v = video();
    if (v) { try { v.pause(); } catch (_) {} }
  }

  // --------------------------------------------------------- visibility spoof

  function spoofVisibility() {
    try {
      Object.defineProperty(document, 'visibilityState', {
        configurable: true, get: function () { return 'visible'; },
      });
      Object.defineProperty(document, 'hidden', {
        configurable: true, get: function () { return false; },
      });
      Object.defineProperty(document, 'webkitVisibilityState', {
        configurable: true, get: function () { return 'visible'; },
      });
      Object.defineProperty(document, 'webkitHidden', {
        configurable: true, get: function () { return false; },
      });
      document.hasFocus = function () { return true; };
      window.addEventListener('visibilitychange', function (e) {
        e.stopImmediatePropagation();
      }, true);
      window.addEventListener('blur', function (e) { e.stopImmediatePropagation(); }, true);
    } catch (_) {}
  }

  // ----------------------------------------------------------------- cosmesis

  var CSS = [
    'html,body,ytm-app{background:#0B0B0F !important}',
    '.wz-hidden{display:none !important}',

    /* BROWSE — our chrome replaces YouTube's. */
    'html.wz-browse ytm-header-bar,html.wz-browse #header-bar,',
    'html.wz-browse ytm-mobile-topbar-renderer,html.wz-browse ytm-pivot-bar-renderer,',
    'html.wz-browse ytm-bottom-navigation,html.wz-browse ytm-masthead,',
    'html.wz-browse .mobile-topbar-header{display:none !important}',
    'html.wz-browse body{padding-bottom:80px !important}',
    /* BROWSE — community photo/text posts interleaved into the Home feed.
       The mobile web response carries a backstagePostThreadRenderer rich
       section (an image carousel or text post) that neither the YouTube app
       nor the Chrome mobile web feed shows for the same account; it is not a
       playable video and this shell has no post screen. Drop the whole section
       in every browse surface except a channel's own Posts tab, where the user
       went looking for them. */
    'html.wz-browse:not(.wz-channel) ytm-rich-section-renderer:has(ytm-backstage-post-thread-renderer),',
    'html.wz-browse:not(.wz-channel) ytm-rich-item-renderer:has(ytm-backstage-post-thread-renderer),',
    'html.wz-browse:not(.wz-channel) ytm-backstage-post-thread-renderer,',
    'html.wz-browse:not(.wz-channel) ytm-backstage-post-renderer',
    '{display:none !important}',

    /* One advert we can do without. The Library screen opens on the page header
       for the signed-in channel, and beside "View channel" YouTube puts a "Get
       Premium" button — a subscription this app cannot sell, in the place the
       eye goes first. It goes; the header and the channel button stay. */
    'html.wz-browse yt-flexible-actions-view-model a[href="/premium"],',
    'html.wz-browse yt-page-header-view-model a[href="/premium"]',
    '{display:none !important}',

    /* SHORTS — the page's own vertical player, edge to edge.
       A short is not a video on this screen: it has its own player, its own
       action rail and its own gestures, and re-hosting it in WATCH would show
       it as a letterboxed 16:9 video. So BROWSE simply gives it the whole
       screen and our chrome gets out of the way. */
    'html.wz-shorts ytm-header-bar,html.wz-shorts #header-bar,',
    'html.wz-shorts ytm-mobile-topbar-renderer,html.wz-shorts ytm-pivot-bar-renderer,',
    'html.wz-shorts ytm-bottom-navigation,html.wz-shorts ytm-masthead,',
    'html.wz-shorts yt-top-bar-view-model,html.wz-shorts ytm-home-logo',
    '{display:none !important}',
    'html.wz-shorts body{padding-bottom:0 !important}',
    /* The rail itself is YouTube's, and it is kept for that reason: like,
       comment, save, share and remix all behave exactly as they do in the app
       because it is the app's own component. Only its colour changes. */
    'html.wz-shorts reel-action-bar-view-model{color:#F2F2F5 !important}',

    /* COMMENTS — YouTube's own sheet, promoted to a screen.
       This is the real comment UI: post, like, dislike, replies, sorting. The
       mobile page renders it as a 60% bottom sheet; lifting it to the viewport
       is the whole trick, and it keeps every behaviour YouTube's own code
       wired (a rewrite would lose them). */
    'html.wz-comments ytm-engagement-panel-section-list-renderer.engagement-panel-comments-section{',
    '  position:fixed !important;inset:0 !important;width:100% !important;height:100% !important;',
    '  max-height:none !important;border-radius:0 !important;background:#0B0B0F !important;',
    '  z-index:2147483000 !important}',

    /* WATCH — the page becomes the video and nothing else.
       The host never shrinks the view to the picture: YouTube's watch page
       pauses playback when its viewport collapses under ~260 CSS px, which is
       exactly what a 16:9 window would give it. So the engine keeps the whole
       window, the player is letterboxed here to 16:9 of the width at the top,
       and everything the page would have drawn beneath the picture — metadata,
       ads, comments, related — is hidden: partly by the rule below, partly by
       applyDisplayMode()'s walk-up, which tags what it hides with `.wz-hidden`
       so leaving WATCH restores the page. Our own panel is what fills that
       strip, and it paints itself. */
    'html.wz-watch #movie_player{position:fixed !important;top:0 !important;left:0 !important;',
    '  width:100vw !important;height:56.25vw !important;max-height:100vh !important;',
    '  z-index:2147483000 !important}',
    'html.wz-watch,html.wz-watch body{overflow:hidden !important;margin:0 !important;',
    '  padding:0 !important}',
    'html.wz-watch ytm-header-bar,html.wz-watch ytm-pivot-bar-renderer,',
    'html.wz-watch ytm-bottom-navigation,html.wz-watch ytm-mobile-topbar-renderer,',
    'html.wz-watch ytm-masthead{display:none !important}',
    /* The watch page keeps its own copy of everything under the picture: the
       metadata, the ad rail, the up-next list. We draw all of that natively, so
       the original goes — hidden rather than display:none, because the rail is
       lazy and fills itself only while it still has a layout. */
    'html.wz-watch div.watch-below-the-player{visibility:hidden !important}',

    /* FULLSCREEN — the same page, with the box opened out to the window.
       Inline WATCH is a 16:9 strip at the top of a portrait window, which is
       what the strip the panel sits under has to be. Fullscreen is the whole
       window, and the picture's shape decides what "whole window" means: a
       landscape video lies down (the host asks for a landscape window) and a
       portrait video stands up (the host keeps the window portrait). So the
       player is stretched to the viewport and the <video> inside is
       contain-fitted — the picture ends up as large as the window allows and
       any bars come from the video's own aspect, never from a box we imposed
       on it. This is what fixes the two black pillars a portrait video used to
       get: they were the 16:9 box, not the video. */
    'html.wz-watch.wz-full #movie_player{width:100vw !important;height:100vh !important;',
    '  max-height:none !important}',
    /* The <video> is NOT given a size here. YouTube sizes it itself, and it does
       it correctly: for a portrait frame in the now-portrait player it writes
       inline width/height/left/top that already fill the window to the video's
       own aspect. A `height:100%` on this element resolves against
       `.html5-video-container`, whose height is 0, and collapses the picture to
       nothing — a black screen. Only the fit is ours to insist on, so the
       picture is never cropped by a `cover` YouTube may have left on it. */
    'html.wz-watch.wz-full #movie_player video{object-fit:contain !important}',

    /* HEALING — our own recovery, with YouTube's card out of the way.
       When playback dies the page draws "Something went wrong. Refresh or try
       again later." and its own button says the one thing that cannot work: a
       reload arrives without activation, so the player it rebuilds can never
       start. The host revives the picture itself (a real touch, a re-cue, at
       last a fresh document), and while it is doing that the card is hidden so
       the user sees a player coming back rather than a wall. If every step in
       the ladder fails the class comes off and YouTube's card is left alone,
       because a message is better than a black rectangle. */
    'html.wz-heal yt-playability-error-supported-renderers,',
    'html.wz-heal .ytp-error{display:none !important}',

    /* MINI — the player we already have, pinned to a corner.
       Mobile YouTube has no floating miniplayer element to restyle, so the only
       miniplayer that can exist is the one pinned here. The watch page keeps its
       player in a sticky container (#player-container-id) that holds the very
       same <video> that was playing a moment ago, so MINI pins that container,
       hides the slot it came from, and lets the page's own rail scroll behind
       it. Nothing is navigated and nothing is reloaded, which is the whole
       reason playback survives the tap. */
    'html.wz-mini ytm-header-bar,html.wz-mini #header-bar,',
    'html.wz-mini ytm-mobile-topbar-renderer,html.wz-mini ytm-pivot-bar-renderer,',
    'html.wz-mini ytm-bottom-navigation,html.wz-mini ytm-masthead,',
    'html.wz-mini .mobile-topbar-header{display:none !important}',
    /* MINI — YouTube's related-filter chip bar (All / From <video> / Related /
       For you) has no place in the mini rail: it would sit mid-feed and its
       row steals height from the related cards. Hide it. */
    'html.wz-mini ytm-chip-cloud-renderer,html.wz-mini yt-related-chip-cloud-renderer,',
    'html.wz-mini ytm-related-chip-cloud-renderer,html.wz-mini ytm-feed-filter-chip-bar-renderer,',
    'html.wz-mini yt-chip-cloud-bar-renderer,html.wz-mini .chip-bar{display:none !important}',
    'html.wz-mini #player-container-id{position:fixed !important;left:auto !important;',
    '  right:10px !important;top:auto !important;bottom:10px !important;',
    '  width:61vw !important;height:34.3125vw !important;z-index:2100 !important;',
    '  background:#000 !important;border-radius:14px !important;overflow:hidden !important;',
    '  box-shadow:0 12px 30px rgba(0,0,0,.65) !important}',
    'html.wz-mini #player-container-id #player,html.wz-mini #player-container-id #movie_player,',
    'html.wz-mini #player-container-id .html5-video-container{',
    '  position:absolute !important;left:0 !important;top:0 !important;',
    '  right:0 !important;bottom:0 !important;',
    '  width:auto !important;height:auto !important;',
    '  max-width:100% !important;max-height:100% !important}',
    'html.wz-mini #player-container-id video{',
    '  position:absolute !important;left:0 !important;top:0 !important;',
    '  width:100% !important;height:100% !important;object-fit:contain !important}',
    'html.wz-mini #player-thumbnail-overlay,html.wz-mini ytm-cinematic-container-renderer,',
    'html.wz-mini .below-the-player-cinematic-container,',
    'html.wz-mini ytm-watch .player-size,html.wz-mini ytm-watch .player-placeholder',
    '{display:none !important}',
    'html.wz-mini .related-items-container{padding-bottom:150px !important}',
    'html.wz-mini #wz-toast{bottom:156px !important}',
    /* Audio only has no picture to show; the box stays, as a labelled tap target
       back to the video, rather than a black rectangle over the rail. */
    'html.wz-mini.wz-audio #player-container-id::after{content:"Audio only";',
    '  position:absolute !important;inset:0 !important;display:flex !important;',
    '  align-items:center !important;justify-content:center !important;',
    '  color:#8A8A96 !important;font:500 13px system-ui,sans-serif !important}',

    /* AUDIO — the picture goes, the sound never does. */
    'html.wz-audio #movie_player video,html.wz-audio video{opacity:0 !important}',
    'html.wz-audio #movie_player,html.wz-audio ytd-player{background:#0B0B0F !important}',

    /* WATCH with our own controls — YouTube's bar, its gradients, its big centre
       play button and every one of its overlays go, so the only thing drawn on
       the picture is ours. */
    'html.wz-native .ytp-chrome-bottom,html.wz-native .ytp-chrome-top,',
    'html.wz-native .ytp-gradient-bottom,html.wz-native .ytp-gradient-top,',
    'html.wz-native .ytp-pause-overlay,html.wz-native .ytp-ce-element,',
    'html.wz-native .ytp-endscreen-content,html.wz-native .ytp-suggested-action,',
    'html.wz-native .ytp-ad-overlay-container,html.wz-native .ytp-caption-window-container',
    '{opacity:0 !important;pointer-events:none !important}',
    /* ...except the centre of the picture. YouTube's big play button goes
       invisible too, but it must stay tappable AND its poster must stay on
       screen: with the overlay hidden the player is a black rectangle before
       the first play, which reads as broken. Only the button itself is
       transparent, so what the user sees is the video's own thumbnail. */
    'html.wz-native .ytp-cued-thumbnail-overlay{opacity:1 !important}',
    'html.wz-native .ytp-large-play-button{opacity:0 !important;pointer-events:auto !important}',

    /* CHANNEL — YouTube's header is replaced by ours, its tab row is kept.
       Only `yt-page-header-renderer` goes: our native screen draws the avatar,
       the name and the Subscribe pill instead. The tab row below it STAYS and is
       only recoloured — it is already a working control that switches tabs on a
       real touch, so re-drawing it natively would buy nothing but a broken tab
       strip. The 48px spacer `ytm-app` reserves for the topbar (which this page
       does not render) is dropped so the tabs sit right under our header. */
    'html.wz-channel ytm-app{padding-top:0 !important}',
    'html.wz-channel yt-page-header-renderer{display:none !important}',
    'html.wz-channel .ytTabShapeTab{color:#9A9AA5 !important}',
    'html.wz-channel yt-tab-shape[aria-selected="true"] .ytTabShapeTab{color:#F2F2F5 !important}',
    'html.wz-channel .ytTabShapeTabBarSelected{background:#FF2B4E !important;height:2px !important}',

    /* A little polish on the surfaces we keep. */
    '.wz-ryd{margin-left:6px;font-size:1.3rem;font-weight:500;opacity:.9}',
    '#wz-toast{position:fixed;left:50%;bottom:96px;transform:translateX(-50%);',
    '  background:rgba(21,21,27,.96);color:#F2F2F5;border:1px solid #26262F;',
    '  border-radius:999px;padding:10px 18px;font:500 14px system-ui,sans-serif;',
    '  z-index:2147483647;pointer-events:none;opacity:0;transition:opacity .18s}',
    '#wz-toast.wz-show{opacity:1}',
  ].join('');

  function installStyle() {
    if (document.getElementById('wz-style')) return;
    var s = document.createElement('style');
    s.id = 'wz-style';
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  function installShortsStyle() {
    var s = document.getElementById('wz-shorts-style');
    if (state.hideShorts) {
      if (s) return;
      s = document.createElement('style');
      s.id = 'wz-shorts-style';
      s.textContent = [
        'ytd-reel-shelf-renderer,ytd-rich-shelf-renderer[is-shorts],',
        'ytm-shorts-lockup-view-model,ytm-shorts-shelf-renderer,',
        'ytd-guide-entry-renderer a[title="Shorts"],',
        'ytd-mini-guide-entry-renderer[aria-label="Shorts"],',
        'ytm-pivot-bar-item-renderer:has(a[href="/shorts"])',
        '{display:none !important}',
      ].join('');
      (document.head || document.documentElement).appendChild(s);
    } else if (s) {
      s.remove();
    }
  }

  function toast(text) {
    if (!document.body) return;
    var el = document.getElementById('wz-toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'wz-toast';
      document.body.appendChild(el);
    }
    el.textContent = text;
    el.classList.add('wz-show');
    clearTimeout(el.__wzT);
    el.__wzT = setTimeout(function () { el.classList.remove('wz-show'); }, 1400);
  }

  // -------------------------------------------------------------- audio only

  function applyAudioOnly() {
    document.documentElement.classList.toggle('wz-audio', !!(state.audioOnly || state.bgAudioOnly));
  }

  // ------------------------------------------------------------ display mode

  /**
   * One page, four costumes, one class change.
   *
   * WATCH and MINI additionally hide every sibling of the branch that contains
   * the player, so the page shows the video and nothing else — the metadata,
   * comments and related rail are ours to draw. The walk-up is defensive
   * because YouTube reshuffles this tree regularly; the worst case is that a
   * sibling stays visible, never a blank page.
   */
  function applyDisplayMode() {
    var root = document.documentElement;
    root.classList.toggle('wz-browse', state.mode === 'BROWSE');
    root.classList.toggle('wz-shorts', !!shortsId());
    root.classList.toggle('wz-watch', state.mode === 'WATCH');
    root.classList.toggle('wz-mini', state.mode === 'MINI');
    // Fullscreen is WATCH with the box opened out to the whole window. It is a
    // separate class rather than a separate mode because the page is otherwise
    // identical, and the host owns every control in both.
    root.classList.toggle('wz-full', !!state.full && state.mode === 'WATCH');
    root.classList.toggle('wz-audio', state.mode === 'AUDIO' || state.audioOnly || state.bgAudioOnly);
    // The channel screen is our chrome over the page's grid, so the page's own
    // header row goes and its tab row stays.
    root.classList.toggle('wz-channel', isChannelPage());
    // Our transport replaces YouTube's only on the watch screen, and only when
    // the user has kept the premium chrome on.
    root.classList.toggle(
      'wz-native',
      (state.mode === 'WATCH' || state.mode === 'MINI') && state.nativeControls
    );
    try {
      var pl = player();
      if (!pl) return;
      var host = pl;
      while (host.parentElement && host.parentElement.children.length < 2) host = host.parentElement;
      var parent = host.parentElement;
      if (!parent) return;
      // Only WATCH is the player alone. MINI keeps the feed visible — it is
      // the page's own floating miniplayer that gets restyled.
      var isolate = state.mode === 'WATCH';
      Array.prototype.forEach.call(parent.children, function (c) {
        if (c === host) c.classList.remove('wz-hidden');
        else c.classList.toggle('wz-hidden', isolate);
      });
    } catch (_) {}
  }

  // ------------------------------------------------------------ SponsorBlock

  function sponsorTick() {
    if (!state.sponsorBlock || !state.sponsorSegments.length) return;
    var v = video();
    if (!v) return;
    var now = v.currentTime;
    for (var i = 0; i < state.sponsorSegments.length; i++) {
      var seg = state.sponsorSegments[i];
      if (now >= seg.start - 0.35 && now < seg.end - 0.5) {
        if (i === state.lastSegmentIdx) return;
        state.lastSegmentIdx = i;
        try { v.currentTime = seg.end; } catch (_) {}
        toast('Skipped ' + String(seg.category || 'segment').replace(/_/g, ' '));
        post({ type: 'sponsor-skip', category: seg.category });
        return;
      }
    }
  }

  // --------------------------------------------------------------- ad skip

  function isAdElement(p) {
    if (!p) return false;
    if (p.classList.contains('ad-showing') ||
      p.classList.contains('ad-interrupting')) return true;
    var o = p.querySelector('.ytp-ad-player-overlay, .ytp-ad-player-overlay-layout, ' +
      '.ytp-ad-text-overlay');
    if (o && o.offsetHeight > 0) return true;
    return !!skipButton();
  }

  /*
   * Only the skip button is pressed. Seeking the ad clip to its end used to be
   * the fallback, but on the mobile player that leaves the ad module wedged:
   * the clip stops at its last frame with `ad-showing` still on the player, the
   * real video never starts, and the ad overlay never clears.
   */
  /** The visible "Skip ad" control, whatever class name this build gave it. */
  function adSkipButton() {
    var p = player();
    return (p && p.querySelector(
      '.ytp-ad-skip-button, .ytp-ad-skip-button-modern, .ytp-skip-ad-button, ' +
      '.ytp-ad-skip-button-container button, button[class*="skip-ad"]'
    )) || skipButton();
  }

  function adAutoSkip() {
    if (!state.adSkip) return;
    var p = player();
    if (!p || !isAdElement(p)) return;
    var btn = adSkipButton();
    if (btn) { try { btn.click(); } catch (_) {} }
  }

  /** Any visible button whose label says "skip", whatever YouTube named it. */
  function skipButton() {
    var btns = document.querySelectorAll('button, [role="button"]');
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      if (b.offsetParent === null) continue;
      var text = String(b.textContent || '').trim();
      var label = String(b.getAttribute('aria-label') || '');
      var cls = String(b.className || '');
      if (/\bskip\b/i.test(text) || /\bskip\b/i.test(label) || /skip-ad/i.test(cls)) return b;
    }
    return null;
  }

  // ---------------------------------------------------- Return YouTube Dislike

  function injectDislike(votes) {
    if (!state.showDislikes || !votes) return;
    var id = currentVideoId();
    var btn = document.querySelector(
      'like-button-view-model + dislike-button-view-model button, ' +
      'dislike-button-view-model button, button[aria-label*="dislike" i]'
    );
    if (!btn) return;
    if (btn.getAttribute('data-wz-dislikes') === id) return;
    var badge = btn.querySelector('.wz-ryd');
    if (!badge) {
      badge = document.createElement('span');
      badge.className = 'wz-ryd';
      btn.appendChild(badge);
    }
    badge.textContent = Number(votes.dislikes).toLocaleString();
    try { btn.setAttribute('data-wz-dislikes', id); } catch (_) {}
  }

  // ------------------------------------------------------- player-side toggles

  /**
   * Which caption track to ask for.
   *
   * `getOption('captions', 'tracklist')` is the right source and the one the
   * player's own menu reads, but it only answers once a track has already been
   * selected — until then it is undefined, which is exactly the state we are in
   * the first time the user switches captions on. The video's own tracklist in
   * the player response is the fallback, and English is the last resort: a
   * wrong-but-real track is silence the user can see, an empty request is
   * nothing at all.
   */
  function captionLang() {
    var p = player();
    var list = null;
    if (p) { try { list = p.getOption('captions', 'tracklist'); } catch (_) {} }
    if (!list || !list.length) {
      var r = window.ytInitialPlayerResponse;
      var c = r && r.captions && r.captions.playerCaptionsTracklistRenderer;
      list = (c && c.captionTracks) || null;
    }
    if (!list || !list.length) return 'en';
    var first = null;
    for (var i = 0; i < list.length; i++) {
      var lc = String((list[i] || {}).languageCode || '');
      if (!lc) continue;
      if (!first) first = lc;
      if (/^en/i.test(lc)) return lc;
    }
    return first || 'en';
  }

  /**
   * Captions on/off.
   *
   * Phone YouTube builds no subtitles button at this width — the player drops
   * into `ytp-xsmall-width-mode` and its whole right-hand control cluster (CC,
   * settings, fullscreen) is never created — so the DOM button is only the
   * first half of the job. When it is missing the player API takes the
   * request: `setOption('captions','track', …)` is the same call the player's
   * own menu would make, `{}` means off, and it turns the cues on without
   * disturbing playback.
   */
  function setCaptions(on) {
    state.captions = !!on;
    var b = document.querySelector(
      '.ytp-subtitles-button, .ytp-cc-button, button[aria-label*="ubtitle" i]'
    );
    if (b) {
      var pressed = b.getAttribute('aria-pressed') === 'true' ||
        b.classList.contains('ytp-button-active') ||
        String(b.getAttribute('aria-label') || '').toLowerCase().indexOf('turn off') >= 0;
      if (pressed !== !!on) { try { b.click(); } catch (_) {} }
      return;
    }
    var p = player();
    if (!p || typeof p.setOption !== 'function') return;
    try {
      if (on) p.setOption('captions', 'track', { languageCode: captionLang() });
      else p.setOption('captions', 'track', {});
    } catch (_) {}
  }

  function toggleCaptions() { setCaptions(!state.captions); }

  function setSpeed(rate) {
    var v = video();
    if (!v) return;
    try { v.playbackRate = rate; state.speed = rate; } catch (_) {}
  }

  /**
   * YouTube's player API takes level names ('tiny', 'small', 'medium', 'large',
   * 'hd720' …), never pixel heights, and the set it accepts depends on the
   * video. The height is therefore resolved against the levels this video
   * actually offers; a height it does not offer is left alone rather than
   * guessed at. 0 is the user's "Auto", which is a level name in its own right.
   */
  function setQuality(height) {
    var p = player();
    if (!p) return;
    var level = '';
    if (!height) {
      level = 'auto';
    } else {
      var data = [];
      try { data = p.getAvailableQualityData() || []; } catch (_) {}
      var want = String(height);
      for (var i = 0; i < data.length; i++) {
        var q = data[i] || {};
        if (q.isPlayable === false) continue;
        if (String(q.qualityLabel || '').replace(/[^0-9]/g, '') === want) {
          level = q.quality;
          break;
        }
      }
      if (!level) return;
    }
    try {
      if (typeof p.setPlaybackQualityRange === 'function') p.setPlaybackQualityRange(level, level);
      else if (typeof p.setPlaybackQuality === 'function') p.setPlaybackQuality(level);
    } catch (_) {}
  }

  function applyPerVideo() {
    if (state.speed && state.speed !== 1) setSpeed(state.speed);
    if (state.captions) setCaptions(true);
    if (state.quality) setQuality(state.quality);
    applyAudioOnly();
    installShortsStyle();
    applyDisplayMode();
  }

  // ------------------------------------------------------------------ rail
  /**
   * The watch page's own recommendation rail, for our native "Up next" list.
   *
   * Fixed sub-element queries, not `innerText`: WATCH hides the rail, and text
   * of a node that is not being rendered has no line breaks left in it. Every
   * field is optional — a card with a title and an id is still useful.
   */
  function related() {
    var host = document.querySelector('ytm-single-column-watch-next-results-renderer') ||
      document.querySelector('ytm-item-section-renderer');
    if (!host) return [];
    var nodes = host.querySelectorAll('ytm-video-with-context-renderer, ytm-compact-video-renderer');
    var out = [];
    for (var i = 0; i < nodes.length && out.length < 20; i++) {
      var e = nodes[i];
      var a = e.querySelector('a[href*="/watch?v="]');
      if (!a) continue;
      var href = a.getAttribute('href') || '';
      var m = /[?&]v=([^&]+)/.exec(href);
      if (!m) continue;
      var id = m[1];
      if (id === currentVideoId()) continue;
      var head = e.querySelector('.media-item-headline, yt-formatted-string, h3, h2');
      var dur = e.querySelector('ytm-thumbnail-overlay-time-status-renderer');
      var bylines = e.querySelectorAll('.ytmBadgeAndBylineRendererItemByline, .yt-core-attributed-string');
      var parts = [];
      for (var b = 0; b < bylines.length; b++) {
        var t = (bylines[b].textContent || '').trim();
        if (t && parts.indexOf(t) < 0) parts.push(t);
      }
      // Channel first, then whatever YouTube prints beside it (views, age).
      var channel = parts.shift() || '';
      var meta = parts.join(' · ');
      out.push({
        id: id,
        title: ((head && head.textContent) || '').trim(),
        channel: channel,
        meta: meta,
        length: ((dur && dur.textContent) || '').trim(),
      });
    }
    return out;
  }

  function postRelated() {
    if (shortsId()) return;
    post({ type: 'related', videoId: currentVideoId(), items: related() });
  }

  /**
   * Open a video our native rail picked, without throwing the document away.
   *
   * `loadUrl` on the host is a new document: YouTube boots its whole watch page
   * again and a two-to-four second wait comes with it. The page already holds a
   * link to every row the rail shows — [related] reads the same nodes — and
   * clicking that link is an in-page navigation, so the document, its router and
   * its `<video>` all survive. That is what makes opening a related video feel
   * like the phone app rather than a web page.
   *
   * A synthetic click is untrusted, which is exactly right here: the engine gates
   * *activation* on a real gesture — the POST behind a like or a subscribe — but
   * an anchor's own navigation handler has no such check. Playback is a separate
   * problem and the host already solves it: it remembers the id and taps the
   * player itself once the page reports the new video.
   *
   * Returns 'spa' when a link was clicked, 'load' when the rail held none and
   * the document had to be navigated outright instead — the old behaviour, and
   * the only thing that works on a cold start or for a link from another app.
   */
  function openVideo(id) {
    if (!id) return 'none';
    // Only a watch document has a player worth keeping and a rail to hop
    // through. Everywhere else — a cold start on Home, a Shorts feed, a channel
    // page — the document is navigated outright, which is what this always did.
    if (!currentVideoId() || shortsId()) {
      location.href = withAccount('/watch?v=' + encodeURIComponent(id));
      return 'load';
    }
    var host = document.querySelector('ytm-single-column-watch-next-results-renderer') ||
      document.querySelector('ytm-item-section-renderer');
    if (host) {
      var links = host.querySelectorAll('a[href*="/watch?v="]');
      var pick = null;
      for (var i = 0; i < links.length; i++) {
        var m = /[?&]v=([^&]+)/.exec(links[i].getAttribute('href') || '');
        if (!m || m[1] !== id) continue;
        if (!pick) pick = links[i];
        // A row carries several links to the same video (thumbnail, title,
        // byline). Prefer one with a real box: that is the anchor a finger
        // would have landed on, and the one wired to the row's handler.
        if (links[i].getBoundingClientRect().width > 0) { pick = links[i]; break; }
      }
      if (pick) { pick.click(); return 'spa'; }
    }
    // Relative on purpose: it resolves against whatever YouTube origin the
    // document is on rather than assuming one.
    location.href = withAccount('/watch?v=' + encodeURIComponent(id));
    return 'load';
  }

  /**
   * Previous / next, on the page's own queue.
   *
   * The desktop selectors (`.ytp-next-button`, `.ytp-prev-button`) do not exist
   * on the mobile watch page — the two buttons shipped earlier were dead: a tap
   * returned false and nothing moved. The player element is the real surface:
   * `nextVideo()` walks the same queue the page is already autoplaying. The
   * mobile prev/next control is the fallback, and on a lone video "previous"
   * restarts the picture, which is what the phone app does.
   */
  function stepVideo(dir) {
    var p = document.querySelector('#movie_player');
    if (p) {
      try {
        if (dir > 0 && typeof p.nextVideo === 'function') {
          p.nextVideo();
          return true;
        }
        if (dir < 0 && typeof p.previousVideo === 'function') {
          p.previousVideo();
          return true;
        }
      } catch (_) {}
    }
    var btns = document.querySelectorAll('.player-middle-controls-prev-next-button');
    var b = dir > 0 ? btns[btns.length - 1] : btns[0];
    if (b && !/icon-disable/.test(b.className)) {
      b.click();
      return true;
    }
    var v = video();
    if (v) {
      v.currentTime = 0;
      return true;
    }
    return false;
  }

  // ----------------------------------------------------------------- commands

  function cmd(message) {
    // Google's own account pages are visited in this engine too, and none of
    // YouTube's treatment belongs on them: a `mode` would add a `wz-*` class to
    // a sign-in form. There is also no player to command there.
    if (!IS_YT) return '';
    var name = message && message.cmd;
    var arg = message ? message.arg : null;
    var v = video();
    if (name === 'seek' || name === 'seekBy' || name === 'play' || name === 'pause' ||
        name === 'playpause' || name === 'mode' || name === 'full' ||
        name === 'recue' || name === 'healing') {
      log('[cmd] ' + name + ' arg=' + JSON.stringify(arg) + ' v=' + (v ? v.currentTime.toFixed(2) : 'none'));
    }
    switch (name) {
      case 'mode':
        state.mode = String(arg || 'BROWSE').toUpperCase();
        applyDisplayMode();
        if (state.mode === 'WATCH') setTimeout(postRelated, 400);
        return true;
      case 'full':
        // The whole window, rather than the 16:9 inline box. The host sets this
        // on the way into and out of its fullscreen surface.
        state.full = !!arg;
        applyDisplayMode();
        return true;
      case 'settings': applySettings(arg); return true;
      case 'playpause':
        var wasPaused = !v || v.paused;
        if (wasPaused) { state.held = false; startPlay(); }
        else { state.held = true; stopPlay(); }
        return wasPaused;
      case 'play': state.held = false; startPlay(); return true;
      case 'pause': state.held = true; stopPlay(); return true;
      // A source the player can no longer play is not revived by `play()`: the
      // stream it is holding is the dead part, and loading the video again at
      // the same second builds a new one in the same document. This is the
      // page-side half of the host's recovery ladder; the gesture is the host's
      // and it follows in the next breath.
      case 'recue':
        var at = Math.max(0, Number(arg) || 0);
        var rec = player();
        if (rec && typeof rec.loadVideoById === 'function') {
          try {
            rec.loadVideoById({ videoId: currentVideoId(), startSeconds: at });
            return true;
          } catch (_) {}
        }
        return false;
      // YouTube's own "Something went wrong" card, out of the way while the
      // host is reviving the picture — and back if it cannot. See the CSS.
      case 'healing':
        document.documentElement.classList.toggle('wz-heal', !!arg);
        return true;
      case 'next': return stepVideo(1);
      case 'prev': return stepVideo(-1);
      case 'seek': {
        var seekTo = Math.max(0, Number(arg) || 0);
        if (v && isFinite(v.duration) && v.duration > 0) {
          seekTo = Math.min(seekTo, Math.max(0, v.duration - 0.05));
        }
        videoTrace('seek-pre target=' + seekTo.toFixed(2));
        if (v) v.currentTime = seekTo;
        videoTrace('seek-post target=' + seekTo.toFixed(2));
        setTimeout(function () { videoTrace('seek+400 target=' + seekTo.toFixed(2)); }, 400);
        setTimeout(function () { videoTrace('seek+1500 target=' + seekTo.toFixed(2)); }, 1500);
        return true;
      }
      case 'seekBy': {
        var byDelta = Number(arg) || 0;
        var byTo = v ? Math.max(0, v.currentTime + byDelta) : 0;
        if (v && isFinite(v.duration) && v.duration > 0) {
          byTo = Math.min(byTo, Math.max(0, v.duration - 0.05));
        }
        videoTrace('seekBy-pre delta=' + byDelta + ' target=' + byTo.toFixed(2));
        if (v) v.currentTime = byTo;
        videoTrace('seekBy-post target=' + byTo.toFixed(2));
        setTimeout(function () { videoTrace('seekBy+400 target=' + byTo.toFixed(2)); }, 400);
        setTimeout(function () { videoTrace('seekBy+1500 target=' + byTo.toFixed(2)); }, 1500);
        return true;
      }
      case 'speed': setSpeed(Number(arg) || 1); return true;
      case 'normalSpeed': setSpeed(1); return true;
      case 'faster': setSpeed(Math.min(4, round2((v ? v.playbackRate : 1) + 0.25))); return true;
      case 'slower': setSpeed(Math.max(0.25, round2((v ? v.playbackRate : 1) - 0.25))); return true;
      case 'quality': state.quality = Number(arg) || 0; setQuality(state.quality); return true;
      case 'audioOnly': state.audioOnly = !!arg; applyAudioOnly(); return true;
      case 'bgAudio': state.bgAudioOnly = !!arg; applyAudioOnly(); return true;
      case 'captions':
        if (typeof arg === 'boolean') setCaptions(arg); else toggleCaptions();
        return state.captions;
      case 'theater':
      case 'rotate': var sz = document.querySelector('.ytp-size-button'); if (sz) sz.click(); return !!sz;
      case 'fullscreen':
        var fs = document.querySelector('.ytp-fullscreen-button');
        if (fs) fs.click();
        return !!fs;
      case 'pip': return togglePip();
      case 'sponsor': state.sponsorSegments = Array.isArray(arg) ? arg : []; state.lastSegmentIdx = -1; return true;
      case 'dislikes': injectDislike(arg); return true;
      case 'related': postRelated(); return true;
      // "Where is this control, in CSS px?" — the host relays a real touch to
      // the answer, because a JavaScript `.click()` is not a user gesture and
      // YouTube's handlers refuse it.
      case 'target': return targetRect(String(arg || ''));
      // The same measurement, for the player itself, and it arms the mini-box
      // click guard in the same turn: the host's activation tap lands on the
      // very element whose click expands the box, so the guard has to be true
      // by then. Returns "<x>,<y>,<innerWidth>", or ''.
      case 'player':
        state.tapGuardUntil = Date.now() + TAP_GUARD_MS;
        var pv = document.getElementById('movie_player') || document.querySelector('video');
        return pv ? rectOf(pv) : '';
      // The rail's own navigation: click the page's link when it has one, so
      // the document survives; navigate outright when it does not. See openVideo.
      case 'open': return openVideo(String(arg || ''));
      case 'comments': return comments(String(arg || 'open'));
      case 'navigate': location.href = withAccount(String(arg)); return true;
      // A native filter choice: navigate to YouTube's own filtered results URL,
      // keeping the selected account in the address so the reload stays on it.
      case 'filter': {
        var filterUrl = String(arg || '');
        if (!filterUrl) return false;
        location.href = withAccount(filterUrl);
        return true;
      }
      case 'back': history.back(); return true;
      case 'forward': history.forward(); return true;
      case 'reload': location.reload(); return true;
      default: return null;
    }
  }

  function round2(n) { return Math.round(n * 100) / 100; }

  function togglePip() {
    var v = video();
    if (!v) return false;
    try {
      if (document.pictureInPictureElement) { document.exitPictureInPicture(); return false; }
      if (v.requestPictureInPicture) { v.requestPictureInPicture().catch(function () {}); return true; }
    } catch (_) {}
    return false;
  }

  function applySettings(s) {
    if (!s) return;
    if (typeof s.audioOnly === 'boolean') state.audioOnly = s.audioOnly;
    if (typeof s.audioOnlyInBackground === 'boolean') {
      state.audioOnlyInBackground = s.audioOnlyInBackground;
    }
    if (typeof s.premiumChrome === 'boolean') state.nativeControls = s.premiumChrome;
    if (typeof s.backgroundPlayback === 'boolean') state.backgroundPlayback = s.backgroundPlayback;
    if (typeof s.sponsorBlockEnabled === 'boolean') state.sponsorBlock = s.sponsorBlockEnabled;
    if (Array.isArray(s.sponsorCategories)) state.sponsorCategories = s.sponsorCategories;
    if (typeof s.showDislikes === 'boolean') state.showDislikes = s.showDislikes;
    if (typeof s.adAutoSkip === 'boolean') state.adSkip = s.adAutoSkip;
    if (typeof s.hideShorts === 'boolean') { state.hideShorts = s.hideShorts; installShortsStyle(); }
    if (typeof s.captionsEnabled === 'boolean') state.captions = s.captionsEnabled;
    if (typeof s.playbackSpeed === 'number') state.speed = s.playbackSpeed;
    if (typeof s.videoQuality === 'number') state.quality = s.videoQuality;
    applyAudioOnly();
    applyDisplayMode();
    // Re-apply the player-stateful ones lazily; the player may not exist yet.
    setSpeed(state.speed);
    setCaptions(state.captions);
    setQuality(state.quality);
  }

  // ---------------------------------------------------------------- comments

  /**
   * The comments screen is the page's own sheet, not a rebuild.
   *
   * m.youtube.com renders comments into `engagement-panel-comments-section`
   * and opens them from an entry point in the watch metadata. We promote that
   * sheet to the whole viewport (see the CSS) and click the entry point for the
   * user. Everything inside — posting, liking, replying, sorting — is YouTube's
   * own code, which is exactly the point: it behaves like the app because it is
   * the app's own component.
   *
   * The sheet's own X closes it, so a watcher reports that back to the host
   * instead of leaving the user on a browse page they did not ask for.
   */
  var ENTRY_SELECTOR = [
    'yt-video-metadata-carousel-view-model[aria-label="Comments"]',
    'yt-carousel-item-view-model[aria-label="Comments"]',
    'ytm-comments-entry-point-header-renderer',
    'yt-comments-entry-point-header-renderer',
    'ytm-comments-entry-point-teaser-renderer',
    'ytm-comment-teaser-carousel-item-view-model',
    'yt-comments-entry-point-teaser-view-model',
  ].join(',');

  function commentsPanel() {
    return document.querySelector(
      'ytm-engagement-panel-section-list-renderer.engagement-panel-comments-section'
    );
  }

  function panelShown(panel) {
    if (!panel) return false;
    var r = panel.getBoundingClientRect();
    return r.width > 2 && r.height > 2;
  }

  function commentsEntry() {
    var all = document.querySelectorAll(ENTRY_SELECTOR);
    for (var i = 0; i < all.length; i++) {
      var r = all[i].getBoundingClientRect();
      if (r.width > 2 && r.height > 2) return all[i];
    }
    return all[0] || null;
  }

  var commentsWatch = 0;

  /**
   * Watches for the sheet going away — its own X, a navigation, anything.
   * That is the moment the host has to get its watch screen back.
   */
  function watchComments() {
    if (commentsWatch) return;
    commentsWatch = setInterval(function () {
      if (!document.documentElement.classList.contains('wz-comments')) return;
      if (panelShown(commentsPanel())) return;
      clearInterval(commentsWatch);
      commentsWatch = 0;
      document.documentElement.classList.remove('wz-comments');
      post({ type: 'comments-closed' });
    }, 500);
  }

  /**
   * The entry point is a custom element whose click handler YouTube may not
   * have bound on the first paint, so it is retried rather than trusted once.
   */
  function openComments(tries) {
    var panel = commentsPanel();
    if (panel && panel.style.display === 'none') panel.style.display = '';
    if (panelShown(panel)) {
      document.documentElement.classList.add('wz-comments');
      watchComments();
      return 'open';
    }
    document.documentElement.classList.add('wz-comments');
    var ep = commentsEntry();
    if (ep) { try { ep.click(); } catch (_) {} }
    if ((tries || 0) >= 10) return false;
    setTimeout(function () { openComments((tries || 0) + 1); }, 350);
    return 'opening';
  }

  function closeComments() {
    document.documentElement.classList.remove('wz-comments');
    if (commentsWatch) { clearInterval(commentsWatch); commentsWatch = 0; }
    var panel = commentsPanel();
    if (!panel) return true;
    // Its own X: the polite way out, which leaves YouTube's state consistent so
    // the sheet opens again next time. The element carries an off-screen
    // 12px twin first, so the one to press is the biggest, not the first.
    var best = null;
    var bestArea = 0;
    var xs = panel.querySelectorAll('button[aria-label="Close"]');
    for (var i = 0; i < xs.length; i++) {
      var r = xs[i].getBoundingClientRect();
      var area = r.width * r.height;
      if (area > bestArea) { best = xs[i]; bestArea = area; }
    }
    if (best) { try { best.click(); } catch (_) {} }
    // If the sheet ignored it, hide it rather than leave the user staring at a
    // comment list they already left. Cleared again on the next open. Playback
    // is restarted by the host, which is the only side the engine lets do it.
    setTimeout(function () {
      var p = commentsPanel();
      if (p && panelShown(p)) p.style.display = 'none';
    }, 700);
    return true;
  }

  function comments(arg) {
    return /^close$/i.test(arg) ? closeComments() : openComments(0);
  }

  // ------------------------------------------------------------------ reporting

  var lastVideoId = '';

  /** The parked Short last reported, when, and the least silence between two. */
  var stallId = '';
  var stallAt = 0;
  var STALL_REPORT_MS = 1500;

  /**
   * Tells the host when the Short on screen is parked, so it can supply the one
   * thing that ends a stall: a real touch ([shortsParked] says why).
   *
   * Reported again while it lasts, because the first touch may have landed a
   * moment too early; the host is what keeps that from being a tap a second.
   */
  /*
   * The results page's own filter sheet, read off the page's data model.
   *
   * YouTube's mobile search filters are a set of `<select>` rows inside a hidden
   * sub-menu. GeckoView has no PromptDelegate, so the engine's dropdown is
   * refused and the page's own controls cannot be used; instead the groups and
   * their navigation URLs are lifted into `ytInitialData`, the host draws them
   * natively (BrowseChrome), and picking one navigates to that URL with the
   * selected account kept. The model is only re-read when the results URL or
   * the data object changes, and only a real change is posted.
   */
  var lastFiltersKey = '';
  var lastFiltersSource = null;
  var lastFiltersSig = '';

  function labelOf(o) {
    if (!o) return '';
    return o.simpleText || dig(o, 'runs', 0, 'text') || '';
  }

  function findSearchSubMenu(o, depth) {
    if (!o || typeof o !== 'object' || depth > 14) return null;
    if (o.searchSubMenuRenderer) return o.searchSubMenuRenderer;
    if (Array.isArray(o)) {
      for (var i = 0; i < o.length; i++) {
        var hit = findSearchSubMenu(o[i], depth + 1);
        if (hit) return hit;
      }
      return null;
    }
    for (var k in o) {
      if (!Object.prototype.hasOwnProperty.call(o, k)) continue;
      var found = findSearchSubMenu(o[k], depth + 1);
      if (found) return found;
    }
    return null;
  }

  function searchFiltersModel() {
    var root = window.ytInitialData;
    if (!root) return null;
    var menu = dig(root, 'contents', 'sectionListRenderer', 'subMenu', 'searchSubMenuRenderer') ||
      findSearchSubMenu(root, 0);
    if (!menu) return null;
    var groups = [];
    var rawGroups = menu.groups || [];
    for (var i = 0; i < rawGroups.length; i++) {
      var grp = rawGroups[i].searchFilterGroupRenderer || rawGroups[i];
      var options = [];
      var rawFilters = grp.filters || [];
      for (var j = 0; j < rawFilters.length; j++) {
        var fr = rawFilters[j].searchFilterRenderer || rawFilters[j];
        var label = labelOf(fr.label);
        var url = dig(fr, 'navigationEndpoint', 'commandMetadata', 'webCommandMetadata', 'url') || '';
        if (!label || !url) continue;
        options.push({
          label: label,
          selected: fr.status === 'FILTER_STATUS_SELECTED',
          url: url,
        });
      }
      if (options.length) groups.push({ title: labelOf(grp.title), options: options });
    }
    if (!groups.length) return null;
    return { title: labelOf(menu.title) || 'Filters', groups: groups };
  }

  function reportFilters() {
    if (!/^\/results/.test(location.pathname)) {
      if (lastFiltersSig !== '') {
        lastFiltersSig = '';
        lastFiltersKey = '';
        lastFiltersSource = null;
        post({ type: 'filters', title: '', groups: [] });
      }
      return;
    }
    var key = location.pathname + location.search;
    if (key === lastFiltersKey && window.ytInitialData === lastFiltersSource) return;
    var model = searchFiltersModel();
    // Data can lag the URL by a tick; try again next report.
    if (!model) return;
    lastFiltersKey = key;
    lastFiltersSource = window.ytInitialData;
    var sig = JSON.stringify(model);
    if (sig === lastFiltersSig) return;
    lastFiltersSig = sig;
    post({ type: 'filters', title: model.title, groups: model.groups });
  }

  function reportStall() {
    var id = shortsId();
    if (!id || !shortsParked()) return;
    var now = Date.now();
    if (id === stallId && now - stallAt < STALL_REPORT_MS) return;
    stallId = id;
    stallAt = now;
    post({ type: 'shorts-stall', videoId: id });
  }

  /**
   * The watch page's own byline: views and upload age.
   *
   * New mobile markup renders `yt-video-subtitle-view-model` with one leaf span
   * per piece (@handle, likes, views, age, hashtags, more). Views and age are
   * matched by their labels, with a positional fallback for locales whose
   * words we cannot enumerate. The native panel draws this under the title the
   * way the phone app does; the DOM itself is hidden in WATCH.
   */
  function videoMeta() {
    var host = document.querySelector('yt-video-subtitle-view-model');
    if (!host) return { views: '', age: '' };
    var spans = host.querySelectorAll('span.ytVideoSubtitleViewModelSubstring');
    var views = '';
    var age = '';
    var rest = [];
    for (var i = 0; i < spans.length; i++) {
      var el = spans[i];
      var t = (el.textContent || '').replace(/\s+/g, ' ').trim();
      var a = (el.getAttribute('aria-label') || '').trim();
      if (!t || t.charAt(0) === '@' || t.charAt(0) === '#' || /^more$/i.test(t)) continue;
      if (/\blikes?\b/i.test(t) || /\blikes?\b/i.test(a)) continue;
      var isAge = /\bago\b/i.test(a) || /\bago\b/i.test(t) ||
        /(?:^|\s)\d+\s*(?:s|m|h|d|w|y|mo)\s+ago$/i.test(t);
      var isViews = /\bviews?\b/i.test(a) || /\bviews?\b/i.test(t);
      if (isAge && !age) age = t;
      else if (isViews && !views) views = t;
      else rest.push(t);
    }
    if (!views && !age && rest.length >= 2) {
      views = rest[rest.length - 2];
      age = rest[rest.length - 1];
    } else if (!age && rest.length && !/^#/.test(rest[rest.length - 1])) {
      age = rest[rest.length - 1];
    } else if (!views && rest.length) {
      views = rest[0];
    }
    return { views: views, age: age };
  }

  function report() {
    var v = video();
    var id = currentVideoId();
    // Left the video for a feed, channel or other page: forget it, so opening
    // the same video again is reported as a fresh video to the host.
    if (!id) lastVideoId = '';
    if (id && id !== lastVideoId) {
      lastVideoId = id;
      state.lastSegmentIdx = -1;
      // A stall belongs to the video it stopped on; the new one has not been
      // asked to stay quiet, so the previous pause intent goes with it.
      state.held = false;
      var isShort = !!shortsId();
      post({ type: 'video', videoId: id, title: title(), channel: channel(), shorts: isShort });
      // A short has no rail and no 16:9 player to re-apply to; the page owns it.
      if (!isShort) {
        // The rail renders late and keeps filling in; three passes over a few
        // seconds is enough to catch it without polling the DOM forever.
        var relTries = 0;
        postRelated();
        var relTimer = setInterval(function () {
          postRelated();
          if (++relTries >= 3) clearInterval(relTimer);
        }, 2000);
      }
      // YouTube navigates internally; the player object for the new video does
      // not exist the instant the URL changes, so re-apply for a few seconds.
      var tries = 0;
      var reapply = setInterval(function () {
        applyPerVideo();
        if (++tries >= 4) clearInterval(reapply);
      }, 1200);
    }
    var p = player();
    // A picture that is moving is not one we are holding down, whatever asked
    // for the pause: the user's own tap on the page's player resumes playback
    // without going through the host, and only the host sets `held`.
    if (v && !v.paused) state.held = false;
    // YouTube's own player drops back to 1x when it swaps the media source
    // under a running video, and nothing on our side is listening for that.
    // The chosen speed is a setting, so it is re-asserted instead of silently
    // lost. setSpeed keeps state.speed in step, so this never fights the
    // hold-for-2x press (which sets both) and never touches 1x or an advert.
    if (v && state.speed && state.speed !== 1 && !v.ended &&
      v.playbackRate !== state.speed &&
      !(p && p.classList.contains('ad-showing'))) {
      setSpeed(state.speed);
    }
    // Which of our screens this document is. The host cannot infer it: the
    // video id is sticky, so without this it used to keep the watch screen on
    // top of a channel the user had navigated to.
    var kind = pageKind();
    var stalled = playbackStalled(v, p, kind);
    if (stalled) {
      var nowStall = Date.now();
      if (nowStall - (state.lastStallLog || 0) > 2000) {
        state.lastStallLog = nowStall;
        var errCode = -1;
        try { errCode = (p && p.getVideoData && p.getVideoData().errorCode) || 0; } catch (_) {}
        var errCard = document.querySelector('yt-playability-error-supported-renderers');
        log('[stall] id=' + id + ' t=' + (v ? v.currentTime.toFixed(2) : 'na') +
          ' dur=' + (v && isFinite(v.duration) ? v.duration.toFixed(2) : 'na') +
          ' paused=' + (v ? (v.paused ? 1 : 0) : 'na') +
          ' rs=' + (v ? v.readyState : 'na') +
          ' ended=' + (v ? (v.ended ? 1 : 0) : 'na') +
          ' st=' + (p && p.getPlayerState ? p.getPlayerState() : 'na') +
          ' errCode=' + errCode +
          ' card=' + (errCard ? (errCard.offsetHeight || 0) + ':' +
            String(errCard.textContent || '').trim().slice(0, 80) : 'none'));
      }
    }
    reportFilters();
    var vm = videoMeta();
    post({
      type: 'state',
      kind: kind,
      videoId: id,
      title: title(),
      channel: channel(),
      owner: owner(),
      likes: likeState(),
      views: vm.views,
      age: vm.age,
      time: v ? v.currentTime : 0,
      duration: v && isFinite(v.duration) ? v.duration : 0,
      paused: v ? v.paused : true,
      buffering: !!(v && v.readyState !== undefined && v.readyState < 3 && !v.paused),
      ad: !!(p && (p.classList.contains('ad-showing') || p.classList.contains('ad-interrupting'))),
      speed: v ? v.playbackRate : state.speed,
      captions: state.captions,
      // The picture's own shape, which is what decides which way the window
      // lies in fullscreen. `videoWidth`/`videoHeight` are the frame's, not the
      // element's, so they are correct however YouTube has sized the box.
      vw: v ? (v.videoWidth || 0) : 0,
      vh: v ? (v.videoHeight || 0) : 0,
      // Playback that has died and cannot restart itself. The page can see the
      // shape; only the host can make the touch that revives it, so this is the
      // whole of the page's part in the recovery. See playbackStalled.
      stalled: stalled,
    });
    if (kind === 'channel') {
      var info = channelPageInfo();
      if (info) post({ type: 'channel', info: info });
    } else if (kind === 'shorts') {
      var sinfo = shortsInfo();
      if (sinfo) post({ type: 'short', info: sinfo });
      reportStall();
    } else if (isYouPage()) {
      var yinfo = youPageInfo();
      if (yinfo) post({ type: 'account', info: yinfo });
    }
    if (kind === 'watch' || kind === 'shorts') {
      videoTrace('tick kind=' + kind + ' repT=' + (v ? v.currentTime.toFixed(2) : 'na') +
        ' repD=' + (v && isFinite(v.duration) ? v.duration.toFixed(2) : 'na') +
        ' paused=' + (v ? (v.paused ? 1 : 0) : 'na'));
    }
  }

  // --------------------------------------------------------------------- boot

  var booted = false;

  function boot() {
    if (booted || !IS_TOP) return;
    booted = true;
    // Google's own account pages get none of YouTube's treatment: no `wz-*`
    // class, no display mode, no `ready`. The host only wants the account list
    // the chooser draws, and it says which page this is so the host can tell a
    // sign-in page from a browse page.
    if (IS_GOOGLE) {
      post({ type: 'google' });
      reportAccounts();
      setInterval(reportAccounts, 1000);
      return;
    }
    installStyle();
    installShortsStyle();
    applyAudioOnly();
    applyDisplayMode();

    window.addEventListener('yt-navigate-finish', function () {
      applyPerVideo();
    }, true);
    window.addEventListener('spfdone', function () { applyPerVideo(); }, true);
    window.addEventListener('popstate', function () { applyPerVideo(); }, true);

    // In MINI the box is the affordance: a tap expands it back to the watch
    // screen. Capture phase, and propagation is stopped so the player's own
    // click-to-pause — which sits on the very element being tapped — never
    // sees the event.
    //
    // The exception is a tap the host made on our behalf to buy playback
    // activation for `play`: that one has to fall through to the player, and
    // must not read as "the user wants the big screen".
    document.addEventListener('click', function (e) {
      if (Date.now() < (state.tapGuardUntil || 0)) return;
      if (state.mode !== 'MINI') return;
      var c = document.getElementById('player-container-id');
      if (!c || !c.contains(e.target)) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      post({ type: 'expand' });
    }, true);

    setInterval(adAutoSkip, 250);
    setInterval(sponsorTick, 250);
    setInterval(report, 1000);
    report();
    post({ type: 'ready' });
  }

  // The parts that must exist before YouTube's first script. Everything else
  // is a plain function above, parsed but not run until boot().
  window.__wz = {
    version: 1,
    state: state,
    cmd: cmd,
    refresh: function () {
      var s = readSettings();
      if (s) applySettings(s);
      boot();
    },
  };

  if (IS_YT) {
    spoofVisibility();
    var initial = readSettings();
    if (initial) applySettings(initial);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
