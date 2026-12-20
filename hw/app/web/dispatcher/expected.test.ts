// B12 · ตรวจว่า dispatcher/expected.json (B13) ตรงกับฟังก์ชันใน lib/rules.ts
// รัน: node --test web/dispatcher/expected.test.ts   (BUG_MODE=0)
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
// @ts-ignore -- node type-stripping ต้องการนามสกุล .ts
import * as R from '../lib/rules.ts';

const exp = JSON.parse(readFileSync(new URL('./expected.json', import.meta.url), 'utf8'));
const byId = (id: string) => exp.cases.find((c: { id: string }) => c.id === id);

for (const id of ['G4-mixed-u10-n10', 'G4-urgent-only-7', 'G4-carried-streak-4-then-normal-1']) {
  test(`expected.json ${id} = simulatePicks`, () => {
    const c = byId(id);
    const [u, n, s] = c.input.simulatePicks_args;
    assert.deepEqual(R.simulatePicks(u, n, s), c.expected.groups);
    let streak = s;
    const after = c.expected.groups.map((g: 'urgent' | 'normal') => (streak = R.nextUrgentStreak(g, streak)));
    assert.deepEqual(after, c.expected.urgent_streak_after_each_pick);
  });
}

test('expected.json G6 = checkQueueCap / retryAfterSeconds', () => {
  const c = byId('G6-cap-199-200-201');
  for (const r of c.expected.results) {
    if (r.P_plus_n === null) continue; // ชุดด่วน
    const P = r.P_plus_n > 200 ? 200 : 0; // ขั้นที่ล้น: P = 200 แล้ว · ขั้นที่รับ: ใช้ P + n รวม
    const res = R.checkQueueCap(P, r.P_plus_n - P, false);
    assert.equal(res.ok, r.accepted, `step ${r.step}`);
    if (!res.ok) assert.equal(res.retryAfter, r.retry_after, `step ${r.step}`);
  }
  assert.equal(R.checkQueueCap(200, 5, true).ok, true, 'ชุดด่วนไม่ถูกนับ');
  assert.equal(R.retryAfterSeconds(200, 1), 60);
  assert.equal(R.retryAfterSeconds(200, 8), 60);
  assert.equal(R.retryAfterSeconds(200, 9), 120);
});
