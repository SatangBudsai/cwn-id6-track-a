// unit test ของ lib/rules.ts ครบทุกแถวของ spec/TEST-DATA.md
// รัน: node --test web/lib/rules.test.ts            (BUG_MODE=0 ต้องผ่านทั้งหมด)
//      BUG_MODE=1 node --test web/lib/rules.test.ts (ต้องผิดเฉพาะกรณีที่จับ BUG-01 · BUG-02 · BUG-03)
import test from 'node:test';
import assert from 'node:assert/strict';
// @ts-ignore -- node type-stripping ต้องการนามสกุล .ts · Next typecheck ไม่เปิด allowImportingTsExtensions
import * as R from './rules.ts';

type Counts = { cola: number; fanta: number; sprite: number };

/** อ่านจำนวนจากชื่อไฟล์แบบเดียวกับ mock (DESIGN 7 ส่วนที่ 3) · ชื่ออื่น = a8_f8_s8 */
function countsFromName(name: string): Counts {
  const m = /a(\d+)_f(\d+)_s(\d+)/.exec(name);
  if (!m) return { cola: 8, fanta: 8, sprite: 8 };
  return { cola: Number(m[1]), fanta: Number(m[2]), sprite: Number(m[3]) };
}

/* ---------------- 1. ค่าขอบของ R1–R4 + G7 ---------------- */

const R_CASES: [id: string, file: string, T: number, N: number, expected: string][] = [
  ['TC-R1-1', 'a3_f3_s3.jpg', 9, 3, 'ALERT'],
  ['TC-R1-2', 'a4_f3_s3.jpg', 10, 3, 'WARN'],
  ['TC-R1-3', 'a5_f3_s3.jpg', 11, 3, 'WARN'],
  ['TC-R1-4', 'a7_f6_s6.jpg', 19, 6, 'WARN'],
  ['TC-R1-5', 'a8_f6_s6.jpg', 20, 6, 'OK'],
  ['TC-R1-6', 'a9_f6_s6.jpg', 21, 6, 'OK'],
  ['TC-R2-1', 'a12_f12_s0.jpg', 24, 0, 'ALERT'],
  ['TC-R3-1', 'a12_f12_s1.jpg', 25, 1, 'WARN'],
  ['TC-R3-2', 'a12_f12_s2.jpg', 26, 2, 'WARN'],
  ['TC-R3-3', 'a12_f12_s3.jpg', 27, 3, 'OK'],
  ['TC-R3-4', 'a12_f12_s4.jpg', 28, 4, 'OK'],
  ['TC-R4-1', 'a0_f0_s0.jpg', 0, 0, 'INVALID'],
  ['TC-R4-2', 'a1_f0_s0.jpg', 1, 0, 'ALERT'],
  ['TC-R4-3', 'a1_f1_s0.jpg', 2, 0, 'ALERT'],
  ['TC-R4-4', 'a20_f18_s6.jpg', 44, 6, 'OK'],
  ['TC-R4-5', 'a20_f19_s6.jpg', 45, 6, 'OK'],
  ['TC-R4-6', 'a20_f20_s6.jpg', 46, 6, 'INVALID'],
  ['TC-PRI-1', 'a0_f0_s0.jpg', 0, 0, 'INVALID'],
  ['TC-PRI-2', 'a30_f15_s1.jpg', 46, 1, 'INVALID'],
  ['TC-MOCK-1', 'cooler.jpg', 24, 8, 'OK'],
];

for (const [id, file, T, N, expected] of R_CASES) {
  test(`${id} ${file} T=${T} N=${N} → ${expected}`, () => {
    const c = countsFromName(file);
    const ev = R.evaluate(c);
    assert.equal(ev.T, T, 'T');
    assert.equal(ev.N, N, 'N');
    assert.equal(R.computeStatus(c), expected);
  });
}

test('TC-R4-2/3 เข้าทั้ง R1 และ R2 (ALERT)', () => {
  assert.deepEqual(R.evaluate(countsFromName('a1_f0_s0.jpg')).matched, ['R1', 'R2']);
  assert.deepEqual(R.evaluate(countsFromName('a1_f1_s0.jpg')).matched, ['R1', 'R2']);
});

