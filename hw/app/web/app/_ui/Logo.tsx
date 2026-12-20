'use client';
// โลโก้ /logo.svg (B12 วางไฟล์) · ไม่มีไฟล์ → ซ่อนรูป หน้าไม่พัง
// ตรวจทั้ง onError และสภาพรูปหลัง hydrate (กรณีโหลดพังก่อน React ผูก event)
import { useEffect, useRef, useState } from 'react';

export default function Logo() {
  const [ok, setOk] = useState(true);
  const ref = useRef<HTMLImageElement>(null);
  useEffect(() => {
    const img = ref.current;
    if (img && img.complete && img.naturalWidth === 0) setOk(false);
  }, []);
  if (!ok) return null;
  // eslint-disable-next-line @next/next/no-img-element
  return <img ref={ref} className="logo" src="/logo.svg" alt="" width={28} height={28} onError={() => setOk(false)} />;
}
