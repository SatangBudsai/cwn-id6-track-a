// ตัวช่วยร่วมของชุดทดสอบ CoolerCheck (TEST-PLAN หัวข้อ 1.1 ขั้นตอนมาตรฐาน)
// - Api   : เรียก API ตรงด้วย cookie ของแต่ละบัญชี (ใช้เตรียมข้อมูล · ตรวจ server · test API)
// - UI    : ทำงานผ่านเบราว์เซอร์จริง + แถบคำบรรยายและตารางผลตรวจบนหน้าเว็บ (ให้เห็นใน GIF)
// - ช่วงรอ (waitPhase) ถูกบันทึกเวลาไว้ใน runs/<TC>.json เพื่อให้ scripts/make-gifs.mjs เร่งเฉพาะช่วงรอ
import { test as base, expect, type Page, type Locator, type TestInfo } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { JPG, type F } from './data';

export const BASE = (process.env.BASE ?? 'http://127.0.0.1:3430').replace(/\/$/, '');
export const PROJECT = process.env.COMPOSE_PROJECT ?? process.env.COMPOSE_PROJECT_NAME ?? '';
export const TEST_KEY = process.env.TEST_KEY ?? 'hw-test-key';
export const PASS = process.env.SEED_PASSWORD ?? 'Hw-test-pass';
export const E2E_DIR = path.resolve(__dirname, '..');
export const HW_DIR = path.resolve(E2E_DIR, '..', '..');
export const APP_DIR = path.join(HW_DIR, 'app');
export const REPO_DIR = path.resolve(HW_DIR, '..');
const RUNS_DIR = path.join(E2E_DIR, 'runs');

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
export const FINAL = new Set(['OK', 'WARN', 'ALERT', 'INVALID', 'ERROR']);