test('TC-PRI-1 a0_f0_s0 เข้า R1 R2 R4 → G7 เลือก INVALID', () => {
  const ev = R.evaluate({ cola: 0, fanta: 0, sprite: 0 });
  assert.deepEqual(ev.matched, ['R1', 'R2', 'R4']);
  assert.equal(ev.status, 'INVALID');
});

test('G7 worst() ใช้ลำดับ INVALID > ALERT > WARN > OK', () => {
  assert.deepEqual(R.STATUS_PRIORITY, ['INVALID', 'ALERT', 'WARN', 'OK']);
  assert.equal(R.worst(), 'OK');
  assert.equal(R.worst('OK', 'WARN'), 'WARN');
  assert.equal(R.worst('WARN', 'ALERT', 'OK'), 'ALERT');
  assert.equal(R.worst('ALERT', 'INVALID'), 'INVALID');
  assert.throws(() => R.worst('ERROR' as never));
});

test('R1–R4 ปฏิเสธจำนวนที่ไม่ใช่จำนวนเต็มไม่ติดลบ', () => {
  assert.throws(() => R.computeStatus({ cola: -1, fanta: 5, sprite: 5 }));
  assert.throws(() => R.computeStatus({ cola: 1.5, fanta: 5, sprite: 5 }));
});

test('countBoxes นับกรอบที่ conf >= conf_threshold ต่อคลาส', () => {
  const boxes = [
    { cls: 'coca-cola', conf: 0.25 }, // เท่ากับเส้น → นับ
    { cls: 'coca-cola', conf: 0.2499 }, // ต่ำกว่า → ไม่นับ
    { cls: 'coca-cola', conf: 0.9134 },
    { cls: 'fanta', conf: 0.3 },
    { cls: 'sprite', conf: 0.1 },
    { cls: 'pepsi', conf: 0.99 }, // คลาสอื่นไม่นับ
  ];
  assert.deepEqual(R.countBoxes(boxes, 0.25), { cola: 2, fanta: 1, sprite: 0 });
  // 0.1 + 0.2 ไม่ตรง 0.3 ในทศนิยมฐานสอง แต่เทียบเป็นจำนวนเต็มแล้วต้องนับ
  assert.deepEqual(R.countBoxes([{ cls: 'fanta', conf: 0.3 }], 0.1 + 0.2), { cola: 0, fanta: 1, sprite: 0 });
});

/* ---------------- 2. ค่าขอบของกติกากลาง ---------------- */

const JPG_HEAD = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0, 0x10, 0x4a, 0x46, 0x49, 0x46, 0, 1]);
const jpg = (name = 'a9_f7_s5.jpg', size = 1234) => ({ name, size, head: JPG_HEAD });
const many = (n: number) => Array.from({ length: n }, (_, i) => jpg(`a9_f7_s5_${i}.jpg`));

test('G1 0 · 1 · 29 · 30 · 31 ไฟล์ → ปฏิเสธ · รับ · รับ · รับ · ปฏิเสธทั้งชุด', () => {
  const got = [0, 1, 29, 30, 31].map((n) => R.validateBatch(many(n), false).ok);
  assert.deepEqual(got, [false, true, true, true, false]);
  const r = R.validateBatch(many(31), false);
  assert.equal(!r.ok && r.rule, 'G1');
  assert.equal(R.validateBatch(many(2), false).ok, true);
});

test('G2 ขนาด 5,242,879 · 5,242,880 · 5,242,881 ไบต์ → รับ · รับ · ปฏิเสธทั้งชุด', () => {
  assert.equal(R.MAX_FILE_BYTES, 5_242_880);
  const got = [5_242_879, 5_242_880, 5_242_881].map((size) => R.validateBatch([jpg('a.jpg', size)], false).ok);
  assert.deepEqual(got, [true, true, false]);
  // ไฟล์ใหญ่ 1 ไฟล์ปนในชุด → ทั้งชุดปฏิเสธ
  const r = R.validateBatch([jpg(), jpg('big.jpg', 5_242_881), jpg()], false);
  assert.equal(!r.ok && r.rule, 'G2');
});

