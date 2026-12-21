#!/usr/bin/env node
// ฉาก GPU 3 ไฟล์ของขั้นที่ 6 (evidence/gif/gpu-e2e.gif · gpu-load.gif · gpu-failover.gif) ด้วย Playwright + ffmpeg-static
// กติกา GIF เดียวกับ scripts/make-gifs.mjs: 10 fps · กว้าง 960 px · ≤ 3 MB · ≤ 20 วินาที (ย่อเฉพาะ "ช่วงรอ" ที่สคริปต์บันทึกไว้)
// ไม่ผ่าน playwright test runner · ไม่ใช้ ENABLE_TEST_API (ทำผ่านหน้าเว็บจริงเท่านั้น)
//
// วิธีใช้ (Git Bash บน Windows · ครั้งแรก: cd hw/test/e2e && npm ci && npx playwright install chromium)
//   cd hw/test/e2e
//   export SEED_PASSWORD='<รหัสผ่านของบัญชี seed ตาม .env ของ hw/app>'   # ชื่อ env เดียวกับที่ hw/app ใช้ seed · ห้ามเขียนรหัสลงไฟล์
//   BASE=http://127.0.0.1:3430                                           # เว็บบนเครื่องเรา (โหมด GPU)
//   # ช่วง serve · ORDER10.tsv ที่ดึงจาก ~/hw-run/c1 ของเครื่องเช่า (ภาพ 10 ไฟล์อยู่โฟลเดอร์เดียวกับ ORDER10.tsv)
//   node scripts/gpu-scenes.mjs e2e --base $BASE --items ./c1/ORDER10.tsv --out-md ../../results/E2E.md
//   # ช่วง load (แบบที่ 3) · เริ่มหลัง loadgen เริ่มยิง
//   node scripts/gpu-scenes.mjs load --base $BASE --seconds 18
//   # ช่วง failover · เริ่มตอนวินาทีที่ ~24 ของ failover
//   node scripts/gpu-scenes.mjs failover --base $BASE --seconds 20
// ตัวเลือกเพิ่ม: --gif-dir <โฟลเดอร์> (ค่าเริ่ม hw/evidence/gif) · --headed (ดูเบราว์เซอร์)
// env: CHROME_PATH (ถ้าใช้ chromium ที่ติดตั้งเอง) · SEED_PASSWORD (จำเป็น) · STAFF_USER (staff1) · ADMIN_USER (admin1) · STAFF_PASSWORD/ADMIN_PASSWORD (ถ้าต่างจาก SEED_PASSWORD)
import { chromium } from '@playwright/test';
import ffmpeg from 'ffmpeg-static';
import { execFileSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const E2E = path.resolve(HERE, '..');
const FPS = 10, WIDTH = 960, MAX_FRAMES = 200, MAX_BYTES = 3 * 1024 * 1024;
const VIEW = { width: 1280, height: 800 };
const FINAL = new Set(['OK', 'WARN', 'ALERT', 'INVALID', 'ERROR']);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/* ------------------------------- arguments ------------------------------- */
const [cmd, ...rest] = process.argv.slice(2);
const opt = {};
for (let i = 0; i < rest.length; i++) {
  const k = rest[i];
  if (!k.startsWith('--')) die(`อาร์กิวเมนต์ไม่รู้จัก: ${k}`);
  const name = k.slice(2);
  if (name === 'headed') opt.headed = true;
  else opt[name] = rest[++i];
}
function die(msg) { console.error(`✘ ${msg}`); process.exit(2); }
if (!['e2e', 'load', 'failover'].includes(cmd)) die('ใช้: node scripts/gpu-scenes.mjs <e2e|load|failover> --base <url> … (ดูหัวไฟล์)');
if (!opt.base) die('ต้องระบุ --base <url>');
const BASE = opt.base.replace(/\/$/, '');
const GIF_DIR = path.resolve(opt['gif-dir'] ?? path.resolve(E2E, '..', '..', 'evidence', 'gif'));
const STAFF = process.env.STAFF_USER || 'staff1';
const ADMIN = process.env.ADMIN_USER || 'admin1';
const PASS = process.env.SEED_PASSWORD;
const STAFF_PASS = process.env.STAFF_PASSWORD || PASS;
const ADMIN_PASS = process.env.ADMIN_PASSWORD || PASS;
if (!STAFF_PASS || !ADMIN_PASS) die('ตั้ง env SEED_PASSWORD ก่อน (รหัสผ่านบัญชี seed ของ hw/app)');

/* -------------------------------- recording -------------------------------- */
// ช่วงรอ (วินาทีนับจากเริ่มวิดีโอ) → ย่อใน GIF เหมือน make-gifs.mjs
class Rec {
  constructor(browser, name) { this.browser = browser; this.name = name; this.waits = []; }
  async open(storageState) {
    this.dir = fs.mkdtempSync(path.join(os.tmpdir(), `gpu-${this.name}-`));
    this.ctx = await this.browser.newContext({ viewport: VIEW, recordVideo: { dir: this.dir, size: VIEW }, storageState });
    this.t0 = Date.now();
    // build-stamp ติดขอบล่างของจอเสมอ (องค์ประกอบเดิมของหน้า ไม่สร้างข้อมูลใหม่) ให้เห็นทุกเฟรม
    await this.ctx.addInitScript(() => {
      const css = '.build-stamp{position:fixed!important;left:0;right:0;bottom:0;z-index:2147483000}body{padding-bottom:44px}';
      const add = () => { const s = document.createElement('style'); s.textContent = css; document.head.appendChild(s); };
      if (document.head) add(); else document.addEventListener('DOMContentLoaded', add);
    });
    this.page = await this.ctx.newPage();
    return this.page;
  }
  now() { return (Date.now() - this.t0) / 1000; }
  async wait(fn) { const a = this.now(); try { return await fn(); } finally { this.waits.push([a, this.now()]); } }
  async close() {
    const video = this.page.video();
    await this.ctx.close();
    this.video = await video.path();
  }
}

function pickFrames(total, waits, keep) {
  const inWait = (t) => waits.findIndex(([a, b]) => t >= a && t < b);
  const picked = [], buckets = new Map();
  for (let i = 0; i < total; i++) {
    const w = inWait(i / FPS);
    if (w < 0) { picked.push(i); continue; }
    if (!buckets.has(w)) buckets.set(w, []);
    buckets.get(w).push(i);
  }
  for (const [w, idx] of buckets) {
    const kw = waits[w][2] ?? keep; // ช่วงหัว/ท้ายของฉาก (ก่อนหน้าโหลด · หลังจบ) ระบุ keep เองได้
    const k = Math.max(1, Math.min(idx.length, Math.round(kw * FPS)));
    for (let j = 0; j < k; j++) picked.push(idx[Math.floor((j * idx.length) / k)]);
  }
  return [...new Set(picked)].sort((a, b) => a - b);
}

function makeGif(rec, outName) {
  fs.mkdirSync(GIF_DIR, { recursive: true });
  const dir = path.join(rec.dir, 'frames');
  fs.mkdirSync(dir, { recursive: true });
  execFileSync(ffmpeg, ['-v', 'error', '-i', rec.video, '-vf', `fps=${FPS},scale=${WIDTH}:-2:flags=lanczos,mpdecimate=hi=64*30:lo=64*12:frac=0.5,fps=${FPS}`, '-fps_mode', 'cfr', path.join(dir, 'f%05d.png')]);
  const frames = fs.readdirSync(dir).filter((f) => f.startsWith('f')).sort();
  let mode = 'จริง', picked = pickFrames(frames.length, rec.waits, 1.0);
  for (const keep of [0.5, 0.3]) if (picked.length > MAX_FRAMES) { picked = pickFrames(frames.length, rec.waits, keep); mode = `ช่วงรอเหลือ ${keep} s`; }
  if (picked.length <= MAX_FRAMES && picked.length < frames.length) mode = 'เร่งเฉพาะช่วงรอ';
  if (picked.length > MAX_FRAMES) {
    const u = picked.length / MAX_FRAMES;
    picked = Array.from({ length: MAX_FRAMES }, (_, j) => picked[Math.floor(j * u)]);
    mode = `เร่งทั้งคลิป ×${u.toFixed(2)}`;
  }
  const seq = path.join(dir, 'seq'); fs.mkdirSync(seq);
  picked.forEach((i, j) => fs.copyFileSync(path.join(dir, frames[i]), path.join(seq, `s${String(j).padStart(5, '0')}.png`)));
  const gif = path.join(GIF_DIR, outName);
  let size = 0, colors = 0;
  for (const c of [64, 48, 32, 24, 16]) {
    execFileSync(ffmpeg, ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(seq, 's%05d.png'), '-vf',
      `split[a][b];[a]palettegen=max_colors=${c}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`, '-r', String(FPS), '-loop', '0', gif]);
    size = fs.statSync(gif).size; colors = c;
    if (size <= MAX_BYTES) break;
  }
  fs.rmSync(rec.dir, { recursive: true, force: true });
  const sec = picked.length / FPS, ok = size <= MAX_BYTES && sec <= 20;
  console.log(`${ok ? '✔' : '✘'} ${gif}: วิดีโอ ${(frames.length / FPS).toFixed(1)}s → GIF ${sec.toFixed(1)}s ${picked.length} เฟรม ${Math.round(size / 1024)} KB สี ${colors} · ${mode}`);
  return ok;
}

