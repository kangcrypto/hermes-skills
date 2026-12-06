#!/usr/bin/env node
// Parameterized Turnstile solver.
//
//   xvfb-run -a --server-args="-screen 0 1400x1000x24" \
//     node turnstile_token.mjs --parent https://app.vendor.tld \
//       --challenge https://check.vendor.tld --sitekey 0xSITEKEY \
//       --binding "$BINDING" [--out /tmp/token.txt]
//
// WHY THE DESIGN
// --------------
//  * `headless: false` + Xvfb is REQUIRED. Cloudflare will not solve
//    Turnstile in headless mode — the widget renders but never completes.
//  * The token is written to a FILE, never to stdout. Stdout carries a
//    banner, and a contaminated token value looks like a malformed token to
//    the server (403).
//  * The postMessage listener accepts the CHALLENGE origin, not the parent
//    origin. The widget posts TO the parent, so ev.origin is the iframe's
//    origin. Filtering on the parent origin silently drops every token while
//    the widget shows "Success!".
//  * The token is bound to the client IP: mint and POST over the SAME
//    address family.
//
// EXIT CODES: 0 = token written, 3 = no token, 2 = bad args.

import fs from 'node:fs';
import crypto from 'node:crypto';

const argv = process.argv.slice(2);
const arg = (k, dflt = null) => {
  const i = argv.indexOf(`--${k}`);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : dflt;
};

const PARENT = arg('parent');
const CHALLENGE = arg('challenge');
const SITEKEY = arg('sitekey');
const BINDING = arg('binding');
const OUT = arg('out', '/tmp/turnstile-token.txt');

if (!PARENT || !CHALLENGE || !SITEKEY || !BINDING) {
  console.error('usage: turnstile_token.mjs --parent <url> --challenge <url> --sitekey <key> --binding <hex> [--out <file>]');
  process.exit(2);
}
if (!/^[0-9a-f]{64}$/i.test(BINDING)) {
  console.error('binding must be 64 hex chars (sha256)');
  process.exit(2);
}
if (!/^[A-Za-z0-9_-]{1,100}$/.test(SITEKEY)) {
  console.error('sitekey shape looks wrong');
  process.exit(2);
}

const puppeteer = await import('puppeteer-core');
const executablePath = ['/usr/bin/google-chrome-stable', '/usr/bin/google-chrome']
  .find((p) => fs.existsSync(p));
if (!executablePath) { console.error('no chrome binary found'); process.exit(2); }

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.default.launch({
  executablePath,
  headless: false,                       // Xvfb supplies the X server
  args: [
    '--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
    '--disable-blink-features=AutomationControlled', '--no-first-run',
    '--no-default-browser-check', '--disable-gpu', '--lang=en-US',
    '--window-size=1280,900',
  ],
  ignoreDefaultArgs: ['--enable-automation'],
  defaultViewport: { width: 1280, height: 900 },
});

let token = null;
try {
  const page = await browser.newPage();
  await page.setUserAgent('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36');
  await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });

  await page.evaluateOnNewDocument((checkOrigin) => {
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    window.__tok = null;
    window.__bind = null;
    window.__msgs = [];
    window.addEventListener('message', (ev) => {
      try {
        window.__msgs.push({ origin: ev.origin, hasTok: !!(ev.data && typeof ev.data.token === 'string') });
        if (ev.origin !== checkOrigin) return;      // CHALLENGE origin
        if (ev.data && typeof ev.data.token === 'string') {
          window.__tok = ev.data.token;
          window.__bind = ev.data.binding || null;
        }
      } catch (_) { /* ignore */ }
    });
  }, CHALLENGE);

  // Inject the challenge iframe INTO THE PARENT page (the origin the token
  // is posted to). Navigating straight to the challenge origin does not work.
  await page.goto(PARENT, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.evaluate((sitekey, bind, src) => {
    const f = document.createElement('iframe');
    f.id = 'challenge-iframe'; f.width = '300'; f.height = '80';
    f.style.cssText = 'position:fixed;left:20px;top:20px;z-index:999999;background:#fff';
    f.src = src + '/#' + new URLSearchParams({ sitekey, binding: bind });
    document.body.appendChild(f);
  }, SITEKEY, BINDING, CHALLENGE);
  await sleep(9000);

  const getTok = async () =>
    page.evaluate(() => ({ tok: window.__tok, bind: window.__bind })).catch(() => ({}));

  // The checkbox sits in the left ~35px of a 300x80 iframe.
  const xs = [48, 40, 32, 24, 56];
  const ys = [62, 52, 72, 42, 82];
  outer:
  for (const y of ys) {
    for (const x of xs) {
      await page.mouse.move(x, y, { steps: 10 });
      await sleep(200);
      await page.mouse.down(); await sleep(90); await page.mouse.up();
      await sleep(3200);
      const st = await getTok();
      if (st.tok) { token = st.tok; break outer; }
    }
  }

  if (!token) {
    // Some widgets solve themselves (invisible mode) — wait it out.
    for (let i = 0; i < 12 && !token; i++) {
      await sleep(5000);
      const st = await getTok();
      if (st.tok) token = st.tok;
    }
  }

  if (!token) {
    const msgs = await page.evaluate(() => window.__msgs || []).catch(() => []);
    console.error('no token; messages seen:', JSON.stringify(msgs).slice(0, 800));
    await page.screenshot({ path: '/tmp/turnstile-debug.png' });
  }
} catch (e) {
  console.error('ERROR:', String(e.message || e).slice(0, 300));
} finally {
  try { await browser.close(); } catch (_) { /* ignore */ }
}

if (token && /^[0-9A-Za-z._-]{100,2048}$/.test(token)) {
  fs.writeFileSync(OUT, token);
  fs.writeFileSync(`${OUT}.meta.json`, JSON.stringify({
    binding: BINDING, sitekey: SITEKEY, challenge: CHALLENGE, parent: PARENT,
    at: new Date().toISOString(),
  }, null, 1));
  console.error(`token written to ${OUT} (len ${token.length})`);
  process.exit(0);
}
console.error('NO_TOKEN');
process.exit(3);
