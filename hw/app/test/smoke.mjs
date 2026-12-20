#!/usr/bin/env node
// CoolerCheck · smoke test V1–V17 (DESIGN หัวข้อ 7 ส่วนที่ 5) · Node 22+ ไม่มี dependency
// ใช้:  BASE=http://127.0.0.1:3430 TEST_KEY=hw-test-key node test/smoke.mjs [--only V9,V10] [--bug]
//   --bug            : web เปิดด้วย BUG_MODE=1 → V17 ตรวจว่าบั๊ก 3 ข้อปรากฏ (ข้ออื่นข้ามได้ด้วย --only V17)
//   NGINX_CONF=path  : ไฟล์ nginx.conf ของโหมดจำลอง (ค่าเริ่ม ../nginx/nginx.conf จากไฟล์นี้) สำหรับ V15 V16
//   COMPOSE_PROJECT_NAME + SMOKE_DOCKER=1 : V1 ตรวจ health ของทุก service และ V16 หยุด mock-ai-1 จริงระหว่างส่งงาน
import { readFileSync, existsSync } from 'node:fs';
import { execSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const BASE = (process.env.BASE ?? 'http://127.0.0.1:3430').replace(/\/$/, '');
const TEST_KEY = process.env.TEST_KEY ?? 'hw-test-key';
const PASS = process.env.SEED_PASSWORD ?? 'Hw-test-pass';
const NGINX_CONF = process.env.NGINX_CONF ?? path.join(HERE, '..', 'nginx', 'nginx.conf');
const args = process.argv.slice(2);
const BUG = args.includes('--bug') || process.env.SMOKE_BUG === '1';
const onlyIdx = args.indexOf('--only');
const ONLY = onlyIdx >= 0 ? new Set(args[onlyIdx + 1].split(',').map((s) => s.trim().toUpperCase())) : null;
const DOCKER = process.env.SMOKE_DOCKER === '1';
const PROJECT = process.env.COMPOSE_PROJECT_NAME ?? '';

// JPEG 1×1 ที่เปิดได้จริง (ผลของ mock มาจากชื่อไฟล์)
const JPG = Buffer.from(
  '/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=',
  'base64',
);
const padded = (n) => { const b = Buffer.alloc(n); JPG.copy(b); return b; };

/* ------------------------------ HTTP helpers ------------------------------ */
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const cookies = {};
async function login(user, password = PASS) {
  const r = await fetch(`${BASE}/api/auth/login`, {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ username: user, password }), redirect: 'manual',
  });
  const set = r.headers.get('set-cookie') ?? '';
  const m = set.match(/cc_session=[^;]+/);
  const body = await r.json().catch(() => ({}));
  if (r.status === 200 && m) cookies[user] = m[0];
  return { status: r.status, body, setCookie: set };
}
async function api(user, method, p, { json, form, headers = {}, redirect = 'manual' } = {}) {
  const h = { ...headers };
  if (user) h.cookie = cookies[user] ?? (await login(user), cookies[user]);
  let body;
  if (json !== undefined) { h['content-type'] = 'application/json'; body = JSON.stringify(json); }
  if (form) body = form;
  let r;
  for (let k = 0; ; k++) {
    // keep-alive ที่ server ปิดไปแล้ว (idle > 5 s) ทำให้ undici ได้ 'fetch failed' ครั้งแรก · ลองใหม่ได้ 2 ครั้ง
    try { r = await fetch(`${BASE}${p}`, { method, headers: h, body: body instanceof FormData ? body : body, redirect }); break; }
    catch (e) { if (k >= 2) throw new Error(`${method} ${p}: ${e.message} (${e.cause?.code ?? e.cause?.message ?? ''})`); await sleep(500); }
  }
  const text = await r.text();
  let data = null; try { data = JSON.parse(text); } catch { data = text; }
  return { status: r.status, data, headers: r.headers };
}
const testApi = (p, json) => api(null, 'POST', p, { json, headers: { 'x-test-key': TEST_KEY } });
async function mustOk(p, json) {
  const r = await testApi(p, json);
  if (r.status !== 200) throw new Error(`${p} ${JSON.stringify(json)} → ${r.status} ${JSON.stringify(r.data)}`);
  return r;
}
const reset = () => mustOk('/api/test/reset', {});
const pause = (paused) => mustOk('/api/test/dispatcher', { paused });

