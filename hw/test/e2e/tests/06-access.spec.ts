// 2.2 G12 สิทธิ์ · 2.3 FR-01 ล็อกอิน
import { test, expect } from './fixtures';
import { jpg } from './data';

/** เปิดหน้าแล้วคืน pathname สุดท้ายและ HTTP status ของเอกสาร */
async function visit(ui: any, p: string) {
  const resp = await ui.page.goto(p);
  await ui.page.waitForTimeout(300);
  return { path: new URL(ui.page.url()).pathname, status: resp ? resp.status() : 0 };
}
const blocked = (v: { path: string; status: number }) => v.path === '/login' || v.status === 403;

async function oneItem(api: any) {
  await api.reset();
  await api.submit('staff1', [jpg('a7_f6_s6.jpg')]);
  const it = await api.waitAll(1);
  return it[0].id as number;
}

test('TC-G12-1 G12 ผู้ส่งงานเห็นเฉพาะหน่วยตัวเอง ทั้งหน้าและ API รายรายการ', async ({ ui, api }) => {
  await api.reset();
  await api.submit('staff1', [jpg('a7_f6_s6.jpg'), jpg('a12_f12_s0.jpg'), jpg('a9_f7_s5_poison.jpg')]);
  await api.submit('staff2', [jpg('a8_f6_s6.jpg')]);
  const items = await ui.waitPhase('S-WAIT(4)', () => api.waitAll(4));
  await ui.login('staff2');
  await ui.results(1);
  const rows = await ui.rows().evaluateAll((rs) => rs.map((x) => (x as HTMLElement).dataset.unit));
  await ui.focus(ui.rows());
  ui.check('staff2 /results หน่วยของแถว', rows, ['U2']);
  const l1 = await api.req('staff2', 'GET', '/api/items');
  const l2 = await api.req('staff2', 'GET', '/api/items?unit=U1');
  ui.check('staff2 GET /api/items · ?unit=U1 หน่วยที่เห็น', [[...new Set(l1.data.items.map((i: any) => i.unit))], [...new Set(l2.data.items.map((i: any) => i.unit))]], [['U2'], ['U2']]);
  const u1 = items.find((i) => i.item_name === 'a7_f6_s6.jpg')!.id;
  const pe = items.find((i) => i.item_name === 'a9_f7_s5_poison.jpg')!.id;
  const s = [
    (await api.req('staff2', 'GET', `/api/items/${u1}`)).status,
    (await api.req('staff2', 'GET', `/api/items/${u1}/image`)).status,
    (await api.req('staff2', 'POST', `/api/items/${pe}/resubmit`)).status,
  ];
  ui.check('staff2 → item · image · resubmit ของ U1', s, [403, 403, 403]);
  await ui.hold(900);
  await ui.login('staff1');
  await ui.results(3);
  ui.check('staff1 จำนวนแถว (U1)', await ui.page.locator('[data-testid="result-row"][data-unit="U1"]').count(), 3);
  await ui.login('reviewer1');
  await ui.results(4);
  ui.check('reviewer1 จำนวนแถว', await ui.rows().count(), 4);
});

test('TC-G12-2 G12 ผู้ดูแลระบบใช้ได้เฉพาะ /telemetry', async ({ ui, api }) => {
  const id = await oneItem(api);
  await ui.login('admin1');
  ui.check('admin1 หน้าแรกหลังล็อกอิน', new URL(ui.page.url()).pathname, '/telemetry');
  await ui.hold(700);
  for (const p of ['/submit', '/results', '/report']) {
    await ui.say(`admin1 เปิด ${p}`);
    const v = await visit(ui, p);
    ui.ok(`admin1 ${p} → /login หรือ 403`, blocked(v), `${v.path} (${v.status})`, '/login หรือ 403');
  }
  const sub = await api.submit('admin1', [jpg('a9_f7_s5.jpg')]);
  ui.check('admin1 POST /api/submit', sub.status, 403);
  const ov = await api.req('admin1', 'POST', `/api/items/${id}/override`, { json: { status: 'OK', reason: 'ทดสอบสิทธิ์ 1234' } });
  ui.check('admin1 POST override', ov.status, 403);
  const it = (await api.item(id)).data.item;
  ui.check('หลังยิง: สถานะ · override_count', [it.status, it.override_count], ['WARN', 0]);
  await ui.page.goto('/telemetry');
});

