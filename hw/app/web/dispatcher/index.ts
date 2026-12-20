// CoolerCheck · Outbox Dispatcher (B06) · DESIGN หัวข้อ 6 (G3 · G4 · G5 · G6) + หัวข้อ 5 (API contract)
//
// - ตาราง items คือ Outbox · Dispatcher ทำงานใน process เดียวกับเว็บ มีตัวส่งพร้อมกัน DISPATCH_CONCURRENCY (16)
// - การหยิบ 1 ครั้ง = 1 transaction สั้น ๆ ที่ล็อกแถว dispatcher_state (FOR UPDATE) → seq เรียงตามลำดับหยิบจริง (6.3)
// - ส่งรวมไม่เกิน 3 ครั้ง · attempts+1 บันทึกก่อนส่ง · ลองซ้ำโดยตัวส่งเดิม seq ไม่เปลี่ยน · timeout 60 วินาที (6.4)
// - เปิดใหม่: PROCESSING ที่ attempts < 3 ถูกส่งต่อ · ครบ 3 แล้ว → ERROR (6.4)
// - upstream_stats จาก X-Upstream ที่อาจมีหลายที่อยู่ · ตัวสุดท้ายคือตัวที่ตอบ ตัวก่อนหน้านับเป็นล้มเหลว (6.5)
// - paused อยู่ในแถว dispatcher_state · pause ไม่หยุดรายการที่กำลังส่ง · urgent_streak ไม่ถูกล้างตอน pause/resume
// - การรับชุด (advisory lock 3430 + P ≤ 200, 6.1–6.2) อยู่ที่ lib/intake.ts (B07) · ไฟล์นี้ไม่ทำซ้ำ
//
// การเริ่ม: เรียก startDispatcher() ครั้งเดียวต่อ process (เช่นจาก instrumentation.ts ฝั่ง nodejs) หลัง migrate()
// ค่าคงที่ของกติกาทั้งหมดมาจาก lib/rules.ts
// @ts-ignore -- นามสกุล .ts เพื่อให้ `node` (strip types) โหลดได้ตรง ๆ ตอนทดสอบ · Next/webpack resolve ได้เหมือนกัน
import { getPool } from '../lib/db.ts';
import {
  MAX_ATTEMPTS,
  RETRY_DELAY_MS,
  REQUEST_TIMEOUT_MS,
  afterFailure,
  chooseGroup,
  computeStatus,
  countBoxes,
  isSuccessfulAttempt,
  nextUrgentStreak,
  type Box,
  type Counts,
  type Group,
  // @ts-ignore -- ดูเหตุผลด้านบน
} from '../lib/rules.ts';
import type { Pool, PoolClient } from 'pg';

/* ------------------------------------------------------------------ */
/* ค่าตั้ง                                                              */
/* ------------------------------------------------------------------ */

export interface DispatcherOptions {
  pool?: Pool;
  /** จำนวนตัวส่งพร้อมกัน · ค่าเริ่ม DISPATCH_CONCURRENCY หรือ 16 */
  concurrency?: number;
  /** เช่น http://nginx:8080 · ค่าเริ่ม AI_BASE_URL */
  baseUrl?: string;
  apiKey?: string;
  /** ช่วงเวลาตรวจคิวเมื่อว่าง (ms) */
  idlePollMs?: number;
  timeoutMs?: number;
  retryDelayMs?: number;
  log?: (msg: string, extra?: Record<string, unknown>) => void;
}

interface Resolved {
  pool: Pool;
  concurrency: number;
  baseUrl: string;
  apiKey: string;
  idlePollMs: number;
  timeoutMs: number;
  retryDelayMs: number;
  log: (msg: string, extra?: Record<string, unknown>) => void;
}