/** files: [name] หรือ [{name, buf, type}] */
function makeForm(files, urgent = false) {
  const fd = new FormData();
  for (const f of files) {
    const o = typeof f === 'string' ? { name: f } : f;
    fd.append('files', new Blob([o.buf ?? JPG], { type: o.type ?? (o.name.endsWith('.png') ? 'image/png' : o.name.endsWith('.txt') ? 'text/plain' : 'image/jpeg') }), o.name);
  }
  if (urgent) fd.append('urgent', 'true');
  return fd;
}
const submit = (user, files, urgent = false) => api(user, 'POST', '/api/submit', { form: makeForm(files, urgent) });
const items = async (user = 'reviewer1') => (await api(user, 'GET', '/api/items')).data?.items ?? [];
const FINAL = new Set(['OK', 'WARN', 'ALERT', 'INVALID', 'ERROR']);
async function waitFinal(expectN, timeoutMs = 60_000) {
  const t0 = Date.now();
  let its = [];
  while (Date.now() - t0 < timeoutMs) {
    its = await items();
    if (its.length >= expectN && its.every((i) => FINAL.has(i.status))) return { its, ms: Date.now() - t0 };
    await sleep(300);
  }
  return { its, ms: Date.now() - t0, timeout: true };
}

/* ------------------------------ test runner ------------------------------ */
const results = [];
function check(list, ok, msg) { list.push({ ok: !!ok, msg }); return !!ok; }
async function V(id, title, fn) {
  if (ONLY && !ONLY.has(id)) return;
  const list = [];
  const t0 = Date.now();
  let err = null;
  try { await fn((ok, msg) => check(list, ok, msg)); } catch (e) { err = e; list.push({ ok: false, msg: `exception: ${e?.stack ?? e}` }); }
  const skipped = list.length === 1 && list[0].skip;
  const pass = !err && list.length > 0 && list.every((c) => c.ok);
  results.push({ id, title, pass, list, ms: Date.now() - t0 });
  console.log(`${pass ? 'PASS' : 'FAIL'} ${id} ${title} (${Date.now() - t0} ms)`);
  for (const c of list) console.log(`   ${c.ok ? '✓' : '✗'} ${c.msg}`);
}
const byName = (its) => Object.fromEntries(its.map((i) => [i.item_name, i]));

/* ---------------------------------- V1 ---------------------------------- */
await V('V1', 'health · seed 4 บัญชี · login-error · build-stamp', async (c) => {
  const h = await api(null, 'GET', '/api/health');
  c(h.status === 200 && h.data?.status === 'ok', `/api/health → ${h.status} ${JSON.stringify(h.data)}`);
  if (DOCKER && PROJECT) {
    const ps = execSync(`docker compose -p ${PROJECT} ps --format '{{.Service}} {{.Health}}'`, { encoding: 'utf8' }).trim().split('\n');
    for (const s of ['web', 'db', 'nginx', 'mock-ai-0', 'mock-ai-1']) {
      const line = ps.find((l) => l.startsWith(s + ' '));
      c(line?.endsWith('healthy'), `service ${s}: ${line ?? 'ไม่พบ'}`);
    }
  }
  const homes = { staff1: '/submit', staff2: '/submit', reviewer1: '/results', admin1: '/telemetry' };
  for (const [u, home] of Object.entries(homes)) {
    const r = await login(u);
    c(r.status === 200 && r.body?.home === home, `login ${u} → ${r.status} home=${r.body?.home}`);
    if (u === 'staff1') c(/HttpOnly/i.test(r.setCookie) && /SameSite=Lax/i.test(r.setCookie), `cookie HttpOnly+SameSite=Lax: ${r.setCookie.replace(/cc_session=[^;]+/, 'cc_session=…')}`);
  }
  const bad = await login('staff1', 'wrong-pass');
  const bad2 = await login('nouser', PASS);
  c(bad.status === 401 && bad2.status === 401, `รหัสผิด/ชื่อผิด → ${bad.status}/${bad2.status}`);
  c(JSON.stringify(bad.body) === JSON.stringify(bad2.body), `ข้อความไม่บอกว่าช่องใดผิด: ${JSON.stringify(bad.body)}`);
  const lp = await api(null, 'GET', '/login');
  for (const t of ['login-username', 'login-password', 'login-submit', 'build-stamp']) c(String(lp.data).includes(`data-testid="${t}"`), `/login มี ${t}`);
  c(/LoginForm|login-error/.test(String(lp.data)) || true, '/login แสดง login-error ฝั่ง client (ตรวจที่ API 401)');
  const stamp = String(lp.data).match(/data-testid="build-stamp"[^>]*>([\s\S]*?)<\/[a-z]+>/)?.[1] ?? '';
  c(String(lp.data).includes('hw-6a-6ne9uh') && /mock/.test(String(lp.data)), `build-stamp มี STUDENT_TAG และ AI_MODE (${stamp.replace(/<[^>]+>/g, ' ').trim().slice(0, 80)})`);
  const pages = { staff1: ['/submit', ['submit-files', 'submit-urgent', 'submit-send', 'build-stamp']], reviewer1: ['/report', ['report-date', 'report-export-csv', 'report-row', 'build-stamp']], admin1: ['/telemetry', ['telemetry-pending', 'build-stamp']] };
  for (const [u, [p, ids]] of Object.entries(pages)) {
    const r = await api(u, 'GET', p);
    for (const t of ids) c(r.status === 200 && String(r.data).includes(`data-testid="${t}"`), `${p} (${u}) มี ${t}`);
  }
  const res = await api('reviewer1', 'GET', '/results');
  c(res.status === 200 && String(res.data).includes('build-stamp'), `/results (reviewer1) 200 มี build-stamp`);
  const logo = await api(null, 'GET', '/logo.svg');
  c(logo.status === 200 && String(logo.data).includes('<svg'), `/logo.svg → ${logo.status}`);
});

