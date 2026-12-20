// CoolerCheck · session (B07)
// - cookie `cc_session` แบบ HttpOnly · SameSite=Lax (FR-01) เก็บแค่ uid + เวลาหมดอายุ ลงลายมือชื่อ HMAC-SHA256
// - ทุกคำขออ่านบทบาท/หน่วยงานจากฐานข้อมูลใหม่ จึงไม่เชื่อค่าจาก cookie
// - ใช้ได้ทั้งใน route handler และ server component (ส่ง cookie header หรือไม่ส่งก็ได้)
import { createHmac, randomBytes, scryptSync, timingSafeEqual } from 'node:crypto';
import { cookies } from 'next/headers';
import { getPool } from '@/lib/db';
import { migrate } from '@/db/migrate';
import { isRole, type Role, type SessionUser } from '@/lib/rules';

export const SESSION_COOKIE = 'cc_session';
const SESSION_TTL_SEC = 12 * 60 * 60;

export interface AuthUser extends SessionUser {
  id: number;
  username: string;
  role: Role;
  unit: string | null;
}

const g = globalThis as unknown as { __ccSessionSecret?: Buffer; __ccDbReady?: Promise<void> };

function secret(): Buffer {
  if (!g.__ccSessionSecret) {
    const s = process.env.SESSION_SECRET;
    // ไม่ตั้งค่า → สุ่มต่อ process (รีสตาร์ตแล้วต้องล็อกอินใหม่)
    g.__ccSessionSecret = s ? Buffer.from(s, 'utf8') : randomBytes(32);
  }
  return g.__ccSessionSecret;
}

/** migration + seed ครั้งเดียวต่อ process ก่อนแตะตาราง (ซ้ำได้ ปลอดภัย) */
export function ensureDb(): Promise<void> {
  if (!g.__ccDbReady) {
    g.__ccDbReady = migrate().catch((e) => {
      g.__ccDbReady = undefined;
      throw e;
    });
  }
  return g.__ccDbReady;
}

/* ------------------------------ password ------------------------------ */

/** รูปแบบ scrypt$<saltHex>$<hashHex> (B03 · db/migrate.ts) */
export function verifyPassword(password: string, stored: string | null | undefined): boolean {
  const parts = String(stored ?? '').split('$');
  if (parts.length !== 3 || parts[0] !== 'scrypt') {
    // ทำงานเท่ากันเพื่อไม่ให้เวลาบอกว่าชื่อผู้ใช้มีอยู่หรือไม่
    scryptSync(password, 'dummy-salt-000000', 64);
    return false;
  }
  const salt = Buffer.from(parts[1], 'hex');
  const expected = Buffer.from(parts[2], 'hex');
  if (expected.length === 0) return false;
  const actual = scryptSync(password, salt, expected.length);
  return timingSafeEqual(actual, expected);
}

/* ------------------------------- token -------------------------------- */

function sign(payload: string): string {
  return createHmac('sha256', secret()).update(payload).digest('base64url');
}

export function createSessionToken(uid: number, nowMs = Date.now()): string {
  const payload = Buffer.from(JSON.stringify({ uid, exp: Math.floor(nowMs / 1000) + SESSION_TTL_SEC })).toString('base64url');
  return `${payload}.${sign(payload)}`;
}

export function readSessionToken(token: string | null | undefined, nowMs = Date.now()): number | null {
  if (!token) return null;
  const dot = token.indexOf('.');
  if (dot <= 0) return null;
  const payload = token.slice(0, dot);
  const sig = Buffer.from(token.slice(dot + 1));
  const want = Buffer.from(sign(payload));
  if (sig.length !== want.length || !timingSafeEqual(sig, want)) return null;
  try {
    const { uid, exp } = JSON.parse(Buffer.from(payload, 'base64url').toString('utf8'));
    if (!Number.isInteger(uid) || typeof exp !== 'number' || exp * 1000 < nowMs) return null;
    return uid;
  } catch {
    return null;
  }
}

export function sessionCookie(token: string) {
  return {
    name: SESSION_COOKIE,
    value: token,
    httpOnly: true,
    sameSite: 'lax' as const,
    path: '/',
    maxAge: SESSION_TTL_SEC,
  };
}

export function clearedSessionCookie() {
  return { name: SESSION_COOKIE, value: '', httpOnly: true, sameSite: 'lax' as const, path: '/', maxAge: 0 };
}

/* ----------------------------- current user ----------------------------- */

export async function loadUser(uid: number): Promise<AuthUser | null> {
  await ensureDb();
  const r = await getPool().query('SELECT id, username, role, unit FROM users WHERE id = $1', [uid]);
  const u = r.rows[0];
  if (!u || !isRole(u.role)) return null;
  return { id: u.id, username: u.username, role: u.role, unit: u.unit ?? null };
}

function tokenFromCookieHeader(header: string | null): string | null {
  if (!header) return null;
  for (const part of header.split(';')) {
    const i = part.indexOf('=');
    if (i > 0 && part.slice(0, i).trim() === SESSION_COOKIE) return decodeURIComponent(part.slice(i + 1).trim());
  }
  return null;
}

/** ผู้ใช้ปัจจุบัน · ไม่ได้ล็อกอินหรือ cookie ไม่ถูกต้อง → null */
export async function getSessionUser(req?: Request): Promise<AuthUser | null> {
  let token: string | null;
  if (req) token = tokenFromCookieHeader(req.headers.get('cookie'));
  else token = (await cookies()).get(SESSION_COOKIE)?.value ?? null;
  const uid = readSessionToken(token);
  return uid === null ? null : loadUser(uid);
}
