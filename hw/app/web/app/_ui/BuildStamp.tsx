// build-stamp ทุกหน้า (FR-14) · server ส่งเวลา UTC ของ server ตอน render แล้ว client เดินนาฬิกาต่อจากเวลานั้น
import { buildInfo } from './build-info';
import UtcClock from './UtcClock';

export default function BuildStamp() {
  const b = buildInfo();
  const serverNow = new Date().toISOString();
  return (
    <footer
      className="build-stamp"
      data-testid="build-stamp"
      data-tag={b.tag}
      data-ai-mode={b.aiMode}
      data-commit={b.commit}
      data-instance={b.instanceId ?? ''}
    >
      <span>{b.tag}</span>
      <span>AI_MODE={b.aiMode}</span>
      <span>commit {b.commit}</span>
      {b.instanceId !== null && <span>instance {b.instanceId}</span>}
      <UtcClock serverIso={serverNow} />
    </footer>
  );
}