function resolveOptions(o: DispatcherOptions): Resolved {
  const n = Number(o.concurrency ?? process.env.DISPATCH_CONCURRENCY ?? 16);
  return {
    pool: o.pool ?? getPool(),
    concurrency: Number.isInteger(n) && n > 0 ? n : 16,
    baseUrl: (o.baseUrl ?? process.env.AI_BASE_URL ?? 'http://nginx:8080').replace(/\/+$/, ''),
    apiKey: o.apiKey ?? process.env.AI_API_KEY ?? '',
    idlePollMs: o.idlePollMs ?? 250,
    timeoutMs: o.timeoutMs ?? REQUEST_TIMEOUT_MS,
    retryDelayMs: o.retryDelayMs ?? RETRY_DELAY_MS,
    log: o.log ?? ((msg, extra) => console.log(`[dispatcher] ${msg}`, extra ? JSON.stringify(extra) : '')),
  };
}

/* ------------------------------------------------------------------ */
/* ส่วนที่ทดสอบได้โดยไม่ต้องมีเครือข่าย                                  */
/* ------------------------------------------------------------------ */

/**
 * แยก X-Upstream ของ NGINX · "a:8000, b:8000" (ย้ายคำขอ) หรือ "a:8000 : b:8000" (ข้ามกลุ่ม)
 * คืนลำดับที่อยู่ · ตัวสุดท้ายคือตัวที่ตอบ · ค่าว่างหรือ "-" ถูกตัดทิ้ง
 */
export function parseUpstreams(header: string | null | undefined): string[] {
  if (!header) return [];
  return header
    .split(/\s*,\s*|\s+:\s+/)
    .map((s) => s.trim())
    .filter((s) => s !== '' && s !== '-');
}

export interface DetectResponse {
  boxes: Box[];
  conf_threshold: number;
  imgsz?: number;
}

/** ตรวจ schema ของคำตอบ (DESIGN 5.2) · ไม่ตรง → null (นับเป็นไม่สำเร็จ G5) */
export function parseDetectResponse(body: unknown): DetectResponse | null {
  if (!body || typeof body !== 'object') return null;
  const b = body as Record<string, unknown>;
  if (!Array.isArray(b.boxes)) return null;
  if (typeof b.conf_threshold !== 'number' || !Number.isFinite(b.conf_threshold)) return null;
  for (const x of b.boxes) {
    if (!x || typeof x !== 'object') return null;
    const bx = x as Record<string, unknown>;
    if (typeof bx.cls !== 'string' || typeof bx.conf !== 'number' || !Number.isFinite(bx.conf)) return null;
    if (bx.xyxy !== undefined && !(Array.isArray(bx.xyxy) && bx.xyxy.every((v) => typeof v === 'number'))) return null;
  }
  return b as unknown as DetectResponse;
}

export interface AttemptResult {
  ok: boolean;
  httpStatus: number | null;
  elapsedMs: number;
  requestId: string | null;
  upstreams: string[];
  raw: DetectResponse | null;
  answer: Counts | null;
  error: string | null;
}

/* ------------------------------------------------------------------ */
/* เรียก AI ผ่าน NGINX (DESIGN 5.1)                                     */
/* ------------------------------------------------------------------ */

export interface OutboxItem {
  id: number;
  item_name: string;
  mime: string | null;
  /** picked_at เป็นข้อความ ใช้เป็นตัวยืนยันว่ายังเป็นแถวเดิม (กัน reset ระหว่างส่ง) */
  token: string;
  seq: number | null;
}