/* ---------------------------------- web ---------------------------------- */
async function login(page, user, pass) {
  await page.goto(`${BASE}/login`, { waitUntil: 'domcontentloaded' });
  await page.getByTestId('login-username').fill(user);
  await page.getByTestId('login-password').fill(pass);
  await Promise.all([
    page.waitForURL((u) => !u.pathname.startsWith('/login'), { timeout: 20_000 }),
    page.getByTestId('login-submit').click(),
  ]).catch(async () => {
    const err = await page.getByTestId('login-error').textContent().catch(() => '');
    throw new Error(`ล็อกอิน ${user} ไม่สำเร็จ ${err ?? ''}`);
  });
}

async function stampInfo(page) {
  const s = page.getByTestId('build-stamp');
  await s.waitFor({ state: 'visible', timeout: 15_000 });
  return { tag: await s.getAttribute('data-tag'), mode: await s.getAttribute('data-ai-mode'), commit: await s.getAttribute('data-commit'), instance: await s.getAttribute('data-instance') };
}

async function caption(page, text) {
  await page.evaluate((t) => {
    let el = document.getElementById('gpu-scene-caption');
    if (!el) {
      el = document.createElement('div'); el.id = 'gpu-scene-caption';
      el.style.cssText = 'position:fixed;bottom:44px;right:8px;z-index:2147483001;background:#1d2733;color:#fff;font:600 14px/1.4 system-ui,sans-serif;padding:6px 12px;border-radius:6px;opacity:.92;max-width:60%';
      document.body.appendChild(el);
    }
    el.textContent = t;
  }, text).catch(() => {});
}

