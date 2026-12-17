/*
 * wetubeZero — the isolated-world half of the bridge.
 *
 * GeckoView gives an app no `evaluateJavascript` and no `addJavascriptInterface`
 * on a session, so the two sides meet through a WebExtension instead. This file
 * is the only part of that chain that can see both worlds:
 *
 *   page.js (MAIN)  --window.postMessage-->  relay.js (ISOLATED)
 *   relay.js        --browser.runtime.connect-->  bg.js
 *   bg.js           --connectNative-->  the app
 *
 * and back down the same path. Both directions are transparent: the objects
 * arrive unmodified, which is what keeps the page script's commands the same
 * shape they were when the host called them directly.
 *
 * Only the top document is the app. YouTube keeps hidden frames alive (a
 * passive-login `accounts.google.com` frame, among others), and a relay inside
 * one of those would open a port of its own, take the native channel from the
 * real page, and hand every command to the wrong window. The page script makes
 * the same decision on its own side.
 *
 * The `hello` below exists only because the two worlds may be injected in either
 * order. A `postMessage` that arrives before the other side is listening is gone
 * for good, and the page's first message is the one that opens the session — so
 * the page deliberately holds everything until it has seen a `hello`, and this
 * side repeats it until the page answers. Once a single message comes up, both
 * listeners are known to exist and the repetition stops.
 */
(function () {
  'use strict';

  var IS_TOP = false;
  try { IS_TOP = window.top === window; } catch (_) { IS_TOP = false; }
  if (!IS_TOP) return;

  var port = null;
  // Page -> host, held until the port exists. `browser.runtime.connect` can
  // throw before the extension's background page is running, and a document
  // may speak before it does.
  var pending = [];

  var heard = false;
  var helloTimer = 0;

  function stopHello() {
    if (helloTimer) { clearInterval(helloTimer); helloTimer = 0; }
  }

  /*
   * The up direction is installed in the same block that starts the hellos, for
   * the same reason the page holds its own: whichever side installs second must
   * still hear the other. Installed first of all, so a message that lands the
   * moment this script runs is still caught.
   */
  window.addEventListener('message', function (e) {
    if (e.source !== window) return;
    var d = e.data;
    if (!d || d.__wz !== 'up') return;
    heard = true;
    stopHello();
    if (port) {
      try { port.postMessage(d.m); return; } catch (_) {}
    }
    pending.push(d.m);
  }, false);

  function hello() {
    if (heard) return;
    try { window.postMessage({ __wz: 'down', m: { type: 'hello' } }, '*'); } catch (_) {}
  }

  hello();
  helloTimer = setInterval(hello, 150);

  function connect() {
    var opened = null;
    try { opened = browser.runtime.connect({ name: 'wz' }); } catch (_) { opened = null; }
    if (!opened) {
      // The background is starting. Try again shortly; nothing is lost, the
      // queue above holds the page's messages meanwhile.
      setTimeout(connect, 250);
      return;
    }
    port = opened;
    opened.onMessage.addListener(function (m) {
      // Everything the host sends down is either a command for the page or a
      // reply to one. bg.js has already taken out its own control messages.
      window.postMessage({ __wz: 'down', m: m }, '*');
    });
    opened.onDisconnect.addListener(function () {
      if (port === opened) port = null;
      setTimeout(connect, 250);
    });
    while (pending.length) {
      try { opened.postMessage(pending.shift()); } catch (_) { break; }
    }
  }

  connect();
})();
