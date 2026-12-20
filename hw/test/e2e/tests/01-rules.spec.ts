// 2.1 Test Case ขั้นต่ำของโจทย์ · R1–R4 · G7 · รูปแบบจำลอง
// ขั้นตอนร่วม: S-RESET → S-SUBMIT(staff1, ไฟล์, ไม่ด่วน) ผ่านหน้าเว็บ → S-WAIT(1) → S-ROW(ไฟล์)
import { test } from './fixtures';
import { jpg } from './data';

type Case = [tc: string, rule: string, file: string, cola: number, fanta: number, sprite: number, expected: string];
const CASES: Case[] = [
  ['TC-R1-1', 'R1 T=9', 'a3_f3_s3.jpg', 3, 3, 3, 'ALERT'],
  ['TC-R1-2', 'R1 T=10', 'a4_f3_s3.jpg', 4, 3, 3, 'WARN'],
  ['TC-R1-3', 'R1 T=11', 'a5_f3_s3.jpg', 5, 3, 3, 'WARN'],
  ['TC-R1-4', 'R1 T=19', 'a7_f6_s6.jpg', 7, 6, 6, 'WARN'],
  ['TC-R1-5', 'R1 T=20', 'a8_f6_s6.jpg', 8, 6, 6, 'OK'],
  ['TC-R1-6', 'R1 T=21', 'a9_f6_s6.jpg', 9, 6, 6, 'OK'],
  ['TC-R2-1', 'R2 N=0', 'a12_f12_s0.jpg', 12, 12, 0, 'ALERT'],
  ['TC-R2-2', 'R2 cola หมด', 'a0_f12_s12.jpg', 0, 12, 12, 'ALERT'],
  ['TC-R3-1', 'R3 N=1', 'a12_f12_s1.jpg', 12, 12, 1, 'WARN'],
  ['TC-R3-2', 'R3 N=2', 'a12_f12_s2.jpg', 12, 12, 2, 'WARN'],
  ['TC-R3-3', 'R3 N=3', 'a12_f12_s3.jpg', 12, 12, 3, 'OK'],
  ['TC-R3-4', 'R3 N=4', 'a12_f12_s4.jpg', 12, 12, 4, 'OK'],
  ['TC-R3-5', 'R3 fanta ใกล้หมด', 'a12_f2_s12.jpg', 12, 2, 12, 'WARN'],
  ['TC-R4-1', 'R4 T=0', 'a0_f0_s0.jpg', 0, 0, 0, 'INVALID'],
  ['TC-R4-2', 'R4 T=1', 'a1_f0_s0.jpg', 1, 0, 0, 'ALERT'],
  ['TC-R4-3', 'R4 T=2', 'a1_f1_s0.jpg', 1, 1, 0, 'ALERT'],
  ['TC-R4-4', 'R4 T=44', 'a20_f18_s6.jpg', 20, 18, 6, 'OK'],
  ['TC-R4-5', 'R4 T=45', 'a20_f19_s6.jpg', 20, 19, 6, 'OK'],
  ['TC-R4-6', 'R4 T=46', 'a20_f20_s6.jpg', 20, 20, 6, 'INVALID'],
  ['TC-PRI-1', 'G7 R1+R2+R4', 'a0_f0_s0.jpg', 0, 0, 0, 'INVALID'],
  ['TC-PRI-2', 'G7 R3+R4', 'a30_f15_s1.jpg', 30, 15, 1, 'INVALID'],
  ['TC-PRI-3', 'G7 ALERT(R2) ชน WARN(R1)', 'a10_f5_s0.jpg', 10, 5, 0, 'ALERT'],
  ['TC-PRI-4', 'G7 ALERT(R1) ชน WARN(R3)', 'a4_f3_s1.jpg', 4, 3, 1, 'ALERT'],
  ['TC-MOCK-1', 'ชื่อไม่ตรงรูปแบบ → a8_f8_s8', 'cooler.jpg', 8, 8, 8, 'OK'],
];

for (const [tc, rule, file, a, f, s, expected] of CASES) {
  test(`${tc} ${rule} · ${file} → ${expected}`, async ({ ui, api }) => {
    await api.reset();
    await ui.login('staff1');
    const r = await ui.submit([jpg(file)]);
    ui.check('HTTP ของ /api/submit', r.status, 201);
    await ui.waitPhase('S-WAIT(1) รอ Dispatcher', () => api.waitAll(1));
    await ui.say(`ดูผลที่ /results · ${file}`);
    await ui.results(1);
    const row = ui.row(file);
    await ui.focus(row);
    const d = await ui.attrs(row);
    ui.check('data-status', d.status, expected);
    ui.check('data-original-status', d.originalStatus, expected);
    ui.check('data-attempts', d.attempts, '1');
    const cnt = async (id: string) => (await row.getByTestId(id).innerText()).trim();
    ui.check('จำนวน cola · fanta · sprite · รวม', [await cnt('count-cola'), await cnt('count-fanta'), await cnt('count-sprite'), await cnt('count-total')],
      [String(a), String(f), String(s), String(a + f + s)]);
    ui.ok('แถวมีคำกำกับสถานะ (ไม่ใช้สีอย่างเดียว)', d.text.includes(expected), d.text.slice(0, 60), `มีคำ ${expected}`);
    await ui.hold(800);
  });
}
