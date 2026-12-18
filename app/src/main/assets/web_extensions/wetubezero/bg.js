/*
 * wetubeZero — the extension's background script.
 *
 * It is the only place in a WebExtension allowed to talk to the app, so it owns
 * both ends of the bridge:
 *
 *   page (relay.js, port name "wz")  <->  bg.js  <->  the app (native port)
 *
 * Both channels are opened lazily and independently, so either side may come up
 * first. Messages that arrive before the far end exists are queued here rather
 * than dropped, which matters because the page posts `ready` exactly once, at
 * document start, long before a port is certain to exist.
 *
 * It also carries the request-layer ad blocker, because this is the one process
 * in the app that can call `webRequest.onBeforeRequest` with `["blocking"]`.
 */

const NATIVE_APP = 'wetubezero.bridge';

/* ----------------------------------------------------------------- ad rules */

/*
 * Third-party ad and tracking hosts, matched exactly or as a parent domain
 * (`a.b.com` matches `b.com`). Video hosts are deliberately absent: blocking
 * `googlevideo.com`, `ytimg.com` or `ggpht.com` would take the picture with it.
 */
const HOSTS = [
  "doubleclick.net", "googleadservices.com", "googlesyndication.com", "googletagservices.com",
  "google-analytics.com", "googletagmanager.com", "adservice.google.com", "ads.google.com",
  "imasdk.googleapis.com", "2mdn.net", "admob.com", "app-measurement.com",
  "firebaseinstallations.googleapis.com", "adnxs.com", "adsafeprotected.com", "adsrvr.org",
  "advertising.com", "amazon-adsystem.com", "applovin.com", "applifier.com",
  "bidswitch.net", "casalemedia.com", "criteo.com", "criteo.net",
  "crwdcntrl.net", "demdex.net", "dotomi.com", "exelator.com",
  "flashtalking.com", "inmobi.com", "ipredictive.com", "lijit.com",
  "mathtag.com", "mopub.com", "moatads.com", "openx.net",
  "outbrain.com", "pubmatic.com", "rubiconproject.com", "sharethrough.com",
  "smartadserver.com", "sovrn.com", "spotxchange.com", "taboola.com",
  "tapad.com", "teads.tv", "turn.com", "unityads.unity3d.com",
  "yieldmo.com", "zemanta.com", "adcolony.com", "adjust.com",
  "adsymptotic.com", "amplitude.com", "appsflyer.com", "branch.io",
  "bugsnag.com", "chartbeat.com", "comscore.com", "conviva.com",
  "doubleverify.com", "flurry.com", "hotjar.com", "krxd.net",
  "mixpanel.com", "newrelic.com", "nr-data.net", "optimizely.com",
  "quantcast.com", "quantserve.com", "scorecardresearch.com", "segment.com",
  "segment.io", "sentry.io", "statcounter.com", "tealiumiq.com",
  "tremorhub.com", "tynt.com", "weborama.fr", "yieldlab.net"
];

const HOST_SET = new Set(HOSTS);

/*
 * YouTube's own ad endpoints live on `youtube.com` itself, so only a path can
 * tell them from the video. These are matched anywhere in the URL, on YouTube
 * and Google hosts only.
 */
const AD_PATHS = [
  '/pagead/',
  '/ptracking',
  '/api/stats/ads',
  '/get_midroll_info',
  'ad_break=',
  'adformat=',
  '/pcs/activeview'
];

const YT_GOOGLE = /(^|\.)youtube(-nocookie)?\.com$|(^|\.)google\.com$/;

/*
 * Every http(s) URL is offered to [shouldBlock], which is the one exact rule.
 * Narrowing the filter to the hosts in HOSTS would miss a bare `doubleclick.net`
 * (no subdomain) and any endpoint not listed, so the list is only a lookup.
 */
const PATTERNS = ['*://*/*'];

function hostMatches(host) {
  let h = host;
  for (;;) {
    if (HOST_SET.has(h)) return true;
    const dot = h.indexOf('.');
    if (dot < 0) return false;
    h = h.substring(dot + 1);
  }
}