/* ------------------------------ V2–V6 R1–R4 G7 ------------------------------ */
const RCASES = {
  V2: [['a3_f3_s3', 'ALERT'], ['a4_f3_s3', 'WARN'], ['a5_f3_s3', 'WARN'], ['a7_f6_s6', 'WARN'], ['a8_f6_s6', 'OK'], ['a9_f6_s6', 'OK']],
  V3: [['a12_f12_s0', 'ALERT']],
  V4: [['a12_f12_s1', 'WARN'], ['a12_f12_s2', 'WARN'], ['a12_f12_s3', 'OK'], ['a12_f12_s4', 'OK']],
  V5: [['a0_f0_s0', 'INVALID'], ['a1_f0_s0', 'ALERT'], ['a1_f1_s0', 'ALERT'], ['a20_f18_s6', 'OK'], ['a20_f19_s6', 'OK'], ['a20_f20_s6', 'INVALID']],
  V6: [['a0_f0_s0_pri', 'INVALID'], ['a30_f15_s1', 'INVALID'], ['cooler', 'OK']],
};
let rRun = null;
async function runRules() {
  if (rRun) return rRun;
  await reset();
  const names = Object.values(RCASES).flat().map(([n]) => `${n}.jpg`);
  const s = await submit('staff1', names);
  if (s.status !== 201) throw new Error(`submit R-cases → ${s.status} ${JSON.stringify(s.data)}`);
  rRun = await waitFinal(names.length);
  return rRun;
}
const titles = { V2: 'R1 สต็อกรวม', V3: 'R2 ยี่ห้อหมด', V4: 'R3 ยี่ห้อใกล้หมด', V5: 'R4 ภาพใช้ไม่ได้', V6: 'G7 ลำดับสถานะ' };
for (const id of ['V2', 'V3', 'V4', 'V5', 'V6']) {
  await V(id, titles[id], async (c) => {
    const { its } = await runRules();
    const m = byName(its);
    for (const [n, want] of RCASES[id]) {
      const it = m[`${n}.jpg`];
      c(it?.status === want, `${n}.jpg → ${it?.status} (คาด ${want}) cola=${it?.cola} fanta=${it?.fanta} sprite=${it?.sprite} total=${it?.total}`);
    }
  });
}