/* ----------------------------------- docker ----------------------------------- */
/** docker compose -p $COMPOSE_PROJECT … (PR-21: ไม่แตะ project อื่น) */
export function dc(args: string[], opts: { timeout?: number } = {}): string {
  if (!PROJECT) throw new Error('ต้องตั้ง COMPOSE_PROJECT (ชื่อ compose project ของเว็บที่ทดสอบ)');
  const port = new URL(BASE).port || '80';
  return execFileSync('docker', ['compose', '-p', PROJECT, ...args], {
    cwd: APP_DIR,
    env: { ...process.env, COMPOSE_PROJECT_NAME: PROJECT, WEB_PORT: port },
    encoding: 'utf8',
    timeout: opts.timeout ?? 120_000,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
}
export function envFile(): Record<string, string> {
  const p = path.join(APP_DIR, '.env');
  const out: Record<string, string> = {};
  for (const line of fs.readFileSync(p, 'utf8').split('\n')) {
    const m = line.match(/^([A-Z0-9_]+)=(.*)$/);
    if (m) out[m[1]] = m[2].trim();
  }
  return out;
}
export function psql(sql: string): string {
  const e = envFile();
  return dc(['exec', '-T', 'db', 'psql', '-U', e.POSTGRES_USER, '-d', e.POSTGRES_DB, '-At', '-c', sql]).trim();
}

/* ------------------------------------ API ------------------------------------ */
export type Res = { status: number; data: any; headers: Headers };
export type Item = {
  id: number; item_name: string; unit: string; urgent: boolean; status: string; original_status: string;
  seq: number | null; attempts: number; upstream: string | null; cola: number; fanta: number; sprite: number; total: number;
  override_count: number;
};

export class Api {
  cookies: Record<string, string> = {};

  async login(user: string, password = PASS) {
    const r = await this.fetchRetry(`${BASE}/api/auth/login`, {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ username: user, password }), redirect: 'manual',
    });
    const setCookie = r.headers.get('set-cookie') ?? '';
    const m = setCookie.match(/cc_session=[^;]+/);
    if (r.status === 200 && m) this.cookies[user] = m[0];
    const body = await r.json().catch(() => ({}));
    return { status: r.status, setCookie, body };
  }

  private async fetchRetry(url: string, init: RequestInit): Promise<Response> {
    for (let k = 0; ; k++) {
      try { return await fetch(url, init); } catch (e: any) {
        if (k >= 3) throw new Error(`${init.method ?? 'GET'} ${url}: ${e.message}`);
        await sleep(400);
      }
    }
  }

  async req(user: string | null, method: string, p: string, o: { json?: unknown; form?: FormData; headers?: Record<string, string> } = {}): Promise<Res> {
    const h: Record<string, string> = { ...(o.headers ?? {}) };
    if (user) { if (!this.cookies[user]) await this.login(user); h.cookie = this.cookies[user]; }
    let body: any;
    if (o.json !== undefined) { h['content-type'] = 'application/json'; body = JSON.stringify(o.json); }
    if (o.form) body = o.form;
    const r = await this.fetchRetry(`${BASE}${p}`, { method, headers: h, body, redirect: 'manual' });
    const text = await r.text();
    let data: any = text; try { data = JSON.parse(text); } catch { /* text */ }
    return { status: r.status, data, headers: r.headers };
  }

  /** S-API-SUBMIT: POST /api/submit ตรง (ข้ามหน้าเว็บ) */
  async submit(user: string | null, files: F[], urgent = false): Promise<Res> {
    const fd = new FormData();
    for (const f of files) fd.append('files', new Blob([new Uint8Array(f.buffer)], { type: f.mimeType }), f.name);
    if (urgent) fd.append('urgent', 'true');
    return this.req(user, 'POST', '/api/submit', { form: fd });
  }

  async reset() {
    const r = await this.req(null, 'POST', '/api/test/reset', { headers: { 'X-Test-Key': TEST_KEY } });
    expect(r.status, 'S-RESET ต้องได้ 200').toBe(200);
  }
  async pause(paused = true) {
    const r = await this.req(null, 'POST', '/api/test/dispatcher', { json: { paused }, headers: { 'X-Test-Key': TEST_KEY } });
    expect(r.status, `S-${paused ? 'PAUSE' : 'RESUME'} ต้องได้ 200`).toBe(200);
  }
  resume() { return this.pause(false); }

  async items(user = 'reviewer1'): Promise<Item[]> {
    const r = await this.req(user, 'GET', '/api/items');
    if (r.status !== 200) throw new Error(`GET /api/items (${user}) → ${r.status}`);
    return r.data.items as Item[];
  }
  async item(id: number, user = 'reviewer1') { return this.req(user, 'GET', `/api/items/${id}`); }
  async telemetry() {
    const r = await this.req('admin1', 'GET', '/api/telemetry');
    if (r.status !== 200) throw new Error(`GET /api/telemetry → ${r.status}`);
    return r.data as { pending: number; paused: boolean; upstreams: { upstream: string; state: string; count: number }[] };
  }
  /** S-WAIT(k): รอให้มีครบ k รายการและทุกรายการได้สถานะสุดท้าย (PR-31) */
  async waitAll(k: number, timeoutMs = 60_000): Promise<Item[]> {
    const t0 = Date.now();
    let items: Item[] = [];
    while (Date.now() - t0 < timeoutMs) {
      items = await this.items();
      if (items.length === k && items.every((i) => FINAL.has(i.status))) return items;
      if (items.length > k) throw new Error(`S-WAIT(${k}): มี ${items.length} รายการ เกินที่คาด`);
      await sleep(500);
    }
    throw new Error(`S-WAIT(${k}): ครบ ${timeoutMs / 1000} วินาทีแล้วยังไม่ครบ (มี ${items.length} · ค้าง ${items.filter((i) => !FINAL.has(i.status)).length})`);
  }
  async waitPendingZero(timeoutMs = 60_000) {
    const t0 = Date.now();
    while (Date.now() - t0 < timeoutMs) {
      const t = await this.telemetry();
      if (t.pending === 0) return;
      await sleep(400);
    }
    throw new Error('telemetry pending ไม่เป็น 0 ภายในเวลา');
  }
  /** S-FILL(P): หยุด Dispatcher แล้วส่งชุดปกติผ่าน API จนค้าง = P */
  async fill(P: number, prefix = 'a9_f7_s5_fill') {
    await this.pause();
    let n = 0, b = 0;
    while (n < P) {
      const k = Math.min(30, P - n);
      const files: F[] = [];
      for (let i = 0; i < k; i++) files.push({ name: `${prefix}${b}_${String(i).padStart(2, '0')}.jpg`, mimeType: 'image/jpeg', buffer: JPG });
      const user = b % 2 === 0 ? 'staff1' : 'staff2';
      const r = await this.submit(user, files);
      if (r.status !== 201) throw new Error(`S-FILL: ชุดที่ ${b + 1} ได้ ${r.status} ${JSON.stringify(r.data)}`);
      n += k; b++;
    }
    const t = await this.telemetry();
    expect(t.pending, `S-FILL(${P}) telemetry pending`).toBe(P);
  }
  /** ส่งรายการจำนวนมากโดยรอ pending = 0 ก่อนส่งชุดถัดไป (EXPLORATION O-5) */
  async bulk(user: string, files: F[]) {
    for (let i = 0; i < files.length; i += 30) {
      await this.waitPendingZero();
      const r = await this.submit(user, files.slice(i, i + 30));
      if (r.status !== 201) throw new Error(`bulk ชุดที่ ${i / 30 + 1} ได้ ${r.status} ${JSON.stringify(r.data)}`);
    }
  }
}

