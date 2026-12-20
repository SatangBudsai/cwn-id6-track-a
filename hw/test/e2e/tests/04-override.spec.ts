// 2.2 G8 การแก้ผลโดยผู้ตรวจทาน
import { test, expect } from './fixtures';
import { jpg } from './data';

/** reviewer1 แก้ผลผ่านกล่องโต้ตอบ คืน HTTP status และข้อความ override-error */
async function override(ui: any, item: string, status: string, reason: string) {
  const page = ui.page;
  const row = ui.row(item);
  if (!(await page.getByTestId('override-status').isVisible().catch(() => false))) await row.getByTestId('override-open').click();
  await page.getByTestId('override-status').selectOption(status);
  await page.getByTestId('override-reason').fill(reason);
  const rp = page.waitForResponse((r: any) => r.url().includes('/override') && r.request().method() === 'POST', { timeout: 8000 }).catch(() => null);
  await page.getByTestId('override-submit').click();
  const resp = await rp;
  await page.waitForTimeout(700);
  const e = page.getByTestId('override-error');
  const err = (await e.count()) && (await e.isVisible()) ? (await e.innerText()).trim() : '';
  return { status: resp ? resp.status() : null, err };
}

async function g8Setup(ui: any, api: any) {
  await api.reset();
  await ui.login('staff1');
  ui.check('ส่ง a7_f6_s6.jpg → HTTP', (await ui.submit([jpg('a7_f6_s6.jpg')])).status, 201);
  await ui.waitPhase('S-WAIT(1)', () => api.waitAll(1));
  await ui.login('reviewer1');
  await ui.results(1);
  await ui.focus(ui.row('a7_f6_s6.jpg'));
}

test('TC-G8-1 G8 ความยาวเหตุผล 9 · ช่องว่าง · อีโมจิ · 10 · 11 ตัว', async ({ ui, api }) => {
  await g8Setup(ui, api);
  const st = async () => ui.row('a7_f6_s6.jpg').getAttribute('data-status');
  for (const [label, reason] of [['9 ตัว', 'ขวดถูกบัง'], ['ช่องว่างหัวท้าย (9)', '   ขวดถูกบัง   '], ['อีโมจิ 9 code point', 'ขวดถูกบั😀']]) {
    await ui.say(`แก้ผลด้วยเหตุผล ${label}`);
    const r = await override(ui, 'a7_f6_s6.jpg', 'OK', reason);
    ui.ok(`${label} → ปฏิเสธ (override-error)`, r.err.length > 0 && (r.status === null || r.status >= 400), `${r.status} ${r.err.slice(0, 45)}`, 'มี override-error');
    ui.check(`${label} → สถานะยัง`, await st(), 'WARN');
    await ui.hold(600);
  }
  await ui.say('แก้ผลด้วยเหตุผล 10 ตัว');
  let r = await override(ui, 'a7_f6_s6.jpg', 'OK', 'ขวดถูกบัง1');
  ui.check('10 ตัว → HTTP', r.status, 200);
  await expect(ui.row('a7_f6_s6.jpg')).toHaveAttribute('data-status', 'OK');
  ui.check('10 ตัว → data-status', await st(), 'OK');
  await ui.say('แก้ผลด้วยเหตุผล 11 ตัว');
  r = await override(ui, 'a7_f6_s6.jpg', 'OK', 'ขวดถูกบัง12');
  ui.check('11 ตัว → HTTP', r.status, 200);
  await ui.focus(ui.row('a7_f6_s6.jpg'));
});