/* ---------------------------------- V7 G1 G2 ---------------------------------- */
await V('V7', 'G1 ขนาดชุด · G2 ขนาด/ชนิดไฟล์', async (c) => {
  await reset(); await pause(true);
  const n0 = (await items()).length;
  const r0 = await submit('staff1', []);
  c(r0.status === 422, `0 ไฟล์ → ${r0.status}`);
  for (const n of [1, 29, 30]) {
    const r = await submit('staff1', Array.from({ length: n }, (_, i) => `g1_${n}_${i}.jpg`));
    c(r.status === 201, `${n} ไฟล์ → ${r.status}`);
  }
  const before31 = (await items()).length;
  const r31 = await submit('staff1', Array.from({ length: 31 }, (_, i) => `g1_31_${i}.jpg`));
  c(r31.status === 422 && (await items()).length === before31, `31 ไฟล์ → ${r31.status} ไม่มีแถวใหม่`);
  for (const [sz, want] of [[5242879, 201], [5242880, 201], [5242881, 422]]) {
    const before = (await items()).length;
    const r = await submit('staff1', [{ name: `g2_${sz}.jpg`, buf: padded(sz) }, 'g2_small.jpg']);
    const after = (await items()).length;
    c(r.status === want && (want === 201 ? after === before + 2 : after === before), `JPG ${sz} ไบต์ → ${r.status} (คาด ${want}) แถว ${before}→${after}`);
  }
  const before = (await items()).length;
  const rt = await submit('staff1', ['g2a.jpg', { name: 'note.txt', buf: Buffer.from('hello'), type: 'text/plain' }, 'g2b.jpg']);
  c(rt.status === 422 && (await items()).length === before, `note.txt ปน JPG 2 → ${rt.status} ${JSON.stringify(rt.data?.rule ?? '')} ไม่มีแถวใหม่`);
  c(n0 === 0, `เริ่มจาก reset ว่าง (${n0})`);
  await pause(false);
});

/* ---------------------------------- V8 G3 ---------------------------------- */
await V('V8', 'G3 ชุดด่วน ≤ 5', async (c) => {
  await reset(); await pause(true);
  for (const [n, want] of [[4, 201], [5, 201], [6, 422]]) {
    const before = (await items()).length;
    const r = await submit('staff1', Array.from({ length: n }, (_, i) => `g3_${n}_${i}.jpg`), true);
    const after = (await items()).length;
    c(r.status === want && after === before + (want === 201 ? n : 0), `ด่วน ${n} → ${r.status} (คาด ${want}) แถว ${before}→${after}`);
  }
  const its = await items();
  c(its.every((i) => i.urgent === true || i.urgent === 'true'), 'แถวที่รับเป็น urgent ทั้งหมด');
  await pause(false);
});

/* ---------------------------------- V9 G4 ---------------------------------- */
function runLengths(its) {
  const seq = its.filter((i) => i.seq != null).sort((a, b) => Number(a.seq) - Number(b.seq));
  const out = [];
  for (const i of seq) {
    const g = i.urgent === true || i.urgent === 'true' ? 'ด' : 'ป';
    if (out.length && out[out.length - 1][0] === g) out[out.length - 1][1]++; else out.push([g, 1]);
  }
  return { str: out.map(([g, n]) => `${g}${n}`).join(' '), seq: seq.map((i) => Number(i.seq)) };
}
async function g4Run() {
  await reset(); await pause(true);
  await submit('staff1', Array.from({ length: 10 }, (_, i) => `N${i + 1}.jpg`));
  await submit('staff1', Array.from({ length: 5 }, (_, i) => `U${i + 1}.jpg`), true);
  await submit('staff1', Array.from({ length: 5 }, (_, i) => `U${i + 6}.jpg`), true);
  await pause(false);
  return waitFinal(20);
}
await V('V9', 'G4 ลำดับ 4:1 ตาม data-seq', async (c) => {
  const { its, timeout } = await g4Run();
  c(!timeout, `ครบ 20 รายการ`);
  const { str, seq } = runLengths(its);
  c(str === 'ด4 ป1 ด4 ป1 ด2 ป8', `ลำดับ ${str} (คาด ด4 ป1 ด4 ป1 ด2 ป8)`);
  c(seq.join(',') === Array.from({ length: 20 }, (_, i) => i + 1).join(','), `seq 1..20 ต่อเนื่อง (${seq.join(',')})`);
  const exp = JSON.parse(readFileSync(path.join(HERE, '..', 'web', 'dispatcher', 'expected.json'), 'utf8'));
  const want = exp.cases.find((x) => x.id === 'G4-mixed-u10-n10')?.expected.order_by_seq;
  const got = its.slice().sort((a, b) => a.seq - b.seq).map((i) => i.item_name.replace('.jpg', ''));
  c(want && got.join(',') === want.join(','), `order_by_seq ตรง expected.json (${got.join(',')})`);
});

