// 2.3 FR และ NFR ระดับระบบ
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { test, expect, dc, psql, envFile, sleep, APP_DIR, HW_DIR, REPO_DIR, BASE } from './fixtures';
import { jpg, many, JPG } from './data';

const LOG = path.join(APP_DIR, 'logs', 'nginx_access.log');
const logLines = () => (fs.existsSync(LOG) ? fs.readFileSync(LOG, 'utf8').split('\n').filter(Boolean) : []);

test('TC-FR06-1 FR-06 หน้าผลอัปเดตเองโดยไม่ reload และรายการใหม่อยู่บน', async ({ ui, api }) => {
  await api.reset();
  await api.pause();
  await ui.login('staff1');
  ui.check('ส่ง 2 ไฟล์ → HTTP', (await ui.submit([jpg('a9_f7_s5.jpg'), jpg('a12_f12_s0.jpg')])).status, 201);
  await ui.page.goto('/results');
  await ui.results(2, false);
  const q = await ui.attrs(ui.row('a9_f7_s5.jpg'));
  ui.check('ขณะหยุด: status · seq · attempts', [q.status, q.seq, q.attempts], ['QUEUED', '', '0']);
  await ui.hold(800);
  await api.resume();
  await ui.say('S-RESUME · รอโดยไม่ reload ≤ 5 วินาที');
  const t = Date.now();
  await expect(ui.row('a9_f7_s5.jpg')).toHaveAttribute('data-status', 'OK', { timeout: 5000 });
  await expect(ui.row('a12_f12_s0.jpg')).toHaveAttribute('data-status', 'ALERT', { timeout: 5000 });
  const sec = (Date.now() - t) / 1000;
  ui.ok('สถานะเปลี่ยนเองภายใน 5 วินาที (ไม่ reload)', sec <= 5, `${sec.toFixed(1)} วินาที`, '≤ 5');
  const cnt = async (n: string) => Promise.all(['count-cola', 'count-fanta', 'count-sprite', 'count-total'].map(async (id) => (await ui.row(n).getByTestId(id).innerText()).trim()));
  ui.check('แถว a9_f7_s5 แสดง', await cnt('a9_f7_s5.jpg'), ['9', '7', '5', '21']);
  ui.check('แถว a12_f12_s0 แสดง', await cnt('a12_f12_s0.jpg'), ['12', '12', '0', '24']);
  await ui.focus(ui.row('a12_f12_s0.jpg'));
  await ui.hold(800);
  ui.check('ส่งชุดที่ 2 → HTTP', (await ui.submit([jpg('a8_f6_s6.jpg')])).status, 201);
  await ui.page.goto('/results');
  await ui.results(3);
  await ui.focus(ui.rows().first());
  ui.check('แถวบนสุด', await ui.rows().first().getAttribute('data-item'), 'a8_f6_s6.jpg');
});

test('TC-FR09-1 FR-09 · FR-12 upstream 2 ตัว least_conn ได้งานทั้งคู่', async ({ ui, api }) => {
  await api.reset();
  const before = logLines().length;
  await ui.login('staff1');
  ui.check('ส่ง 30 ไฟล์ → HTTP', (await ui.submit(many('a9_f7_s5_', 1, 30))).status, 201);
  const items = await ui.waitPhase('S-WAIT(30)', () => api.waitAll(30));
  await ui.login('admin1');
  await ui.page.goto('/telemetry');
  const ups = await ui.page.getByTestId('upstream-row').evaluateAll((rs) => rs.map((r) => ({ ...(r as HTMLElement).dataset })));
  await ui.focus(ui.page.getByTestId('upstream-row'));
  ui.check('จำนวน upstream-row', ups.length, 2);
  ui.ok('data-count > 0 ทั้งคู่ และรวม = 30', ups.every((u) => Number(u.count) > 0) && ups.reduce((s, u) => s + Number(u.count), 0) === 30, ups.map((u) => u.count).join(' + '), '> 0 · รวม 30');
  ui.check('data-state', ups.map((u) => u.state), ['up', 'up']);
  const addrs = new Set(ups.map((u) => u.upstream));
  ui.ok('data-upstream ของทุกรายการอยู่ใน 2 ค่านี้', items.every((i) => addrs.has(i.upstream!)), [...new Set(items.map((i) => i.upstream))].join(' '), 'อยู่ในชุด upstream-row');
  await sleep(1000);
  const logUp = new Set(logLines().slice(before).map((l) => l.split('|')[2]));
  ui.check('log NGINX มี upstream ต่างกัน', logUp.size, 2);
  await ui.hold(800);
});