test('TC-G12-3 G12 หน้าและ API ที่บทบาทอื่นห้ามใช้', async ({ ui, api }) => {
  const id = await oneItem(api);
  await ui.login('staff1');
  for (const p of ['/telemetry', '/report']) {
    await ui.say(`staff1 เปิด ${p}`);
    const v = await visit(ui, p);
    ui.ok(`staff1 ${p} → /login`, blocked(v), `${v.path} (${v.status})`, '/login');
  }
  ui.check('staff1 GET /api/report.csv', (await api.req('staff1', 'GET', '/api/report.csv')).status, 403);
  ui.check('staff1 POST override', (await api.req('staff1', 'POST', `/api/items/${id}/override`, { json: { status: 'OK', reason: 'ทดสอบสิทธิ์ 1234' } })).status, 403);
  await ui.login('staff1');
  await ui.results(1);
  ui.check('staff1 ปุ่ม override-open', await ui.page.getByTestId('override-open').count(), 0);
  await ui.login('reviewer1');
  for (const p of ['/submit', '/telemetry']) {
    await ui.say(`reviewer1 เปิด ${p}`);
    const v = await visit(ui, p);
    ui.ok(`reviewer1 ${p} → /login`, blocked(v), `${v.path} (${v.status})`, '/login');
  }
  ui.check('reviewer1 POST /api/submit', (await api.submit('reviewer1', [jpg('a9_f7_s5.jpg')])).status, 403);
  await ui.page.context().clearCookies();
  await ui.say('ไม่ล็อกอิน เปิด /results');
  const v = await visit(ui, '/results');
  ui.ok('ไม่ล็อกอิน /results → /login', v.path === '/login', `${v.path} (${v.status})`, '/login');
  const anon = [
    (await api.req(null, 'GET', '/api/items')).status,
    (await api.submit(null as any, [jpg('a9_f7_s5.jpg')])).status,
    (await api.req(null, 'GET', '/api/report.csv')).status,
  ];
  ui.check('ไม่ล็อกอิน items · submit · report.csv', anon, [401, 401, 401]);
  const it = (await api.item(id)).data.item;
  ui.check('รายการยัง WARN · override_count 0', [it.status, it.override_count], ['WARN', 0]);
});

test('TC-FR01-1 FR-01 ล็อกอิน 4 บัญชี cookie HttpOnly SameSite=Lax และข้อความผิดเหมือนกัน', async ({ ui, api }) => {
  const homes: Record<string, string> = { staff1: '/submit', staff2: '/submit', reviewer1: '/results', admin1: '/telemetry' };
  let cookie = '';
  for (const u of Object.keys(homes)) {
    const rp = ui.page.waitForResponse((r) => r.url().includes('/api/auth/login'));
    await ui.login(u);
    const resp = await rp;
    if (u === 'staff1') cookie = (await resp.headerValue('set-cookie')) ?? '';
    ui.check(`${u} → หน้าแรก`, new URL(ui.page.url()).pathname, homes[u]);
    await ui.hold(400);
  }
  ui.ok('cookie มี HttpOnly', /httponly/i.test(cookie), cookie.replace(/cc_session=[^;]+/, 'cc_session=…'), 'HttpOnly');
  ui.ok('cookie มี SameSite=Lax (ไม่สนตัวพิมพ์ · PR-17)', /samesite=lax/i.test(cookie), (cookie.match(/samesite=\w+/i) ?? [''])[0], 'SameSite=Lax');
  const errs: string[] = [];
  for (const [u, p] of [['staff1', 'wrong-pass'], ['nobody', 'Hw-test-pass']]) {
    await ui.page.context().clearCookies();
    await ui.page.goto('/login');
    await ui.say(`ล็อกอินผิด ${u} / ${p}`);
    await ui.page.getByTestId('login-username').fill(u);
    await ui.page.getByTestId('login-password').fill(p);
    await ui.page.getByTestId('login-submit').click();
    const e = ui.page.getByTestId('login-error');
    await expect(e).toBeVisible();
    await ui.focus(e);
    errs.push((await e.innerText()).trim());
    ui.check(`${u}/${p} ยังอยู่หน้า`, new URL(ui.page.url()).pathname, '/login');
    await ui.hold(700);
  }
  ui.ok('ข้อความ login-error เหมือนกันทั้ง 2 กรณี', errs[0] === errs[1] && errs[0].length > 0, errs[0], 'เหมือนกัน');
});
