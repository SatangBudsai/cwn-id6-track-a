import { redirect } from 'next/navigation';

export const dynamic = 'force-dynamic';

// หน้า / พาไป /login (หน้าที่มี build-stamp)
export default function Home() {
  redirect('/login');
}