test('TC-FR09-2 FR-09 Failover: หยุด mock-ai-1 แล้ว 20 รายการยังได้ OK ทั้งหมด', async ({ ui, api }) => {
  test.setTimeout(300_000);
  await api.reset();
  const ip = dc(['exec', '-T', 'mock-ai-1', 'hostname', '-i']).trim().split(/\s+/)[0];
  try {
    await ui.waitPhase(`docker compose -p … stop mock-ai-1 (${ip}) แล้วรอ 10 วินาที`, async () => { dc(['stop', 'mock-ai-1']); await sleep(10_000); });
    await ui.login('staff1');
    ui.check('ส่ง 20 ไฟล์ → HTTP', (await ui.submit(many('a9_f7_s5_', 1, 20))).status, 201);
    const t = Date.now();
    const items = await ui.waitPhase('S-WAIT(20)', () => api.waitAll(20, 60_000));
    const sec = (Date.now() - t) / 1000;
    ui.ok('20 รายการได้สถานะสุดท้ายภายใน 60 วินาที', sec <= 60, `${sec.toFixed(1)} วินาที`, '≤ 60');
    ui.check('จำนวนที่เป็น OK · ERROR', [items.filter((i) => i.status === 'OK').length, items.filter((i) => i.status === 'ERROR').length], [20, 0]);
    ui.check(`รายการที่ไปที่ ${ip}:8000`, items.filter((i) => i.upstream === `${ip}:8000`).length, 0);
    await ui.login('admin1');
    await ui.page.goto('/telemetry');
    const ups = await ui.page.getByTestId('upstream-row').evaluateAll((rs) => rs.map((r) => ({ ...(r as HTMLElement).dataset })));
    await ui.focus(ui.page.getByTestId('upstream-row'));
    const dead = ups.filter((u) => u.upstream === `${ip}:8000`);
    ui.ok('แถวของ mock-ai-1 ไม่มี หรือเป็น down', dead.length === 0 || dead.every((u) => u.state === 'down'), dead.length ? dead.map((u) => u.state).join(',') : 'ไม่มีแถว', 'ไม่มี / down');
    ui.check('ผลรวม data-count ของแถวที่ up', ups.filter((u) => u.state === 'up').reduce((s, u) => s + Number(u.count), 0), 20);
    await ui.hold(1000);
  } finally {
    dc(['start', 'mock-ai-1']);
    for (let k = 0; k < 60; k++) {
      const st = execFileSync('docker', ['inspect', '-f', '{{.State.Health.Status}}', `${process.env.COMPOSE_PROJECT}-mock-ai-1-1`], { encoding: 'utf8' }).trim();
      if (st === 'healthy') break;
      await sleep(1000);
    }
  }
});

test('TC-FR11-1 FR-11 ไฟล์ผลการเทรนและการวัดผล (ระยะ M และ C)', async ({ ui }) => {
  const R = path.join(HW_DIR, 'results');
  const f = (p: string) => path.join(R, p);
  const has = (p: string) => fs.existsSync(f(p));
  await ui.say('ตรวจไฟล์ใน hw/results/ (ผลแสดงในตารางด้านล่าง)');
  const need = ['train/train-config.json', 'train/val-log.csv', 'train/model-card.json', 'quality/predictions.jsonl', 'quality/baseline_predictions.jsonl'];
  for (const p of need) ui.ok(`มีไฟล์ hw/results/${p}`, has(p), has(p) ? 'มี' : 'ไม่มี', 'มี');
  if (has('train/train-config.json')) {
    const c = JSON.parse(fs.readFileSync(f('train/train-config.json'), 'utf8'));
    ui.ok('epochs ≥ 10 · มี conf_threshold และ image_size', c.epochs >= 10 && 'conf_threshold' in c && 'image_size' in c, JSON.stringify(c).slice(0, 60), 'ครบ');
  }
  if (has('train/val-log.csv')) {
    const n = fs.readFileSync(f('train/val-log.csv'), 'utf8').trim().split('\n').length - 1;
    ui.ok('val-log.csv ≥ 10 epoch', n >= 10, n, '≥ 10');
  }
  if (has('quality/predictions.jsonl') && has('quality/baseline_predictions.jsonl')) {
    const a = fs.readFileSync(f('quality/predictions.jsonl'), 'utf8').trim().split('\n');
    const b = fs.readFileSync(f('quality/baseline_predictions.jsonl'), 'utf8').trim().split('\n');
    ui.check('บรรทัด predictions = baseline', a.length, b.length);
  }
  await ui.page.goto('/login');
  await ui.hold(1500);
});