test('TC-G8-2 G8 เก็บสถานะเดิม ผู้แก้ เวลา และประวัติ 2 ครั้ง', async ({ ui, api }) => {
  await g8Setup(ui, api);
  const t = Date.now();
  ui.check('แก้ครั้งที่ 1 (ขวดถูกบัง1) → HTTP', (await override(ui, 'a7_f6_s6.jpg', 'OK', 'ขวดถูกบัง1')).status, 200);
  ui.check('แก้ครั้งที่ 2 (ขวดถูกบัง12) → HTTP', (await override(ui, 'a7_f6_s6.jpg', 'OK', 'ขวดถูกบัง12')).status, 200);
  const row = ui.row('a7_f6_s6.jpg');
  await expect(row).toHaveAttribute('data-status', 'OK');
  const d = await ui.attrs(row);
  ui.check('data-status', d.status, 'OK');
  ui.check('data-original-status (ไม่ถูกเขียนทับ)', d.originalStatus, 'WARN');
  await ui.say('กด "ดูประวัติการแก้ทั้งหมด"');
  await row.getByRole('button', { name: 'ดูประวัติการแก้ทั้งหมด' }).click();
  const hist = row.getByTestId('override-history');
  await expect(hist.locator('li')).toHaveCount(2);
  await ui.focus(hist);
  const htext = (await hist.innerText()).replace(/\s+/g, ' ');
  ui.ok('override-history มี reviewer1 และเหตุผลทั้ง 2', htext.includes('reviewer1') && htext.includes('ขวดถูกบัง1') && htext.includes('ขวดถูกบัง12'), htext.slice(0, 80), 'มีครบ');
  const id = (await api.items()).find((i) => i.item_name === 'a7_f6_s6.jpg')!.id;
  const it = (await api.item(id)).data;
  ui.check('API override_count', it.item.override_count, 2);
  const ovs: any[] = it.overrides ?? [];
  const within = (o: any) => Object.values(o).some((v) => typeof v === 'string' && /^\d{4}-\d\d-\d\dT/.test(v) && Math.abs(Date.parse(v) - t) <= 60_000);
  ui.ok('ทุกรายการใน overrides: ผู้แก้ reviewer1 · เวลา UTC ± 60 วินาที', ovs.length === 2 && ovs.every((o) => JSON.stringify(o).includes('reviewer1') && within(o)), JSON.stringify(ovs.map((o) => Object.keys(o).length)), '2 รายการครบ');
  ui.ok('เหตุผลใน overrides ตรง', ['ขวดถูกบัง1', 'ขวดถูกบัง12'].every((x) => ovs.some((o) => Object.values(o).includes(x))), ovs.length, 'มีทั้ง 2 เหตุผล');
  await ui.hold(1000);
});

test('TC-G8-3 G8 ตัวเลือกสถานะ 4 ค่า · ห้ามแก้เป็น ERROR · ห้ามแก้รายการ ERROR และ QUEUED', async ({ ui, api }) => {
  await api.reset();
  await ui.login('staff1');
  ui.check('ส่ง 2 ไฟล์ → HTTP', (await ui.submit([jpg('a8_f6_s6.jpg'), jpg('a9_f7_s5_poison.jpg')])).status, 201);
  await ui.waitPhase('S-WAIT(2)', () => api.waitAll(2));
  await ui.login('reviewer1');
  await ui.results(2);
  await ui.row('a8_f6_s6.jpg').getByTestId('override-open').click();
  const opts = await ui.page.getByTestId('override-status').locator('option').evaluateAll((os) => os.map((o) => (o as HTMLOptionElement).value).filter(Boolean));
  await ui.focus(ui.page.getByTestId('override-status'));
  ui.check('ตัวเลือก override-status', opts, ['OK', 'WARN', 'ALERT', 'INVALID']);
  await ui.hold(1200);
  await ui.page.keyboard.press('Escape');
  const items = await api.items();
  const idOk = items.find((i) => i.item_name === 'a8_f6_s6.jpg')!.id;
  const idErr = items.find((i) => i.item_name === 'a9_f7_s5_poison.jpg')!.id;
  const r1 = await api.req('reviewer1', 'POST', `/api/items/${idOk}/override`, { json: { status: 'ERROR', reason: 'ทดสอบสถานะต้องห้าม' } });
  ui.ok('override เป็น ERROR → 4xx', r1.status >= 400 && r1.status < 500, r1.status, '4xx');
  ui.check('สถานะ a8_f6_s6 ยัง', (await api.item(idOk)).data.item.status, 'OK');
  const r2 = await api.req('reviewer1', 'POST', `/api/items/${idErr}/override`, { json: { status: 'OK', reason: 'ทดสอบแก้รายการ ERROR' } });
  ui.ok('แก้รายการ ERROR → 4xx', r2.status >= 400 && r2.status < 500, r2.status, '4xx');
  ui.check('สถานะ poison ยัง', (await api.item(idErr)).data.item.status, 'ERROR');
  await api.pause();
  await api.submit('staff1', [jpg('a8_f6_s6_q.jpg')]);
  const idQ = (await api.items()).find((i) => i.item_name === 'a8_f6_s6_q.jpg')!.id;
  const r3 = await api.req('reviewer1', 'POST', `/api/items/${idQ}/override`, { json: { status: 'OK', reason: 'ทดสอบแก้รายการ QUEUED' } });
  ui.ok('แก้รายการ QUEUED → 4xx', r3.status >= 400 && r3.status < 500, r3.status, '4xx');
  await api.resume();
  await ui.page.reload();
  await ui.results(3, false);
  await ui.focus(ui.row('a9_f7_s5_poison.jpg'));
});