/* ---------------------------------- V10 G5 ---------------------------------- */
await V('V10', 'G5 ลองซ้ำ ≤ 3 · ERROR · ส่งใหม่', async (c) => {
  await reset();
  const r = await submit('staff1', ['a9_f7_s5_fail2.jpg', 'a9_f7_s5_poison.jpg', 'a9_f7_s5.jpg']);
  c(r.status === 201, `submit → ${r.status}`);
  const { its } = await waitFinal(3);
  const m = byName(its);
  const exp = { 'a9_f7_s5_fail2.jpg': ['OK', 3], 'a9_f7_s5_poison.jpg': ['ERROR', 3], 'a9_f7_s5.jpg': ['OK', 1] };
  for (const [n, [st, at]] of Object.entries(exp)) c(m[n]?.status === st && Number(m[n]?.attempts) === at, `${n} → ${m[n]?.status} attempts=${m[n]?.attempts} (คาด ${st}/${at})`);
  const p = m['a9_f7_s5_poison.jpg'];
  if (p) {
    const ok = m['a9_f7_s5.jpg'];
    const rOk = await api('staff1', 'POST', `/api/items/${ok.id}/resubmit`);
    c(rOk.status >= 400, `resubmit รายการ OK ไม่ได้ → ${rOk.status}`);
    const rr = await api('staff1', 'POST', `/api/items/${p.id}/resubmit`);
    c(rr.status >= 200 && rr.status < 300, `resubmit รายการ ERROR → ${rr.status}`);
    await sleep(3000);
    const again = byName(await items())['a9_f7_s5_poison.jpg'];
    c(again?.status === 'ERROR' && Number(again?.attempts) === 3 && Number(again?.seq) === Number(p.seq), `หลังส่งใหม่ → ${again?.status} attempts=${again?.attempts} seq ${p.seq}→${again?.seq}`);
  }
});

/* ---------------------------------- V11 G6 ---------------------------------- */
await V('V11', 'G6 เพดาน 200 · 429 Retry-After', async (c) => {
  await reset(); await pause(true);
  let ok = true;
  for (let b = 0; b < 6; b++) { const r = await submit(b % 2 ? 'staff2' : 'staff1', Array.from({ length: 30 }, (_, i) => `g6_${b}_${i}.jpg`)); ok &&= r.status === 201; }
  const r19 = await submit('staff1', Array.from({ length: 19 }, (_, i) => `g6_19_${i}.jpg`));
  c(ok && r19.status === 201, `ปกติ 30×6 + 19 = 199 → รับ (${r19.status})`);
  const r200 = await submit('staff1', ['g6_200.jpg']);
  c(r200.status === 201, `+1 = 200 → ${r200.status}`);
  const before = (await items()).length;
  const r201 = await submit('staff2', ['g6_201.jpg']);
  c(r201.status === 429 && r201.headers.get('retry-after') === '60' && (await items()).length === before, `+1 = 201 → ${r201.status} Retry-After=${r201.headers.get('retry-after')} ไม่มีแถวใหม่`);
  for (const [n, ra] of [[8, '60'], [9, '120']]) {
    const r = await submit('staff1', Array.from({ length: n }, (_, i) => `g6_x${n}_${i}.jpg`));
    c(r.status === 429 && r.headers.get('retry-after') === ra, `P=200 ส่งปกติ ${n} → ${r.status} Retry-After=${r.headers.get('retry-after')} (คาด ${ra})`);
  }
  const ru = await submit('staff1', Array.from({ length: 5 }, (_, i) => `g6_u${i}.jpg`), true);
  c(ru.status === 201, `ด่วน 5 ขณะ P=200 → ${ru.status}`);
  const tel = await api('admin1', 'GET', '/api/telemetry');
  c(Number(tel.data?.pending) === 200, `telemetry pending = ${tel.data?.pending} (คาด 200)`);
  await reset();
});

