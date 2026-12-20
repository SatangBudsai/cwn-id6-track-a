// POST /api/test/reset · ล้างรายการ ผล การแก้ผล และตัวนับ upstream · คงบัญชีผู้ใช้
// ตั้ง Dispatcher เป็นทำงาน (paused=false) · last_seq=0 (data-seq เริ่มใหม่) · urgent_streak=0
// เปิดเมื่อ ENABLE_TEST_API=1 และ X-Test-Key ตรง · ปิด → 404 · key ผิด → 403
import { SUBMIT_LOCK_KEY, handle, withTransaction } from '@/lib/api';
import { dispatcherHooks, testApiGate } from '@/lib/testapi';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function POST(req: Request) {
  const denied = testApiGate(req);
  if (denied) return denied;
  return handle(async () => {
    await withTransaction(async (c) => {
      await c.query('SELECT pg_advisory_xact_lock($1)', [SUBMIT_LOCK_KEY]);
      // ล็อกแถว dispatcher_state ก่อน TRUNCATE ให้ลำดับล็อกเดียวกับ Dispatcher (pickOne) · กัน deadlock
      await c.query('SELECT 1 FROM dispatcher_state WHERE id = 1 FOR UPDATE');
      await c.query('TRUNCATE overrides, items, batches RESTART IDENTITY CASCADE');
      await c.query('DELETE FROM upstream_stats');
      await c.query(
        `INSERT INTO dispatcher_state (id, paused, last_seq, urgent_streak) VALUES (1, false, 0, 0)
         ON CONFLICT (id) DO UPDATE SET paused = false, last_seq = 0, urgent_streak = 0`,
      );
    });
    await dispatcherHooks()?.onReset?.();
    return Response.json({ ok: true, paused: false, last_seq: 0 });
  });
}
