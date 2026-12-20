// /telemetry · สถานะระบบ (FR-09) · ผู้ดูแลระบบเท่านั้น (G12)
// ข้อมูลจาก loadTelemetry() ตัวเดียวกับ GET /api/telemetry · ปรับเองทุก 1 วินาที
import Shell from '../_ui/Shell';
import { requirePage } from '../_ui/guard';
import { loadTelemetry } from '@/lib/telemetry';
import TelemetryView from './TelemetryView';

export const dynamic = 'force-dynamic';
export const metadata = { title: 'สถานะระบบ · CoolerCheck' };

export default async function TelemetryPage() {
  const user = await requirePage('/telemetry');
  const t = await loadTelemetry();
  return (
    <Shell user={user} active="/telemetry" title="สถานะระบบ">
      <TelemetryView initial={t} />
    </Shell>
  );
}
