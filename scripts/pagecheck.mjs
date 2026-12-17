// Open each HTML page in headless Chrome and report console errors, uncaught exceptions and failed loads.
// usage: node pagecheck.mjs <page.html|url>... [--wait ms] [--tiles outdir] [--width 1280] [--height 900]
//   --tiles saves viewport-sized screenshots down the page (t00.png, t01.png...) per page, to look at the layout.
//   Don't take one full-page screenshot instead: past ~10 000 px tall headless Chrome returns a corrupted image.
//   A page URL may carry a #fragment (e.g. viewer.html#embed&lang=ar); check each fragment in its own run.
// exit code 1 if any page has an error.
import { spawn } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, basename } from 'node:path';

const args = process.argv.slice(2), pages = [];
let wait = 1500, tiles = null, W = 1280, H = 900;
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--wait') wait = +args[++i];
  else if (args[i] === '--tiles') tiles = args[++i];
  else if (args[i] === '--width') W = +args[++i];
  else if (args[i] === '--height') H = +args[++i];
  else pages.push(args[i]);
}
if (!pages.length) { console.error('usage: node pagecheck.mjs <page.html>... [--wait ms] [--tiles dir]'); process.exit(2); }

const CHROME = process.env.CHROME || ['/usr/bin/google-chrome', '/usr/bin/chromium', '/snap/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(p => existsSync(p));
if (!CHROME) { console.error('Chrome not found: set CHROME=/path/to/chrome'); process.exit(2); }
const port = 9800 + Math.floor(Math.random() * 500);
const prof = mkdtempSync(join(process.env.TMPDIR || tmpdir(), 'chk-'));
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`,
  `--window-size=${W},${H}`, '--hide-scrollbars', '--allow-file-access-from-files', '--use-angle=swiftshader',
  '--enable-unsafe-swiftshader', '--no-first-run', '--mute-audio', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));

let bad = 0;
try {
  let targets;
  for (let i = 0; i < 100; i++) {
    try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (targets.find(t => t.type === 'page')) break; } catch {}
    await sleep(100);
  }
  for (const p of pages) {
    // a fresh tab per page: reusing one tab for the same file with another #fragment doesn't reload it
    const tgt = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
    const ws = new WebSocket(tgt.webSocketDebuggerUrl);
    await new Promise(r => ws.onopen = r);
    let id = 0; const pending = new Map(), errs = [];
    ws.onmessage = e => {
      const m = JSON.parse(e.data);
      if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); return; }
      if (m.method === 'Runtime.exceptionThrown') { const d = m.params.exceptionDetails; errs.push('exception: ' + (d.exception?.description || d.text).split('\n')[0]); }
      if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errs.push('console.error: ' + m.params.args.map(a => a.value ?? a.description).join(' ').slice(0, 200));
      if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') errs.push('log: ' + m.params.entry.text.slice(0, 200) + (m.params.entry.url ? ' ' + m.params.entry.url : ''));
    };
    const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
    await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    const url = /^[a-z]+:\/\//.test(p) ? p : 'file://' + resolve(p.split('#')[0]) + (p.includes('#') ? '#' + p.split('#').slice(1).join('#') : '');
    const loaded = new Promise(r => ws.addEventListener('message', e => { if (JSON.parse(e.data).method === 'Page.loadEventFired') r(); }));
    await send('Page.navigate', { url });
    await Promise.race([loaded, sleep(15000)]);
    await sleep(wait);
    if (tiles) {
      const dir = join(tiles, basename(p.split('#')[0]).replace(/\.html?$/, '') + (p.includes('#') ? '_' + p.split('#')[1].replace(/\W+/g, '_') : ''));
      mkdirSync(dir, { recursive: true });
      const r = await send('Runtime.evaluate', { expression: 'document.documentElement.scrollHeight', returnByValue: true });
      const total = Math.min(r.result.result.value || H, 40000);
      for (let y = 0, k = 0; y < total; y += H, k++) {
        await send('Runtime.evaluate', { expression: `window.scrollTo(0, ${y})` }); await sleep(250);
        const s = await send('Page.captureScreenshot', { format: 'png' });
        writeFileSync(join(dir, `t${String(k).padStart(2, '0')}.png`), Buffer.from(s.result.data, 'base64'));
      }
    }
    if (errs.length) bad++;
    console.log((errs.length ? '✗ ' : '✓ ') + p + (errs.length ? '\n    ' + [...new Set(errs)].join('\n    ') : ''));
    ws.close();
    await fetch(`http://127.0.0.1:${port}/json/close/${tgt.id}`).catch(() => {});
  }
} finally { chrome.kill(); }
console.log(`${pages.length - bad}/${pages.length} pages without errors`);
process.exit(bad ? 1 : 0);
