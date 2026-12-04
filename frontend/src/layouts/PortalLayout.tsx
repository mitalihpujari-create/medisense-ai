import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  BellRing,
  Bot,
  Building2,
  CalendarCheck,
  ClipboardList,
  Clock,
  CreditCard,
  FileBarChart2,
  FileText,
  FolderHeart,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareHeart,
  PackageCheck,
  Pill,
  Shield,
  Stethoscope,
  Store,
  UserCheck,
  UserCog,
  Users,
  Wifi,
  WifiOff,
  X,
} from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { NotificationCenter } from '@/components/common/NotificationCenter';
import { OfflineBanner } from '@/components/common/OfflineBanner';
import { SandboxBanner } from '@/components/common/StateFeedback';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/contexts/AuthContext';
import { useGeeni } from '@/contexts/GeeniContext';
import { useNetworkOffline } from '@/contexts/NetworkOfflineContext';
import type { UserRole } from '@/types/api';

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const ROLE_NAV_MAP: Record<UserRole, NavItem[]> = {
  patient: [
    { to: '/patient/overview', label: 'Overview', icon: LayoutDashboard },
    { to: '/patient/geeni', label: 'Geeni AI Assistant', icon: Bot },
    { to: '/patient/symptom-checker', label: 'AI Symptom Checker', icon: HeartPulse },
    { to: '/patient/triage', label: 'Smart Triage', icon: Activity },
    { to: '/patient/reports', label: 'Medical Reports', icon: FileBarChart2 },
    { to: '/patient/records', label: 'Health Records', icon: FolderHeart },
    { to: '/patient/timeline', label: 'Health Timeline', icon: Clock },
    { to: '/patient/hospitals', label: 'Hospitals', icon: Building2 },
    { to: '/patient/medical-stores', label: 'Medical Stores', icon: Store },
    { to: '/patient/doctor-connect', label: 'Doctor Connect', icon: Stethoscope },
    { to: '/patient/appointments', label: 'Appointments', icon: CalendarCheck },
    { to: '/patient/pharmacy-orders', label: 'Pharmacy Orders', icon: Pill },
    { to: '/patient/reminders', label: 'Reminders', icon: BellRing },
    { to: '/patient/emergency-card', label: 'Emergency Health Card', icon: CreditCard },
    { to: '/patient/profile', label: 'Profile & Settings', icon: UserCog },
  ],
  doctor: [
    { to: '/doctor/dashboard', label: 'Doctor Dashboard', icon: LayoutDashboard },
    { to: '/doctor/schedule', label: 'Appointment Schedule', icon: CalendarCheck },
    { to: '/doctor/queue', label: 'Patient Queue', icon: Users },
    { to: '/doctor/records', label: 'Authorised Records', icon: FolderHeart },
    { to: '/doctor/consultation', label: 'Consultation & Notes', icon: FileText },
    { to: '/doctor/follow-ups', label: 'Follow-Up Management', icon: Clock },
  ],
  staff: [
    { to: '/staff/dashboard', label: 'Staff Dashboard', icon: LayoutDashboard },
    { to: '/staff/appointments', label: 'Appointment Search', icon: CalendarCheck },
    { to: '/staff/queue', label: 'Check-In & Queue', icon: UserCheck },
    { to: '/staff/billing-reports', label: 'Billing & Reports', icon: ClipboardList },
    { to: '/staff/ai-handoff', label: 'AI Receptionist Handoff', icon: Bot },
  ],
  pharmacy: [
    { to: '/pharmacy/dashboard', label: 'Pharmacy Dashboard', icon: LayoutDashboard },
    { to: '/pharmacy/orders', label: 'Incoming Orders', icon: PackageCheck },
    { to: '/pharmacy/prescriptions', label: 'Prescription Review', icon: Pill },
  ],
  admin: [
    { to: '/admin/dashboard', label: 'Admin Dashboard', icon: LayoutDashboard },
    { to: '/admin/users', label: 'Users & Staff', icon: Users },
    { to: '/admin/facilities', label: 'Hospitals & Pharmacies', icon: Building2 },
    { to: '/admin/analytics', label: 'Platform Analytics', icon: Activity },
    { to: '/admin/feedback', label: 'Feedback', icon: MessageSquareHeart },
    { to: '/admin/audit-logs', label: 'Audit Logs', icon: Shield },
  ],
};

export function PortalLayout() {
  const { user, logout, isSandboxSession } = useAuth();
  const { isOnline } = useNetworkOffline();
  const { setIsOpen: openGeeni } = useGeeni();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  if (!user) return null;

  const navItems = ROLE_NAV_MAP[user.role] || [];

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const SidebarContent = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-200">
      <div className="flex h-16 items-center justify-between border-b border-white/10 px-4">
        <BrandLogo dark />
        <button
          type="button"
          onClick={() => setSidebarOpen(false)}
          className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="border-b border-white/10 px-4 py-3">
        <p className="truncate text-sm font-bold text-white">{user.full_name}</p>
        <div className="mt-1 flex items-center gap-2">
          <Badge variant="teal" className="uppercase">
            {user.role}
          </Badge>
          {isSandboxSession && (
            <Badge variant="amber" className="text-[10px]">
              SANDBOX
            </Badge>
          )}
        </div>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-3" aria-label="Portal navigation">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-teal-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-white/10 hover:text-white'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-3">
        <button
          type="button"
          onClick={() => void handleLogout()}
          className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium text-slate-300 hover:bg-red-500/20 hover:text-red-200"
        >
          <LogOut className="h-4 w-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="no-print hidden w-64 shrink-0 lg:block">{SidebarContent}</aside>

      {/* Mobile Sidebar Overlay */}
      {sidebarOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Portal navigation"
          className="fixed inset-0 z-50 flex lg:hidden"
        >
          <div className="w-72 max-w-[85vw]">{SidebarContent}</div>
          <div
            className="flex-1 bg-navy-950/50"
            onClick={() => setSidebarOpen(false)}
            aria-hidden="true"
          />
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <OfflineBanner />
        {isSandboxSession && <SandboxBanner />}

        <header className="no-print sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-navy-900 hover:bg-slate-100 lg:hidden"
              aria-label="Open navigation sidebar"
              aria-expanded={sidebarOpen}
            >
              <Menu aria-hidden="true" className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs font-medium text-slate-600">
              {isOnline ? (
                <span className="inline-flex items-center gap-1.5 text-emerald-700">
                  <Wifi aria-hidden="true" className="h-3.5 w-3.5" /> Connected
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 text-status-red">
                  <WifiOff aria-hidden="true" className="h-3.5 w-3.5" /> Offline Draft Mode
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {user.role === 'patient' && (
              <Button variant="teal" size="sm" onClick={() => openGeeni(true)}>
                <Bot aria-hidden="true" className="h-4 w-4" />
                Ask Geeni
              </Button>
            )}
            <NotificationCenter />
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
