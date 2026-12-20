// GET /api/auth/me · ผู้ใช้ปัจจุบัน → 200 {user, home} · ไม่ได้ล็อกอิน → 401
import { getSessionUser } from '@/lib/auth';
import { homePath } from '@/lib/rules';
import { handle, jsonError } from '@/lib/api';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function GET(req: Request) {
  return handle(async () => {
    const user = await getSessionUser(req);
    if (!user) return jsonError(401, 'ยังไม่ได้เข้าสู่ระบบ');
    return Response.json({ user, home: homePath(user.role) });
  });
}