test('TC-FR12-1 FR-12 · NFR-05 NGINX ตรวจ API key และส่ง header', async ({ ui }) => {
  const key = envFile().AI_API_KEY;
  const script = `
const jpg = Buffer.from(${JSON.stringify(JPG.toString('base64'))}, 'base64');
const call = async (auth) => { const h = {'x-item-name':'a9_f7_s5.jpg','x-attempt':'1','content-type':'image/jpeg'}; if (auth) h.authorization = auth;
  const r = await fetch('http://nginx:8080/v1/detect', {method:'POST', headers:h, body:jpg});
  return {status:r.status, upstream:r.headers.get('x-upstream'), rid:r.headers.get('x-request-id'), body:await r.text()}; };
(async () => { console.log(JSON.stringify([await call(null), await call('Bearer wrong'), await call(process.argv[1])])); })();`;
  const out = JSON.parse(dc(['exec', '-T', 'web', 'node', '-e', script, `Bearer ${key}`]).trim().split('\n').pop()!);
  const [none, wrong, good] = out;
  await ui.say('ยิง POST http://nginx:8080/v1/detect จากใน container web 3 แบบ');
  ui.check('ไม่มี Authorization → HTTP', none.status, 401);
  ui.check('Bearer wrong → HTTP', wrong.status, 401);
  ui.check('key ถูก → HTTP', good.status, 200);
  let body: any = {}; try { body = JSON.parse(good.body); } catch { /* */ }
  ui.ok('body มี boxes · conf_threshold · imgsz', Array.isArray(body.boxes) && 'conf_threshold' in body && 'imgsz' in body, Object.keys(body).join(','), 'มีครบ');
  const n = (lab: string) => (body.boxes ?? []).filter((b: any) => Object.values(b).includes(lab)).length;
  ui.check('นับกรอบ coca-cola · fanta · sprite', [n('coca-cola'), n('fanta'), n('sprite')], [9, 7, 5]);
  ui.ok('มี X-Upstream และ X-Request-Id 32 ตัวฐาน 16', !!good.upstream && /^[0-9a-f]{32}$/.test(good.rid ?? ''), `${good.upstream} · ${good.rid}`, 'มีครบ');
  const conf = fs.readFileSync(path.join(APP_DIR, 'nginx', 'nginx.conf'), 'utf8');
  ui.ok('nginx.conf มี least_conn', /least_conn/.test(conf), /least_conn/.test(conf), 'true');
  await ui.login('admin1');
  await ui.hold(1500);
});

