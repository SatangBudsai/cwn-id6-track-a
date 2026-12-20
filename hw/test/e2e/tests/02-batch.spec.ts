// 2.2 G1 · G2 · G3 การรับและปฏิเสธชุด (ผ่านหน้าเว็บ + API ตรงตาม PR-10)
import { test } from './fixtures';
import { jpg, png, raw, many, GIF } from './data';

test('TC-G1-1 G1 เส้นบน 29 · 30 · 31 ไฟล์ · NFR-06 30 รายการใน 60 วินาที', async ({ ui, api }) => {
  await api.reset();
  await ui.login('staff1');
  let r = await ui.submit(many('a9_f7_s5_', 1, 29), false, '(29)');
  ui.check('29 ไฟล์ → HTTP', r.status, 201);
  await ui.waitPhase('S-WAIT(29)', () => api.waitAll(29));
  r = await ui.submit(many('a9_f7_s5_b', 1, 30), false, '(30 · จับเวลา)');
  const t30 = Date.now();
  ui.check('30 ไฟล์ → HTTP', r.status, 201);
  await ui.waitPhase('S-WAIT(59) จับเวลาชุด 30', () => api.waitAll(59));
  const sec = (Date.now() - t30) / 1000;
  ui.ok('ชุด 30 ได้สถานะสุดท้ายภายใน 60 วินาที', sec <= 60, `${sec.toFixed(1)} วินาที`, '≤ 60');
  r = await ui.submit(many('a9_f7_s5_c', 1, 31), false, '(31)');
  ui.ok('31 ไฟล์ผ่านหน้าเว็บ → 4xx', r.status >= 400 && r.status < 500, r.status, '4xx');
  ui.ok('submit-error มีคำว่า 30', r.error.includes('30'), r.error.slice(0, 70), 'มี 30');
  await ui.hold(1200);
  const a = await api.submit('staff1', many('a9_f7_s5_c', 1, 31));
  ui.check('31 ไฟล์ผ่าน API ตรง → HTTP', a.status, 422);
  await ui.say('นับแถวที่ /results');
  await ui.results(59);
  ui.check('จำนวน result-row', await ui.rows().count(), 59);
  ui.check('แถวจากชุด 31 (c01)', await ui.row('a9_f7_s5_c01.jpg').count(), 0);
});

test('TC-G1-2 G1 เส้นล่าง 0 · 1 · 2 ไฟล์', async ({ ui, api }) => {
  await api.reset();
  await ui.login('staff1');
  let r = await ui.submit([], false, '(0 ไฟล์)');
  ui.ok('0 ไฟล์ → ปฏิเสธ', r.status >= 400 && r.status < 500, r.status, '4xx');
  ui.ok('submit-error มองเห็น', r.error.length > 0, r.error.slice(0, 60), 'มีข้อความ');
  await ui.hold(1200);
  r = await ui.submit([jpg('a9_f7_s5_01.jpg')], false, '(1 ไฟล์)');
  ui.check('1 ไฟล์ → HTTP', r.status, 201);
  r = await ui.submit([jpg('a9_f7_s5_02.jpg'), jpg('a9_f7_s5_03.jpg')], false, '(2 ไฟล์)');
  ui.check('2 ไฟล์ → HTTP', r.status, 201);
  await ui.waitPhase('S-WAIT(3)', () => api.waitAll(3));
  await ui.results(3);
  ui.check('จำนวน result-row', await ui.rows().count(), 3);
});

test('TC-G2-1 G2 ขนาดไฟล์ 5,242,879 · 5,242,880 · 5,242,881 ไบต์', async ({ ui, api }) => {
  await api.reset();
  await ui.login('staff1');
  let r = await ui.submit([jpg('a9_f7_s5_big1.jpg', 5_242_879)], false, '(A 5,242,879 B)');
  ui.check('A 5,242,879 ไบต์ → HTTP', r.status, 201);
  r = await ui.submit([jpg('a9_f7_s5_big2.jpg', 5_242_880)], false, '(B 5,242,880 B)');
  ui.check('B 5,242,880 ไบต์ → HTTP', r.status, 201);
  const C = [jpg('a9_f7_s5_ok.jpg'), jpg('a9_f7_s5_big3.jpg', 5_242_881)];
  r = await ui.submit(C, false, '(C ปกติ + 5,242,881 B)');
  ui.ok('C ผ่านหน้าเว็บ → 4xx', r.status >= 400 && r.status < 500, r.status, '4xx');
  ui.ok('submit-error มีชื่อไฟล์ที่เกิน', r.error.includes('a9_f7_s5_big3.jpg'), r.error.slice(0, 70), 'มี a9_f7_s5_big3.jpg');
  await ui.hold(1200);
  const a = await api.submit('staff1', C);
  ui.check('C ผ่าน API ตรง → HTTP', a.status, 422);
  await ui.waitPhase('S-WAIT(2)', () => api.waitAll(2));
  await ui.results(2);
  ui.check('จำนวน result-row', await ui.rows().count(), 2);
  ui.check('แถว a9_f7_s5_ok.jpg', await ui.row('a9_f7_s5_ok.jpg').count(), 0);
});