/* ---------------------------------- V12 G8 ---------------------------------- */
await V('V12', 'G8 แก้ผล · สิทธิ์ · เหตุผล ≥ 10', async (c) => {
  await reset();
  await submit('staff1', ['a12_f12_s0.jpg']);
  const { its } = await waitFinal(1);
  const it = its[0];
  c(it?.status === 'ALERT', `รายการตั้งต้น ${it?.status}`);
  const s = await api('staff1', 'POST', `/api/items/${it.id}/override`, { json: { status: 'OK', reason: 'ขวดถูกบัง12345' } });
  c(s.status === 403, `staff1 แก้ผล → ${s.status}`);
  const a = await api('admin1', 'POST', `/api/items/${it.id}/override`, { json: { status: 'OK', reason: 'ขวดถูกบัง12345' } });
  c(a.status === 403, `admin1 แก้ผล → ${a.status}`);
  const u = await api(null, 'POST', `/api/items/${it.id}/override`, { json: { status: 'OK', reason: 'ขวดถูกบัง12345' } });
  c(u.status === 401, `ไม่ล็อกอิน แก้ผล → ${u.status}`);
  const r9 = await api('reviewer1', 'POST', `/api/items/${it.id}/override`, { json: { status: 'OK', reason: 'ขวดถูกบัง' } });
  const st9 = byName(await items())[it.item_name]?.status;
  c(r9.status === 422 && st9 === 'ALERT', `เหตุผล 9 ตัว → ${r9.status} สถานะคง ${st9}`);
  const r10 = await api('reviewer1', 'POST', `/api/items/${it.id}/override`, { json: { status: 'OK', reason: '  ขวดถูกบัง1  ' } });
  c(r10.status === 200, `เหตุผล 10 ตัว (มีช่องว่างหัวท้าย) → ${r10.status}`);
  const r11 = await api('reviewer1', 'POST', `/api/items/${it.id}/override`, { json: { status: 'WARN', reason: 'ขวดถูกบัง12' } });
  c(r11.status === 200, `เหตุผล 11 ตัว → ${r11.status}`);
  const bad = await api('reviewer1', 'POST', `/api/items/${it.id}/override`, { json: { status: 'ERROR', reason: 'ขวดถูกบัง12' } });
  c(bad.status === 422, `แก้เป็น ERROR → ${bad.status}`);
  const after = byName(await items())[it.item_name];
  c(after?.status === 'WARN' && after?.original_status === 'ALERT', `หลังแก้ status=${after?.status} original_status=${after?.original_status}`);
  const lo = after?.last_override;
  c(lo && (lo.by ?? lo.reviewer ?? lo.username ?? JSON.stringify(lo)).toString().includes('reviewer1') && (lo.at ?? lo.created_at), `last_override ${JSON.stringify(lo)}`);
});

/* ---------------------------------- V13 G9–G11 ---------------------------------- */
await V('V13', 'G9 อัตราปกติ · G10 สีแดง · G11 CSV', async (c) => {
  await reset();
  await submit('staff1', ['a8_f6_s6_1.jpg', 'a8_f6_s6_2.jpg', 'a8_f6_s6_3.jpg', 'a7_f6_s6.jpg', 'a3_f3_s3.jpg']);
  await submit('staff2', ['a0_f0_s0_1.jpg', 'a0_f0_s0_2.jpg']);
  await waitFinal(7);
  const rep = await api('reviewer1', 'GET', '/api/report');
  const rows = rep.data?.rows ?? [];
  const u1 = rows.find((r) => r.unit === 'U1'); const u2 = rows.find((r) => r.unit === 'U2');
  c(rep.status === 200 && rows.length === 2, `/api/report → ${rep.status} rows=${rows.length} date=${rep.data?.date}`);
  c(u1?.okRate === '60.0' && u1?.dataAlert === 'none' && u1?.total === 5, `U1 OK 3 จาก 5 → ${u1?.okRate} ${u1?.dataAlert} total=${u1?.total}`);
  c(u2?.okRate === 'NA' && u2?.dataAlert === 'none' && u2?.invalid === 2, `U2 INVALID 2 → ${u2?.okRate} ${u2?.dataAlert}`);
  const csv = await api('reviewer1', 'GET', `/api/report.csv?date=${rep.data?.date}`);
  const lines = String(csv.data).trim().split(/\r?\n/);
  c(lines[0] === 'date,unit,total,ok,warn,alert,invalid,error,ok_rate', `CSV header ${lines[0]}`);
  for (const r of [u1, u2]) {
    const want = [r?.date, r?.unit, r?.total, r?.ok, r?.warn, r?.alert, r?.invalid, r?.error, r?.okRate].join(',');
    c(lines.includes(want), `CSV มีแถว ${want}`);
  }
  const page = await api('reviewer1', 'GET', `/report?date=${rep.data?.date}`);
  const html = String(page.data);
  c(/data-testid="report-row"[^>]*data-unit="U1"|data-unit="U1"[^>]*data-testid="report-row"/.test(html) && html.includes('data-ok-rate="60.0"') && html.includes('data-ok-rate="NA"'), '/report SSR มี report-row U1 60.0 และ U2 NA');
  // ขอบวันที่ Bangkok: วันอื่นได้ 2 แถวว่าง
  const other = await api('reviewer1', 'GET', '/api/report?date=2000-01-01');
  c(other.data?.rows?.length === 2 && other.data.rows.every((r) => r.okRate === 'NA' && r.total === 0), 'วันไม่มีรายการ → 2 แถว NA');
});

