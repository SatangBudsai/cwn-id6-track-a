// CoolerCheck · กติกาธุรกิจทั้งหมด (R1–R4 · G1–G12) เป็นฟังก์ชันบริสุทธิ์
// - ไฟล์เดียวที่รู้จัก BUG_MODE (DESIGN 6.6) · ไม่แตะ DB / network / เวลาปัจจุบัน (เวลาเป็นพารามิเตอร์)
// - ค่าทศนิยม/ร้อยละเทียบด้วยจำนวนเต็ม (หน่วย 0.1) · ข้อความนับเป็น Unicode code point หลัง trim
// - เขียนเฉพาะ TypeScript ที่ "ลบชนิดได้" (ไม่มี enum/namespace) เพื่อให้ `node --test` รันไฟล์ .ts ได้ตรง ๆ

/* ------------------------------------------------------------------ */
/* BUG_MODE (BUGS-SECRET.md) · เปลี่ยนค่าคงที่ 3 ตัวเท่านั้น              */
/* ------------------------------------------------------------------ */

const BUG = typeof process !== 'undefined' && process.env?.BUG_MODE === '1' ? 1 : 0;

/** R1: T >= STOCK_OK_MIN → OK */
export const STOCK_OK_MIN = 20 + BUG;
/** R4: T > COUNT_MAX → INVALID */
export const COUNT_MAX = 45 + BUG;
/** G4: ด่วนติดกันได้สูงสุดเมื่อมีปกติรอ */
export const URGENT_STREAK_MAX = 4 + BUG;

/* ------------------------------------------------------------------ */
/* ค่าคงที่อื่นของกติกา                                                 */
/* ------------------------------------------------------------------ */

/** R1: 10 <= T <= 19 → WARN · T < 10 → ALERT */
export const STOCK_WARN_MIN = 10;
/** R3: 1 <= N <= 2 → อย่างน้อย WARN */
export const BRAND_LOW_MAX = 2;

/** G1 */
export const BATCH_MIN = 1;
export const BATCH_MAX = 30;
/** G2 · 5 × 1024 × 1024 */
export const MAX_FILE_BYTES = 5 * 1024 * 1024;
export const ALLOWED_EXTENSIONS = ['.jpg', '.jpeg', '.png'] as const;
/** G3 */
export const URGENT_BATCH_MAX = 5;
/** G5 */
export const MAX_ATTEMPTS = 3;
export const RETRY_DELAY_MS = 300;
export const REQUEST_TIMEOUT_MS = 60_000;
/** G6 */
export const QUEUE_CAP = 200;
export const RETRY_AFTER_MIN_SEC = 60;
export const RETRY_AFTER_ITEMS_PER_MIN = 8;
/** G8 */
export const REASON_MIN_CHARS = 10;
/** G10 · 60.0 ในหน่วย 0.1 */
export const RED_BELOW_TENTHS = 600;
/** G9 · Asia/Bangkok = UTC+7 ตลอดปี (ไม่มี DST) */
export const BANGKOK_OFFSET_MS = 7 * 60 * 60 * 1000;
/** หน่วยงานที่รายงานต้องแสดงเสมอ */
export const UNITS = ['U1', 'U2'] as const;

/* ------------------------------------------------------------------ */
/* สถานะและ G7                                                         */
/* ------------------------------------------------------------------ */

export type RuleStatus = 'OK' | 'WARN' | 'ALERT' | 'INVALID';
export type FinalStatus = RuleStatus | 'ERROR';
export type ItemStatus = FinalStatus | 'QUEUED' | 'PROCESSING';

/** G7 · ลำดับเดียวที่ประกาศไว้จุดเดียว: สำคัญมาก → น้อย */
export const STATUS_PRIORITY: readonly RuleStatus[] = ['INVALID', 'ALERT', 'WARN', 'OK'];
/** สถานะที่ผู้ตรวจทานเลือกได้ (FR-07) */
export const OVERRIDE_STATUSES: readonly RuleStatus[] = ['OK', 'WARN', 'ALERT', 'INVALID'];
export const FINAL_STATUSES: readonly FinalStatus[] = ['OK', 'WARN', 'ALERT', 'INVALID', 'ERROR'];