test('TC-G2-2 G2 ชนิดไฟล์ txt · GIF ปลอม · PNG · .jpeg · .JPG', async ({ ui, api }) => {
  await api.reset();
  await ui.login('staff1');
  let r = await ui.submit([raw('note.txt', 'text/plain', Buffer.from('hello')), jpg('a9_f7_s5_1.jpg'), jpg('a9_f7_s5_2.jpg')], false, '(A note.txt)');
  ui.ok('A note.txt + jpg 2 → 4xx', r.status >= 400 && r.status < 500, `${r.status} ${r.error.slice(0, 40)}`, '4xx');
  await ui.hold(900);
  r = await ui.submit([raw('fake.jpg', 'image/jpeg', GIF), jpg('a9_f7_s5_3.jpg')], false, '(B fake.jpg)');
  ui.ok('B fake.jpg (GIF89a) → 4xx', r.status >= 400 && r.status < 500, `${r.status} ${r.error.slice(0, 40)}`, '4xx');
  await ui.hold(900);
  r = await ui.submit([png('a8_f6_s6.png')], false, '(C PNG จริง)');
  ui.check('C a8_f6_s6.png → HTTP', r.status, 201);
  r = await ui.submit([jpg('a8_f6_s6_x.jpeg'), jpg('a8_f6_s6_y.JPG')], false, '(D .jpeg .JPG)');
  ui.check('D .jpeg + .JPG → HTTP', r.status, 201);
  await ui.waitPhase('S-WAIT(3)', () => api.waitAll(3));
  await ui.results(3);
  ui.check('จำนวน result-row', await ui.rows().count(), 3);
  const d = await ui.attrs(ui.row('a8_f6_s6.png'));
  await ui.focus(ui.row('a8_f6_s6.png'));
  ui.check('สถานะ a8_f6_s6.png', d.status, 'OK');
  ui.check('แถวของชุด A/B (a9_f7_s5_1 · _3)', await ui.row('a9_f7_s5_1.jpg').count() + await ui.row('a9_f7_s5_3.jpg').count(), 0);
});

test('TC-G3-1 G3 ชุดด่วน 4 · 5 · 6 ไฟล์ และชุดปกติ data-urgent=false', async ({ ui, api }) => {
  await api.reset();
  await ui.login('staff1');
  let r = await ui.submit(many('a9_f7_s5_u', 1, 4, 1), true, '(4)');
  ui.check('ด่วน 4 → HTTP', r.status, 201);
  r = await ui.submit(many('a9_f7_s5_v', 1, 5, 1), true, '(5)');
  ui.check('ด่วน 5 → HTTP', r.status, 201);
  r = await ui.submit(many('a9_f7_s5_w', 1, 6, 1), true, '(6)');
  ui.ok('ด่วน 6 ผ่านหน้าเว็บ → 4xx', r.status >= 400 && r.status < 500, r.status, '4xx');
  ui.ok('submit-error มองเห็น', r.error.length > 0, r.error.slice(0, 60), 'มีข้อความ');
  await ui.hold(1200);
  const a = await api.submit('staff1', many('a9_f7_s5_w', 1, 6, 1), true);
  ui.check('ด่วน 6 ผ่าน API ตรง → HTTP', a.status, 422);
  r = await ui.submit([jpg('a9_f7_s5_n1.jpg')], false, '(ปกติ 1)');
  ui.check('ปกติ 1 → HTTP', r.status, 201);
  await ui.waitPhase('S-WAIT(10)', () => api.waitAll(10));
  await ui.results(10);
  const rows = await ui.rows().evaluateAll((rs) => rs.map((x) => (x as HTMLElement).dataset));
  ui.check('จำนวน result-row', rows.length, 10);
  ui.check('แถวชุดด่วนที่ data-urgent=true', rows.filter((x) => x.item !== 'a9_f7_s5_n1.jpg' && x.urgent === 'true').length, 9);
  await ui.focus(ui.row('a9_f7_s5_n1.jpg'));
  ui.check('แถวปกติ n1 data-urgent', rows.find((x) => x.item === 'a9_f7_s5_n1.jpg')?.urgent, 'false');
});
