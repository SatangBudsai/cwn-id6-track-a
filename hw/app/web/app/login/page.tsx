// /login · เข้าสู่ระบบ (FR-01) · ผิด → login-error ข้อความเดียว ไม่บอกว่าชื่อหรือรหัสที่ผิด
import Shell from '../_ui/Shell';
import LoginForm from './LoginForm';

export const dynamic = 'force-dynamic';
export const metadata = { title: 'เข้าสู่ระบบ · CoolerCheck' };

export default async function LoginPage({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const sp = await searchParams;
  const failed = sp.error !== undefined;
  return (
    <Shell user={null} title="เข้าสู่ระบบ">
      <div className="card" style={{ maxWidth: 420 }}>
        <LoginForm initialError={failed ? 'ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง' : null} />
      </div>
    </Shell>
  );
}
