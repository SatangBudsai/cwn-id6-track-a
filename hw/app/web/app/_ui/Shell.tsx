// โครงหน้าร่วม: แถบบน (โลโก้ เมนูตามสิทธิ์ ผู้ใช้) · เนื้อหา · build-stamp ท้ายหน้า
import './ui.css';
import Link from 'next/link';
import type { AuthUser } from '@/lib/auth';
import { can, type Action } from '@/lib/rules';
import BuildStamp from './BuildStamp';
import Logo from './Logo';
import LogoutButton from './LogoutButton';
import { ROLE_TH } from './status';

const NAV: { href: string; label: string; action: Action }[] = [
  { href: '/submit', label: 'ส่งงาน', action: 'submit' },
  { href: '/results', label: 'ผล', action: 'viewResults' },
  { href: '/report', label: 'รายงานรายวัน', action: 'viewReport' },
  { href: '/telemetry', label: 'สถานะระบบ', action: 'viewTelemetry' },
];

export default function Shell({
  user,
  active,
  title,
  children,
}: {
  user: AuthUser | null;
  active?: string;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <Logo />
          <span className="brand-name">CoolerCheck</span>
        </div>
        {user && (
          <nav className="nav" aria-label="เมนูหลัก">
            {NAV.filter((n) => can(user.role, n.action)).map((n) => (
              <Link key={n.href} href={n.href} className={n.href === active ? 'active' : undefined} aria-current={n.href === active ? 'page' : undefined}>
                {n.label}
              </Link>
            ))}
          </nav>
        )}
        {user && (
          <div className="who" data-testid="current-user" data-role={user.role} data-unit={user.unit ?? ''}>
            <span>
              {user.username} · {ROLE_TH[user.role] ?? user.role}
              {user.unit ? ` · ${user.unit}` : user.role === 'reviewer' ? ' · ทุกหน่วยงาน' : ''}
            </span>
            <LogoutButton />
          </div>
        )}
      </header>
      <main className="main">
        <h1>{title}</h1>
        {children}
      </main>
      <BuildStamp />
    </div>
  );
}