test('G2 ชนิด note.txt ปนกับ JPG 2 ไฟล์ → ปฏิเสธทั้งชุด', () => {
  const files = [jpg('a.jpg'), { name: 'note.txt', size: 10, head: new TextEncoder().encode('hello note') }, jpg('b.jpg')];
  const r = R.validateBatch(files, false);
  assert.equal(r.ok, false);
  assert.equal(!r.ok && r.rule, 'G2');
  assert.equal(!r.ok && r.httpStatus, 422);
});

test('G2 นามสกุล .jpg .jpeg .png ไม่สนตัวพิมพ์ · ลายเซ็นชนิดอื่นถูกปฏิเสธ', () => {
  for (const n of ['x.jpg', 'X.JPG', 'x.Jpeg', 'x.png', 'x.PNG']) assert.equal(R.checkFile({ name: n, size: 1 }).ok, true, n);
  for (const n of ['x.gif', 'x', 'x.jpg.txt', 'x.webp']) assert.equal(R.checkFile({ name: n, size: 1 }).ok, false, n);
  const sigs: [string, number[]][] = [
    ['GIF', [0x47, 0x49, 0x46, 0x38, 0x39, 0x61]],
    ['WebP', [0x52, 0x49, 0x46, 0x46, 0, 0, 0, 0, 0x57, 0x45, 0x42, 0x50]],
    ['BMP', [0x42, 0x4d, 0, 0]],
    ['PDF', [0x25, 0x50, 0x44, 0x46, 0x2d]],
    ['ZIP', [0x50, 0x4b, 0x03, 0x04]],
  ];
  for (const [sig, bytes] of sigs) {
    assert.equal(R.foreignSignature(new Uint8Array(bytes)), sig);
    assert.equal(R.checkFile({ name: 'fake.jpg', size: 100, head: new Uint8Array(bytes) }).ok, false, sig);
  }
  assert.equal(R.foreignSignature(JPG_HEAD), null);
  assert.equal(R.mimeOf('a.JPEG'), 'image/jpeg');
  assert.equal(R.mimeOf('a.png'), 'image/png');
});

test('G3 ด่วน 4 · 5 · 6 ไฟล์ → รับ · รับ · ปฏิเสธทั้งชุด', () => {
  const got = [4, 5, 6].map((n) => R.validateBatch(many(n), true).ok);
  assert.deepEqual(got, [true, true, false]);
  const r = R.validateBatch(many(6), true);
  assert.equal(!r.ok && r.rule, 'G3');
  assert.equal(R.validateBatch(many(6), false).ok, true, 'ชุดปกติ 6 ไฟล์ไม่เกี่ยวกับ G3');
});

test('G1 → G2 → G3 ตรวจตามลำดับ', () => {
  const r = R.validateBatch([...many(30), { name: 'note.txt', size: 1 }], true);
  assert.equal(!r.ok && r.rule, 'G1');
  const r2 = R.validateBatch([jpg(), jpg(), jpg(), jpg(), jpg(), { name: 'note.txt', size: 1 }], true);
  assert.equal(!r2.ok && r2.rule, 'G2');
});

const short = (gs: string[]) => gs.map((g) => (g === 'urgent' ? 'ด' : 'ป'));
function runLength(gs: string[]): string {
  const out: string[] = [];
  for (const g of gs) {
    const last = out[out.length - 1];
    if (last && last[0] === g) out[out.length - 1] = g + (Number(last.slice(1)) + 1);
    else out.push(g + '1');
  }
  return out.join(' ');
}

test('TC-G4-1 ปกติ 10 → ด่วน 5 + 5 → ลำดับ ด4 ป1 ด4 ป1 ด2 ป8', () => {
  assert.equal(runLength(short(R.simulatePicks(10, 10))), 'ด4 ป1 ด4 ป1 ด2 ป8');
});

test('TC-G4-2 urgent_streak 3 → ถัดไปเป็นด่วนได้ · 4 → ต้องเป็นปกติ (เมื่อมีปกติรอ)', () => {
  assert.equal(R.chooseGroup(true, true, 0), 'urgent');
  assert.equal(R.chooseGroup(true, true, 3), 'urgent');
  assert.equal(R.chooseGroup(true, true, 4), 'normal');
});