export async function callDetect(
  cfg: Pick<Resolved, 'baseUrl' | 'apiKey' | 'timeoutMs'>,
  name: string,
  mime: string,
  image: Uint8Array,
  attempt: number,
): Promise<AttemptResult> {
  const t0 = Date.now();
  const res: AttemptResult = {
    ok: false, httpStatus: null, elapsedMs: 0, requestId: null, upstreams: [], raw: null, answer: null, error: null,
  };
  try {
    const r = await fetch(`${cfg.baseUrl}/v1/detect`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${cfg.apiKey}`,
        'Content-Type': mime,
        'X-Item-Name': encodeURIComponent(name),
        'X-Attempt': String(attempt),
      },
      body: new Uint8Array(image), // สำเนาเป็น ArrayBuffer ธรรมดา (BodyInit)
      signal: AbortSignal.timeout(cfg.timeoutMs),
    });
    res.httpStatus = r.status;
    res.requestId = r.headers.get('x-request-id');
    res.upstreams = parseUpstreams(r.headers.get('x-upstream'));
    const text = await r.text(); // อ่านภายใต้ timeout เดียวกัน
    res.elapsedMs = Date.now() - t0;
    if (!isSuccessfulAttempt(r.status, res.elapsedMs)) {
      res.error = r.status === 200 ? `timeout > ${cfg.timeoutMs} ms` : `HTTP ${r.status}`;
      return res;
    }
    let json: unknown;
    try {
      json = JSON.parse(text);
    } catch {
      res.error = 'คำตอบไม่ใช่ JSON';
      return res;
    }
    const parsed = parseDetectResponse(json);
    if (!parsed) {
      res.error = 'JSON ไม่ตรง schema';
      return res;
    }
    res.raw = parsed;
    res.answer = countBoxes(parsed.boxes, parsed.conf_threshold);
    res.ok = true;
    return res;
  } catch (e) {
    res.elapsedMs = Date.now() - t0;
    const err = e as Error & { cause?: { code?: string } };
    res.error =
      err.name === 'TimeoutError' || err.name === 'AbortError'
        ? `timeout > ${cfg.timeoutMs} ms`
        : `เชื่อมต่อไม่ได้: ${err.cause?.code ?? err.message}`;
    return res;
  }
}

/* ------------------------------------------------------------------ */
/* SQL                                                                 */
/* ------------------------------------------------------------------ */

async function tx<T>(pool: Pool, fn: (c: PoolClient) => Promise<T>): Promise<T> {
  const c = await pool.connect();
  try {
    await c.query('BEGIN');
    const out = await fn(c);
    await c.query('COMMIT');
    return out;
  } catch (e) {
    await c.query('ROLLBACK').catch(() => {});
    throw e;
  } finally {
    c.release();
  }
}

export type PickResult = { kind: 'paused' } | { kind: 'empty' } | { kind: 'picked'; item: OutboxItem; group: Group };

/** DESIGN 6.3 · หยิบ 1 รายการใน transaction สั้น ๆ ที่ไม่รวมการเรียก AI */
export async function pickOne(pool: Pool): Promise<PickResult> {
  return tx(pool, async (c) => {
    const st = await c.query(
      'SELECT paused, last_seq, urgent_streak FROM dispatcher_state WHERE id = 1 FOR UPDATE',
    );
    if (st.rowCount === 0) return { kind: 'empty' } as PickResult;
    const { paused, last_seq, urgent_streak } = st.rows[0] as { paused: boolean; last_seq: number; urgent_streak: number };
    if (paused) return { kind: 'paused' } as PickResult;

    const w = await c.query(
      `SELECT EXISTS (SELECT 1 FROM items WHERE status = 'QUEUED' AND urgent = true)  AS u,
              EXISTS (SELECT 1 FROM items WHERE status = 'QUEUED' AND urgent = false) AS n`,
    );
    const group = chooseGroup(w.rows[0].u, w.rows[0].n, urgent_streak);
    if (!group) return { kind: 'empty' } as PickResult;

    const row = await c.query(
      `SELECT id FROM items WHERE status = 'QUEUED' AND urgent = $1
        ORDER BY submitted_at, id LIMIT 1 FOR UPDATE SKIP LOCKED`,
      [group === 'urgent'],
    );
    if (row.rowCount === 0) return { kind: 'empty' } as PickResult;

    const seq = last_seq + 1;
    const streak = nextUrgentStreak(group, urgent_streak);
    const up = await c.query(
      `UPDATE items SET status = 'PROCESSING', seq = $1, picked_at = clock_timestamp()
        WHERE id = $2 RETURNING id, item_name, mime, seq, picked_at::text AS token`,
      [seq, row.rows[0].id],
    );
    await c.query('UPDATE dispatcher_state SET last_seq = $1, urgent_streak = $2 WHERE id = 1', [seq, streak]);
    const r = up.rows[0];
    return {
      kind: 'picked',
      group,
      item: { id: Number(r.id), item_name: r.item_name, mime: r.mime, seq: r.seq, token: r.token },
    } as PickResult;
  });
}

/** DESIGN 6.4 · ตอนเปิด: PROCESSING ที่ครบ 3 ครั้ง → ERROR · ที่เหลือคืนให้ส่งต่อ (seq เดิม) */
export async function recoverProcessing(pool: Pool): Promise<OutboxItem[]> {
  return tx(pool, async (c) => {
    await c.query(
      `UPDATE items
          SET status = 'ERROR', original_status = COALESCE(original_status, 'ERROR'),
              error = COALESCE(error, 'process ถูกปิดระหว่างส่ง และส่งครบ ${MAX_ATTEMPTS} ครั้งแล้ว'),
              finished_at = clock_timestamp()
        WHERE status = 'PROCESSING' AND attempts >= $1`,
      [MAX_ATTEMPTS],
    );
    const r = await c.query(
      `UPDATE items SET picked_at = COALESCE(picked_at, clock_timestamp())
        WHERE status = 'PROCESSING' AND attempts < $1
        RETURNING id, item_name, mime, seq, picked_at::text AS token`,
      [MAX_ATTEMPTS],
    );
    return r.rows
      .map((x) => ({ id: Number(x.id), item_name: x.item_name, mime: x.mime, seq: x.seq, token: x.token }))
      .sort((a, b) => (a.seq ?? 0) - (b.seq ?? 0));
  });
}

/** attempts + 1 ก่อนส่ง · คืน attempts ใหม่ และภาพ · null = แถวถูก reset/เปลี่ยนไปแล้ว */
async function beginAttempt(pool: Pool, it: OutboxItem): Promise<{ attempts: number; image: Buffer; mime: string } | null> {
  const r = await pool.query(
    `UPDATE items SET attempts = attempts + 1
      WHERE id = $1 AND status = 'PROCESSING' AND picked_at::text = $2 AND attempts < $3
      RETURNING attempts, image, mime`,
    [it.id, it.token, MAX_ATTEMPTS],
  );
  if (r.rowCount === 0) return null;
  const row = r.rows[0];
  return { attempts: row.attempts, image: row.image ?? Buffer.alloc(0), mime: row.mime ?? it.mime ?? 'image/jpeg' };
}

/** DESIGN 6.5 · ตัวสุดท้ายคือตัวที่ตอบ · ตัวก่อนหน้านับเป็นล้มเหลว */
export async function recordUpstreams(pool: Pool, upstreams: string[], responderOk: boolean): Promise<void> {
  if (upstreams.length === 0) return;
  const failed = upstreams.slice(0, -1);
  const last = upstreams[upstreams.length - 1];
  for (const u of failed) {
    await pool.query(
      `INSERT INTO upstream_stats (upstream, last_fail_at) VALUES ($1, clock_timestamp())
       ON CONFLICT (upstream) DO UPDATE SET last_fail_at = EXCLUDED.last_fail_at`,
      [u],
    );
  }
  if (responderOk) {
    await pool.query(
      `INSERT INTO upstream_stats (upstream, answer_count, last_ok_at) VALUES ($1, 1, clock_timestamp())
       ON CONFLICT (upstream) DO UPDATE SET answer_count = upstream_stats.answer_count + 1, last_ok_at = EXCLUDED.last_ok_at`,
      [last],
    );
  } else {
    await pool.query(
      `INSERT INTO upstream_stats (upstream, last_fail_at) VALUES ($1, clock_timestamp())
       ON CONFLICT (upstream) DO UPDATE SET last_fail_at = EXCLUDED.last_fail_at`,
      [last],
    );
  }
}

/* ------------------------------------------------------------------ */
/* Dispatcher                                                          */
/* ------------------------------------------------------------------ */

export interface DispatcherHandle {
  readonly running: boolean;
  /** จำนวนรายการที่กำลังส่ง */
  readonly inFlight: number;
  /** ปลุกตัวส่งให้ตรวจคิวทันที (เช่นหลังรับชุดใหม่) */
  kick(): void;
  setPaused(paused: boolean): Promise<void>;
  /** ล้างสถานะ Dispatcher ในฐานข้อมูลและหน่วยความจำ (ไม่ลบรายการ) */
  resetState(): Promise<void>;
  /** หยุดหยิบงานใหม่ แล้วรอรายการที่กำลังส่งจนจบ */
  stop(): Promise<void>;
}

class Dispatcher implements DispatcherHandle {
  private cfg: Resolved;
  private stopped = false;
  private generation = 0;
  private recovered: OutboxItem[] = [];
  private waiters: Array<() => void> = [];
  private workers: Promise<void>[] = [];
  private ticker: ReturnType<typeof setInterval> | null = null;
  private busy = 0;
  running = false;

  constructor(opts: DispatcherOptions) {
    this.cfg = resolveOptions(opts);
  }

  get inFlight(): number {
    return this.busy;
  }

  async start(): Promise<void> {
    if (this.running) return;
    this.running = true;
    // รอ DB/ตารางพร้อม แล้วกู้รายการ PROCESSING ก่อนตัวส่งตัวแรกเริ่มหยิบ
    for (let delay = 500; !this.stopped; delay = Math.min(delay * 2, 5000)) {
      try {
        this.recovered = await recoverProcessing(this.cfg.pool);
        if (this.recovered.length) this.cfg.log('กู้รายการ PROCESSING', { ids: this.recovered.map((x) => x.id) });
        break;
      } catch (e) {
        this.cfg.log('รอฐานข้อมูล', { error: (e as Error).message });
        await sleep(delay);
      }
    }
    for (let i = 0; i < this.cfg.concurrency; i++) this.workers.push(this.worker(i));
    // ตัวส่งที่ว่างรอสัญญาณ · ทุก idlePollMs ปลุก 1 ตัว (ตัวที่หยิบได้จะปลุกตัวถัดไปต่อเป็นทอด)
    this.ticker = setInterval(() => this.wakeOne(), this.cfg.idlePollMs);
    (this.ticker as { unref?: () => void }).unref?.();
  }

  kick(): void {
    this.wakeOne();
  }

  private wakeOne(): void {
    const w = this.waiters.shift();
    if (w) w();
  }

  private wakeAll(): void {
    const ws = this.waiters.splice(0);
    for (const w of ws) w();
  }

  private idle(): Promise<void> {
    if (this.stopped) return Promise.resolve();
    return new Promise((res) => this.waiters.push(res));
  }

  private async worker(idx: number): Promise<void> {
    while (!this.stopped) {
      let item: OutboxItem | undefined = this.recovered.shift();
      if (!item) {
        let p: PickResult;
        try {
          p = await pickOne(this.cfg.pool);
        } catch (e) {
          this.cfg.log('หยิบงานไม่สำเร็จ', { worker: idx, error: (e as Error).message });
          await this.idle();
          continue;
        }
        if (p.kind !== 'picked') {
          await this.idle();
          continue;
        }
        item = p.item;
        this.wakeOne(); // ยังอาจมีงานรอ → ให้ตัวส่งว่างตัวถัดไปหยิบต่อ
      }
      this.busy++;
      try {
        await this.process(item);
      } catch (e) {
        this.cfg.log('ส่งรายการผิดพลาด', { id: item.id, error: (e as Error).message });
      } finally {
        this.busy--;
      }
    }
  }

  /** DESIGN 6.4 · ส่งรวมไม่เกิน 3 ครั้งโดยตัวส่งเดิม */
  private async process(it: OutboxItem): Promise<void> {
    const gen = this.generation;
    const pool = this.cfg.pool;
    for (;;) {
      if (gen !== this.generation) return; // reset ระหว่างส่ง → ทิ้ง
      const a = await beginAttempt(pool, it);
      if (!a) return;
      const r = await callDetect(this.cfg, it.item_name, a.mime, a.image, a.attempts);
      if (gen !== this.generation) return;
      await recordUpstreams(pool, r.upstreams, r.ok).catch((e) =>
        this.cfg.log('บันทึก upstream_stats ไม่สำเร็จ', { error: (e as Error).message }),
      );
      const upstream = r.upstreams.length ? r.upstreams[r.upstreams.length - 1] : null;
      if (r.ok && r.answer && r.raw) {
        const status = computeStatus(r.answer);
        await pool.query(
          `UPDATE items SET status = $3, original_status = COALESCE(original_status, $3),
                  upstream = $4, request_id = $5, raw = $6, answer = $7, error = NULL, finished_at = clock_timestamp()
            WHERE id = $1 AND status = 'PROCESSING' AND picked_at::text = $2`,
          [it.id, it.token, status, upstream, r.requestId, JSON.stringify(r.raw), JSON.stringify(r.answer)],
        );
        return;
      }
      if (afterFailure(a.attempts) === 'ERROR') {
        await pool.query(
          `UPDATE items SET status = 'ERROR', original_status = COALESCE(original_status, 'ERROR'),
                  upstream = COALESCE($3, upstream), request_id = COALESCE($4, request_id),
                  error = $5, finished_at = clock_timestamp()
            WHERE id = $1 AND status = 'PROCESSING' AND picked_at::text = $2`,
          [it.id, it.token, upstream, r.requestId, `ส่งครบ ${a.attempts} ครั้งไม่สำเร็จ · ครั้งล่าสุด: ${r.error}`],
        );
        return;
      }
      // ยังไม่ครบ → บันทึกข้อผิดพลาดล่าสุด รอ 300 ms แล้วส่งใหม่ (ไม่กลับเข้าคิว seq ไม่เปลี่ยน)
      await pool.query(
        `UPDATE items SET error = $3, upstream = COALESCE($4, upstream), request_id = COALESCE($5, request_id)
          WHERE id = $1 AND status = 'PROCESSING' AND picked_at::text = $2`,
        [it.id, it.token, `ครั้งที่ ${a.attempts}: ${r.error}`, upstream, r.requestId],
      );
      await sleep(this.cfg.retryDelayMs);
    }
  }

  async setPaused(paused: boolean): Promise<void> {
    await this.cfg.pool.query(
      `INSERT INTO dispatcher_state (id, paused) VALUES (1, $1)
       ON CONFLICT (id) DO UPDATE SET paused = EXCLUDED.paused`,
      [paused],
    );
    this.onPausedChange(paused);
  }

  async resetState(): Promise<void> {
    await this.cfg.pool.query(
      `INSERT INTO dispatcher_state (id, paused, last_seq, urgent_streak) VALUES (1, false, 0, 0)
       ON CONFLICT (id) DO UPDATE SET paused = false, last_seq = 0, urgent_streak = 0`,
    );
    this.onReset();
  }

  /** hook จาก /api/test/reset · รายการที่กำลังส่งถูกทิ้ง (แถวถูกลบไปแล้ว) */
  onReset(): void {
    this.generation++;
    this.recovered = [];
    this.wakeAll();
  }

  onPausedChange(paused: boolean): void {
    if (!paused) this.wakeAll();
  }

  async stop(): Promise<void> {
    this.stopped = true;
    if (this.ticker) clearInterval(this.ticker);
    this.wakeAll();
    await Promise.all(this.workers);
    this.workers = [];
    this.running = false;
  }
}

function sleep(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms));
}

/* ------------------------------------------------------------------ */
/* singleton ต่อ process                                                */
/* ------------------------------------------------------------------ */

type G = {
  __ccDispatcher?: Dispatcher;
  __ccDispatcherHooks?: { onReset?: () => void; onPausedChange?: (paused: boolean) => void };
};
const g = globalThis as unknown as G;

/** เริ่ม Dispatcher (เรียกซ้ำได้ ได้ตัวเดิม) · ลงทะเบียน globalThis.__ccDispatcherHooks ให้ API ทดสอบ */
export function startDispatcher(opts: DispatcherOptions = {}): DispatcherHandle {
  if (!g.__ccDispatcher) {
    const d = new Dispatcher(opts);
    g.__ccDispatcher = d;
    g.__ccDispatcherHooks = {
      onReset: () => d.onReset(),
      onPausedChange: (paused: boolean) => d.onPausedChange(paused),
    };
    d.start().catch((e) => console.error('[dispatcher] start failed', e));
  }
  return g.__ccDispatcher;
}

export function getDispatcher(): DispatcherHandle | undefined {
  return g.__ccDispatcher;
}

/** หยุดและลบ singleton (ใช้ในการทดสอบ หรือก่อนปิด process) */
export async function stopDispatcher(): Promise<void> {
  const d = g.__ccDispatcher;
  if (!d) return;
  g.__ccDispatcher = undefined;
  g.__ccDispatcherHooks = undefined;
  await d.stop();
}