async function upstreams(page) {
  return page.$$eval('[data-testid="upstream-row"]', (rs) => rs.map((r) => ({ up: r.dataset.upstream, state: r.dataset.state, count: Number(r.dataset.count) })));
}

/** login แบบไม่อัด แล้วคืน storageState (ช่วงล็อกอินไม่ต้องอยู่ในฉาก load/failover) */
async function adminState(browser) {
  const ctx = await browser.newContext({ viewport: VIEW });
  const p = await ctx.newPage();
  await login(p, ADMIN, ADMIN_PASS);
  const st = await ctx.storageState();
  await ctx.close();
  return st;
}

/* --------------------------------- scenes --------------------------------- */
function readItems(file) {
  const lines = fs.readFileSync(file, 'utf8').split(/\r?\n/).filter((l) => l.trim());
  const head = lines.shift().split('\t');
  const col = (n) => { const i = head.indexOf(n); if (i < 0) die(`${file}: ไม่มีคอลัมน์ ${n} (ต้องเป็น ORDER10.tsv จาก session.sh serve: rank id file sha256)`); return i; };
  const [ri, ii, fi, si] = ['rank', 'id', 'file', 'sha256'].map(col);
  const dir = path.dirname(path.resolve(file));
  const items = lines.map((l) => {
    const c = l.split('\t');
    const p = path.join(dir, c[fi]);
    if (!fs.existsSync(p)) die(`ไม่พบภาพ ${p}`);
    const sha = crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
    if (sha !== c[si]) die(`sha256 ของ ${c[fi]} ไม่ตรงกับ ORDER10.tsv`);
    return { rank: Number(c[ri]), id: c[ii], file: c[fi], path: p };
  }).sort((a, b) => a.rank - b.rank);
  if (items.length !== 10) die(`${file}: ต้องมี 10 รายการ (พบ ${items.length})`);
  if (new Set(items.map((i) => i.file)).size !== 10) die('ชื่อไฟล์ซ้ำกัน');
  return items;
}

