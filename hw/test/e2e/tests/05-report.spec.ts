// 2.2 G9 อัตราปกติรายวัน · G10 สีแดง · G11 CSV
import fs from 'node:fs';
import { test, expect, psql } from './fixtures';
import { jpg, type F } from './data';
import { okRateTenths, alertAttr, bangkokDate, bangkokDayRange } from '../../../app/web/lib/rules';

const thaiDate = (ms = Date.now()) => new Date(ms + 7 * 3600_000).toISOString().slice(0, 10);
const nameSet = (prefix: string, n: number, start = 1): F[] => Array.from({ length: n }, (_, i) => jpg(`${prefix}${String(i + start).padStart(2, '0')}.jpg`));

async function openReport(ui: any) {
  await ui.login('reviewer1');
  await ui.page.goto('/report');
  await expect(ui.page.getByTestId('report-row').first()).toBeVisible();
  await ui.page.waitForTimeout(600);
}
async function setDate(ui: any, date: string) {
  await ui.say(`เปลี่ยน report-date เป็น ${date}`);
  await ui.page.getByTestId('report-date').fill(date);
  await expect.poll(async () => (await ui.reportRows()).every((r: any) => r.date === undefined || r.date === date) && ui.page.getByTestId('report-date').inputValue(), { timeout: 8000 }).toBe(date);
  await ui.page.waitForTimeout(1200);
}
async function downloadCsv(ui: any): Promise<string[]> {
  const dl = ui.page.waitForEvent('download');
  await ui.page.getByTestId('report-export-csv').click();
  const d = await dl;
  const p = await d.path();
  return fs.readFileSync(p!, 'utf8').trim().split(/\r?\n/);
}
const pick = (r: Record<string, string>) => ({ okRate: r.okRate, alert: r.alert, total: r.total, nOk: r.nOk, nWarn: r.nWarn, nAlert: r.nAlert, nInvalid: r.nInvalid, nError: r.nError });

async function g9Data(api: any) {
  await api.reset();
  const u1 = [...nameSet('a8_f6_s6_', 3), ...nameSet('a7_f6_s6_', 2), jpg('a3_f3_s3_1.jpg'), jpg('a0_f0_s0_1.jpg'), jpg('a9_f7_s5_poison.jpg')];
  return u1;
}

test('TC-G9-1 G9 สูตรอัตราปกติ ตัวหารมี ALERT ไม่นับ INVALID ERROR และ NA', async ({ ui, api }) => {
  const u1 = await g9Data(api);
  await ui.login('staff1');
  ui.check('U1 ส่ง 8 ไฟล์ → HTTP', (await ui.submit(u1)).status, 201);
  await ui.login('staff2');
  ui.check('U2 ส่ง 2 ไฟล์ → HTTP', (await ui.submit([jpg('a0_f0_s0_2.jpg'), jpg('a0_f0_s0_3.jpg')])).status, 201);
  await ui.waitPhase('S-WAIT(10)', () => api.waitAll(10));
  await openReport(ui);
  const U1 = await ui.reportRow('U1'), U2 = await ui.reportRow('U2');
  await ui.focus(ui.page.locator('[data-testid="report-row"][data-unit="U1"]'));
  ui.check('U1 rate · alert · total', [U1.okRate, U1.alert, U1.total], ['50.0', 'red', '8']);
  ui.check('U1 ok · warn · alert · invalid · error', [U1.nOk, U1.nWarn, U1.nAlert, U1.nInvalid, U1.nError], ['3', '2', '1', '1', '1']);
  ui.check('U2 rate · alert · total', [U2.okRate, U2.alert, U2.total], ['NA', 'none', '2']);
  await ui.hold(800);
});

test('TC-G9-2 G9 ปัดครึ่งขึ้น 33.3 · 66.7 · 6.3', async ({ ui, api }) => {
  await api.reset();
  await api.submit('staff1', [jpg('a8_f6_s6_1.jpg'), jpg('a7_f6_s6_1.jpg'), jpg('a7_f6_s6_2.jpg')]);
  await api.submit('staff2', [jpg('a8_f6_s6_2.jpg'), jpg('a8_f6_s6_3.jpg'), jpg('a7_f6_s6_3.jpg')]);
  await ui.waitPhase('S-WAIT(6)', () => api.waitAll(6));
  await openReport(ui);
  ui.check('U1 1 ÷ 3', (await ui.reportRow('U1')).okRate, '33.3');
  ui.check('U2 2 ÷ 3', (await ui.reportRow('U2')).okRate, '66.7');
  await ui.focus(ui.page.getByTestId('report-row'));
  await ui.hold(1200);
  await api.reset();
  await api.submit('staff1', [jpg('a8_f6_s6_1.jpg'), ...nameSet('a7_f6_s6_w', 15)]);
  await ui.waitPhase('S-RESET → U1 OK 1 + WARN 15 → S-WAIT(16)', () => api.waitAll(16));
  await ui.page.reload();
  await ui.page.waitForTimeout(800);
  await ui.focus(ui.page.locator('[data-testid="report-row"][data-unit="U1"]'));
  ui.check('U1 1 ÷ 16 = 6.25', (await ui.reportRow('U1')).okRate, '6.3');
});