test('G4 ไม่มีปกติรอ → ด่วนติดกันกี่รายการก็ได้ · ไม่มีด่วนรอ → ปกติ · ว่าง → null', () => {
  assert.equal(R.chooseGroup(true, false, 4), 'urgent');
  assert.equal(R.chooseGroup(true, false, 99), 'urgent');
  assert.equal(R.chooseGroup(false, true, 0), 'normal');
  assert.equal(R.chooseGroup(false, false, 0), null);
  assert.deepEqual(R.simulatePicks(7, 0), Array(7).fill('urgent'));
  assert.equal(R.nextUrgentStreak('urgent', 3), 4);
  assert.equal(R.nextUrgentStreak('normal', 4), 0);
});

/** จำลอง Dispatcher G5 ต่อ 1 รายการกับ mock (fail2 · poison) */
function runItem(name: string): { status: string; attempts: number } {
  let attempts = 0;
  for (;;) {
    attempts++;
    const http = name.includes('poison') ? 500 : name.includes('fail2') && attempts <= 2 ? 500 : 200;
    if (R.isSuccessfulAttempt(http, 200)) return { status: R.computeStatus(countsFromName(name)), attempts };
    if (R.afterFailure(attempts) === 'ERROR') return { status: 'ERROR', attempts };
  }
}

test('G5 fail2 · poison · ปกติ → OK attempts 3 · ERROR attempts 3 · OK attempts 1', () => {
  assert.deepEqual(runItem('a9_f7_s5_fail2.jpg'), { status: 'OK', attempts: 3 });
  assert.deepEqual(runItem('a9_f7_s5_poison.jpg'), { status: 'ERROR', attempts: 3 });
  assert.deepEqual(runItem('a9_f7_s5.jpg'), { status: 'OK', attempts: 1 });
  assert.equal(R.afterFailure(1), 'retry');
  assert.equal(R.afterFailure(2), 'retry');
  assert.equal(R.afterFailure(3), 'ERROR');
  assert.equal(R.isSuccessfulAttempt(200, 60_001), false);
  assert.equal(R.isSuccessfulAttempt(401, 10), false);
  assert.equal(R.isSuccessfulAttempt(null, 10), false);
});

test('G6 ปกติ 30×6 + 19 = 199 → +1 = 200 → +1 = 201 → ด่วน 5: รับ · รับ · 429 Retry-After 60 · รับ', () => {
  let P = 0;
  for (let i = 0; i < 6; i++) {
    assert.equal(R.checkQueueCap(P, 30, false).ok, true);
    P += 30;
  }
  const a = R.checkQueueCap(P, 19, false);
  assert.equal(a.ok, true);
  P += 19;
  assert.equal(P, 199);
  const b = R.checkQueueCap(P, 1, false);
  assert.equal(b.ok, true);
  P += 1;
  const c = R.checkQueueCap(P, 1, false);
  assert.equal(c.ok, false);
  assert.equal(!c.ok && c.httpStatus, 429);
  assert.equal(!c.ok && c.retryAfter, 60);
  assert.equal(R.checkQueueCap(P, 5, true).ok, true, 'ชุดด่วนไม่ถูกปฏิเสธด้วย G6');
});

test('G6 สูตร P = 200 แล้วส่งปกติ 8 · 9 → Retry-After 60 · 120', () => {
  assert.equal(R.retryAfterSeconds(200, 8), 60);
  assert.equal(R.retryAfterSeconds(200, 9), 120);
  const r = R.checkQueueCap(200, 9, false);
  assert.equal(!r.ok && r.retryAfter, 120);
  assert.equal(!r.ok && r.minutes, 2);
  assert.equal(R.retryAfterSeconds(200, 1), 60);
  assert.equal(R.retryAfterSeconds(200, 16), 120);
  assert.equal(R.retryAfterSeconds(200, 17), 180);
});

