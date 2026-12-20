'use client';
// ส่งแบบ JSON ไป /api/auth/login · ไม่มี JS ก็ยังส่ง form ได้ (API ตอบ 303)
import { useState } from 'react';

const FAILED = 'ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง';

export default function LoginForm({ initialError }: { initialError: string | null }) {
  const [error, setError] = useState<string | null>(initialError);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: String(f.get('username') ?? ''), password: String(f.get('password') ?? '') }),
      });
      if (res.ok) {
        const data = await res.json().catch(() => ({}));
        window.location.href = typeof data.home === 'string' ? data.home : '/';
        return;
      }
      setError(res.status === 401 ? FAILED : `เข้าสู่ระบบไม่สำเร็จ (HTTP ${res.status})`);
    } catch {
      setError('ติดต่อเซิร์ฟเวอร์ไม่ได้ ลองใหม่อีกครั้ง');
    }
    setBusy(false);
  }

  return (
    <form method="post" action="/api/auth/login" onSubmit={onSubmit} noValidate>
      <div className="field">
        <label htmlFor="login-username">ชื่อผู้ใช้</label>
        <input id="login-username" name="username" type="text" autoComplete="username" autoCapitalize="none" required data-testid="login-username" />
      </div>
      <div className="field">
        <label htmlFor="login-password">รหัสผ่าน</label>
        <input id="login-password" name="password" type="password" autoComplete="current-password" required data-testid="login-password" />
      </div>
      {error && (
        <div className="msg msg-error" role="alert" data-testid="login-error">
          ✕ {error}
        </div>
      )}
      <button type="submit" className="btn" disabled={busy} data-testid="login-submit">
        {busy ? 'กำลังเข้าสู่ระบบ…' : 'เข้าสู่ระบบ'}
      </button>
    </form>
  );
}
