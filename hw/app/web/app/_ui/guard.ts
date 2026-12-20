// ตรวจสิทธิ์ของหน้าเว็บ (G12 · FR-10) · ไม่ล็อกอินหรือไม่มีสิทธิ์ → พากลับ /login
import { redirect } from 'next/navigation';
import { ensureDb, getSessionUser, type AuthUser } from '@/lib/auth';
import { canAccessPage } from '@/lib/rules';

export async function requirePage(path: '/submit' | '/results' | '/report' | '/telemetry'): Promise<AuthUser> {
  await ensureDb();
  const user = await getSessionUser();
  if (!user || !canAccessPage(user.role, path)) redirect('/login');
  return user;
}