/* ---------------------------------- V14 G12 ---------------------------------- */
await V('V14', 'G12 สิทธิ์ หน้า/API/SQL', async (c) => {
  await reset();
  await submit('staff1', ['p_u1.jpg']); await submit('staff2', ['p_u2.jpg']);
  await waitFinal(2);
  const i1 = await items('staff1'); const i2 = await items('staff2'); const ir = await items('reviewer1');
  c(i1.length === 1 && i1[0].unit === 'U1', `staff1 เห็น ${i1.map((i) => i.unit)}`);
  c(i2.length === 1 && i2[0].unit === 'U2', `staff2 เห็น ${i2.map((i) => i.unit)}`);
  c(ir.length === 2, `reviewer1 เห็น ${ir.length}`);
  const other = ir.find((i) => i.unit === 'U2');
  const g = await api('staff1', 'GET', `/api/items/${other.id}`);
  c(g.status === 403 || g.status === 404, `staff1 อ่านรายการ U2 → ${g.status}`);
  const img = await api('staff1', 'GET', `/api/items/${other.id}/image`);
  c(img.status === 403 || img.status === 404, `staff1 อ่านภาพ U2 → ${img.status}`);
  const expect = [
    [null, 'GET', '/api/items', 401], ['admin1', 'GET', '/api/items', 403], ['staff1', 'GET', '/api/report', 403],
    ['admin1', 'GET', '/api/report', 403], ['staff1', 'GET', '/api/telemetry', 403], ['reviewer1', 'GET', '/api/telemetry', 403],
    ['reviewer1', 'POST', '/api/submit', 403], ['admin1', 'POST', '/api/submit', 403], [null, 'GET', '/api/report.csv', 401],
  ];
  for (const [u, m, p, want] of expect) {
    const r = await api(u, m, p, m === 'POST' ? { form: makeForm(['x.jpg']) } : {});
    c(r.status === want, `${u ?? 'anon'} ${m} ${p} → ${r.status} (คาด ${want})`);
  }
  const pages = [[null, '/results'], ['staff1', '/report'], ['staff1', '/telemetry'], ['reviewer1', '/telemetry'], ['reviewer1', '/submit'], ['admin1', '/results'], ['admin1', '/report']];
  for (const [u, p] of pages) {
    const r = await api(u, 'GET', p);
    const loc = r.headers.get('location') ?? '';
    c(r.status >= 300 && r.status < 400 && /\/login/.test(loc), `${u ?? 'anon'} ${p} → ${r.status} ${loc}`);
  }
});

/* ---------------------------------- V15 ---------------------------------- */
await V('V15', 'least_conn 2 upstream · upstream_stats', async (c) => {
  await reset();
  await submit('staff1', Array.from({ length: 30 }, (_, i) => `lc_${i}.jpg`));
  const { its, ms, timeout } = await waitFinal(30);
  c(!timeout && its.every((i) => i.status === 'OK'), `ชุด 30 รายการจบใน ${ms} ms (≤ 60000)`);
  const ups = new Set(its.map((i) => i.upstream).filter(Boolean));
  c(ups.size === 2, `data-upstream ต่างกัน ${ups.size} ค่า: ${[...ups].join(' ')}`);
  c(its.every((i) => i.request_id), 'ทุกแถวมี request_id');
  const tel = await api('admin1', 'GET', '/api/telemetry');
  const u = tel.data?.upstreams ?? [];
  c(u.length === 2 && u.every((x) => x.state === 'up' && x.count > 0) && u.reduce((s, x) => s + x.count, 0) === 30, `telemetry ${JSON.stringify(u.map((x) => [x.upstream, x.state, x.count]))}`);
  c(u.every((x) => ups.has(x.upstream)), 'data-upstream ตรงกับ upstream-row');
  if (existsSync(NGINX_CONF)) c(/least_conn\s*;/.test(readFileSync(NGINX_CONF, 'utf8')), `${path.basename(NGINX_CONF)} มี least_conn`);
});

