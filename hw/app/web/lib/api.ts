// CoolerCheck · ตัวช่วยร่วมของ API (B07)
// ตรวจสิทธิ์ที่ server ทุกเส้นทาง: ไม่ล็อกอิน → 401 · บทบาทผิด → 403 (G12 · FR-10)
// ตัวเลขกติกาทั้งหมดมาจาก lib/rules.ts เท่านั้น
import type { PoolClient } from 'pg';
import { getPool } from '@/lib/db';
import { ensureDb, getSessionUser, type AuthUser } from '@/lib/auth';
import { authorize, resultScope, type Action, type SessionUser } from '@/lib/rules';

export function jsonError(status: number, error: string, extra: Record<string, unknown> = {}, headers?: HeadersInit): Response {
  return Response.json({ error, ...extra }, { status, headers });
}

const AUTH_MESSAGE: Record<401 | 403, string> = {
  401: 'ยังไม่ได้เข้าสู่ระบบ',
  403: 'ไม่มีสิทธิ์ใช้งานส่วนนี้',
};

/** คืนผู้ใช้เมื่อมีสิทธิ์ `action` · ไม่เช่นนั้นคืน Response 401/403 */
export async function requireUser(req: Request, action: Action): Promise<AuthUser | Response> {
  const user = await getSessionUser(req);
  const denied = authorize(user, action);
  if (denied !== null) return jsonError(denied, AUTH_MESSAGE[denied]);
  return user as AuthUser;
}

/** id จาก path · ไม่ใช่จำนวนเต็มบวก → null */
export function parseId(raw: string | undefined): number | null {
  if (!raw || !/^\d{1,15}$/.test(raw)) return null;
  const n = Number(raw);
  return n > 0 ? n : null;
}

/* ------------------------------ G12 ใน SQL ------------------------------ */

/**
 * เงื่อนไข WHERE ของหน่วยงานที่ผู้ใช้เห็น (G12) · ใช้กับตาราง alias `i`
 * คืน `sql` ที่ใช้พารามิเตอร์ตำแหน่ง `$<index>` และค่า params ที่ต้องต่อท้าย
 */
export function unitFilter(user: SessionUser, index: number): { sql: string; params: unknown[] } {
  const scope = resultScope(user);
  if (scope === 'all') return { sql: 'TRUE', params: [] };
  return { sql: `i.unit = ANY($${index}::text[])`, params: [scope] };
}

/* ------------------------------ G6 · ค่า P ------------------------------ */

/** P ของ G6 · ใช้ทั้งการรับชุดและ telemetry-pending (DESIGN 6.5) */
export const PENDING_SQL = `SELECT count(*)::int AS p FROM items WHERE urgent = false AND status IN ('QUEUED','PROCESSING')`;

/** ล็อกเดียวกับ DESIGN 6.2 ให้การรับชุดเกิดทีละชุด */
export const SUBMIT_LOCK_KEY = 3430;

export async function pendingCount(client?: PoolClient): Promise<number> {
  const r = await (client ?? getPool()).query(PENDING_SQL);
  return r.rows[0].p as number;
}

/* --------------------------- transaction helper --------------------------- */

export async function withTransaction<T>(fn: (c: PoolClient) => Promise<T>): Promise<T> {
  await ensureDb();
  const client = await getPool().connect();
  try {
    await client.query('BEGIN');
    const out = await fn(client);
    await client.query('COMMIT');
    return out;
  } catch (e) {
    await client.query('ROLLBACK').catch(() => {});
    throw e;
  } finally {
    client.release();
  }
}

/** ข้อผิดพลาดที่ตั้งใจตอบกลับเป็น HTTP (ใช้ยกเลิก transaction) */
export class HttpError extends Error {
  constructor(public status: number, message: string, public extra: Record<string, unknown> = {}, public headers?: HeadersInit) {
    super(message);
  }
  toResponse(): Response {
    return jsonError(this.status, this.message, this.extra, this.headers);
  }
}

/** ห่อ handler: HttpError → คำตอบตามนั้น · อื่น ๆ → 500 โดยไม่รั่วรายละเอียด */
export async function handle(fn: () => Promise<Response>): Promise<Response> {
  try {
    return await fn();
  } catch (e) {
    if (e instanceof HttpError) return e.toResponse();
    console.error('[api]', e);
    return jsonError(500, 'เกิดข้อผิดพลาดภายในระบบ');
  }
}

/* ------------------------------- items ------------------------------- */

/** คอลัมน์ที่หน้า /results ใช้ (ไม่ดึง image) · alias ตาราง items = i */
export const ITEM_COLUMNS = `
  i.id, i.batch_id, i.item_name, i.unit, i.urgent, i.status, i.original_status, i.seq, i.attempts,
  i.upstream, i.request_id, i.answer, i.error, i.submitted_at, i.picked_at, i.finished_at,
  lo.from_status AS last_override_from, lo.to_status AS last_override_to, lo.reason AS last_override_reason,
  lo.created_at AS last_override_at, lu.username AS last_override_by,
  (SELECT count(*)::int FROM overrides o2 WHERE o2.item_id = i.id) AS override_count`;

export const ITEM_JOINS = `
  LEFT JOIN LATERAL (
    SELECT o.from_status, o.to_status, o.reason, o.created_at, o.reviewer_id
      FROM overrides o WHERE o.item_id = i.id ORDER BY o.created_at DESC, o.id DESC LIMIT 1
  ) lo ON TRUE
  LEFT JOIN users lu ON lu.id = lo.reviewer_id`;

function num(v: unknown): number | null {
  return typeof v === 'number' && Number.isFinite(v) ? v : null;
}

export interface ItemDto {
  id: number;
  batch_id: number;
  item_name: string;
  unit: string;
  urgent: boolean;
  status: string;
  original_status: string | null;
  seq: number | null;
  attempts: number;
  upstream: string | null;
  request_id: string | null;
  cola: number | null;
  fanta: number | null;
  sprite: number | null;
  total: number | null;
  error: string | null;
  submitted_at: string;
  picked_at: string | null;
  finished_at: string | null;
  override_count: number;
  last_override: null | { from_status: string; to_status: string; reason: string; by: string | null; at: string };
}

function iso(v: unknown): string | null {
  if (v === null || v === undefined) return null;
  return new Date(v as string).toISOString();
}

export function toItemDto(r: Record<string, any>): ItemDto {
  const a = (r.answer ?? {}) as Record<string, unknown>;
  const cola = num(a.cola);
  const fanta = num(a.fanta);
  const sprite = num(a.sprite);
  const total = cola !== null && fanta !== null && sprite !== null ? cola + fanta + sprite : null;
  return {
    id: Number(r.id),
    batch_id: Number(r.batch_id),
    item_name: r.item_name,
    unit: r.unit,
    urgent: !!r.urgent,
    status: r.status,
    original_status: r.original_status ?? null,
    seq: r.seq ?? null,
    attempts: r.attempts ?? 0,
    upstream: r.upstream ?? null,
    request_id: r.request_id ?? null,
    cola,
    fanta,
    sprite,
    total,
    error: r.error ?? null,
    submitted_at: iso(r.submitted_at)!,
    picked_at: iso(r.picked_at),
    finished_at: iso(r.finished_at),
    override_count: r.override_count ?? 0,
    last_override: r.last_override_to
      ? {
          from_status: r.last_override_from,
          to_status: r.last_override_to,
          reason: r.last_override_reason,
          by: r.last_override_by ?? null,
          at: iso(r.last_override_at)!,
        }
      : null,
  };
}