/* ------------------------------------- UI ------------------------------------- */
type Check = { name: string; actual: string; expected: string; ok: boolean };
const fmt = (v: unknown) => (typeof v === 'string' ? v : JSON.stringify(v));

async function paint(page: Page, tc: string, caption: string, checks: Check[], final?: { status: string; error?: string }) {
  await page.evaluate(({ tc, caption, checks, final }) => {
    const doc = document;
    if (!doc.body) return;
    let cap = doc.getElementById('cc-e2e-cap');
    if (!cap) {
      cap = doc.createElement('div'); cap.id = 'cc-e2e-cap';
      cap.setAttribute('style', 'position:fixed;left:0;right:0;top:0;z-index:2147483647;pointer-events:none;background:#1f2937;color:#fff;font:600 14px/1.35 sans-serif;padding:5px 10px;opacity:.93');
      doc.body.appendChild(cap);
    }
    cap.textContent = `${tc} · ${caption}`;
    let box = doc.getElementById('cc-e2e-checks');
    if (!box) {
      box = doc.createElement('div'); box.id = 'cc-e2e-checks';
      doc.body.appendChild(box);
    }
    const big = !!final;
    box.setAttribute('style', `position:fixed;right:6px;bottom:6px;z-index:2147483647;pointer-events:none;background:rgba(255,255,255,.96);color:#111;border:3px solid ${final ? (final.status === 'passed' ? '#15803d' : '#b91c1c') : '#374151'};border-radius:6px;padding:6px 8px;font:${big ? 13 : 12}px/1.3 sans-serif;max-width:${big ? 74 : 52}%;max-height:${big ? 84 : 46}%;overflow:hidden`);
    const list = big ? checks : checks.slice(-7);
    const esc = (s: string) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c] as string));
    let html = '';
    if (final) {
      const pass = final.status === 'passed';
      const nOk = checks.filter((c) => c.ok).length;
      html += `<div style="font-weight:700;font-size:16px;color:${pass ? '#15803d' : '#b91c1c'}">${pass ? '✔ ผ่าน' : '✘ ไม่ผ่าน'} · ${esc(tc)} · ตรวจ ${nOk}/${checks.length} ข้อ</div>`;
      if (final.error) html += `<div style="color:#b91c1c;white-space:pre-wrap">${esc(final.error.slice(0, 260))}</div>`;
    } else if (list.length) html += '<div style="font-weight:700">ผลตรวจล่าสุด</div>';
    for (const c of list) {
      html += `<div style="color:${c.ok ? '#14532d' : '#b91c1c'}">${c.ok ? '✔' : '✘'} ${esc(c.name)}: <b>${esc(c.actual)}</b>${c.ok ? '' : ` (คาด ${esc(c.expected)})`}</div>`;
    }
    box.innerHTML = html;
    box.style.display = html ? 'block' : 'none';
  }, { tc, caption, checks, final }).catch(() => undefined);
}

