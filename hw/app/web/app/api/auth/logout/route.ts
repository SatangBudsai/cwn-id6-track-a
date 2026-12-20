// POST /api/auth/logout · ลบ session cookie เสมอ (ไม่ต้องล็อกอินก็เรียกได้) → 200 {ok:true}
import { NextResponse } from 'next/server';
import { clearedSessionCookie } from '@/lib/auth';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function POST() {
  const res = NextResponse.json({ ok: true });
  res.cookies.set(clearedSessionCookie());
  return res;
}
