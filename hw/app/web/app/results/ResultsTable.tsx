'use client';
// ตารางผล · ดึง GET /api/items ทุก 1 วินาที (ต่อจากรอบก่อนเสร็จ ไม่ซ้อนกัน) · รายการใหม่อยู่บนตามลำดับของ API
// แถวที่ข้อมูลไม่เปลี่ยนใช้ object เดิม (React.memo ข้ามการวาดใหม่) จึงรองรับ 300+ แถวได้ลื่น
import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { ItemDto } from '@/lib/api';
import StatusBadge from '../_ui/StatusBadge';
import { fmtBangkok, statusLabel } from '../_ui/status';
import OverrideDialog from './OverrideDialog';

const POLL_MS = 1000;

interface Props {
  initialItems: ItemDto[];
  canOverride: boolean;
  canResubmit: boolean;
  overrideStatuses: string[];
  reasonMin: number;
}

interface Flash {
  kind: 'ok' | 'error';
  text: string;
}

interface HistoryEntry {
  id: number;
  from_status: string;
  to_status: string;
  reason: string;
  reviewer: string;
  created_at: string;
}

/** ใช้ object เดิมของแถวที่ไม่เปลี่ยน */
function mergeItems(prev: ItemDto[], next: ItemDto[], cache: Map<number, string>): ItemDto[] {
  const byId = new Map(prev.map((p) => [p.id, p]));
  let same = prev.length === next.length;
  const out = next.map((n, i) => {
    const key = JSON.stringify(n);
    const old = byId.get(n.id);
    if (old && cache.get(n.id) === key) {
      if (prev[i] !== old) same = false;
      return old;
    }
    cache.set(n.id, key);
    same = false;
    return n;
  });
  return same ? prev : out;
}

function num(v: number | null): string {
  return v === null || v === undefined ? '—' : String(v);
}