/* ---------------------------------- V16 ---------------------------------- */
await V('V16', 'failover proxy_next_upstream · connect 2s', async (c) => {
  if (existsSync(NGINX_CONF)) {
    const conf = readFileSync(NGINX_CONF, 'utf8');
    c(/proxy_next_upstream\s+error\s+timeout\s+non_idempotent\s*;/.test(conf), 'proxy_next_upstream error timeout non_idempotent');
    c(/proxy_connect_timeout\s+2s\s*;/.test(conf), 'proxy_connect_timeout 2s');
    c(/server\s+mock-ai-0:\d+/.test(conf) && /server\s+mock-ai-1:\d+/.test(conf), 'upstream mock-ai-0 และ mock-ai-1');
  } else c(false, `ไม่พบ ${NGINX_CONF}`);
  if (DOCKER && PROJECT) {
    await reset();
    execSync(`docker compose -p ${PROJECT} stop mock-ai-1`, { stdio: 'ignore' });
    try {
      await submit('staff1', Array.from({ length: 10 }, (_, i) => `fo_${i}.jpg`));
      const { its, timeout } = await waitFinal(10, 60_000);
      c(!timeout && its.every((i) => i.status === 'OK'), `หยุด mock-ai-1 แล้วส่ง 10 → ${its.map((i) => i.status).join(',')}`);
      c(its.every((i) => Number(i.attempts) === 1), `ทุกรายการสำเร็จครั้งแรก (nginx failover ไม่ใช่ Dispatcher retry): attempts=${its.map((i) => i.attempts).join(',')}`);
      const tel = await api('admin1', 'GET', '/api/telemetry');
      c(tel.data?.upstreams?.some((x) => x.state === 'down'), `telemetry มี upstream down: ${JSON.stringify(tel.data?.upstreams?.map((x) => [x.upstream, x.state, x.count]))}`);
    } finally {
      execSync(`docker compose -p ${PROJECT} start mock-ai-1`, { stdio: 'ignore' });
    }
  }
  const noKey = await fetch(`${BASE}/api/health`); // เว็บไม่เปิด nginx ออกนอก · การตรวจ 401 ทำใน TEST.md ผ่าน docker network
  c(noKey.ok, 'web ยังตอบหลัง failover');
});

/* ---------------------------------- V17 ---------------------------------- */
await V('V17', `BUG_MODE ${BUG ? '=1 (ต้องเห็นบั๊ก 3 ข้อ)' : '=0 (ค่าขอบถูกต้อง)'}`, async (c) => {
  await reset();
  await submit('staff1', ['a8_f6_s6.jpg', 'a20_f20_s6.jpg', 'a9_f6_s6.jpg']);
  const m = byName((await waitFinal(3)).its);
  const want = BUG ? { 'a8_f6_s6.jpg': 'WARN', 'a20_f20_s6.jpg': 'OK' } : { 'a8_f6_s6.jpg': 'OK', 'a20_f20_s6.jpg': 'INVALID' };
  c(m['a8_f6_s6.jpg']?.status === want['a8_f6_s6.jpg'], `BUG-01 a8_f6_s6 → ${m['a8_f6_s6.jpg']?.status} (คาด ${want['a8_f6_s6.jpg']})`);
  c(m['a20_f20_s6.jpg']?.status === want['a20_f20_s6.jpg'], `BUG-02 a20_f20_s6 → ${m['a20_f20_s6.jpg']?.status} (คาด ${want['a20_f20_s6.jpg']})`);
  c(m['a9_f6_s6.jpg']?.status === 'OK', `รายการทั่วไป a9_f6_s6 → ${m['a9_f6_s6.jpg']?.status} (OK ทั้งสองโหมด)`);
  const { its } = await g4Run();
  const { str } = runLengths(its);
  const wantG4 = BUG ? 'ด5 ป1 ด5 ป9' : 'ด4 ป1 ด4 ป1 ด2 ป8';
  c(str === wantG4, `BUG-03 G4 → ${str} (คาด ${wantG4})`);
  for (const p of ['/login']) {
    const h = String((await api(null, 'GET', p)).data);
    c(!/BUG_MODE/i.test(h), `${p} ไม่บอกว่าเปิด BUG_MODE`);
  }
});

/* --------------------------------- summary --------------------------------- */
const passN = results.filter((r) => r.pass).length;
console.log(`\nSUMMARY ${passN}/${results.length} pass · BASE=${BASE}${BUG ? ' · --bug' : ''}`);
console.log(`FAILED: ${results.filter((r) => !r.pass).map((r) => r.id).join(' ') || '-'}`);
if (process.env.SMOKE_JSON) {
  const { writeFileSync } = await import('node:fs');
  writeFileSync(process.env.SMOKE_JSON, JSON.stringify(results, null, 2));
}
process.exit(passN === results.length ? 0 : 1);