async function sceneE2E(browser) {
  if (!opt.items || !opt['out-md']) die('e2e ต้องมี --items <ORDER10.tsv> และ --out-md <E2E.md>');
  const items = readItems(opt.items);
  const rec = new Rec(browser, 'e2e');
  const page = await rec.open();
  await login(page, STAFF, STAFF_PASS);
  await page.goto(`${BASE}/submit`, { waitUntil: 'domcontentloaded' });
  const stamp = await stampInfo(page);
  await caption(page, `gpu-e2e · ${STAFF} ส่ง 10 รายการแรกของ ORDER`);
  await page.getByTestId('submit-files').setInputFiles(items.map((i) => i.path));
  await sleep(800);
  await page.getByTestId('submit-send').click();
  const ok = page.getByTestId('submit-ok');
  await rec.wait(() => ok.waitFor({ timeout: 120_000 }));
  const batchId = Number(await ok.getAttribute('data-batch-id'));
  const count = Number(await ok.getAttribute('data-count'));
  if (!batchId || count !== 10) throw new Error(`ส่งชุดได้ ${count} รายการ (batch ${batchId})`);
  await sleep(1200);

  await page.goto(`${BASE}/results`, { waitUntil: 'domcontentloaded' });
  await caption(page, `gpu-e2e · ชุดที่ ${batchId} · รอสถานะครบ 10 รายการ`);
  // รายการของชุดนี้: id ของแถว (data-id) จาก /api/items ของบัญชีเดียวกัน (กรอง batch_id)
  const batchRows = async () => {
    const r = await page.request.get(`${BASE}/api/items`);
    if (!r.ok()) throw new Error(`GET /api/items HTTP ${r.status()}`);
    return (await r.json()).items.filter((it) => it.batch_id === batchId);
  };
  const ids = (await batchRows()).map((it) => String(it.id));
  if (ids.length !== 10) throw new Error(`ชุด ${batchId} มี ${ids.length} รายการ`);
  const readDom = () => page.$$eval('[data-testid="result-row"]', (rs, want) => rs.filter((r) => want.includes(r.dataset.id))
    .map((r) => ({ rowId: r.dataset.id, item: r.dataset.item, status: r.dataset.status, request_id: r.dataset.requestId, upstream: r.dataset.upstream })), ids);
  const deadline = Date.now() + Number(opt.timeout ?? 600) * 1000;
  let dom = [];
  await rec.wait(async () => {
    for (;;) {
      dom = await readDom();
      if (dom.length === 10 && dom.every((d) => FINAL.has(d.status) && d.request_id)) return;
      if (Date.now() > deadline) throw new Error(`สถานะยังไม่ครบ: ${dom.map((d) => `${d.item}=${d.status}`).join(' ')}`);
      await sleep(500);
    }
  });
  const api = Object.fromEntries((await batchRows()).map((it) => [String(it.id), it]));
  await caption(page, `gpu-e2e · ครบ 10 รายการ · ชุดที่ ${batchId}`);
  for (const d of dom) await page.locator(`[data-testid="result-row"][data-id="${d.rowId}"]`).evaluate((el) => { el.style.outline = '3px solid #1f6feb'; }).catch(() => {});
  await page.locator('[data-testid="result-row"]').first().scrollIntoViewIfNeeded().catch(() => {});
  await sleep(2500);

  // E2E.md
  const byFile = Object.fromEntries(dom.map((d) => [d.item, d]));
  const rows = items.map((it) => {
    const d = byFile[it.file];
    if (!d) throw new Error(`ไม่พบแถวของ ${it.file} ใน /results`);
    const a = api[d.rowId] ?? {};
    return { ...it, ...d, utc: a.finished_at ?? new Date().toISOString() };
  });
  // admin1 → /telemetry
  await rec.wait(async () => {
    await page.request.post(`${BASE}/api/auth/logout`).catch(() => {});
    await page.context().clearCookies();
    await login(page, ADMIN, ADMIN_PASS);
  });
  await page.goto(`${BASE}/telemetry`, { waitUntil: 'domcontentloaded' });
  await caption(page, `gpu-e2e · ${ADMIN} /telemetry · upstream ทั้ง 2 กลุ่ม`);
  const seen = new Set(rows.map((r) => r.upstream).filter(Boolean));
  let ups = [];
  await rec.wait(async () => {
    for (let k = 0; k < 30; k++) {
      ups = await upstreams(page);
      if (ups.filter((u) => u.state === 'up').length >= 2) return;
      await sleep(1000);
    }
  });
  await sleep(3000);
  await rec.close();
  const upOk = ups.filter((u) => u.state === 'up').length >= 2;

  const md = [
    '# E2E · ขั้น C1 (10 รายการแรกของ ORDER ผ่านเว็บ)',
    '',
    `- เว็บ: ${BASE} · ผู้ส่ง ${STAFF} · ชุดที่ ${batchId} · บันทึกเมื่อ ${new Date().toISOString()}`,
    `- build-stamp: ${stamp.tag} · AI_MODE=${stamp.mode} · commit ${stamp.commit}${stamp.instance ? ` · instance ${stamp.instance}` : ''}`,
    `- ที่มา: ${path.basename(opt.items)} (sha256 ของภาพตรงทุกไฟล์) · ค่าในตารางอ่านจาก data-request-id · data-upstream · data-status ของหน้า /results · เวลา = finished_at ของรายการ`,
    `- /telemetry (${ADMIN}): ${ups.map((u) => `${u.up} ${u.state} (${u.count})`).join(' · ') || '—'}`,
    '',
    '| ลำดับ | id รายการ | request_id | x_upstream | สถานะ | เวลา UTC |',
    '|---|---|---|---|---|---|',
    ...rows.map((r) => `| ${r.rank} | ${r.id} | ${r.request_id} | ${r.upstream} | ${r.status} | ${r.utc} |`),
    '',
  ].join('\n');
  fs.mkdirSync(path.dirname(path.resolve(opt['out-md'])), { recursive: true });
  fs.writeFileSync(opt['out-md'], md, 'utf8');
  console.log(`✔ ${path.resolve(opt['out-md'])}: 10 แถว · upstream ในผล ${[...seen].join(', ')}`);
  console.log(`${upOk ? '✔' : '✘'} /telemetry: ${ups.map((u) => `${u.up}=${u.state}/${u.count}`).join(' ')}`);
  const gifOk = makeGif(rec, 'gpu-e2e.gif');
  return upOk && gifOk && seen.size >= 2 ? 0 : 1;
}