test('TC-G9-3 G9 ใช้สถานะหลังแก้ 60.0 → 80.0 → 75.0 และ CSV', async ({ ui, api }) => {
  await api.reset();
  await api.submit('staff1', [...nameSet('a8_f6_s6_', 3), ...nameSet('a7_f6_s6_', 2)]);
  await ui.waitPhase('S-WAIT(5)', () => api.waitAll(5));
  await openReport(ui);
  ui.check('ก่อนแก้ U1', (await ui.reportRow('U1')).okRate, '60.0');
  const ov = async (item: string, status: string) => {
    await ui.page.goto('/results');
    await ui.results(5);
    await ui.say(`แก้ ${item} เป็น ${status}`);
    await ui.row(item).getByTestId('override-open').click();
    await ui.page.getByTestId('override-status').selectOption(status);
    await ui.page.getByTestId('override-reason').fill('ตรวจภาพแล้วขวดครบ');
    await ui.page.getByTestId('override-submit').click();
    await expect(ui.row(item)).toHaveAttribute('data-status', status);
    await ui.hold(500);
    await ui.page.goto('/report');
    await expect(ui.page.getByTestId('report-row').first()).toBeVisible();
    await ui.page.waitForTimeout(600);
  };
  await ov('a7_f6_s6_01.jpg', 'OK');
  ui.check('หลังแก้ WARN → OK', (await ui.reportRow('U1')).okRate, '80.0');
  await ov('a8_f6_s6_01.jpg', 'INVALID');
  const U1 = await ui.reportRow('U1');
  await ui.focus(ui.page.locator('[data-testid="report-row"][data-unit="U1"]'));
  ui.check('หลังแก้ OK → INVALID: rate · n-invalid', [U1.okRate, U1.nInvalid], ['75.0', '1']);
  const csv = await downloadCsv(ui);
  ui.check('CSV บรรทัด U1', csv.find((l) => l.includes(',U1,')), `${thaiDate()},U1,5,3,1,0,1,0,75.0`);
});

test('TC-G9-4 G9 วันตามเวลา Asia/Bangkok และเส้น 00:00 น.', async ({ ui, api }) => {
  await api.reset();
  await api.submit('staff1', [jpg('a8_f6_s6.jpg'), jpg('a8_f6_s6_d1.jpg'), jpg('a8_f6_s6_d2.jpg'), jpg('a8_f6_s6_d3.jpg')]);
  await ui.waitPhase('S-WAIT(4)', () => api.waitAll(4));
  const sets = [['a8_f6_s6_d1.jpg', '2026-12-10T16:59:59Z'], ['a8_f6_s6_d2.jpg', '2026-12-10T17:00:00Z'], ['a8_f6_s6_d3.jpg', '2026-12-10T17:00:01Z']];
  for (const [n, t] of sets) psql(`UPDATE items SET submitted_at='${t}' WHERE item_name='${n}'`);
  await openReport(ui);
  const today = thaiDate();
  ui.check('report-date เริ่มต้น = วันนี้ตามเวลาไทย', await ui.page.getByTestId('report-date').inputValue(), today);
  ui.check('วันนี้ U1 total', (await ui.reportRow('U1')).total, '1');
  await setDate(ui, thaiDate(Date.now() - 86_400_000));
  ui.check('วันก่อน U1 total', (await ui.reportRow('U1')).total, '0');
  await setDate(ui, '2026-12-10');
  ui.check('2026-12-10 U1 total (23:59:59 น.)', (await ui.reportRow('U1')).total, '1');
  await setDate(ui, '2026-12-11');
  await ui.focus(ui.page.locator('[data-testid="report-row"][data-unit="U1"]'));
  ui.check('2026-12-11 U1 total (00:00:00 · 00:00:01 น.)', (await ui.reportRow('U1')).total, '2');
  ui.check('unit bangkokDate 16:59:59Z · 17:00:00Z · 17:00:01Z',
    ['2026-12-21T16:59:59Z', '2026-12-21T17:00:00Z', '2026-12-21T17:00:01Z'].map((t) => bangkokDate(t)), ['2026-12-21', '2026-12-22', '2026-12-22']);
  const rg = bangkokDayRange('2026-12-22');
  ui.check('unit bangkokDayRange(2026-12-22)', [rg.start.toISOString(), rg.end.toISOString()], ['2026-12-21T17:00:00.000Z', '2026-12-22T17:00:00.000Z']);
});