test('TC-NFR05-1 NFR-05 ไม่มีความลับในหน้าเว็บและ log · รหัสผ่านเก็บเป็น hash', async ({ ui, api }) => {
  const env = envFile();
  const rows = psql('SELECT username, password_hash FROM users ORDER BY username').split('\n').map((l) => l.split('|'));
  ui.check('จำนวนบัญชีที่อ่านได้', rows.length >= 4, true);
  ui.ok('password_hash ≠ รหัสผ่านจริง และยาว ≥ 40', rows.every(([, h]) => h !== env.SEED_PASSWORD && !h.includes(env.SEED_PASSWORD) && h.length >= 40), rows.map(([u, h]) => `${u}:${h.length}`).join(' '), 'ทุกบัญชี');
  const tracked = execFileSync('git', ['ls-files', 'hw/app/.env'], { cwd: REPO_DIR, encoding: 'utf8' }).trim();
  ui.check('git ls-files hw/app/.env (ต้องไม่ถูก track)', tracked, '');
  await api.reset();
  await api.submit('staff1', [jpg('a8_f6_s6.jpg')]);
  await api.waitAll(1);
  const secrets = [env.AI_API_KEY, env.SESSION_SECRET].filter(Boolean);
  const pages: [string, string][] = [['staff1', '/submit'], ['staff1', '/results'], ['reviewer1', '/report'], ['reviewer1', '/results'], ['admin1', '/telemetry']];
  let leaks: string[] = [];
  let last = '';
  for (const [u, p] of pages) {
    if (u !== last) { await ui.login(u); last = u; }
    await ui.page.goto(p);
    await ui.page.waitForTimeout(500);
    const html = await ui.page.content();
    leaks = leaks.concat(secrets.filter((s) => html.includes(s)).map((s) => `${p}:${s.length}ตัว`));
  }
  ui.check('ค่า AI_API_KEY · SESSION_SECRET ใน HTML 5 หน้า', leaks, []);
  const log = fs.existsSync(LOG) ? fs.readFileSync(LOG, 'utf8') : '';
  ui.check('ค่า AI_API_KEY ใน nginx_access.log', secrets.filter((s) => log.includes(s)).length, 0);
  await ui.hold(800);
});

test('TC-FR13-1 FR-13 API ทดสอบ reset · dispatcher', async ({ ui, api }) => {
  const nokey = await api.req(null, 'POST', '/api/test/reset');
  const wrong = await api.req(null, 'POST', '/api/test/reset', { headers: { 'X-Test-Key': 'wrong' } });
  ui.check('reset ไม่มี key · key ผิด', [nokey.status, wrong.status], [403, 403]);
  await api.reset();
  await api.submit('staff1', many('a9_f7_s5_r', 1, 3));
  await ui.waitPhase('S-WAIT(3)', () => api.waitAll(3));
  await api.reset();
  ui.check('หลัง reset จำนวนรายการ', (await api.items()).length, 0);
  await ui.login('staff1');
  ui.check('ส่ง 1 ไฟล์ → HTTP', (await ui.submit([jpg('a9_f7_s5_s1.jpg')])).status, 201);
  await ui.waitPhase('S-WAIT(1)', () => api.waitAll(1));
  await ui.page.goto('/results');
  await ui.results(1);
  ui.check('data-seq หลัง reset', await ui.row('a9_f7_s5_s1.jpg').getAttribute('data-seq'), '1');
  await api.pause();
  ui.check('S-PAUSE แล้วส่ง 2 ไฟล์ → HTTP', (await ui.submit([jpg('a9_f7_s5_p1.jpg'), jpg('a9_f7_s5_p2.jpg')])).status, 201);
  await ui.page.goto('/results');
  await ui.waitPhase('รอ 5 วินาทีขณะหยุด', () => sleep(5000));
  await ui.results(3, false);
  const p = await Promise.all(['a9_f7_s5_p1.jpg', 'a9_f7_s5_p2.jpg'].map((n) => ui.attrs(ui.row(n))));
  await ui.focus(ui.row('a9_f7_s5_p1.jpg'));
  ui.check('หลัง 5 วินาที: สถานะ · seq', p.map((x) => [x.status, x.seq]), [['QUEUED', ''], ['QUEUED', '']]);
  await ui.hold(700);
  await api.resume();
  await ui.waitPhase('S-RESUME → S-WAIT(3)', () => api.waitAll(3));
  await ui.results(3);
  ui.check('หลัง S-RESUME สถานะ p1 · p2', [await ui.row('a9_f7_s5_p1.jpg').getAttribute('data-status'), await ui.row('a9_f7_s5_p2.jpg').getAttribute('data-status')], ['OK', 'OK']);
  await api.pause();
  await api.reset();
  await api.submit('staff1', [jpg('a9_f7_s5_z.jpg')]);
  const it = await ui.waitPhase('S-PAUSE → S-RESET → ส่ง 1 (ไม่ S-RESUME) → S-WAIT(1)', () => api.waitAll(1, 15_000));
  ui.check('reset เปิด Dispatcher คืน: สถานะ', it[0].status, 'OK');
  await ui.login('admin1');
  await ui.page.goto('/telemetry');
  const ups = await ui.page.getByTestId('upstream-row').evaluateAll((rs) => rs.map((r) => Number((r as HTMLElement).dataset.count)));
  await ui.focus(ui.page.getByTestId('telemetry-pending'));
  ui.check('ผลรวม data-count หลัง reset + 1 รายการ', ups.reduce((a, b) => a + b, 0), 1);
});

