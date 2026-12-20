// POST /api/test/dispatcher · body {"paused": true|false} → หยุดหรือเปิด Dispatcher (dispatcher_state.paused)
// เปิดเมื่อ ENABLE_TEST_API=1 และ X-Test-Key ตรง · ปิด → 404 · key ผิด → 403 · body ผิด → 422
import { handle, jsonError } from '@/lib/api';
import { ensureDb } from '@/lib/auth';
import { getPool } from '@/lib/db';
import { dispatcherHooks, testApiGate } from '@/lib/testapi';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function POST(req: Request) {
  const denied = testApiGate(req);
  if (denied) return denied;
  return handle(async () => {
    let paused: unknown;
    try {
      paused = (await req.json())?.paused;
    } catch {
      paused = undefined;
    }
    if (typeof paused !== 'boolean') return jsonError(422, 'body ต้องเป็น {"paused": true} หรือ {"paused": false}');
    await ensureDb();
    await getPool().query(
      `INSERT INTO dispatcher_state (id, paused) VALUES (1, $1)
       ON CONFLICT (id) DO UPDATE SET paused = EXCLUDED.paused`,
      [paused],
    );
    await dispatcherHooks()?.onPausedChange?.(paused);
    return Response.json({ ok: true, paused });
  });
}
