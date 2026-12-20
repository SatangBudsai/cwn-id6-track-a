// CoolerCheck · ประตูของ API ทดสอบ (DESIGN 7 ส่วนที่ 3)
// ENABLE_TEST_API ไม่ใช่ '1' → 404 · X-Test-Key ไม่ตรง TEST_KEY → 403
import { timingSafeEqual } from 'node:crypto';
import { jsonError } from '@/lib/api';

export function testApiGate(req: Request): Response | null {
  if (process.env.ENABLE_TEST_API !== '1') return jsonError(404, 'Not Found');
  const want = Buffer.from(process.env.TEST_KEY ?? '', 'utf8');
  const got = Buffer.from(req.headers.get('x-test-key') ?? '', 'utf8');
  if (want.length === 0 || got.length !== want.length || !timingSafeEqual(got, want)) {
    return jsonError(403, 'X-Test-Key ไม่ถูกต้อง');
  }
  return null;
}

/** Dispatcher (B06) ลงทะเบียน hook นี้ได้ถ้ามีสถานะในหน่วยความจำที่ต้องล้างตอน reset */
export interface DispatcherHooks {
  onReset?: () => void | Promise<void>;
  onPausedChange?: (paused: boolean) => void | Promise<void>;
}

export function dispatcherHooks(): DispatcherHooks | undefined {
  return (globalThis as unknown as { __ccDispatcherHooks?: DispatcherHooks }).__ccDispatcherHooks;
}
