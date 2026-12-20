// 2.2 G4 ลำดับ 4:1 · G5 ลองซ้ำ · G6 เพดาน 429
import fs from 'node:fs';
import path from 'node:path';
import { test, APP_DIR } from './fixtures';
import { jpg, many } from './data';
import { isSuccessfulAttempt } from '../../../app/web/lib/rules';

const LOG = path.join(APP_DIR, 'logs', 'nginx_access.log');
const logLines = () => (fs.existsSync(LOG) ? fs.readFileSync(LOG, 'utf8').split('\n').filter(Boolean) : []);

async function seqTable(ui: any) {
  return (await ui.rows().evaluateAll((rs: Element[]) => rs.map((x) => ({ ...(x as HTMLElement).dataset })))) as Record<string, string>[];
}

test('TC-G4-1 G4 ลำดับ 4 ด่วน : 1 ปกติ เมื่อมีปกติรอ', async ({ ui, api }) => {
  await api.reset();
  await api.pause();
  await ui.login('staff1');
  ui.check('ปกติ 10 → HTTP', (await ui.submit(many('a9_f7_s5_n', 1, 10), false, '(ปกติ n01–n10)')).status, 201);
  ui.check('ด่วน 5 → HTTP', (await ui.submit(many('a9_f7_s5_u', 1, 5), true, '(ด่วน u01–u05)')).status, 201);
  ui.check('ด่วน 5 → HTTP ', (await ui.submit(many('a9_f7_s5_u', 6, 10), true, '(ด่วน u06–u10)')).status, 201);
  await ui.say('Dispatcher หยุดอยู่ · ทุกแถว data-seq ว่าง');
  await ui.results(20, false);
  const before = await seqTable(ui);
  ui.check('แถวที่ data-seq ว่างก่อนเปิด Dispatcher', before.filter((x) => !x.seq).length, 20);
  await ui.hold(800);
  await api.resume();
  await ui.waitPhase('S-RESUME → S-WAIT(20)', () => api.waitAll(20));
  await ui.page.reload();
  await ui.results(20);
  const rows = (await seqTable(ui)).sort((a, b) => Number(a.seq) - Number(b.seq));
  ui.check('data-seq = 1–20 ไม่ซ้ำ', rows.map((x) => Number(x.seq)), Array.from({ length: 20 }, (_, i) => i + 1));
  const pattern = rows.map((x) => (x.urgent === 'true' ? 'ด' : 'ป')).join('');
  ui.check('ลำดับการหยิบตาม seq', pattern, 'ดดดดปดดดดปดดปปปปปปปป');
  const seqOf = (n: string) => Number(rows.find((x) => x.item === n)?.seq);
  const maxU = Math.max(...rows.filter((x) => x.urgent === 'true').map((x) => Number(x.seq)));
  ui.ok('ด่วนทุกรายการ seq < seq ของ n03', maxU < seqOf('a9_f7_s5_n03.jpg'), `ด่วนสูงสุด ${maxU} · n03 ${seqOf('a9_f7_s5_n03.jpg')}`, 'น้อยกว่า');
  const inOrder = (pre: string) => { const s = Array.from({ length: 10 }, (_, i) => seqOf(`${pre}${String(i + 1).padStart(2, '0')}.jpg`)); return s.every((v, i) => i === 0 || v > s[i - 1]); };
  ui.ok('ในกลุ่มเดียวกันเรียงตามลำดับที่ส่ง', inOrder('a9_f7_s5_u') && inOrder('a9_f7_s5_n'), `u:${inOrder('a9_f7_s5_u')} n:${inOrder('a9_f7_s5_n')}`, 'true ทั้งคู่');
  await ui.focus(ui.row('a9_f7_s5_n03.jpg'));
});

