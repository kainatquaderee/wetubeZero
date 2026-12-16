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
 * Talks to the host over two channels:
 *   page -> host : WeTubeZero.post(JSON)
 *   host -> page : window.__wz.cmd({cmd, arg})     (returns a JSON value)
 *
 * Ported from the Electron prototype's src/webview-preload.js; the feature list
 * and the selectors are the same, the transport is the only thing that changed.
 */
(function () {
  'use strict';

  if (window.__wz && window.__wz.version === 1) {
    // Re-injected (old WebView fell back to onPageStarted). Refresh state only.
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

  var state = {
    mode: 'BROWSE',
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
    // Mirrors whether a recorder is live. The host owns the capture loop, so
    // this is the only way to see from a devtools session whether the page is
    // still recording — which is exactly what has to be checked when the host
    // walks away from a download.
    recording: false,
  };

  // ---------------------------------------------------------------- transport

  function bridge() {
    try { return window.WeTubeZero || null; } catch (_) { return null; }
  }

  function post(obj) {
    if (!IS_TOP) return;
    var b = bridge();
    if (!b || typeof b.post !== 'function') return;
    // The host refuses anything without this, so a frame that somehow reaches
    // the bridge still cannot poison the state.
    obj.top = 1;
    try { b.post(JSON.stringify(obj)); } catch (_) {}
  }

  function log(message) {
    post({ type: 'log', message: String(message) });
  }

  function readSettings() {
    var b = bridge();
    if (!b || typeof b.getSettings !== 'function') return null;
    try { return JSON.parse(b.getSettings() || 'null'); } catch (_) { return null; }
  }

  // ------------------------------------------------------------------- helpers

  function video() {
    return document.querySelector('video');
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

    /* SHORTS — the page's own vertical player, edge to edge.
       A short is not a video on this screen: it has its own player, its own
       action rail and its own gestures, and re-hosting it in WATCH would show
       it as a letterboxed 16:9 video. So BROWSE simply gives it the whole
       screen and our chrome gets out of the way. */
    'html.wz-shorts ytm-header-bar,html.wz-shorts #header-bar,',
    'html.wz-shorts ytm-mobile-topbar-renderer,html.wz-shorts ytm-pivot-bar-renderer,',
    'html.wz-shorts ytm-bottom-navigation,html.wz-shorts ytm-masthead{display:none !important}',
    'html.wz-shorts body{padding-bottom:0 !important}',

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
       The host never shrinks this WebView to the picture: YouTube's watch page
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
    root.classList.toggle('wz-audio', state.mode === 'AUDIO' || state.audioOnly || state.bgAudioOnly);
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

  function adAutoSkip() {
    if (!state.adSkip) return;
    var p = player();
    var isAd = p && (p.classList.contains('ad-showing') || p.classList.contains('ad-interrupting'));
    if (!isAd) return;
    var btn = document.querySelector(
      '.ytp-ad-skip-button, .ytp-ad-skip-button-modern, .ytp-skip-ad-button'
    );
    if (btn) { try { btn.click(); } catch (_) {} return; }
    var v = video();
    if (v && isFinite(v.duration) && v.duration > 0 && v.duration < 90) {
      try { v.currentTime = v.duration; } catch (_) {}
    }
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

  function setCaptions(on) {
    var b = document.querySelector(
      '.ytp-subtitles-button, .ytp-cc-button, button[aria-label*="ubtitle" i]'
    );
    state.captions = !!on;
    if (!b) return;
    var pressed = b.getAttribute('aria-pressed') === 'true' ||
      b.classList.contains('ytp-button-active') ||
      String(b.getAttribute('aria-label') || '').toLowerCase().indexOf('turn off') >= 0;
    if (pressed !== !!on) { try { b.click(); } catch (_) {} }
  }

  function toggleCaptions() { setCaptions(!state.captions); }

  function setSpeed(rate) {
    var v = video();
    if (!v) return;
    try { v.playbackRate = rate; state.speed = rate; } catch (_) {}
  }

  function setQuality(height) {
    var p = player();
    if (!p || !height) return;
    try {
      if (typeof p.setPlaybackQualityRange === 'function') p.setPlaybackQualityRange(height, height);
      else if (typeof p.setPlaybackQuality === 'function') p.setPlaybackQuality(height);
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
      out.push({
        id: id,
        title: ((head && head.textContent) || '').trim(),
        channel: ((bylines[0] && bylines[0].textContent) || '').trim(),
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

  // ----------------------------------------------------------------- recorder
  //
  // Saving a video is a recording, not a fetch.
  //
  // YouTube's mobile player is fed through SABR: its media arrives as an endless
  // signed POST whose cursor lives inside the request body, and the addresses a
  // resolver mints are refused by googlevideo without a proof-of-origin token we
  // cannot produce. So there is no URL to download from. What there is, is the
  // element already playing, so the recorder takes its tracks with
  // captureStream() and encodes them with MediaRecorder: real time, WebM out,
  // and only while the picture is actually running.
  //
  // Chunks are pulled, not pushed. The host asks for the next batch only once it
  // has written the previous one, so a slow disk throttles the page instead of
  // growing a queue in memory.

  var rec = null;

  function recMime(kind) {
    var wanted = kind === 'audio'
      ? ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4']
      : ['video/webm;codecs=vp8,opus', 'video/webm', 'video/mp4'];
    for (var i = 0; i < wanted.length; i++) {
      if (window.MediaRecorder && MediaRecorder.isTypeSupported(wanted[i])) return wanted[i];
    }
    return '';
  }

  function recFail(message) {
    rec = null;
    state.recording = false;
    post({ type: 'record-error', message: String(message) });
    return false;
  }

  /** Throws away whatever is recording, without telling the host about it. */
  function recDispose() {
    if (rec && rec.recorder && rec.recorder.state !== 'inactive') {
      try { rec.recorder.stop(); } catch (_) {}
    }
    rec = null;
    state.recording = false;
  }

  function recordStart(kind) {
    recDispose();
    var v = video();
    if (!v) return recFail('There is no player on this page');
    if (!v.captureStream) return recFail('This WebView cannot capture the player');
    if (!window.MediaRecorder) return recFail('This WebView cannot record');
    // Recording a player that has not loaded anything makes a valid, empty file
    // — worse than an honest error.
    if (!v.currentSrc || v.readyState < 2) return recFail('The player has not loaded anything yet');
    var mime = recMime(kind);
    if (!mime) return recFail('No recorder codec is available here');
    var stream;
    try { stream = v.captureStream(); } catch (e) { return recFail('Capture failed: ' + e); }
    if (kind === 'audio') stream = new MediaStream(stream.getAudioTracks());
    if (!stream.getTracks().length) return recFail('The player has no tracks to record');
    var recorder;
    try { recorder = new MediaRecorder(stream, { mimeType: mime }); }
    catch (e) { return recFail('The recorder refused: ' + e); }

    // Everything hangs off this one object. `rec` is reassigned whenever a new
    // recording starts, so the handlers must not read it.
    var session = {
      recorder: recorder,
      mime: mime,
      queue: [],
      queued: 0,
      done: false,
      stopping: false,
      error: '',
      videoId: currentVideoId(),
    };
    rec = session;
    state.recording = true;
    recorder.ondataavailable = function (e) {
      if (e.data && e.data.size) { session.queue.push(e.data); session.queued += e.data.size; }
    };
    recorder.onerror = function (e) {
      session.error = String((e && e.error) || 'the recorder failed');
    };
    recorder.onstop = function () { session.done = true; };
    try { recorder.start(1000); } catch (e) { return recFail('Could not start the recorder: ' + e); }
    return true;
  }

  function recordStop() {
    if (!rec) { post({ type: 'record-done' }); return true; }
    if (rec.stopping) return true;
    rec.stopping = true;
    state.recording = false;
    if (rec.recorder && rec.recorder.state !== 'inactive') {
      // stop() flushes one last chunk before `onstop`; `done` is set there, not
      // here, so those final bytes are still collected.
      try { rec.recorder.stop(); } catch (_) { rec.done = true; }
    } else {
      rec.done = true;
    }
    return true;
  }

  function recordPull() {
    if (!rec) { post({ type: 'record-idle' }); return false; }
    if (!rec.queue.length) {
      if (rec.error) return recFail(rec.error);
      if (rec.done) { rec = null; state.recording = false; post({ type: 'record-done' }); return false; }
      post({ type: 'record-idle' });
      return false;
    }
    var blob = new Blob(rec.queue, { type: rec.mime });
    rec.queue = [];
    rec.queued = 0;
    // The bytes are encoded straight from the buffer. A data URL would carry the
    // MIME type, and a video MIME is `video/webm;codecs=vp8,opus` — the comma
    // inside `codecs=` comes before the one that separates the payload, so
    // slicing after the first comma would feed the type text into the decoder.
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var u8 = new Uint8Array(reader.result || new ArrayBuffer(0));
        var s = '';
        for (var i = 0; i < u8.length; i += 0x8000) {
          s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
        }
        post({ type: 'record-chunk', b64: btoa(s) });
      } catch (e) {
        post({ type: 'record-error', message: 'Could not encode a chunk' });
      }
    };
    reader.onerror = function () { post({ type: 'record-error', message: 'Could not read a chunk' }); };
    reader.readAsArrayBuffer(blob);
    return true;
  }

  // ----------------------------------------------------------------- commands

  function cmd(message) {
    var name = message && message.cmd;
    var arg = message ? message.arg : null;
    var v = video();
    switch (name) {
      case 'mode':
        state.mode = String(arg || 'BROWSE').toUpperCase();
        applyDisplayMode();
        if (state.mode === 'WATCH') setTimeout(postRelated, 400);
        return true;
      case 'settings': applySettings(arg); return true;
      case 'playpause':
        var wasPaused = !v || v.paused;
        if (wasPaused) startPlay(); else stopPlay();
        return wasPaused;
      case 'play': startPlay(); return true;
      case 'pause': stopPlay(); return true;
      case 'next': return stepVideo(1);
      case 'prev': return stepVideo(-1);
      case 'seek': if (v) v.currentTime = Math.max(0, Number(arg) || 0); return true;
      case 'seekBy': if (v) v.currentTime = Math.max(0, v.currentTime + (Number(arg) || 0)); return true;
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
      case 'comments': return comments(String(arg || 'open'));
      case 'recordStart': return recordStart(String(arg || 'video'));
      case 'recordStop': return recordStop();
      case 'recordPull': return recordPull();
      case 'navigate': location.href = String(arg); return true;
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
    // is restarted by the host, which is the only side Chrome lets do it.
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

  function report() {
    var v = video();
    var id = currentVideoId();
    if (id && id !== lastVideoId) {
      lastVideoId = id;
      state.lastSegmentIdx = -1;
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
    // A recording belongs to the video it was started on. YouTube's own Next
    // ends it, or the file would hold two videos and the gap between them.
    if (rec && !rec.stopping && (!v || v.ended || rec.videoId !== id)) recordStop();
    post({
      type: 'state',
      videoId: id,
      title: title(),
      channel: channel(),
      time: v ? v.currentTime : 0,
      duration: v && isFinite(v.duration) ? v.duration : 0,
      paused: v ? v.paused : true,
      buffering: !!(v && v.readyState !== undefined && v.readyState < 3 && !v.paused),
      ad: !!(p && (p.classList.contains('ad-showing') || p.classList.contains('ad-interrupting'))),
      speed: v ? v.playbackRate : state.speed,
      captions: state.captions,
    });
  }

  // --------------------------------------------------------------------- boot

  var booted = false;

  function boot() {
    if (booted || !IS_TOP) return;
    booted = true;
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
