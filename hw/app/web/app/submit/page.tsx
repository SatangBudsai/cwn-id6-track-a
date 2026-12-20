// /submit · ผู้ส่งงานส่งภาพเป็นชุด (FR-02 · G1 G2 G3 G6) · ตรวจกติกาที่ server เท่านั้น
import Shell from '../_ui/Shell';
import { requirePage } from '../_ui/guard';
import { BATCH_MAX, BATCH_MIN, MAX_FILE_BYTES, URGENT_BATCH_MAX } from '@/lib/rules';
import SubmitForm from './SubmitForm';

export const dynamic = 'force-dynamic';
export const metadata = { title: 'ส่งงาน · CoolerCheck' };

export default async function SubmitPage() {
  const user = await requirePage('/submit');
  return (
    <Shell user={user} active="/submit" title={`ส่งภาพตู้แช่ · หน่วยงาน ${user.unit ?? '—'}`}>
      <div className="card">
        <SubmitForm
          batchMin={BATCH_MIN}
          batchMax={BATCH_MAX}
          urgentMax={URGENT_BATCH_MAX}
          maxMb={MAX_FILE_BYTES / (1024 * 1024)}
        />
      </div>
    </Shell>
  );
}