test('TC-G4-2 G4 ไม่มีปกติรอ ด่วนติดกันได้เกิน 4', async ({ ui, api }) => {
  await api.reset();
  await api.pause();
  await ui.login('staff1');
  ui.check('ด่วน 5 → HTTP', (await ui.submit(many('a9_f7_s5_u', 1, 5), true, '(u01–u05)')).status, 201);
  ui.check('ด่วน 5 → HTTP ', (await ui.submit(many('a9_f7_s5_u', 6, 10), true, '(u06–u10)')).status, 201);
  await api.resume();
  await ui.waitPhase('S-RESUME → S-WAIT(10)', () => api.waitAll(10));
  await ui.results(10);
  const rows = await seqTable(ui);
  const got = Array.from({ length: 10 }, (_, i) => Number(rows.find((x) => x.item === `a9_f7_s5_u${String(i + 1).padStart(2, '0')}.jpg`)?.seq));
  ui.check('u01…u10 → seq', got, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  ui.check('ทุกแถวได้สถานะสุดท้าย (OK)', rows.filter((x) => x.status === 'OK').length, 10);
});

async function g5Setup(ui: any, api: any) {
  await api.reset();
  await ui.login('staff1');
  const r = await ui.submit([jpg('a9_f7_s5_fail2.jpg'), jpg('a9_f7_s5_poison.jpg'), jpg('a9_f7_s5.jpg')], false, '(fail2 · poison · ปกติ)');
  ui.check('ส่ง 3 ไฟล์ → HTTP', r.status, 201);
  await ui.waitPhase('S-WAIT(3) รอการลองซ้ำ', () => api.waitAll(3));
}

test('TC-G5-1 G5 ลองซ้ำไม่เกิน 3 ครั้ง (fail2 · poison · ปกติ)', async ({ ui, api }) => {
  await api.reset();
  const before = logLines().length;
  await g5Setup(ui, api);
  await ui.page.waitForTimeout(1500); // ให้ NGINX เขียน log ครบ
  const added = logLines().slice(before);
  await ui.results(3);
  const get = async (n: string) => ui.attrs(ui.row(n));
  const f2 = await get('a9_f7_s5_fail2.jpg'), po = await get('a9_f7_s5_poison.jpg'), ok = await get('a9_f7_s5.jpg');
  ui.check('fail2 → สถานะ · attempts', [f2.status, f2.attempts], ['OK', '3']);
  ui.check('poison → สถานะ · attempts', [po.status, po.attempts], ['ERROR', '3']);
  ui.check('ปกติ → สถานะ · attempts', [ok.status, ok.attempts], ['OK', '1']);
  ui.check('บรรทัด log NGINX ที่เพิ่ม', added.length, 7);
  ui.check('seq ของ 3 แถว', [f2.seq, po.seq, ok.seq].map(Number).sort(), [1, 2, 3]);
  ui.check('unit isSuccessfulAttempt(200, 60001) · (200, 59999)', [isSuccessfulAttempt(200, 60001), isSuccessfulAttempt(200, 59999)], [false, true]);
  await ui.focus(ui.row('a9_f7_s5_poison.jpg'));
});

test('TC-G5-2 G5 ส่งรายการ ERROR ใหม่ด้วยปุ่มส่งใหม่', async ({ ui, api }) => {
  await g5Setup(ui, api);
  await ui.say('staff1 เปิด /results · ปุ่ม "ส่งใหม่"');
  await ui.results(3);
  const btn = ui.page.getByTestId('resubmit');
  ui.check('จำนวนปุ่มส่งใหม่ (เฉพาะแถว ERROR)', await btn.count(), 1);
  ui.check('ปุ่มอยู่ในแถว poison', await ui.row('a9_f7_s5_poison.jpg').getByTestId('resubmit').count(), 1);
  await ui.focus(ui.row('a9_f7_s5_poison.jpg'));
  await ui.hold(700);
  await ui.row('a9_f7_s5_poison.jpg').getByTestId('resubmit').click();
  await ui.waitPhase('S-WAIT(4)', () => api.waitAll(4));
  await ui.results(4);
  const rows = (await seqTable(ui)).filter((x) => x.item === 'a9_f7_s5_poison.jpg');
  ui.check('จำนวน result-row', await ui.rows().count(), 4);
  ui.check('seq ของแถว poison (เดิม · ใหม่)', rows.map((x) => Number(x.seq)).sort(), [2, 4]);
  const nw = rows.find((x) => x.seq === '4');
  ui.check('แถวใหม่ สถานะ · attempts', [nw?.status, nw?.attempts], ['ERROR', '3']);
  await ui.focus(ui.page.locator('[data-testid="result-row"][data-seq="4"]'));
});

test('TC-G6-1 G6 เพดาน 200: P+n = 200 รับ · 201 ได้ 429 Retry-After 60', async ({ ui, api }) => {
  await api.reset();
  await ui.waitPhase('S-FILL(199)', () => api.fill(199));
  await ui.login('staff1');
  let r = await ui.submit([jpg('a9_f7_s5_200.jpg')], false, '(รายการที่ 200)');
  ui.check('P+n = 200 → HTTP', r.status, 201);
  r = await ui.submit([jpg('a9_f7_s5_201.jpg')], false, '(รายการที่ 201)');
  ui.check('P+n = 201 → HTTP', r.status, 429);
  ui.check('Retry-After', r.headers['retry-after'], '60');
  ui.ok('submit-error มองเห็น', r.error.length > 0, r.error.slice(0, 60), 'มีข้อความ');
  await ui.hold(1500);
  const items = await api.items();
  ui.check('แถว a9_f7_s5_201.jpg', items.filter((i) => i.item_name === 'a9_f7_s5_201.jpg').length, 0);
  await ui.login('admin1');
  await ui.say('admin1 /telemetry · telemetry-pending');
  await ui.page.goto('/telemetry');
  const pend = ui.page.getByTestId('telemetry-pending');
  await ui.focus(pend);
  ui.check('telemetry-pending', await pend.getAttribute('data-pending'), '200');
});

test('TC-G6-2 G6 สูตร Retry-After: ส่วนเกิน 20 → 180 · 8 → 60 · 9 → 120', async ({ ui, api }) => {
  await api.reset();
  await ui.waitPhase('S-FILL(190)', () => api.fill(190));
  const a = await api.submit('staff1', many('a9_f7_s5_t', 1, 30));
  ui.check('P 190 + n 30 (เกิน 20) → HTTP · Retry-After', [a.status, a.headers.get('retry-after')], [429, '180']);
  const b = await api.submit('staff1', many('a9_f7_s5_k', 1, 10));
  ui.check('P 190 + n 10 = 200 → HTTP', b.status, 201);
  await ui.login('staff1');
  let r = await ui.submit(many('a9_f7_s5_e', 1, 8), false, '(P 200 + 8)');
  ui.check('P 200 + 8 → HTTP · Retry-After', [r.status, r.headers['retry-after']], [429, '60']);
  await ui.hold(1200);
  r = await ui.submit(many('a9_f7_s5_e', 1, 9), false, '(P 200 + 9)');
  ui.check('P 200 + 9 → HTTP · Retry-After', [r.status, r.headers['retry-after']], [429, '120']);
  await ui.hold(1500);
  await ui.login('admin1');
  await ui.page.goto('/telemetry');
  const pend = ui.page.getByTestId('telemetry-pending');
  await ui.focus(pend);
  ui.check('telemetry-pending', await pend.getAttribute('data-pending'), '200');
});

test('TC-G6-3 G6 ชุดด่วนไม่ติดเพดานและไม่ถูกนับใน P', async ({ ui, api }) => {
  await api.reset();
  await ui.waitPhase('S-FILL(195)', () => api.fill(195));
  await ui.login('staff1');
  const r = await ui.submit(many('a9_f7_s5_u', 1, 5, 1), true, '(ด่วน 5 ขณะ P 195)');
  ui.check('ชุดด่วน 5 → HTTP', r.status, 201);
  await ui.login('admin1');
  await ui.page.goto('/telemetry');
  const pend = ui.page.getByTestId('telemetry-pending');
  await ui.focus(pend);
  ui.check('telemetry-pending หลังส่งด่วน', await pend.getAttribute('data-pending'), '195');
  await ui.hold(800);
  const p5 = await api.submit('staff1', many('a9_f7_s5_p', 1, 5, 1));
  ui.check('ปกติ 5 (P 195) → HTTP', p5.status, 201);
  await ui.page.reload();
  ui.check('telemetry-pending หลังปกติ 5', await pend.getAttribute('data-pending'), '200');
  const p1 = await api.submit('staff1', [jpg('a9_f7_s5_p6.jpg')]);
  ui.check('ปกติ 1 (P 200) → HTTP', p1.status, 429);
  await api.resume();
  await ui.waitPhase('S-RESUME → S-WAIT(205)', () => api.waitAll(205));
  await ui.page.reload();
  await ui.focus(pend);
  ui.check('telemetry-pending หลังประมวลผลครบ', await pend.getAttribute('data-pending'), '0');
});

test('TC-G6-4 G6 สองชุดพร้อมกันที่เส้น 200 รับได้ชุดเดียว', async ({ ui, api }) => {
  await api.reset();
  await ui.waitPhase('S-FILL(180)', () => api.fill(180));
  const [x, y] = await Promise.all([
    api.submit('staff1', many('a9_f7_s5_x', 1, 20)),
    api.submit('staff2', many('a9_f7_s5_y', 1, 20)),
  ]);
  ui.check('HTTP ของ 2 คำขอพร้อมกัน (เรียง)', [x.status, y.status].sort(), [201, 429]);
  await ui.login('admin1');
  await ui.page.goto('/telemetry');
  const pend = ui.page.getByTestId('telemetry-pending');
  await ui.focus(pend);
  ui.check('telemetry-pending', await pend.getAttribute('data-pending'), '200');
});