export function isRuleStatus(s: unknown): s is RuleStatus {
  return typeof s === 'string' && (STATUS_PRIORITY as readonly string[]).includes(s);
}
export function isFinalStatus(s: unknown): s is FinalStatus {
  return typeof s === 'string' && (FINAL_STATUSES as readonly string[]).includes(s);
}

/** G7 · เลือกสถานะที่สำคัญที่สุด · ไม่มีอาร์กิวเมนต์ → OK */
export function worst(...statuses: RuleStatus[]): RuleStatus {
  let best = STATUS_PRIORITY.length - 1; // OK
  for (const s of statuses) {
    const i = STATUS_PRIORITY.indexOf(s);
    if (i < 0) throw new TypeError(`unknown status: ${String(s)}`);
    if (i < best) best = i;
  }
  return STATUS_PRIORITY[best];
}

/* ------------------------------------------------------------------ */
/* R1–R4                                                               */
/* ------------------------------------------------------------------ */

export interface Counts {
  cola: number;
  fanta: number;
  sprite: number;
}

function assertCount(name: string, v: unknown): number {
  if (typeof v !== 'number' || !Number.isInteger(v) || v < 0) {
    throw new TypeError(`${name} must be a non-negative integer, got ${String(v)}`);
  }
  return v;
}

export function totalOf(c: Counts): number {
  return assertCount('cola', c.cola) + assertCount('fanta', c.fanta) + assertCount('sprite', c.sprite);
}
export function minOf(c: Counts): number {
  return Math.min(assertCount('cola', c.cola), assertCount('fanta', c.fanta), assertCount('sprite', c.sprite));
}

/** R1 · สต็อกรวม */
export function r1(T: number): RuleStatus {
  if (T >= STOCK_OK_MIN) return 'OK';
  if (T >= STOCK_WARN_MIN) return 'WARN';
  return 'ALERT';
}
/** R2 · ยี่ห้อหมด */
export function r2(N: number): RuleStatus {
  return N === 0 ? 'ALERT' : 'OK';
}
/** R3 · ยี่ห้อใกล้หมด */
export function r3(N: number): RuleStatus {
  return N >= 1 && N <= BRAND_LOW_MAX ? 'WARN' : 'OK';
}
/** R4 · ภาพใช้ไม่ได้ */
export function r4(T: number): RuleStatus {
  return T === 0 || T > COUNT_MAX ? 'INVALID' : 'OK';
}

export interface Evaluation {
  T: number;
  N: number;
  status: RuleStatus;
  /** กติกาที่ทำให้ไม่ใช่ OK เช่น ['R1','R2','R4'] */
  matched: string[];
}

/** R1–R4 + G7 พร้อมรายละเอียดว่าเข้ากติกาใด */
export function evaluate(c: Counts): Evaluation {
  const T = totalOf(c);
  const N = minOf(c);
  const parts: [string, RuleStatus][] = [
    ['R1', r1(T)],
    ['R2', r2(N)],
    ['R3', r3(N)],
    ['R4', r4(T)],
  ];
  const matched = parts.filter(([, s]) => s !== 'OK').map(([r]) => r);
  return { T, N, status: worst(...parts.map(([, s]) => s)), matched };
}

/** FR-05 · จำนวนขวด 3 ยี่ห้อ → สถานะ */
export function computeStatus(c: Counts): RuleStatus {
  return evaluate(c).status;
}

/* ------------------------------------------------------------------ */
/* นับ answer จากคำตอบของ AI (DESIGN 5.2)                              */
/* ------------------------------------------------------------------ */

export interface Box {
  cls: string;
  conf: number;
  xyxy?: number[];
}

/** ความมั่นใจเป็นจำนวนเต็มหน่วย 0.0001 (API ให้ทศนิยม 4 ตำแหน่ง) เพื่อเทียบไม่ให้เพี้ยน */
function confUnits(x: number): number {
  return Math.round(x * 10_000);
}

