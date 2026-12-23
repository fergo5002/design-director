#!/usr/bin/env node
// Capture a reference so it can be stolen from: pictures first, then the numbers behind them.
//
//   node capture.mjs <id> <url|file> [--viewports desktop,phone] [--full] [--scroll 4] [--parts] [--sel "css"] [--open "css >> css >> key:x"]...
//
// Writes ~/.design-director/steal/shots/<id>/: <viewport>.jpg (the fold), full.jpg, phone-full.jpg, scroll-N.jpg, part-*.jpg
// (one strip per control: rest, hover, pressed, focus), sel-N.jpg, and anatomy/<id>.json beside it.
// It looks and never acts: no click but a cookie banner's, no form submitted, no sign-in.
// At most three browsers run at once on one machine, whoever starts them (DD_BROWSERS changes it).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fs.realpathSync(fileURLToPath(import.meta.url)));
const LIB = process.env.DD_LIBRARY || path.join(process.env.DDR_HOME || path.join(os.homedir(), '.design-director'), 'steal');
const argv = process.argv.slice(2);
const sels = [], opens = [];
const opts = { viewports: 'desktop,phone', scroll: '0' };
const pos = [];
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === '--sel') sels.push(argv[++i]);
  else if (a === '--open') opens.push(argv[++i]);
  else if (a === '--viewports' || a === '--scroll' || a === '--wait' || a === '--storage-state') opts[a.slice(2)] = argv[++i];
  else if (a.startsWith('--')) opts[a.slice(2)] = true;
  else pos.push(a);
}
const [id, target] = pos;
if (!id || !target || !/^[a-z0-9][a-z0-9-]{1,70}$/.test(id)) {
  console.error('usage: node capture.mjs <id: a-z 0-9 -> <url|file> [--viewports desktop,phone,wide] [--full] [--scroll 4] [--parts] [--sel "css"] [--wait ms]');
  process.exit(2);
}
const url = /^[a-z]+:\/\//i.test(target) ? target : fs.existsSync(target) ? pathToFileURL(path.resolve(target)).href : 'https://' + target;
const VIEW = {
  desktop: { width: 1512, height: 820, deviceScaleFactor: 1 },
  wide: { width: 1920, height: 1080, deviceScaleFactor: 1 },
  phone: { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
};

function load() {
  for (const root of [path.dirname(HERE), process.cwd()]) {
    try { return createRequire(path.join(root, 'package.json'))('playwright'); } catch { /* next */ }
  }
  console.error('Playwright not found. In the design-director repo run: npm install && npx playwright install chromium');
  process.exit(2);
}

// ------------------------------------------------------------------ two browsers at a time
const SLOTS = path.join(os.tmpdir(), `dd-capture-slots-${os.userInfo().username.replace(/\W/g, '') || 'me'}`);
let slot = null;
const alive = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
async function acquire() {
  fs.mkdirSync(SLOTS, { recursive: true });
  const n = Math.max(1, parseInt(process.env.DD_BROWSERS || '3', 10));
  const until = Date.now() + 8 * 60e3;
  while (Date.now() < until) {
    for (let i = 0; i < n; i++) {
      const f = path.join(SLOTS, `s${i}`);
      try { fs.writeFileSync(f, String(process.pid), { flag: 'wx' }); slot = f; return; } catch (e) { if (e.code !== 'EEXIST') { console.error(`Cannot write to ${SLOTS}: ${e.message}`); process.exit(3); } }
      try { const pid = parseInt(fs.readFileSync(f, 'utf8'), 10); if (pid && !alive(pid)) fs.unlinkSync(f); } catch { /* raced */ }
    }
    await new Promise((r) => setTimeout(r, 400 + Math.random() * 600));
  }
  console.error('No browser slot came free in eight minutes: the machine is busy, try again later.');
  process.exit(3);
}
const release = () => { if (slot) { try { fs.unlinkSync(slot); } catch { /* gone */ } slot = null; } };
process.on('exit', release);
for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => process.exit(130));

