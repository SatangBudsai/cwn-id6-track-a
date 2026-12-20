// /results · ผลทุกรายการที่ผู้ใช้มีสิทธิ์เห็น (FR-06 · G12) · หน้าเดียว ไม่แบ่งหน้า รายการใหม่อยู่บน · ปรับเองทุก 1 วินาที
// render แถวชุดแรกที่ server (SQL และ DTO เดียวกับ GET /api/items) แล้ว ResultsTable ดึง /api/items ต่อทุก 1 วินาที
// แต่ละแถว: data-testid="result-row" + data-item data-unit data-urgent data-status data-original-status data-seq
//           data-attempts data-upstream data-request-id · จำนวนขวด 3 ยี่ห้อ + ยอดรวม · ข้อมูลการแก้ผล (สถานะเดิม ผู้แก้ เวลา เหตุผล)
// ผู้ตรวจทานเห็นปุ่ม override-open ในทุกแถว · ผู้ส่งงานเห็นปุ่มส่งใหม่ของรายการ ERROR
import Shell from '../_ui/Shell';
import { requirePage } from '../_ui/guard';
import { ITEM_COLUMNS, ITEM_JOINS, toItemDto, unitFilter, type ItemDto } from '@/lib/api';
import { getPool } from '@/lib/db';
import { can, OVERRIDE_STATUSES, REASON_MIN_CHARS } from '@/lib/rules';
import ResultsTable from './ResultsTable';

export const dynamic = 'force-dynamic';
export const metadata = { title: 'ผล · CoolerCheck' };

export default async function ResultsPage() {
  const user = await requirePage('/results');
  const f = unitFilter(user, 1);
  const r = await getPool().query(
    `SELECT ${ITEM_COLUMNS} FROM items i ${ITEM_JOINS}
      WHERE ${f.sql}
      ORDER BY i.submitted_at DESC, i.id DESC`,
    f.params,
  );
  const items: ItemDto[] = r.rows.map(toItemDto);
  const scope = user.role === 'reviewer' ? 'ทุกหน่วยงาน' : `หน่วยงาน ${user.unit ?? '—'}`;
  return (
    <Shell user={user} active="/results" title={`ผลการนับขวด · ${scope}`}>
      <ResultsTable
        initialItems={items}
        canOverride={can(user.role, 'override')}
        canResubmit={can(user.role, 'submit')}
        overrideStatuses={[...OVERRIDE_STATUSES]}
        reasonMin={REASON_MIN_CHARS}
      />
    </Shell>
  );
}