export class UI {
  caption = 'เริ่ม';
  checks: Check[] = [];
  waits: [number, number][] = [];
  constructor(public page: Page, public api: Api, public tc: string, public t0: number) {
    page.on('load', () => { void paint(page, tc, this.caption, this.checks); });
  }
  rel() { return (Date.now() - this.t0) / 1000; }
  async say(text: string) { this.caption = text; await paint(this.page, this.tc, this.caption, this.checks); }
  async hold(ms = 900) { await this.page.waitForTimeout(ms); }

  /** ช่วงรอที่ไม่มีอะไรเปลี่ยนบนจอ → GIF เร่งเฉพาะช่วงนี้ */
  async waitPhase<T>(label: string, fn: () => Promise<T>): Promise<T> {
    await this.say(`⏳ ${label}`);
    const a = this.rel();
    try { return await fn(); } finally { this.waits.push([a, this.rel()]); }
  }

  check(name: string, actual: unknown, expected: unknown) {
    const ok = JSON.stringify(actual) === JSON.stringify(expected);
    this.checks.push({ name, actual: fmt(actual), expected: fmt(expected), ok });
    expect.soft(actual, name).toEqual(expected);
    void paint(this.page, this.tc, this.caption, this.checks);
    return ok;
  }
  ok(name: string, cond: boolean, actual: unknown, expected: string) {
    this.checks.push({ name, actual: fmt(actual), expected, ok: !!cond });
    expect.soft(cond, `${name}: ได้ ${fmt(actual)} คาด ${expected}`).toBe(true);
    void paint(this.page, this.tc, this.caption, this.checks);
    return !!cond;
  }

  async focus(loc: Locator) {
    await loc.first().scrollIntoViewIfNeeded().catch(() => undefined);
    await loc.first().evaluate((el: HTMLElement) => { el.style.outline = '4px solid #f59e0b'; el.style.outlineOffset = '-2px'; }).catch(() => undefined);
  }

  /** S-LOGIN(u) ผ่านหน้าเว็บ */
  async login(user: string, password = PASS) {
    await this.page.context().clearCookies();
    await this.page.goto('/login');
    await this.say(`ล็อกอิน ${user}`);
    await this.page.getByTestId('login-username').fill(user);
    await this.page.getByTestId('login-password').fill(password);
    await this.page.getByTestId('login-submit').click();
    if (password === PASS) await this.page.waitForURL((u) => !u.pathname.startsWith('/login'));
  }

  /** S-SUBMIT ผ่านหน้า /submit (ต้องล็อกอินเป็นผู้ส่งงานแล้ว) */
  async submit(files: F[], urgent = false, label = '') {
    const page = this.page;
    if (!page.url().includes('/submit')) await page.goto('/submit');
    await this.say(`ส่ง ${files.length} ไฟล์${urgent ? ' (ด่วน)' : ''} ${label}`);
    await page.getByTestId('submit-files').setInputFiles(files);
    const box = page.getByTestId('submit-urgent');
    if (urgent) await box.check(); else await box.uncheck();
    const rp = page.waitForResponse((r) => r.url().includes('/api/submit') && r.request().method() === 'POST');
    await page.getByTestId('submit-send').click();
    const r = await rp;
    const status = r.status();
    const headers = r.headers();
    let error = '';
    if (status !== 201) {
      await expect(page.getByTestId('submit-error')).toBeVisible();
      error = (await page.getByTestId('submit-error').innerText()).trim();
    } else {
      await expect(page.getByTestId('submit-ok')).toBeVisible();
    }
    return { status, headers, error };
  }