export default function ResultsTable({ initialItems, canOverride, canResubmit, overrideStatuses, reasonMin }: Props) {
  const [items, setItems] = useState<ItemDto[]>(initialItems);
  const [online, setOnline] = useState(true);
  const [lastSync, setLastSync] = useState<string | null>(null);
  const [editing, setEditing] = useState<ItemDto | null>(null);
  const [flash, setFlash] = useState<Flash | null>(null);
  const [history, setHistory] = useState<Record<number, HistoryEntry[] | 'loading' | 'error'>>({});
  const cacheRef = useRef<Map<number, string>>(new Map(initialItems.map((i) => [i.id, JSON.stringify(i)])));
  const lastTextRef = useRef<string>('');
  const pollNowRef = useRef<() => void>(() => {});

  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let inFlight = false;

    async function tick() {
      if (stopped || inFlight) return;
      inFlight = true;
      clearTimeout(timer);
      const t0 = Date.now();
      try {
        const res = await fetch('/api/items', { cache: 'no-store', headers: { Accept: 'application/json' } });
        if (res.status === 401 || res.status === 403) {
          window.location.href = '/login';
          return;
        }
        if (res.ok) {
          const text = await res.text();
          if (text !== lastTextRef.current) {
            lastTextRef.current = text;
            const data = JSON.parse(text) as { items: ItemDto[] };
            setItems((prev) => mergeItems(prev, data.items ?? [], cacheRef.current));
          }
          setOnline(true);
          setLastSync(new Date().toISOString());
        } else {
          setOnline(false);
        }
      } catch {
        setOnline(false);
      } finally {
        inFlight = false;
      }
      if (!stopped) timer = setTimeout(tick, Math.max(0, POLL_MS - (Date.now() - t0)));
    }

    pollNowRef.current = () => void tick();
    timer = setTimeout(tick, POLL_MS);
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, []);

  const onOverrideSaved = useCallback((updated: ItemDto, text: string) => {
    setItems((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
    cacheRef.current.set(updated.id, JSON.stringify(updated));
    setHistory((h) => {
      const c = { ...h };
      delete c[updated.id];
      return c;
    });
    setEditing(null);
    setFlash({ kind: 'ok', text });
    pollNowRef.current();
  }, []);

  const resubmit = useCallback(async (item: ItemDto) => {
    setFlash(null);
    try {
      const res = await fetch(`/api/items/${item.id}/resubmit`, { method: 'POST' });
      const data = await res.json().catch(() => ({}) as Record<string, unknown>);
      if (res.status === 201) {
        setFlash({ kind: 'ok', text: `ส่ง ${item.item_name} ใหม่แล้ว (รายการใหม่อยู่บนสุด)` });
      } else if (res.status === 401) {
        window.location.href = '/login';
        return;
      } else {
        const extra = res.status === 429 ? ` · ลองใหม่ในอีก ${data.minutes ?? Math.ceil(Number(res.headers.get('Retry-After') ?? 60) / 60)} นาที` : '';
        setFlash({ kind: 'error', text: `ส่งใหม่ไม่สำเร็จ: ${typeof data.error === 'string' ? data.error : `HTTP ${res.status}`}${extra}` });
      }
    } catch {
      setFlash({ kind: 'error', text: 'ส่งใหม่ไม่สำเร็จ: ติดต่อเซิร์ฟเวอร์ไม่ได้' });
    }
    pollNowRef.current();
  }, []);

  const toggleHistory = useCallback(async (item: ItemDto, isOpen: boolean) => {
    if (isOpen) {
      setHistory((h) => {
        const c = { ...h };
        delete c[item.id];
        return c;
      });
      return;
    }
    setHistory((h) => ({ ...h, [item.id]: 'loading' }));
    try {
      const res = await fetch(`/api/items/${item.id}`, { cache: 'no-store' });
      const data = await res.json();
      setHistory((h) => (h[item.id] === 'loading' ? { ...h, [item.id]: res.ok ? (data.overrides as HistoryEntry[]) : 'error' } : h));
    } catch {
      setHistory((h) => (h[item.id] === 'loading' ? { ...h, [item.id]: 'error' } : h));
    }
  }, []);

  const summary = useMemo(() => {
    const by: Record<string, number> = {};
    let cola = 0;
    let fanta = 0;
    let sprite = 0;
    for (const it of items) {
      by[it.status] = (by[it.status] ?? 0) + 1;
      cola += it.cola ?? 0;
      fanta += it.fanta ?? 0;
      sprite += it.sprite ?? 0;
    }
    return { by, cola, fanta, sprite };
  }, [items]);

  const statusOrder = ['ALERT', 'WARN', 'OK', 'INVALID', 'ERROR', 'PROCESSING', 'QUEUED'];

  return (
    <>
      <div className="summary" data-testid="results-summary" data-count={items.length}>
        <span className="stat">
          ทั้งหมด <strong>{items.length}</strong> รายการ
        </span>
        {statusOrder
          .filter((s) => summary.by[s])
          .map((s) => (
            <span key={s} className="stat">
              {statusLabel(s).icon} {s} · {statusLabel(s).th} <strong>{summary.by[s]}</strong>
            </span>
          ))}
        <span className="stat">
          ขวดรวม: โคคา-โคล่า <strong>{summary.cola}</strong> · แฟนต้า <strong>{summary.fanta}</strong> · สไปรท์{' '}
          <strong>{summary.sprite}</strong> · รวม <strong>{summary.cola + summary.fanta + summary.sprite}</strong>
        </span>
        <span className="stat" data-testid="results-live" data-online={online ? 'true' : 'false'} aria-live="polite">
          {online ? '● อัปเดตอัตโนมัติทุก 1 วินาที' : '○ ขาดการเชื่อมต่อ กำลังลองใหม่'}
          {lastSync && <span className="meta"> · ล่าสุด {fmtBangkok(lastSync)}</span>}
        </span>
      </div>

      {flash && (
        <div className={`msg ${flash.kind === 'ok' ? 'msg-ok' : 'msg-error'}`} role={flash.kind === 'ok' ? 'status' : 'alert'} data-testid="results-flash">
          {flash.kind === 'ok' ? '✓' : '✕'} {flash.text}{' '}
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setFlash(null)}>
            ปิด
          </button>
        </div>
      )}

      <div className="table-wrap">
        <table className="data stack" data-testid="results-table">
          <thead>
            <tr>
              <th>รายการ</th>
              <th>สถานะ</th>
              <th className="num">โคคา-โคล่า</th>
              <th className="num">แฟนต้า</th>
              <th className="num">สไปรท์</th>
              <th className="num">รวม</th>
              <th>ลำดับ · ครั้งที่ส่ง</th>
              <th>upstream · request id</th>
              {(canOverride || canResubmit) && <th>จัดการ</th>}
            </tr>
          </thead>
          <tbody>
            {items.map((it) => (
              <Row
                key={it.id}
                item={it}
                canOverride={canOverride}
                canResubmit={canResubmit}
                history={history[it.id]}
                onOverride={setEditing}
                onResubmit={resubmit}
                onHistory={toggleHistory}
              />
            ))}
          </tbody>
        </table>
        {items.length === 0 && (
          <p className="msg msg-info" style={{ margin: 12 }} data-testid="results-empty">
            ยังไม่มีรายการ
          </p>
        )}
      </div>

      {editing && (
        <OverrideDialog
          item={editing}
          statuses={overrideStatuses}
          reasonMin={reasonMin}
          onClose={() => setEditing(null)}
          onSaved={onOverrideSaved}
        />
      )}
    </>
  );
}

interface RowProps {
  item: ItemDto;
  canOverride: boolean;
  canResubmit: boolean;
  history: HistoryEntry[] | 'loading' | 'error' | undefined;
  onOverride: (it: ItemDto) => void;
  onResubmit: (it: ItemDto) => void;
  onHistory: (it: ItemDto, isOpen: boolean) => void;
}

