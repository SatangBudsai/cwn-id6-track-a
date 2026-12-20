// POST /api/auth/login · body JSON {username, password} หรือ form (application/x-www-form-urlencoded)
// สำเร็จ → 200 {ok, user, home} + cookie HttpOnly SameSite=Lax · ผิด → 401 ข้อความเดียว ไม่บอกว่าชื่อหรือรหัสที่ผิด (FR-01)
// ส่งแบบ form (ไม่มี JS) → 303 ไปหน้าหลังล็อกอิน หรือ /login?error=1
import { NextResponse } from 'next/server';
import { getPool } from '@/lib/db';
import { createSessionToken, ensureDb, sessionCookie, verifyPassword } from '@/lib/auth';
import { homePath, isRole } from '@/lib/rules';
import { handle, jsonError } from '@/lib/api';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

// Location แบบ relative: หลัง proxy/docker req.url อาจเป็น 0.0.0.0 ซึ่งเบราว์เซอร์เปิดไม่ได้
function seeOther(path: string): NextResponse {
  return new NextResponse(null, { status: 303, headers: { Location: path } });
}

const LOGIN_FAILED = 'ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง';

export async function POST(req: Request) {
  return handle(async () => {
    const ct = req.headers.get('content-type') ?? '';
    const isForm = ct.includes('application/x-www-form-urlencoded') || ct.includes('multipart/form-data');
    let username = '';
    let password = '';
    try {
      if (isForm) {
        const f = await req.formData();
        username = String(f.get('username') ?? '');
        password = String(f.get('password') ?? '');
      } else {
        const b = await req.json();
        username = String(b?.username ?? '');
        password = String(b?.password ?? '');
      }
    } catch {
      return jsonError(400, 'รูปแบบคำขอไม่ถูกต้อง');
    }
    username = username.trim();

    await ensureDb();
    const r = await getPool().query('SELECT id, username, password_hash, role, unit FROM users WHERE username = $1', [username]);
    const u = r.rows[0];
    const ok = verifyPassword(password, u?.password_hash) && !!u && isRole(u.role);

    if (!ok) {
      if (isForm) return seeOther('/login?error=1');
      return jsonError(401, LOGIN_FAILED);
    }

    const home = homePath(u.role);
    const user = { id: u.id, username: u.username, role: u.role, unit: u.unit ?? null };
    const res = isForm
      ? seeOther(home)
      : NextResponse.json({ ok: true, user, home });
    res.cookies.set(sessionCookie(createSessionToken(u.id)));
    return res;
  });
}
