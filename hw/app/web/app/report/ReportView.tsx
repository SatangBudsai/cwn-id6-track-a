'use client';
// เลือกวันที่ → GET /api/report?date= (ฟังก์ชันเดียวกับ CSV) · 2 แถวเสมอ U1 U2
import { useRef, useState } from 'react';
import type { ReportRow } from '@/lib/rules';

export default function ReportView({ initialDate, initialRows, redBelow }: { initialDate: string; initialRows: ReportRow[]; redBelow: string }) {
  const [date, setDate] = useState(initialDate);
  const [rows, setRows] = useState<ReportRow[]>(initialRows);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const reqRef = useRef(0);

  async function load(d: string) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return;
    const my = ++reqRef.current;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/report?date=${encodeURIComponent(d)}`, { cache: 'no-store' });
      if (res.status === 401 || res.status === 403) {
        window.location.href = '/login';
        return;
      }
      const data = await res.json().catch(() => ({}));
      if (my !== reqRef.current) return;
      if (res.ok && Array.isArray(data.rows)) {
        setRows(data.rows);
        window.history.replaceState(null, '', `/report?date=${d}`);
      } else {
        setError(typeof data.error === 'string' ? data.error : `โหลดรายงานไม่สำเร็จ (HTTP ${res.status})`);
      }
    } catch {
      if (my === reqRef.current) setError('ติดต่อเซิร์ฟเวอร์ไม่ได้');
    }
    if (my === reqRef.current) setLoading(false);
  }

  return (
    <>
      <form
        className="card row-actions"
        method="get"
        action="/report"
        onSubmit={(e) => {
          e.preventDefault();
          load(date);
        }}
      >
        <label htmlFor="report-date" className="label">
          วันที่ (เวลาไทย)
        </label>
        <input
          id="report-date"
          name="date"
          type="date"
          value={date}
          data-testid="report-date"
          onChange={(e) => {
            setDate(e.target.value);
            load(e.target.value);
          }}
        />
        <a className="btn btn-light" href={`/api/report.csv?date=${encodeURIComponent(date)}`} download={`report-${date}.csv`} data-testid="report-export-csv">
          ⬇ ดาวน์โหลด CSV
        </a>
        <span className="hint" aria-live="polite">
          {loading ? 'กำลังโหลด…' : `แสดงวันที่ ${rows[0]?.date ?? date}`}
        </span>
      </form>
      {error && (
        <div className="msg msg-error" role="alert">
          ✕ {error}
        </div>
      )}
      <div className="table-wrap">
        <table className="data stack" data-testid="report-table" data-date={rows[0]?.date ?? date}>
          <thead>
            <tr>
              <th>หน่วยงาน</th>
              <th className="num">รวม</th>
              <th className="num">OK ปกติ</th>
              <th className="num">WARN เตือน</th>
              <th className="num">ALERT เร่งด่วน</th>
              <th className="num">INVALID ใช้ไม่ได้</th>
              <th className="num">ERROR ไม่สำเร็จ</th>
              <th className="num">อัตราปกติ</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr
                key={r.unit}
                data-testid="report-row"
                data-date={r.date}
                data-unit={r.unit}
                data-ok-rate={r.okRate}
                data-alert={r.dataAlert}
                data-total={r.total}
                data-n-ok={r.ok}
                data-n-warn={r.warn}
                data-n-alert={r.alert}
                data-n-invalid={r.invalid}
                data-n-error={r.error}
                className={r.dataAlert === 'red' ? 'row-alert' : undefined}
              >
                <td data-label="หน่วยงาน">
                  <strong>{r.unit}</strong>
                </td>
                <td data-label="รวม" className="num">
                  {r.total}
                </td>
                <td data-label="OK ปกติ" className="num">
                  {r.ok}
                </td>
                <td data-label="WARN เตือน" className="num">
                  {r.warn}
                </td>
                <td data-label="ALERT เร่งด่วน" className="num">
                  {r.alert}
                </td>
                <td data-label="INVALID ใช้ไม่ได้" className="num">
                  {r.invalid}
                </td>
                <td data-label="ERROR ไม่สำเร็จ" className="num">
                  {r.error}
                </td>
                <td data-label="อัตราปกติ" className="num">
                  {r.okRate === 'NA' ? (
                    <span className="badge tone-pending">NA · ยังไม่มีข้อมูล</span>
                  ) : r.dataAlert === 'red' ? (
                    <span className="badge tone-alert">▲ {r.okRate}% · ต่ำกว่าเกณฑ์ {redBelow}%</span>
                  ) : (
                    <span className="badge tone-ok">✓ {r.okRate}% · ผ่านเกณฑ์</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">
        รวม = OK + WARN + ALERT + INVALID + ERROR (ไม่นับรายการที่ยังรอคิวหรือกำลังประมวลผล) · อัตราปกติ = OK ÷ (OK + WARN + ALERT) × 100 ใช้สถานะหลังแก้ผล
      </p>
    </>
  );
}