const Row = memo(function Row({ item: it, canOverride, canResubmit, history, onOverride, onResubmit, onHistory }: RowProps) {
  const lo = it.last_override;
  const tone = statusLabel(it.status).tone;
  return (
    <tr
      data-testid="result-row"
      data-id={it.id}
      data-item={it.item_name}
      data-unit={it.unit}
      data-urgent={it.urgent ? 'true' : 'false'}
      data-status={it.status}
      data-original-status={it.original_status ?? ''}
      data-seq={it.seq ?? ''}
      data-attempts={it.attempts}
      data-upstream={it.upstream ?? ''}
      data-request-id={it.request_id ?? ''}
      data-cola={it.cola ?? ''}
      data-fanta={it.fanta ?? ''}
      data-sprite={it.sprite ?? ''}
      data-total={it.total ?? ''}
      data-overridden={lo ? 'true' : 'false'}
      className={tone === 'alert' ? 'row-alert' : undefined}
    >
      <td data-label="รายการ" className="wide">
        <div className="item-name">{it.item_name}</div>
        <div className="meta">
          {it.unit} · ส่งเมื่อ {fmtBangkok(it.submitted_at)} · ชุด {it.batch_id}{' '}
          {it.urgent && <span className="tag-urgent">ด่วน</span>}
        </div>
      </td>
      <td data-label="สถานะ" className="wide">
        <StatusBadge status={it.status} />
        {it.original_status && it.original_status !== it.status && (
          <div className="meta">
            สถานะเดิมจากกติกา: <StatusBadge status={it.original_status} small />
          </div>
        )}
        {it.status === 'ERROR' && it.error && <div className="meta">สาเหตุ: {it.error}</div>}
        {lo && (
          <div
            className="override-info"
            data-testid="override-info"
            data-from-status={lo.from_status}
            data-to-status={lo.to_status}
            data-by={lo.by ?? ''}
            data-at={lo.at}
          >
            <div>
              แก้ผลแล้ว{it.override_count > 1 ? ` ${it.override_count} ครั้ง` : ''}: สถานะเดิม <strong>{lo.from_status}</strong> ({statusLabel(lo.from_status).th}) →{' '}
              <strong>{lo.to_status}</strong> ({statusLabel(lo.to_status).th})
            </div>
            <div>
              ผู้แก้ <strong>{lo.by ?? '—'}</strong> · เวลา {fmtBangkok(lo.at)}
            </div>
            <div>เหตุผล: {lo.reason}</div>
            <button type="button" className="btn btn-ghost btn-sm" style={{ marginTop: 4 }} onClick={() => onHistory(it, history !== undefined)}>
              {history !== undefined ? 'ซ่อนประวัติ' : 'ดูประวัติการแก้ทั้งหมด'}
            </button>
            {history === 'loading' && <div className="meta">กำลังโหลด…</div>}
            {history === 'error' && <div className="meta">โหลดประวัติไม่สำเร็จ</div>}
            {Array.isArray(history) && (
              <ol data-testid="override-history" style={{ margin: '4px 0 0', paddingLeft: 18 }}>
                {history.map((h) => (
                  <li key={h.id}>
                    {fmtBangkok(h.created_at)} · {h.reviewer}: {h.from_status} → {h.to_status} · “{h.reason}”
                  </li>
                ))}
              </ol>
            )}
          </div>
        )}
      </td>
      <td data-label="โคคา-โคล่า" className="num" data-testid="count-cola">
        {num(it.cola)}
      </td>
      <td data-label="แฟนต้า" className="num" data-testid="count-fanta">
        {num(it.fanta)}
      </td>
      <td data-label="สไปรท์" className="num" data-testid="count-sprite">
        {num(it.sprite)}
      </td>
      <td data-label="รวม" className="num" data-testid="count-total">
        <strong>{num(it.total)}</strong>
      </td>
      <td data-label="ลำดับ · ครั้งที่ส่ง">
        {it.seq !== null ? `#${it.seq}` : 'ยังไม่ถูกหยิบ'} · ส่ง {it.attempts}/3 ครั้ง
      </td>
      <td data-label="upstream · request id">
        <span className="meta" style={{ wordBreak: 'break-all' }}>
          {it.upstream ?? '—'}
          {it.request_id ? ` · ${it.request_id}` : ''}
        </span>
      </td>
      {(canOverride || canResubmit) && (
        <td data-label="จัดการ">
          <div className="row-actions">
            {canOverride && (
              <button type="button" className="btn btn-light btn-sm" data-testid="override-open" onClick={() => onOverride(it)}>
                แก้ผล
              </button>
            )}
            {canResubmit && it.status === 'ERROR' && (
              <button type="button" className="btn btn-light btn-sm" data-testid="resubmit" onClick={() => onResubmit(it)}>
                ส่งใหม่
              </button>
            )}
          </div>
        </td>
      )}
    </tr>
  );
});
