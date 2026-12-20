'use client';
// นาฬิกา UTC ของ server: เริ่มจากเวลาที่ server render แล้วเดินต่อด้วยส่วนต่างกับนาฬิกาเครื่องผู้ใช้
import { useEffect, useState } from 'react';

function fmt(ms: number): string {
  return new Date(ms).toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
}

export default function UtcClock({ serverIso }: { serverIso: string }) {
  const [text, setText] = useState(() => fmt(Date.parse(serverIso)));
  useEffect(() => {
    const offset = Date.parse(serverIso) - Date.now();
    const tick = () => setText(fmt(Date.now() + offset));
    tick();
    const t = setInterval(tick, 1000);
    return () => clearInterval(t);
  }, [serverIso]);
  return (
    <time className="utc" dateTime={serverIso} suppressHydrationWarning>
      {text}
    </time>
  );
}