test('TC-FR14-1 FR-14 health ภายใน 600 วินาที และ build-stamp ทุกหน้า', async ({ ui }) => {
  test.setTimeout(900_000);
  const port = new URL(BASE).port;
  const t = Date.now();
  await ui.waitPhase(`docker compose -p … up -d --build (WEB_PORT=${port}) แล้วรอ /api/health`, async () => {
    dc(['up', '-d', '--build'], { timeout: 600_000 });
    for (;;) {
      const r = await fetch(`${BASE}/api/health`).then(async (x) => ({ s: x.status, b: await x.text() })).catch(() => ({ s: 0, b: '' }));
      if (r.s === 200 && r.b.includes('"ok"')) break;
      if (Date.now() - t > 600_000) break;
      await sleep(1000);
    }
  });
  const sec = (Date.now() - t) / 1000;
  const h = await fetch(`${BASE}/api/health`).then((x) => x.json()).catch(() => null);
  ui.check('GET /api/health', h, { status: 'ok' });
  ui.ok('ได้ 200 ภายใน 600 วินาที (วัดแบบอุ่นเครื่อง)', sec <= 600, `${sec.toFixed(1)} วินาที`, '≤ 600');
  const head = execFileSync('git', ['rev-parse', '--short=7', 'HEAD'], { cwd: REPO_DIR, encoding: 'utf8' }).trim();
  const pages: [string | null, string][] = [[null, '/login'], ['staff1', '/submit'], ['staff1', '/results'], ['reviewer1', '/report'], ['admin1', '/telemetry']];
  const bad: string[] = [];
  let last: string | null = 'x';
  for (const [u, p] of pages) {
    if (u !== last) { if (u) await ui.login(u); else await ui.page.context().clearCookies(); last = u; }
    await ui.page.goto(p);
    const st = ui.page.getByTestId('build-stamp');
    await expect(st).toHaveCount(1);
    await ui.focus(st);
    const txt = (await st.innerText()).replace(/\s+/g, ' ');
    const m = txt.match(/(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d:\d\d)/);
    const skew = m ? Math.abs(Date.parse(`${m[1]}T${m[2]}Z`) - Date.now()) / 1000 : 9999;
    const ok = txt.includes('hw-6a-6ne9uh') && txt.includes('AI_MODE=mock') && txt.includes(head) && skew <= 120;
    if (!ok) bad.push(`${p}: ${txt} (skew ${skew})`);
    await ui.say(`${p} build-stamp: ${txt.slice(0, 70)}`);
    await ui.hold(500);
  }
  ui.check(`5 หน้ามี build-stamp ถูกต้อง (tag · AI_MODE=mock · commit ${head} · UTC ±120 วินาที)`, bad, []);
});