test('G8 เหตุผล ขวดถูกบัง (9) · ขวดถูกบัง1 (10) · ขวดถูกบัง12 (11) → ปฏิเสธ · รับ · รับ', () => {
  const reasons = ['ขวดถูกบัง', 'ขวดถูกบัง1', 'ขวดถูกบัง12'];
  assert.deepEqual(reasons.map(R.reasonLength), [9, 10, 11]);
  assert.deepEqual(
    reasons.map((x) => R.validateOverride('reviewer', 'OK', x).ok),
    [false, true, true],
  );
  // ช่องว่างหัวท้ายไม่นับ
  assert.equal(R.reasonLength('  ขวดถูกบัง  '), 9);
  assert.equal(R.validateOverride('reviewer', 'OK', '   ขวดถูกบัง   ').ok, false);
  // code point ไม่ใช่ UTF-16 unit: อีโมจิ 10 ตัว = 10
  assert.equal(R.reasonLength('🍾'.repeat(10)), 10);
  assert.equal(R.reasonLength('🍾'.repeat(9)), 9);
});

test('G8 ผู้ตรวจทานเท่านั้น และสถานะต้องเป็น OK WARN ALERT INVALID', () => {
  const reason = 'ขวดถูกบัง12';
  const v = (role: never, s: unknown) => R.validateOverride(role, s, reason);
  assert.equal((v(null as never, 'OK') as { httpStatus: number }).httpStatus, 401);
  assert.equal((v('submitter' as never, 'OK') as { httpStatus: number }).httpStatus, 403);
  assert.equal((v('admin' as never, 'OK') as { httpStatus: number }).httpStatus, 403);
  assert.equal((v('reviewer' as never, 'ERROR') as { httpStatus: number }).httpStatus, 422);
  for (const s of ['OK', 'WARN', 'ALERT', 'INVALID']) assert.equal(v('reviewer' as never, s).ok, true, s);
});

test('G9 · G10 OK 599 · 600 · 601 จาก 1,000 → 59.9 แดง · 60.0 ไม่แดง · 60.1 ไม่แดง', () => {
  const rows = [599, 600, 601].map((ok) => R.buildReportRow('2026-12-20', 'U1', { ok, warn: 1000 - ok, alert: 0, invalid: 0, error: 0 }));
  assert.deepEqual(rows.map((r) => r.okRate), ['59.9', '60.0', '60.1']);
  assert.deepEqual(rows.map((r) => r.dataAlert), ['red', 'none', 'none']);
});

test('G9 · G10 OK 3 จาก 5 → 60.0 ไม่แดง', () => {
  const r = R.buildReportRow('2026-12-20', 'U2', { ok: 3, warn: 1, alert: 1, invalid: 0, error: 0 });
  assert.equal(r.okRate, '60.0');
  assert.equal(r.dataAlert, 'none');
});

test('G9 ตัวหาร 0: วันที่มีแต่ INVALID 2 รายการ → NA · data-alert none', () => {
  const r = R.buildReportRow('2026-12-20', 'U1', R.countStatuses(['INVALID', 'INVALID']));
  assert.equal(r.okRate, 'NA');
  assert.equal(r.dataAlert, 'none');
  assert.equal(r.total, 2);
  assert.equal(r.invalid, 2);
});

test('G9 จุดปัดครึ่งขึ้น 1/3 → 33.3 · 1/16 → 6.3 · 2/3 → 66.7 · ไม่นับ INVALID ERROR', () => {
  assert.equal(R.formatRate(R.okRateTenths(1, 2, 0)), '33.3');
  assert.equal(R.formatRate(R.okRateTenths(1, 15, 0)), '6.3');
  assert.equal(R.formatRate(R.okRateTenths(2, 1, 0)), '66.7');
  assert.equal(R.formatRate(R.okRateTenths(5, 0, 0)), '100.0');
  assert.equal(R.formatRate(R.okRateTenths(0, 1, 1)), '0.0');
  assert.equal(R.okRateTenths(0, 0, 0), null);
  const c = R.countStatuses(['OK', 'WARN', 'INVALID', 'ERROR', 'QUEUED', 'PROCESSING']);
  assert.deepEqual(c, { ok: 1, warn: 1, alert: 0, invalid: 1, error: 1 });
  const row = R.buildReportRow('2026-12-20', 'U1', c);
  assert.equal(row.total, 4, 'total ไม่นับรายการที่ยังไม่จบ');
  assert.equal(row.okRate, '50.0');
});