// ------------------------------------------------------------------ measured in the page
function anatomy() {
  const vw = document.documentElement.clientWidth, vh = window.innerHeight;
  const vis = (el) => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  const all = [...document.querySelectorAll('body *')].slice(0, 5000).filter(vis);
  const own = (el) => [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join('').trim();
  const bump = (m, k, w) => k && m.set(k, (m.get(k) || 0) + w);
  const top = (m, n) => { const t = [...m.values()].reduce((a, b) => a + b, 0) || 1; return [...m].sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, w]) => `${k} ${Math.round(100 * w / t)}%`); };
  const clear = (c) => !c || c === 'transparent' || /rgba\(.*, 0\)$/.test(c);
  const fam = new Map(), size = new Map(), ink = new Map(), bg = new Map(), rad = new Map(), sh = new Map(), dur = new Map(), gap = new Map();
  bump(bg, [document.body, document.documentElement].map((e) => getComputedStyle(e).backgroundColor).find((c) => !clear(c)) || 'rgb(255, 255, 255)', vw * vh);      // a page with no ground of its own is the browser's white
  for (const el of all) {
    const s = getComputedStyle(el), r = el.getBoundingClientRect(), t = own(el);
    if (t) { bump(fam, s.fontFamily.split(',')[0].replace(/["']/g, ''), t.length); bump(size, `${Math.round(parseFloat(s.fontSize) * 10) / 10}/${s.fontWeight}`, t.length); bump(ink, s.color, t.length); }
    if (!clear(s.backgroundColor)) bump(bg, s.backgroundColor, Math.min(r.width, vw) * Math.min(r.height, 2000));
    if (s.borderTopLeftRadius !== '0px') bump(rad, s.borderTopLeftRadius, 1);
    if (s.boxShadow !== 'none') bump(sh, s.boxShadow.slice(0, 120), 1);
    if (s.transitionDuration !== '0s') bump(dur, `${s.transitionProperty.split(',')[0]} ${s.transitionDuration.split(',')[0]} ${s.transitionTimingFunction.split(/,(?![^(]*\))/)[0]}`, 1);
    if (s.columnGap && s.columnGap !== 'normal' && s.columnGap !== '0px') bump(gap, s.columnGap, 1);
  }
  const role = (sel) => { const el = [...document.querySelectorAll(sel)].find(vis); if (!el) return undefined; const s = getComputedStyle(el), r = el.getBoundingClientRect();
    return { text: (el.innerText || '').trim().slice(0, 80), font: `${s.fontFamily.split(',')[0].replace(/["']/g, '')} ${s.fontSize}/${s.lineHeight} w${s.fontWeight} ls${s.letterSpacing}`, colour: s.color, width: Math.round(r.width) }; };
  const tables = [...document.querySelectorAll('table,[role=table],[role=grid]')].filter(vis).slice(0, 3).map((t) => {
    const rows = [...t.querySelectorAll('tr,[role=row]')].filter(vis);
    const hs = rows.slice(1).map((r) => Math.round(r.getBoundingClientRect().height)).sort((a, b) => a - b);
    const c = rows[1] && rows[1].querySelector('td,[role=cell],[role=gridcell]'), h = rows[0] && rows[0].querySelector('th,[role=columnheader],td');
    const d = (e) => { if (!e) return null; const s = getComputedStyle(e); return { font: `${s.fontSize} w${s.fontWeight}`, colour: s.color, padding: s.padding, borderBottom: s.borderBottom, align: s.textAlign, nums: s.fontVariantNumeric }; };
    return { rows: rows.length, columns: rows[0] ? rows[0].children.length : 0, rowHeight: hs[Math.floor(hs.length / 2)], header: d(h), cell: d(c) };
  });
  const fields = [...document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),select,textarea')].filter(vis).slice(0, 2).map((e) => { const s = getComputedStyle(e); return { height: Math.round(e.getBoundingClientRect().height), radius: s.borderRadius, border: s.border, font: s.fontSize, padding: s.padding, bg: s.backgroundColor }; });
  const fold = all.filter((e) => own(e) && e.getBoundingClientRect().top < vh).map(own).join(' ').split(/\s+/).filter(Boolean).length;
  return {
    title: document.title, words: (document.body.innerText || '').split(/\s+/).filter(Boolean).length, foldWords: fold, screens: +(document.documentElement.scrollHeight / vh).toFixed(1),
    families: top(fam, 4), sizes: top(size, 9), ink: top(ink, 5), grounds: top(bg, 6), radii: top(rad, 4), shadows: top(sh, 3), gaps: top(gap, 4), transitions: top(dur, 5),
    roles: { h1: role('h1'), h2: role('h2'), p: role('main p, p'), nav: role('nav a, header a') }, tables, fields,
    media: { images: document.images.length, videos: document.querySelectorAll('video').length, canvases: document.querySelectorAll('canvas').length, svgs: document.querySelectorAll('svg').length },
  };
}
const FACE = (el) => { const s = getComputedStyle(el); return { bg: s.backgroundColor, image: s.backgroundImage.slice(0, 120), colour: s.color, border: s.border, shadow: s.boxShadow, transform: s.transform, outline: s.outlineStyle === 'none' ? 'none' : s.outline, opacity: s.opacity, filter: s.filter, underline: s.textDecorationLine }; };

// Each control's states, as a strip and as the properties that changed. The press is the :active state set by the browser's own
// inspector, so no handler on the page runs.
async function parts(page, dir, mine = () => true) {
  const out = [];
  const found = await page.evaluateHandle(() => {
    const seen = new Set(), keep = [];
    for (const el of document.querySelectorAll('button,a[class*="btn" i],a[class*="button" i],[role=button],[role=tab],nav a,header a,summary,tbody tr,input[type=text],input[type=email],input[type=search]')) {
      const r = el.getBoundingClientRect(), s = getComputedStyle(el);
      if (r.width < 20 || r.height < 14 || r.width > 1400 || r.height > 160 || r.top < 0 || r.top > 2400 || s.visibility === 'hidden' || s.display === 'none' || s.opacity === '0') continue;
      const k = [el.tagName, s.backgroundColor, s.borderRadius, Math.round(r.height / 4), s.fontSize, s.borderTopWidth].join('|');
      if (seen.has(k)) continue; seen.add(k); keep.push(el); if (keep.length >= 9) break;
    }
    return keep;
  });
  const els = (await found.getProperties()); let n = -1;
  const cdp = await page.context().newCDPSession(page); await cdp.send('DOM.enable'); await cdp.send('CSS.enable');
  const press = async (el, on) => { await el.evaluate((e) => e.setAttribute('data-dd-press', '')); const { root } = await cdp.send('DOM.getDocument', { depth: 0 }), { nodeId } = await cdp.send('DOM.querySelector', { nodeId: root.nodeId, selector: '[data-dd-press]' }); await el.evaluate((e) => e.removeAttribute('data-dd-press')); await cdp.send('CSS.forcePseudoState', { nodeId, forcedPseudoClasses: on ? ['hover', 'active'] : [] }); };
  for (const h of els.values()) {
    const el = h.asElement(); if (!el || !mine(++n)) continue;
    try {
      await el.scrollIntoViewIfNeeded({ timeout: 1500 });
      const b = await el.boundingBox(); if (!b) continue;
      const vp = page.viewportSize(), pad = 14;
      const clip = { x: Math.max(0, b.x - pad), y: Math.max(0, b.y - pad) };
      clip.width = Math.min(vp.width - clip.x, Math.min(b.width, 620) + pad * 2); clip.height = Math.min(vp.height - clip.y, b.height + pad * 2);
      if (clip.width < 8 || clip.height < 8) continue;
      const base = path.join(dir, `.p${n}`), files = [], states = {};
      const snap = async (name) => { const f = `${base}-${name}.png`; await page.screenshot({ path: f, clip, timeout: 8000 }); files.push(f); states[name] = await el.evaluate(FACE); };
      const cx = b.x + Math.min(b.width, 620) / 2, cy = b.y + b.height / 2;
      await page.mouse.move(2, 2); await page.waitForTimeout(200); await snap('rest');
      await page.mouse.move(cx, cy, { steps: 4 }); await page.waitForTimeout(380); await snap('hover');
      await press(el, true); await page.waitForTimeout(180); await snap('pressed'); await press(el, false);
      await page.mouse.move(2, 2, { steps: 2 }); await page.waitForTimeout(150);
      await page.keyboard.press('Shift'); await el.evaluate((e) => e.focus({ focusVisible: true, preventScroll: true })); await page.waitForTimeout(200); await snap('focus');
      await el.evaluate((e) => e.blur());
      const box = await el.evaluate((e) => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return { tag: e.tagName.toLowerCase(), text: (e.innerText || e.placeholder || e.getAttribute('aria-label') || '').trim().slice(0, 50), height: Math.round(r.height), width: Math.round(r.width), padding: s.padding, radius: s.borderRadius, font: `${s.fontSize} w${s.fontWeight}`, transition: s.transition.slice(0, 200), cursor: s.cursor }; });
      const diff = {};
      for (const k of ['hover', 'pressed', 'focus']) diff[k] = Object.fromEntries(Object.entries(states[k]).filter(([p, v]) => states.rest[p] !== v));
      const strip = path.join(dir, `part-${n}.jpg`);
      try { execFileSync('magick', [...files, '-background', '#ffffff', '-gravity', 'center', b.width > 420 ? '-append' : '+append', '-quality', '86', strip], { stdio: 'ignore' }); } catch { fs.copyFileSync(files[1], strip); /* no ImageMagick: the hover state on its own */ }
      files.forEach((f) => fs.rmSync(f, { force: true }));
      out.push({ shot: path.basename(strip), ...box, rest: states.rest, changes: diff });
    } catch { /* a control that moves or vanishes is skipped */ }
  }
  return out;
}

// Everything the page asked for has come, or ms ran out. A stream or a socket never ends, so neither is waited for (networkidle would).
const WAITS = new Set(['document', 'stylesheet', 'script', 'image', 'font', 'xhr', 'fetch']);
function pending(page) {
  const open = new Set();
  page.on('request', (q) => { if (WAITS.has(q.resourceType())) open.add(q); });
  for (const e of ['requestfinished', 'requestfailed']) page.on(e, (q) => open.delete(q));
  return async (ms) => { const until = Date.now() + ms; for (let calm = 0; Date.now() < until && calm < 5;) { calm = open.size ? 0 : calm + 1; await page.waitForTimeout(100); } };
}

async function settle(page) {
  if (id === 'ours') return;                               // our own page is under review, maybe signed in: never press its buttons
  for (const t of [/^(reject|decline|deny)( all)?( cookies)?$/i, /^(only |use )?(necessary|essential)( cookies)?( only)?$/i, /^(accept|allow|agree)( all)?( cookies)?$/i, /^(got it|ok|i agree|continue)$/i]) {
    const b = page.getByRole('button', { name: t }).first();
    try { if (await b.isVisible() && await b.evaluate((e) => { for (let n = e, i = 0; n && i < 9; n = n.parentElement, i++) { const w = n.textContent || ''; if (w.length < 3000 && /cookie|consent|gdpr|tracking|privacy/i.test(w + n.id + n.className)) return true; } return false; })) { await b.click({ timeout: 1000 }); await page.waitForTimeout(400); break; } } catch { /* none */ }
  }
}

const { chromium } = load();
await acquire();
const kill = setTimeout(() => { console.error('capture timed out'); fs.rmSync(dir, { recursive: true, force: true }); process.exit(4); }, id === 'ours' ? 300e3 : 150e3);
const keep = path.join(LIB, 'shots', id), dir = `${keep}.new-${process.pid}`, rec = { id, url, captured: new Date().toISOString().slice(0, 10), shots: [] };
fs.mkdirSync(dir, { recursive: true }); fs.mkdirSync(path.join(LIB, 'anatomy'), { recursive: true });
let code = 0;
const loaded = new Set(), unopened = new Map();
const took = [];                                              // what each size got, kept even when another size fails
let browser;
try {
  browser = await chromium.launch({ args: ['--disable-gpu-sandbox'] });
  // The phone beside the laptop, and the controls in two halves, each on its own page: nearly all of this is waiting for a page
  // to settle. Two big sizes share file names, so they take turns. One that fails never costs the others their pictures.
  const names = opts.viewports.split(',').filter((v) => VIEW[v]);
  const size = async (name) => {
    const k = names.indexOf(name);
    const got = took[k] = [];
    const { width, height, ...rest } = VIEW[name];
    const ctx = await browser.newContext({ viewport: { width, height }, ...rest, locale: 'en-US', ...(opts['storage-state'] ? { storageState: opts['storage-state'] } : {}) });
    ctx.on('request', (q) => { try { if (q.url().startsWith('file:')) loaded.add(fileURLToPath(q.url().split(/[?#]/)[0])); } catch { /* '//cdn...' in a local file: an address, not a file */ } });
    const page = await ctx.newPage(), quiet = pending(page);
    const listen = (p, label) => p.on('pageerror', (e) => (rec.errors ||= []).push(`${label}: ${String(e.message).split('\n')[0].slice(0, 160)}`));
    const lost = async (p, label) => { for (const g of await p.evaluate(() => [...document.images].filter((i) => i.complete && i.currentSrc && !i.naturalWidth && i.getBoundingClientRect().width > 1).map((i) => i.currentSrc.slice(0, 200)))) { const m = `${label}: ${g}`; if (!(rec.missing ||= []).includes(m)) rec.missing.push(m); } if (!rec.missing?.length) delete rec.missing; };
    const walk = async () => { const h = await page.evaluate(() => document.documentElement.scrollHeight); for (let y = 0; y < Math.min(h, 14000); y += height * 0.9) { await page.evaluate((v) => window.scrollTo({ top: v, behavior: 'instant' }), y); await page.waitForTimeout(150); } await quiet(3000); await lost(page, name); await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' })); await page.waitForTimeout(250); };
    listen(page, name);
    const shot = async (f, o = {}) => { await page.screenshot({ path: path.join(dir, f), type: 'jpeg', quality: 80, timeout: 20000, ...o }); got.push(f); };
    const res = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 40000 });
    const status = res ? res.status() : 200;
    await quiet(8000);
    await settle(page); await page.waitForTimeout(parseInt(opts.wait || '900', 10));
    const txt = await page.evaluate(() => (document.title + ' ' + (document.body.innerText || '')).slice(0, 600));
    if (status >= 400 || id !== 'ours' && /just a moment|verify you are human|attention required|access denied|are you a robot/i.test(txt)) { rec.blocked = `${status} ${txt.slice(0, 80)}`; code = 5; await ctx.close(); return; }
    rec.landed ||= page.url();
    await shot(`${name}.jpg`);
    const half = async (which, again = true) => {
      let p3;
      try {
        p3 = await ctx.newPage(); const calm = pending(p3), res3 = await p3.goto(url, { waitUntil: 'domcontentloaded', timeout: 40000 });
        if (res3 && res3.status() >= 400) throw new Error(`the page answered ${res3.status()}`);
        await calm(8000); await settle(p3); await p3.waitForTimeout(parseInt(opts.wait || '900', 10));
        return await parts(p3, dir, (n) => n % 2 === which);
      } catch (e) { if (again) { await p3?.close().catch(() => {}); p3 = null; return half(which, false); } rec.parts_lost = e.message.split('\n')[0]; return []; } finally { await p3?.close().catch(() => {}); }
    };
    const controls = opts.parts && name !== 'phone' ? Promise.all([half(0), half(1)]) : null;
    const a = await page.evaluate(anatomy);
    await lost(page, name);
    if (name === 'phone') rec.phone = { words: a.words, screens: a.screens, sizes: a.sizes, roles: a.roles }; else rec[name === 'desktop' ? 'page' : name] = a;
    if (name === 'phone' && opts.full) { const h = await page.evaluate(() => document.documentElement.scrollHeight); await walk(); await shot('phone-full.jpg', { fullPage: true, clip: { x: 0, y: 0, width, height: Math.min(h, 9000) } }); }
    if (name !== 'phone') {
      const h = await page.evaluate(() => document.documentElement.scrollHeight);
      for (let i = 1; i <= Math.min(12, +opts.scroll) && i * height < h; i++) { await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), i * height * 0.92); await page.waitForTimeout(650); await shot(`scroll-${i}.jpg`); }
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
      if (opts.full) { await walk(); await shot('full.jpg', { fullPage: true, clip: { x: 0, y: 0, width, height: Math.min(h, 7000) } }); }
      for (const [i, s] of sels.entries()) { const l = page.locator(s).first(); try { await l.scrollIntoViewIfNeeded({ timeout: 2500 }); await page.waitForTimeout(300); await l.screenshot({ path: path.join(dir, `sel-${i}.jpg`), type: 'jpeg', quality: 84, timeout: 8000 }); got.push(`sel-${i}.jpg`); } catch { console.error(`selector found nothing: ${s}`); } }
      if (controls) { rec.parts = (await controls).flat().sort((x, y) => parseInt(x.shot.slice(5), 10) - parseInt(y.shot.slice(5), 10)); got.push(...rec.parts.map((x) => x.shot)); }
    }
    // what only shows once you use it, at this size: each --open is a path of clicks, "row >> .chase", or "key:c", from a fresh page
    for (const [i, o] of opens.entries()) {
      const p2 = await ctx.newPage(), f = `${name === 'phone' ? 'phone-' : ''}open-${i + 1}.jpg`; listen(p2, `after ${o}`);
      try {
        await p2.goto(url, { waitUntil: 'domcontentloaded', timeout: 40000 }); await settle(p2); await p2.waitForTimeout(parseInt(opts.wait || '900', 10));
        for (const step of o.split('>>').map((x) => x.trim()).filter(Boolean)) { if (step.startsWith('key:')) await p2.keyboard.press(step.slice(4)); else await p2.locator(step).first().click({ timeout: 4000 }); await p2.waitForTimeout(500); }
        await p2.screenshot({ path: path.join(dir, f), type: 'jpeg', quality: 84 }); got.push(f); await lost(p2, `after ${o}`); unopened.set(o, null);
      } catch (e) { if (!unopened.has(o)) unopened.set(o, e.message.split('\n')[0]); }      // a menu may live at one size only: it counts as unopened when no size could open it
      await p2.close();
    }
    await ctx.close();
  };
  const turns = [names.filter((n) => n !== 'phone'), names.filter((n) => n === 'phone')].map(async (group) => { for (const n of group) await size(n); });
  const failed = (await Promise.allSettled(turns)).find((x) => x.status === 'rejected');
  if (failed) throw failed.reason;
} catch (e) { rec.error = /Executable doesn't exist/.test(e.message) ? 'Chromium is not installed: npx playwright install chromium' : /missing dependencies/i.test(e.message) ? 'Chromium needs system libraries: npx playwright install --with-deps chromium' : e.message.trim().split('\n')[0]; code = 1; } finally { await browser?.close().catch(() => {}); clearTimeout(kill); release(); rec.shots.push(...took.flat()); }
// New pictures go over the old ones only when there are some: a site that now blocks us must not cost us what we had.
for (const k of ['errors', 'missing']) if (rec[k]) rec[k] = [...new Set(rec[k])];
rec.loaded = [...loaded]; if ([...unopened.values()].some(Boolean)) rec.unopened = [...unopened].filter(([, why]) => why).map(([o, why]) => `${o}: ${why}`);
if (id !== 'ours') { delete rec.loaded; delete rec.landed; }
const old = path.join(LIB, 'anatomy', `${id}.json`), had = id !== 'ours' && (rec.blocked || rec.error || rec.parts_lost) && fs.existsSync(old) ? JSON.parse(fs.readFileSync(old, 'utf8')) : {};      // half an answer adds to what we had
if (rec.parts_lost && had.parts && (rec.parts || []).length < had.parts.length) delete rec.parts;
if (rec.shots.length) { fs.mkdirSync(keep, { recursive: true }); for (const f of fs.readdirSync(dir)) if (!f.startsWith('.p')) fs.copyFileSync(path.join(dir, f), path.join(keep, f)); fs.writeFileSync(path.join(LIB, 'anatomy', `${id}.json`), JSON.stringify({ ...had, ...rec, shots: [...new Set([...(had.shots || []), ...rec.shots])] }, null, 1) + '\n'); }
fs.rmSync(dir, { recursive: true, force: true });
const p = rec.page || rec.wide;
console.log(JSON.stringify({ id, url, ok: code === 0, error: rec.error, blocked: rec.blocked, errors: rec.errors, missing: rec.missing, dir: keep, shots: rec.shots, summary: p && { foldWords: p.foldWords, families: p.families, sizes: p.sizes.slice(0, 6), grounds: p.grounds.slice(0, 4), radii: p.radii, h1: p.roles.h1, table: p.tables[0], transitions: p.transitions.slice(0, 3) }, parts: (rec.parts || []).map((x) => ({ shot: x.shot, text: x.text, h: x.height, hover: Object.keys(x.changes.hover), pressed: Object.keys(x.changes.pressed) })) }, null, 1));
process.exit(code);