  row(name: string) { return this.page.locator(`[data-testid="result-row"][data-item="${name}"]`); }
  rows() { return this.page.getByTestId('result-row'); }
  async attrs(loc: Locator) {
    return loc.first().evaluate((el: HTMLElement) => ({ ...el.dataset, text: el.innerText.replace(/\s+/g, ' ') }));
  }
  /** เปิด /results แล้วรอให้มีแถวครบ k */
  async results(k?: number, settled = true) {
    if (!this.page.url().endsWith('/results')) await this.page.goto('/results');
    if (k !== undefined) await expect(this.rows()).toHaveCount(k, { timeout: 15_000 });
    // หน้า /results อัปเดตเองทุก 1 วินาที → รอให้หน้าตามทัน API (ไม่มีแถว QUEUED/PROCESSING) ก่อนอ่านค่า
    if (settled) await expect(this.page.locator('[data-testid="result-row"][data-status="QUEUED"], [data-testid="result-row"][data-status="PROCESSING"]')).toHaveCount(0, { timeout: 15_000 });
    await this.page.waitForTimeout(400);
  }
  async reportRows() {
    return this.page.getByTestId('report-row').evaluateAll((rs) => rs.map((r) => ({ ...(r as HTMLElement).dataset, text: (r as HTMLElement).innerText.replace(/\s+/g, ' ') })));
  }
  async reportRow(unit: string): Promise<Record<string, string>> {
    const rows = await this.reportRows();
    return (rows.find((r) => r.unit === unit) ?? {}) as Record<string, string>;
  }
}

/* ---------------------------------- fixtures ---------------------------------- */
export const test = base.extend<{ api: Api; ui: UI }>({
  api: async ({}, use) => {
    const api = new Api();
    const h = await api.req(null, 'GET', '/api/health');
    if (h.status !== 200) throw new Error(`Suspension: /api/health → ${h.status}`);
    await use(api);
    await api.resume().catch(() => undefined); // ความเสี่ยงหัวข้อ 5: Dispatcher ค้างหยุด
  },
  ui: async ({ page, api }, use, testInfo: TestInfo) => {
    const t0 = Date.now();
    const tc = testInfo.title.split(' ')[0];
    await page.goto('/login');
    const ui = new UI(page, api, tc, t0);
    await ui.say(testInfo.title.slice(tc.length + 1));
    await use(ui);
    // ตารางผลตรวจสุดท้ายบนหน้าเว็บ (เห็นใน GIF ทั้งข้อที่ผ่านและไม่ผ่าน)
    const status = testInfo.errors.length || (testInfo.status && testInfo.status !== 'passed') ? 'failed' : 'passed';
    const error = testInfo.errors.map((e) => (e.message ?? '').replace(/\u001b\[[0-9;]*m/g, '').split('\n')[0]).filter(Boolean).join(' | ');
    await paint(page, tc, status === 'passed' ? 'สรุปผล' : 'สรุปผล (ไม่ผ่าน)', ui.checks, { status, error });
    await page.waitForTimeout(2500);
    fs.mkdirSync(RUNS_DIR, { recursive: true });
    const video = page.video() ? await page.video()!.path() : null;
    fs.writeFileSync(path.join(RUNS_DIR, `${tc}.json`), JSON.stringify({
      tc, title: testInfo.title, status, error, t0, outputDir: testInfo.outputDir, end: (Date.now() - t0) / 1000, waits: ui.waits, video,
      checks: ui.checks, finishedAt: new Date().toISOString(),
    }, null, 1));
  },
});
export { expect };