function shouldBlock(rawUrl) {
  const url = String(rawUrl).toLowerCase();
  if (url.indexOf('http') !== 0) return false;

  const rest = url.substring(url.indexOf('://') + 3);
  const slash = rest.indexOf('/');
  let host = slash >= 0 ? rest.substring(0, slash) : rest;
  const colon = host.indexOf(':');
  if (colon >= 0) host = host.substring(0, colon);

  if (hostMatches(host)) return true;
  if (!YT_GOOGLE.test(host)) return false;

  const path = url.substring(url.indexOf('://') + 3).split('/').slice(1).join('/');
  if (path.indexOf('pagead/') === 0) return true;
  for (let i = 0; i < AD_PATHS.length; i++) {
    if (url.indexOf(AD_PATHS[i]) >= 0) return true;
  }
  return false;
}

/* ------------------------------------------------------------------- state */

let adBlock = true;

let native = null;
const toNative = [];   // page -> host, held until the native port opens
let page = null;
const toPage = [];     // host -> page, held until the page port opens

let blocked = 0;
let blockedTimer = 0;

/* ---------------------------------------------------------------- reporting */

/*
 * Every blocked request would otherwise be a message on its own; a page can
 * fire dozens while it loads. They are coalesced so the host's counter moves
 * without the channel turning into a firehose.
 */
function countBlocked() {
  blocked++;
  if (blockedTimer) return;
  blockedTimer = setTimeout(function () {
    blockedTimer = 0;
    const n = blocked;
    blocked = 0;
    sendToNative({ type: 'blocked', n: n });
  }, 500);
}

browser.webRequest.onBeforeRequest.addListener(
  function (d) {
    if (adBlock && shouldBlock(d.url)) {
      countBlocked();
      return { cancel: true };
    }
    return {};
  },
  { urls: PATTERNS },
  ['blocking']
);

/*
 * Google's sign-in rejects an engine that sends a Chrome User-Agent while
 * exposing Gecko's JS surface ("This browser or app may not be secure"). On
 * Google's account hosts only, send the truthful Firefox Android UA this
 * engine actually is; YouTube keeps the Chrome UA the page expects.
 */
const GOOGLE_ACCOUNTS = {
  urls: ['*://accounts.google.com/*', '*://accounts.youtube.com/*']
};
const FIREFOX_UA =
  'Mozilla/5.0 (Android 14; Mobile; rv:140.0) Gecko/140.0 Firefox/140.0';

browser.webRequest.onBeforeSendHeaders.addListener(
  function (d) {
    const headers = d.requestHeaders;
    if (!headers) return {};
    for (let i = 0; i < headers.length; i++) {
      if (headers[i].name.toLowerCase() === 'user-agent') {
        headers[i].value = FIREFOX_UA;
      }
    }
    return { requestHeaders: headers };
  },
  GOOGLE_ACCOUNTS,
  ['blocking', 'requestHeaders']
);

/* ------------------------------------------------------------------ upstream */

function sendToNative(message) {
  if (native) {
    try { native.postMessage(message); return; } catch (_) { native = null; }
  }
  if (toNative.length < 200) toNative.push(message);
}

function connectNative() {
  let opened = null;
  try { opened = browser.runtime.connectNative(NATIVE_APP); } catch (_) { opened = null; }
  if (!opened) {
    // The app registers its native side right after installing this extension.
    setTimeout(connectNative, 250);
    return;
  }
  native = opened;
  opened.onMessage.addListener(function (message) {
    if (!message || typeof message !== 'object') return;
    // Control messages are for this script and stop here; everything else is a
    // command or a reply on its way to the page.
    if (message.ctl === 'adblock') { adBlock = !!message.enabled; return; }
    sendToPage(message);
  });
  opened.onDisconnect.addListener(function () {
    if (native === opened) native = null;
    setTimeout(connectNative, 250);
  });
  while (toNative.length) {
    try { opened.postMessage(toNative.shift()); } catch (_) { break; }
  }
}

/* ---------------------------------------------------------------- downstream */

function sendToPage(message) {
  if (page) {
    try { page.postMessage(message); return; } catch (_) { page = null; }
  }
  if (toPage.length < 50) toPage.push(message);
}

browser.runtime.onConnect.addListener(function (connection) {
  if (connection.name !== 'wz') return;
  page = connection;
  connection.onMessage.addListener(function (message) {
    if (message && typeof message === 'object') sendToNative(message);
  });
  connection.onDisconnect.addListener(function () {
    if (page === connection) page = null;
  });
  while (toPage.length) {
    try { connection.postMessage(toPage.shift()); } catch (_) { break; }
  }
});

connectNative();