test('G9 เส้นวัน Asia/Bangkok: 23:59:59 → วันเดิม · 00:00:00 → วันใหม่ · 00:00:01 → วันใหม่', () => {
  assert.equal(R.bangkokDate('2026-12-20T23:59:59+07:00'), '2026-12-20');
  assert.equal(R.bangkokDate('2026-12-21T00:00:00+07:00'), '2026-12-21');
  assert.equal(R.bangkokDate('2026-12-21T00:00:01+07:00'), '2026-12-21');
  assert.equal(R.bangkokDate(new Date('2026-12-20T16:59:59Z')), '2026-12-20');
  assert.equal(R.bangkokDate(new Date('2026-12-20T17:00:00Z')), '2026-12-21');
  const { start, end } = R.bangkokDayRange('2026-12-21');
  assert.equal(start.toISOString(), '2026-12-20T17:00:00.000Z');
  assert.equal(end.toISOString(), '2026-12-21T17:00:00.000Z');
  assert.equal(R.isValidDateString('2026-02-30'), false);
  assert.throws(() => R.bangkokDayRange('2026-13-01'));
});

test('G11 CSV คอลัมน์ตามลำดับและตัวเลขตรงกับ report-row', () => {
  const rows = R.buildReport('2026-12-20', { U1: { ok: 3, warn: 1, alert: 1, invalid: 2, error: 1 } });
  assert.equal(rows.length, 2);
  assert.deepEqual(rows.map((r) => r.unit), ['U1', 'U2']);
  const csv = R.toCsv(rows);
  const lines = csv.trimEnd().split('\n');
  assert.equal(lines[0], 'date,unit,total,ok,warn,alert,invalid,error,ok_rate');
  assert.equal(lines[1], '2026-12-20,U1,8,3,1,1,2,1,60.0');
  assert.equal(lines[2], '2026-12-20,U2,0,0,0,0,0,0,NA');
  assert.equal(rows[1].dataAlert, 'none');
});

test('G12 ตารางสิทธิ์', () => {
  const table: [R.Role, R.Action, boolean][] = [
    ['submitter', 'submit', true],
    ['submitter', 'viewResults', true],
    ['submitter', 'override', false],
    ['submitter', 'viewReport', false],
    ['submitter', 'viewTelemetry', false],
    ['reviewer', 'submit', false],
    ['reviewer', 'viewResults', true],
    ['reviewer', 'override', true],
    ['reviewer', 'viewReport', true],
    ['reviewer', 'viewTelemetry', false],
    ['admin', 'submit', false],
    ['admin', 'viewResults', false],
    ['admin', 'override', false],
    ['admin', 'viewReport', false],
    ['admin', 'viewTelemetry', true],
  ];
  for (const [role, action, ok] of table) assert.equal(R.can(role, action), ok, `${role} ${action}`);
  assert.equal(R.can(null, 'viewResults'), false);

  assert.deepEqual(
    ['/submit', '/results', '/report', '/telemetry'].map((p) => R.canAccessPage('admin', p)),
    [false, false, false, true],
  );
  assert.equal(R.canAccessPage('reviewer', '/results'), true);
  assert.equal(R.canAccessPage(undefined, '/results'), false);
  assert.equal(R.homePath('submitter'), '/submit');
  assert.equal(R.homePath('reviewer'), '/results');
  assert.equal(R.homePath('admin'), '/telemetry');

  const staff1 = { role: 'submitter' as const, unit: 'U1' };
  const reviewer1 = { role: 'reviewer' as const, unit: null };
  const admin1 = { role: 'admin' as const, unit: null };
  assert.deepEqual(R.resultScope(staff1), ['U1']);
  assert.equal(R.resultScope(reviewer1), 'all');
  assert.deepEqual(R.resultScope(admin1), []);
  assert.equal(R.canSeeUnit(staff1, 'U1'), true);
  assert.equal(R.canSeeUnit(staff1, 'U2'), false);
  assert.equal(R.canSeeUnit(reviewer1, 'U2'), true);
  assert.equal(R.canSeeUnit(admin1, 'U1'), false);

  assert.equal(R.authorize(null, 'submit'), 401);
  assert.equal(R.authorize(staff1, 'submit'), null);
  assert.equal(R.authorize(staff1, 'viewReport'), 403);
  assert.equal(R.authorize(reviewer1, 'override'), null);
  assert.equal(R.authorize(admin1, 'viewTelemetry'), null);
  assert.equal(R.authorize(admin1, 'viewResults'), 403);
});