async function sceneTelemetry(browser, kind) {
  const seconds = Number(opt.seconds ?? (kind === 'load' ? 18 : 20));
  if (!(seconds > 0 && seconds <= 20)) die('--seconds ต้องอยู่ระหว่าง 1–20');
  const st = await adminState(browser);
  const rec = new Rec(browser, kind);
  const page = await rec.open(st);
  await rec.wait(async () => {
    await page.goto(`${BASE}/telemetry`, { waitUntil: 'domcontentloaded' });
    await stampInfo(page);
  });
  rec.waits.at(-1).push(0.3);
  const t0 = Date.now();
  const first = await upstreams(page);
  const log = [];
  let lastReload = Date.now();
  while (Date.now() - t0 < seconds * 1000) {
    const sec = ((Date.now() - t0) / 1000).toFixed(0);
    await caption(page, `gpu-${kind} · ${ADMIN} /telemetry · ${sec}/${seconds} s`);
    // หน้าอัปเดตเองทุก 1 s · ฉาก load รีเฟรชหน้าเต็มทุก 6 s ด้วย
    if (kind === 'load' && Date.now() - lastReload > 6000) { await page.reload({ waitUntil: 'domcontentloaded' }); lastReload = Date.now(); }
    const u = await upstreams(page).catch(() => []);
    log.push({ t: new Date().toISOString(), u });
    await sleep(1000);
  }
  const last = log.at(-1)?.u ?? [];
  rec.waits.push([rec.now(), 1e9, 0.2]);
  await rec.close();
  const cnt = (arr, up) => arr.find((x) => x.up === up)?.count ?? 0;
  const names = [...new Set([...first, ...last].map((x) => x.up))];
  let ok = true;
  if (kind === 'load') {
    const inc = names.filter((n) => cnt(last, n) > cnt(first, n));
    for (const n of names) console.log(`  ${n}: ${cnt(first, n)} → ${cnt(last, n)}`);
    ok = inc.length >= 2;
    console.log(`${ok ? '✔' : '✘'} ตัวนับเพิ่มขึ้น ${inc.length} กลุ่ม (ต้อง ≥ 2)`);
  } else {
    const trans = [];
    const prev = {};
    for (const e of log) for (const x of e.u) { if (prev[x.up] && prev[x.up] !== x.state) trans.push(`${e.t} ${x.up} ${prev[x.up]}→${x.state}`); prev[x.up] = x.state; }
    for (const n of names) console.log(`  ${n}: ${first.find((x) => x.up === n)?.state ?? '-'}/${cnt(first, n)} → ${last.find((x) => x.up === n)?.state ?? '-'}/${cnt(last, n)}`);
    console.log(trans.length ? `  เปลี่ยนสถานะ: ${trans.join(' · ')}` : '  ไม่เห็นการเปลี่ยนสถานะในช่วงที่อัด');
    const down = last.filter((x) => x.state === 'down').length, upInc = names.filter((n) => last.find((x) => x.up === n)?.state === 'up' && cnt(last, n) > cnt(first, n));
    ok = down >= 1 && upInc.length >= 1;
    console.log(`${ok ? '✔' : '✘'} ปลายฉาก: down ${down} กลุ่ม · up ที่ยังรับงาน ${upInc.length} กลุ่ม`);
  }
  const gifOk = makeGif(rec, `gpu-${kind}.gif`);
  return ok && gifOk ? 0 : 1;
}

/* ---------------------------------- main ---------------------------------- */
const browser = await chromium.launch({ headless: !opt.headed, executablePath: process.env.CHROME_PATH || undefined });
let code = 1;
try {
  code = cmd === 'e2e' ? await sceneE2E(browser) : await sceneTelemetry(browser, cmd);
} catch (e) {
  console.error(`✘ ${cmd}: ${e.message}`);
} finally {
  await browser.close();
}
process.exit(code);
