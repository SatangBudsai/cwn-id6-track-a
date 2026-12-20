'use client';

export default function LogoutButton() {
  async function logout() {
    try {
      await fetch('/api/auth/logout', { method: 'POST' });
    } finally {
      window.location.href = '/login';
    }
  }
  return (
    <button type="button" className="btn btn-ghost" data-testid="logout" onClick={logout}>
      ออกจากระบบ
    </button>
  );
}