test('TC-NFR07-1 NFR-07 จอ 390 px ไม่มี scroll แนวนอน ปุ่มอยู่ในจอ', async ({ ui, api }) => {
  await api.reset();
  await api.submit('staff1', ['a8_f6_s6', 'a7_f6_s6', 'a3_f3_s3', 'a0_f0_s0', 'a9_f7_s5_poison'].map((n) => jpg(`${n}.jpg`)));
  await ui.waitPhase('S-WAIT(5)', () => api.waitAll(5));
  await ui.page.setViewportSize({ width: 390, height: 844 });
  const sw = async () => ui.page.evaluate(() => document.documentElement.scrollWidth);
  const inView = async (testid: string) => {
    const b = await ui.page.getByTestId(testid).first().boundingBox();
    return !!b && b.x >= 0 && b.x + b.width <= 390;
  };
  const widths: Record<string, number> = {};
  await ui.page.context().clearCookies();
  await ui.page.goto('/login'); widths['/login'] = await sw();
  await ui.login('staff1');
  await ui.page.goto('/submit'); widths['/submit'] = await sw();
  ui.ok('submit-send อยู่ในจอ', await inView('submit-send'), 'ดู bbox', 'x 0–390');
  await ui.login('reviewer1');
  await ui.page.goto('/results'); await ui.results(5); widths['/results'] = await sw();
  const texts = await ui.rows().evaluateAll((rs) => rs.map((r) => [(r as HTMLElement).dataset.status, (r as HTMLElement).innerText]));
  ui.ok('ทุก result-row มีคำของสถานะ (รวม ERROR)', texts.every(([s, t]) => t!.includes(s!)), texts.map(([s]) => s).join(' '), 'มีคำครบ 5 แถว');
  ui.ok('override-open อยู่ในจอ', await inView('override-open'), 'ดู bbox', 'x 0–390');
  await ui.page.getByTestId('override-open').first().click();
  ui.ok('override-submit อยู่ในจอ', await inView('override-submit'), 'ดู bbox', 'x 0–390');
  await ui.focus(ui.page.getByTestId('override-submit'));
  await ui.hold(800);
  await ui.page.keyboard.press('Escape');
  await ui.page.goto('/report'); await ui.page.waitForTimeout(600); widths['/report'] = await sw();
  ui.ok('report-export-csv อยู่ในจอ', await inView('report-export-csv'), 'ดู bbox', 'x 0–390');
  await ui.login('admin1');
  await ui.page.goto('/telemetry'); await ui.page.waitForTimeout(600); widths['/telemetry'] = await sw();
  ui.ok('scrollWidth ≤ 390 ทั้ง 5 หน้า', Object.values(widths).every((w) => w <= 390), Object.entries(widths).map(([p, w]) => `${p}=${w}`).join(' '), '≤ 390');
  // จบที่หน้าผล 390 px ของ reviewer1 ให้ GIF เห็นการ์ดของทุกสถานะ (แก้หลังรอบ 2 · ดู reports/script-history.md)
  await ui.login('reviewer1');
  await ui.page.goto('/results');
  await ui.results(5);
  await ui.focus(ui.row('a9_f7_s5_poison.jpg'));
  await ui.hold(800);
});

test('TC-NFR07-2 NFR-07 · FR-06 หน้าผล 300 แถวในหน้าเดียว', async ({ ui, api }) => {
  test.setTimeout(600_000);
  await api.reset();
  const kinds = ['a8_f6_s6', 'a7_f6_s6', 'a3_f3_s3', 'a0_f0_s0', 'a12_f12_s1'];
  const files = Array.from({ length: 300 }, (_, i) => jpg(`${kinds[i % 5]}_${String(i + 1).padStart(3, '0')}.jpg`));
  await ui.waitPhase('ส่ง 10 ชุด × 30 (รอ pending 0 ระหว่างชุด) → S-WAIT(300)', async () => { await api.bulk('staff1', files); await api.waitAll(300, 120_000); });
  await ui.login('reviewer1');
  const t = Date.now();
  await ui.page.goto('/results');
  await expect(ui.rows()).toHaveCount(300, { timeout: 30_000 });
  const ms = Date.now() - t;
  ui.ok('แสดงครบ 300 แถวภายใน 5 วินาที (เกณฑ์ของทีม)', ms <= 5000, `${ms} ms`, '≤ 5000 ms');
  ui.check('จำนวน result-row', await ui.rows().count(), 300);
  ui.check('แถวบนสุด · ล่างสุด data-seq', [await ui.rows().first().getAttribute('data-seq'), await ui.rows().last().getAttribute('data-seq')], ['300', '1']);
  const pager = await ui.page.getByRole('button', { name: /ถัดไป|next|หน้าถัด/i }).count() + await ui.page.getByRole('link', { name: /ถัดไป|next|หน้าถัด/i }).count();
  ui.check('ปุ่มแบ่งหน้า', pager, 0);
  await ui.focus(ui.rows().first());
  await ui.hold(600);
  await ui.rows().last().scrollIntoViewIfNeeded();
  await ui.focus(ui.rows().last());
  await ui.hold(900);
});