test('TC-G9-5 G9 ปัดด้วยจำนวนเต็ม 23 ÷ 80 = 28.8 (ไม่ใช่ 28.7)', async ({ ui, api }) => {
  await api.reset();
  const files = [...nameSet('a8_f6_s6_k', 23), ...nameSet('a7_f6_s6_k', 57)];
  await ui.waitPhase('ส่ง OK 23 + WARN 57 (3 ชุด รอ pending 0) → S-WAIT(80)', async () => { await api.bulk('staff1', files); await api.waitAll(80); });
  await openReport(ui);
  const U1 = await ui.reportRow('U1');
  await ui.focus(ui.page.locator('[data-testid="report-row"][data-unit="U1"]'));
  ui.check('U1 rate · alert · total', [U1.okRate, U1.alert, U1.total], ['28.8', 'red', '80']);
  const csv = await downloadCsv(ui);
  ui.check('CSV บรรทัด U1', csv.find((l) => l.includes(',U1,')), `${thaiDate()},U1,80,23,57,0,0,0,28.8`);
  ui.check('unit okRateTenths(23,57,0) · (41,39,0)', [okRateTenths(23, 57, 0), okRateTenths(41, 39, 0)], [288, 513]);
  await ui.hold(800);
});

test('TC-G10-1 G10 สีแดงต่ำกว่า 60.0: 59.9 แดง · 60.0 · 60.1 ไม่แดง', async ({ ui, api }) => {
  const scenario = async (ok: number, warn: number, label: string) => {
    await api.reset();
    await ui.waitPhase(`${label}: ส่ง OK ${ok} + WARN ${warn} → S-WAIT(${ok + warn})`, async () => {
      await api.bulk('staff1', [...nameSet('a8_f6_s6_g', ok, 100), ...nameSet('a7_f6_s6_g', warn, 100)]);
      await api.waitAll(ok + warn);
    });
    await ui.page.goto('/report');
    await expect(ui.page.getByTestId('report-row').first()).toBeVisible();
    await ui.page.waitForTimeout(700);
    const loc = ui.page.locator('[data-testid="report-row"][data-unit="U1"]');
    await ui.focus(loc);
    const r = await ui.reportRow('U1');
    await ui.hold(900);
    return r;
  };
  await ui.login('reviewer1');
  const a = await scenario(82, 55, '82 ÷ 137');
  ui.check('82 ÷ 137 → rate · alert', [a.okRate, a.alert], ['59.9', 'red']);
  ui.ok('แถวแดงมีข้อความกำกับ', /ต่ำกว่าเกณฑ์|▲/.test(a.text), a.text.slice(0, 60), 'มีคำกำกับ');
  const b = await scenario(3, 2, '3 ÷ 5');
  ui.check('3 ÷ 5 → rate · alert', [b.okRate, b.alert], ['60.0', 'none']);
  const c = await scenario(83, 55, '83 ÷ 138');
  ui.check('83 ÷ 138 → rate · alert', [c.okRate, c.alert], ['60.1', 'none']);
  ui.check('unit alertAttr(599 · 600 · 601)', [alertAttr(599), alertAttr(600), alertAttr(601)], ['red', 'none', 'none']);
  ui.check('unit okRateTenths(599,401,0) · (600,400,0) · (601,399,0)', [okRateTenths(599, 401, 0), okRateTenths(600, 400, 0), okRateTenths(601, 399, 0)], [599, 600, 601]);
  ui.check('unit okRateTenths(241,161,0) → alertAttr', [okRateTenths(241, 161, 0), alertAttr(okRateTenths(241, 161, 0))], [600, 'none']);
});

test('TC-G11-1 G11 CSV ตรงกับ report-row ทั้งวันนี้และวันก่อน', async ({ ui, api }) => {
  const u1 = await g9Data(api);
  await api.submit('staff1', u1);
  await api.submit('staff2', [jpg('a0_f0_s0_2.jpg'), jpg('a0_f0_s0_3.jpg')]);
  await ui.waitPhase('S-WAIT(10)', () => api.waitAll(10));
  await openReport(ui);
  const today = thaiDate();
  const csv = await downloadCsv(ui);
  ui.check('หัว CSV', csv[0], 'date,unit,total,ok,warn,alert,invalid,error,ok_rate');
  ui.check('จำนวนบรรทัดข้อมูล', csv.length - 1, 2);
  ui.check('บรรทัด U1', csv.find((l) => l.includes(',U1,')), `${today},U1,8,3,2,1,1,1,50.0`);
  ui.check('บรรทัด U2', csv.find((l) => l.includes(',U2,')), `${today},U2,2,0,0,0,2,0,NA`);
  const rows = await ui.reportRows();
  const fromRows = rows.map((r: any) => [today, r.unit, r.total, r.nOk, r.nWarn, r.nAlert, r.nInvalid, r.nError, r.okRate].join(','));
  ui.check('CSV = data-* ของ report-row', csv.slice(1).sort(), fromRows.sort());
  await ui.focus(ui.page.getByTestId('report-export-csv'));
  const y = thaiDate(Date.now() - 86_400_000);
  await setDate(ui, y);
  const csv2 = await downloadCsv(ui);
  ui.check('CSV วันก่อน บรรทัด U1', csv2.find((l) => l.includes(',U1,')), `${y},U1,0,0,0,0,0,0,NA`);
  await ui.hold(800);
});