const CLASS_KEY: Record<string, keyof Counts> = {
  'coca-cola': 'cola',
  cola: 'cola',
  fanta: 'fanta',
  sprite: 'sprite',
};

/** answer = จำนวนกรอบที่ conf >= conf_threshold ต่อคลาส · คลาสอื่นไม่นับ */
export function countBoxes(boxes: readonly Box[], confThreshold: number): Counts {
  if (!Array.isArray(boxes)) throw new TypeError('boxes must be an array');
  if (typeof confThreshold !== 'number' || !Number.isFinite(confThreshold)) {
    throw new TypeError('conf_threshold must be a number');
  }
  const th = confUnits(confThreshold);
  const out: Counts = { cola: 0, fanta: 0, sprite: 0 };
  for (const b of boxes) {
    if (!b || typeof b.conf !== 'number' || !Number.isFinite(b.conf)) throw new TypeError('bad box');
    const key = CLASS_KEY[b.cls];
    if (key && confUnits(b.conf) >= th) out[key] += 1;
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* G1 · G2 · G3 · ตรวจทั้งชุดก่อนเปิด transaction                       */
/* ------------------------------------------------------------------ */

export type Rejection = { ok: false; rule: 'G1' | 'G2' | 'G3'; httpStatus: 422; message: string };
export type Accepted = { ok: true };

export interface UploadFile {
  name: string;
  /** จำนวนไบต์จริงที่ได้รับ */
  size: number;
  /** ไบต์ต้นไฟล์ (อย่างน้อย 12 ไบต์ถ้ามี) ใช้ตรวจลายเซ็น */
  head?: Uint8Array;
}

/** G1 */
export function checkBatchSize(n: number): Accepted | Rejection {
  if (!Number.isInteger(n) || n < BATCH_MIN) {
    return { ok: false, rule: 'G1', httpStatus: 422, message: `ต้องเลือกอย่างน้อย ${BATCH_MIN} ไฟล์` };
  }
  if (n > BATCH_MAX) {
    return { ok: false, rule: 'G1', httpStatus: 422, message: `ส่งได้ไม่เกิน ${BATCH_MAX} ไฟล์ต่อชุด (ได้ ${n} ไฟล์)` };
  }
  return { ok: true };
}

function startsWith(b: Uint8Array, sig: readonly number[], offset = 0): boolean {
  if (b.length < offset + sig.length) return false;
  for (let i = 0; i < sig.length; i++) if (b[offset + i] !== sig[i]) return false;
  return true;
}

/** DESIGN 6.7 · ลายเซ็นของชนิดอื่นที่รู้จัก (GIF · WebP · BMP · PDF · ZIP) */
export function foreignSignature(head: Uint8Array): string | null {
  if (startsWith(head, [0x47, 0x49, 0x46, 0x38])) return 'GIF';
  if (startsWith(head, [0x52, 0x49, 0x46, 0x46]) && startsWith(head, [0x57, 0x45, 0x42, 0x50], 8)) return 'WebP';
  if (startsWith(head, [0x42, 0x4d])) return 'BMP';
  if (startsWith(head, [0x25, 0x50, 0x44, 0x46])) return 'PDF';
  if (startsWith(head, [0x50, 0x4b, 0x03, 0x04]) || startsWith(head, [0x50, 0x4b, 0x05, 0x06])) return 'ZIP';
  return null;
}

/** นามสกุลตัวเล็กรวมจุด เช่น '.jpg' · ไม่มี → '' */
export function extensionOf(name: string): string {
  const base = name.split(/[\\/]/).pop() ?? '';
  const i = base.lastIndexOf('.');
  return i < 0 ? '' : base.slice(i).toLowerCase();
}

/** mime ที่ใช้เก็บและส่งให้ AI */
export function mimeOf(name: string): 'image/jpeg' | 'image/png' | null {
  const ext = extensionOf(name);
  if (ext === '.jpg' || ext === '.jpeg') return 'image/jpeg';
  if (ext === '.png') return 'image/png';
  return null;
}

/** G2 · ไฟล์เดียว */
export function checkFile(f: UploadFile): Accepted | Rejection {
  if (mimeOf(f.name) === null) {
    return { ok: false, rule: 'G2', httpStatus: 422, message: `ไฟล์ ${f.name} ไม่ใช่ JPG หรือ PNG` };
  }
  if (f.head) {
    const sig = foreignSignature(f.head);
    if (sig) return { ok: false, rule: 'G2', httpStatus: 422, message: `ไฟล์ ${f.name} เป็น ${sig} ไม่ใช่ JPG หรือ PNG` };
  }
  if (!Number.isInteger(f.size) || f.size < 0) {
    return { ok: false, rule: 'G2', httpStatus: 422, message: `ไฟล์ ${f.name} อ่านขนาดไม่ได้` };
  }
  if (f.size > MAX_FILE_BYTES) {
    return { ok: false, rule: 'G2', httpStatus: 422, message: `ไฟล์ ${f.name} ใหญ่เกิน 5 MB (${f.size} ไบต์)` };
  }
  return { ok: true };
}

/** G3 */
export function checkUrgent(n: number, urgent: boolean): Accepted | Rejection {
  if (urgent && n > URGENT_BATCH_MAX) {
    return { ok: false, rule: 'G3', httpStatus: 422, message: `ชุดด่วนส่งได้ไม่เกิน ${URGENT_BATCH_MAX} ไฟล์ (ได้ ${n} ไฟล์)` };
  }
  return { ok: true };
}

/** ตรวจ G1 → G2 → G3 · ผิดข้อแรกที่พบ ปฏิเสธทั้งชุด */
export function validateBatch(files: readonly UploadFile[], urgent: boolean): Accepted | Rejection {
  const g1 = checkBatchSize(files.length);
  if (!g1.ok) return g1;
  for (const f of files) {
    const g2 = checkFile(f);
    if (!g2.ok) return g2;
  }
  return checkUrgent(files.length, urgent);
}

/* ------------------------------------------------------------------ */
/* G4 · ลำดับ 4 : 1                                                    */
/* ------------------------------------------------------------------ */

export type Group = 'urgent' | 'normal';

/** เลือกกลุ่มที่จะหยิบ · null = ไม่มีงานรอ */
export function chooseGroup(urgentWaiting: boolean, normalWaiting: boolean, urgentStreak: number): Group | null {
  if (!urgentWaiting && !normalWaiting) return null;
  if (!urgentWaiting) return 'normal';
  if (!normalWaiting) return 'urgent';
  return urgentStreak < URGENT_STREAK_MAX ? 'urgent' : 'normal';
}

/** หยิบด่วน → +1 · หยิบปกติ → 0 */
export function nextUrgentStreak(picked: Group, urgentStreak: number): number {
  return picked === 'urgent' ? urgentStreak + 1 : 0;
}

/** จำลองลำดับหยิบทั้งหมดเมื่อมีด่วน u และปกติ n รอ (ใช้ทดสอบ/อธิบาย) */
export function simulatePicks(urgent: number, normal: number, urgentStreak = 0): Group[] {
  const out: Group[] = [];
  let u = urgent;
  let n = normal;
  let s = urgentStreak;
  for (;;) {
    const g = chooseGroup(u > 0, n > 0, s);
    if (!g) return out;
    out.push(g);
    if (g === 'urgent') u--;
    else n--;
    s = nextUrgentStreak(g, s);
  }
}

/* ------------------------------------------------------------------ */
/* G5 · ส่งรวมไม่เกิน 3 ครั้ง                                            */
/* ------------------------------------------------------------------ */

/** หลังครั้งที่ `attempts` (นับรวมครั้งนี้แล้ว) ไม่สำเร็จ → ลองใหม่หรือ ERROR */
export function afterFailure(attempts: number): 'retry' | 'ERROR' {
  return attempts < MAX_ATTEMPTS ? 'retry' : 'ERROR';
}

/** คำตอบนับเป็นสำเร็จเมื่อ HTTP 200 และไม่เกินเวลา */
export function isSuccessfulAttempt(httpStatus: number | null, elapsedMs: number): boolean {
  return httpStatus === 200 && elapsedMs <= REQUEST_TIMEOUT_MS;
}

/* ------------------------------------------------------------------ */
/* G6 · เพดานคิว 200 และ Retry-After                                    */
/* ------------------------------------------------------------------ */

/** Retry-After = max(60, ⌈(P + n − 200) ÷ 8⌉ × 60) วินาที · จำนวนเต็มล้วน */
export function retryAfterSeconds(pending: number, n: number): number {
  const excess = pending + n - QUEUE_CAP;
  const minutes = excess > 0 ? Math.floor((excess + RETRY_AFTER_ITEMS_PER_MIN - 1) / RETRY_AFTER_ITEMS_PER_MIN) : 0;
  return Math.max(RETRY_AFTER_MIN_SEC, minutes * 60);
}

export type CapResult = { ok: true } | { ok: false; httpStatus: 429; retryAfter: number; minutes: number; message: string };

/** P = จำนวนรายการปกติที่ QUEUED + PROCESSING · ชุดด่วนไม่ถูกตรวจ */
export function checkQueueCap(pending: number, n: number, urgent: boolean): CapResult {
  if (urgent || pending + n <= QUEUE_CAP) return { ok: true };
  const retryAfter = retryAfterSeconds(pending, n);
  const minutes = retryAfter / 60;
  return {
    ok: false,
    httpStatus: 429,
    retryAfter,
    minutes,
    message: `คิวเต็ม (${pending} + ${n} > ${QUEUE_CAP}) ลองใหม่ใน ${minutes} นาที`,
  };
}

/* ------------------------------------------------------------------ */
/* G8 · การแก้ผล                                                       */
/* ------------------------------------------------------------------ */

/** จำนวน Unicode code point หลังตัดช่องว่างหัวท้าย */
export function reasonLength(reason: string): number {
  return [...String(reason ?? '').trim()].length;
}

export type Role = 'submitter' | 'reviewer' | 'admin';

export function validateOverride(
  role: Role | null | undefined,
  toStatus: unknown,
  reason: string,
): { ok: true; reason: string; toStatus: RuleStatus } | { ok: false; httpStatus: 401 | 403 | 422; message: string } {
  if (!role) return { ok: false, httpStatus: 401, message: 'ยังไม่ได้เข้าสู่ระบบ' };
  if (!can(role, 'override')) return { ok: false, httpStatus: 403, message: 'เฉพาะผู้ตรวจทานเท่านั้น' };
  if (!isRuleStatus(toStatus)) return { ok: false, httpStatus: 422, message: 'สถานะต้องเป็น OK WARN ALERT หรือ INVALID' };
  const len = reasonLength(reason);
  if (len < REASON_MIN_CHARS) {
    return { ok: false, httpStatus: 422, message: `เหตุผลต้องมีอย่างน้อย ${REASON_MIN_CHARS} ตัวอักษร (ได้ ${len})` };
  }
  return { ok: true, reason: String(reason).trim(), toStatus };
}

/* ------------------------------------------------------------------ */
/* G9 · G10 · อัตราปกติและสีแดง (จำนวนเต็มหน่วย 0.1)                     */
/* ------------------------------------------------------------------ */

/** OK ÷ (OK + WARN + ALERT) × 100 ปัดครึ่งขึ้น ในหน่วย 0.1 · ตัวหาร 0 → null */
export function okRateTenths(ok: number, warn: number, alert: number): number | null {
  for (const [k, v] of [['ok', ok], ['warn', warn], ['alert', alert]] as const) assertCount(k, v);
  const d = ok + warn + alert;
  if (d === 0) return null;
  // round_half_up(ok * 1000 / d) = floor((2 * ok * 1000 + d) / (2 * d))
  return Math.floor((2 * ok * 1000 + d) / (2 * d));
}

/** 600 → '60.0' · null → 'NA' */
export function formatRate(tenths: number | null): string {
  if (tenths === null) return 'NA';
  return `${Math.floor(tenths / 10)}.${tenths % 10}`;
}

/** G10 · ต่ำกว่า 60.0 → แดง · NA ไม่แดง */
export function isRed(tenths: number | null): boolean {
  return tenths !== null && tenths < RED_BELOW_TENTHS;
}
export function alertAttr(tenths: number | null): 'red' | 'none' {
  return isRed(tenths) ? 'red' : 'none';
}

/* ------------------------------------------------------------------ */
/* วันตาม Asia/Bangkok                                                 */
/* ------------------------------------------------------------------ */

function pad(n: number, w = 2): string {
  return String(n).padStart(w, '0');
}

/** เวลา (Date/ISO/ms) → 'YYYY-MM-DD' ตาม Asia/Bangkok */
export function bangkokDate(t: Date | string | number): string {
  const ms = new Date(t).getTime();
  if (!Number.isFinite(ms)) throw new TypeError(`bad time: ${String(t)}`);
  const d = new Date(ms + BANGKOK_OFFSET_MS);
  return `${pad(d.getUTCFullYear(), 4)}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
}

export function isValidDateString(s: unknown): s is string {
  if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
  const [y, m, d] = s.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  return dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 && dt.getUTCDate() === d;
}

/** ช่วงเวลา UTC ของวันตาม Asia/Bangkok: start <= t < end */
export function bangkokDayRange(date: string): { start: Date; end: Date } {
  if (!isValidDateString(date)) throw new TypeError(`bad date: ${date}`);
  const [y, m, d] = date.split('-').map(Number);
  const start = Date.UTC(y, m - 1, d) - BANGKOK_OFFSET_MS;
  return { start: new Date(start), end: new Date(start + 24 * 60 * 60 * 1000) };
}

/* ------------------------------------------------------------------ */
/* แถวรายงาน · G11 CSV                                                 */
/* ------------------------------------------------------------------ */

export interface StatusCounts {
  ok: number;
  warn: number;
  alert: number;
  invalid: number;
  error: number;
}

export interface ReportRow extends StatusCounts {
  date: string;
  unit: string;
  /** OK + WARN + ALERT + INVALID + ERROR (ไม่นับที่ยังไม่จบ) */
  total: number;
  okRateTenths: number | null;
  /** data-ok-rate เช่น '90.0' หรือ 'NA' */
  okRate: string;
  /** data-alert */
  dataAlert: 'red' | 'none';
}

/** นับสถานะสุดท้าย (หลังแก้ผล) · QUEUED/PROCESSING ไม่นับ */
export function countStatuses(statuses: Iterable<string>): StatusCounts {
  const c: StatusCounts = { ok: 0, warn: 0, alert: 0, invalid: 0, error: 0 };
  for (const s of statuses) {
    if (isFinalStatus(s)) c[s.toLowerCase() as keyof StatusCounts] += 1;
  }
  return c;
}

/** หน้าเว็บและ CSV เรียกฟังก์ชันนี้ร่วมกัน */
export function buildReportRow(date: string, unit: string, c: StatusCounts): ReportRow {
  const counts: StatusCounts = {
    ok: assertCount('ok', c.ok),
    warn: assertCount('warn', c.warn),
    alert: assertCount('alert', c.alert),
    invalid: assertCount('invalid', c.invalid),
    error: assertCount('error', c.error),
  };
  const tenths = okRateTenths(counts.ok, counts.warn, counts.alert);
  return {
    date,
    unit,
    ...counts,
    total: counts.ok + counts.warn + counts.alert + counts.invalid + counts.error,
    okRateTenths: tenths,
    okRate: formatRate(tenths),
    dataAlert: alertAttr(tenths),
  };
}

/** 2 แถวเสมอ (U1 U2) แม้ไม่มีรายการ */
export function buildReport(date: string, byUnit: Partial<Record<string, Partial<StatusCounts>>>): ReportRow[] {
  return UNITS.map((u) => {
    const c = byUnit[u] ?? {};
    return buildReportRow(date, u, {
      ok: c.ok ?? 0,
      warn: c.warn ?? 0,
      alert: c.alert ?? 0,
      invalid: c.invalid ?? 0,
      error: c.error ?? 0,
    });
  });
}

export const CSV_COLUMNS = ['date', 'unit', 'total', 'ok', 'warn', 'alert', 'invalid', 'error', 'ok_rate'] as const;
export const CSV_HEADER = CSV_COLUMNS.join(',');

function csvField(v: string | number): string {
  const s = String(v);
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** G11 · บรรทัดคั่นด้วย \n และขึ้นบรรทัดใหม่ท้ายไฟล์ */
export function toCsv(rows: readonly ReportRow[]): string {
  const lines = [CSV_HEADER];
  for (const r of rows) {
    lines.push(
      [r.date, r.unit, r.total, r.ok, r.warn, r.alert, r.invalid, r.error, r.okRate].map(csvField).join(','),
    );
  }
  return lines.join('\n') + '\n';
}

/* ------------------------------------------------------------------ */
/* G12 · ตารางสิทธิ์                                                   */
/* ------------------------------------------------------------------ */

export type Action =
  | 'submit' // ส่งงาน (รวมปุ่มส่งใหม่ของรายการ ERROR)
  | 'viewResults' // ดูผล (ผู้ส่งงานเห็นเฉพาะหน่วยงานตัวเอง)
  | 'override' // แก้ผล G8
  | 'viewReport' // รายงานรายวันและ CSV
  | 'viewTelemetry'; // /telemetry

export const ROLES: readonly Role[] = ['submitter', 'reviewer', 'admin'];

export const PERMISSIONS: Readonly<Record<Role, readonly Action[]>> = {
  submitter: ['submit', 'viewResults'],
  reviewer: ['viewResults', 'override', 'viewReport'],
  admin: ['viewTelemetry'],
};

export function isRole(r: unknown): r is Role {
  return typeof r === 'string' && (ROLES as readonly string[]).includes(r);
}

export function can(role: Role | null | undefined, action: Action): boolean {
  return !!role && isRole(role) && PERMISSIONS[role].includes(action);
}

/** หน้าเว็บ → สิทธิ์ที่ต้องมี */
export const PAGE_ACTION: Readonly<Record<string, Action>> = {
  '/submit': 'submit',
  '/results': 'viewResults',
  '/report': 'viewReport',
  '/telemetry': 'viewTelemetry',
};

export function canAccessPage(role: Role | null | undefined, path: string): boolean {
  const action = PAGE_ACTION[path];
  return action !== undefined && can(role, action);
}

/** หน้าหลังล็อกอิน */
export function homePath(role: Role): string {
  return role === 'submitter' ? '/submit' : role === 'reviewer' ? '/results' : '/telemetry';
}

export interface SessionUser {
  id?: number;
  role: Role;
  unit: string | null;
}

/** API · null = ผ่าน · 401 ยังไม่ล็อกอิน · 403 ไม่มีสิทธิ์ */
export function authorize(user: SessionUser | null | undefined, action: Action): null | 401 | 403 {
  if (!user || !isRole(user.role)) return 401;
  if (!can(user.role, action)) return 403;
  if (user.role === 'submitter' && !user.unit) return 403;
  return null;
}

/**
 * ขอบเขตหน่วยงานของการดูผล (ใช้ทำ WHERE unit = …):
 * - ผู้ส่งงาน → ['U1'] (หน่วยงานตัวเอง) · ผู้ตรวจทาน → 'all' · อื่น ๆ → [] (ไม่เห็นอะไร)
 */
export function resultScope(user: SessionUser | null | undefined): 'all' | string[] {
  if (!user || !can(user.role, 'viewResults')) return [];
  if (user.role === 'reviewer') return 'all';
  return user.unit ? [user.unit] : [];
}

export function canSeeUnit(user: SessionUser | null | undefined, unit: string): boolean {
  const scope = resultScope(user);
  return scope === 'all' || scope.includes(unit);
}
