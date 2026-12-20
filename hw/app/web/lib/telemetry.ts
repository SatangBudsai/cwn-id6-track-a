// CoolerCheck · ข้อมูลหน้า /telemetry (DESIGN 6.5) · ใช้ทั้ง /api/telemetry และหน้าเว็บ
import { getPool } from '@/lib/db';
import { ensureDb } from '@/lib/auth';
import { PENDING_SQL } from '@/lib/api';

/** ไม่มีคำตอบจาก upstream ใน 30 วินาทีล่าสุดขณะที่ upstream อื่นมี → down */
export const UPSTREAM_STALE_SEC = 30;

export interface UpstreamRow {
  upstream: string;
  state: 'up' | 'down';
  count: number;
  last_ok_at: string | null;
  last_fail_at: string | null;
}

export interface Telemetry {
  pending: number;
  paused: boolean;
  last_seq: number;
  urgent_streak: number;
  upstreams: UpstreamRow[];
  server_time: string;
}

export async function loadTelemetry(): Promise<Telemetry> {
  await ensureDb();
  const pool = getPool();
  const [p, d, u] = await Promise.all([
    pool.query(PENDING_SQL),
    pool.query('SELECT paused, last_seq, urgent_streak FROM dispatcher_state WHERE id = 1'),
    pool.query(
      `WITH s AS (
         SELECT upstream, answer_count, last_ok_at, last_fail_at,
                (last_ok_at IS NOT NULL AND last_ok_at >= now() - make_interval(secs => $1)) AS fresh
           FROM upstream_stats
       )
       SELECT upstream, answer_count, last_ok_at, last_fail_at, now() AS db_now,
              CASE
                WHEN last_fail_at IS NOT NULL AND (last_ok_at IS NULL OR last_fail_at > last_ok_at) THEN 'down'
                WHEN NOT fresh AND EXISTS (SELECT 1 FROM s s2 WHERE s2.upstream <> s.upstream AND s2.fresh) THEN 'down'
                ELSE 'up'
              END AS state
         FROM s ORDER BY upstream`,
      [UPSTREAM_STALE_SEC],
    ),
  ]);
  const iso = (v: unknown) => (v ? new Date(v as string).toISOString() : null);
  const ds = d.rows[0] ?? { paused: false, last_seq: 0, urgent_streak: 0 };
  return {
    pending: p.rows[0].p,
    paused: !!ds.paused,
    last_seq: ds.last_seq,
    urgent_streak: ds.urgent_streak,
    upstreams: u.rows.map((r) => ({
      upstream: r.upstream,
      state: r.state,
      count: r.answer_count,
      last_ok_at: iso(r.last_ok_at),
      last_fail_at: iso(r.last_fail_at),
    })),
    server_time: new Date().toISOString(),
  };
}
