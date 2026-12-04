import { useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { Menu, ShieldCheck, X } from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { OfflineBanner } from '@/components/common/OfflineBanner';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/contexts/AuthContext';
import { getPortalHomeForRole } from '@/lib/utils';

const NAV_LINKS = [
  { to: '/', label: 'Home' },
  { to: '/about', label: 'About' },
  { to: '/features', label: 'Features' },
  { to: '/how-it-works', label: 'How It Works' },
  { to: '/services', label: 'Healthcare Services' },
  { to: '/contact', label: 'Contact' },
];

export function PublicLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { isAuthenticated, user } = useAuth();

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <OfflineBanner />
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur-md">
        <div className="section-shell flex h-16 items-center justify-between">
          <BrandLogo />

          <nav className="hidden items-center gap-1 lg:flex" aria-label="Main navigation">
            {NAV_LINKS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-navy-50 text-navy-900 font-semibold'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-navy-900'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden items-center gap-2.5 lg:flex">
            {isAuthenticated && user ? (
              <Link to={getPortalHomeForRole(user.role)}>
                <Button variant="teal" size="md">
                  Open {user.role.charAt(0).toUpperCase() + user.role.slice(1)} Portal
                </Button>
              </Link>
            ) : (
              <>
                <Link to="/login">
                  <Button variant="outline" size="md">
                    Log In
                  </Button>
                </Link>
                <Link to="/register">
                  <Button variant="primary" size="md">
                    Get Started
                  </Button>
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="rounded-lg p-2 text-navy-900 hover:bg-slate-100 lg:hidden"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileOpen}
          >
            {mobileOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </button>
        </div>

        {mobileOpen && (
          <div className="border-t border-slate-200 bg-white px-4 py-4 lg:hidden">
            <nav className="flex flex-col gap-1" aria-label="Mobile navigation">
              {NAV_LINKS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `rounded-lg px-3 py-2.5 text-sm font-medium ${
                      isActive ? 'bg-navy-50 text-navy-900 font-semibold' : 'text-slate-700'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
            <div className="mt-4 flex flex-col gap-2 border-t border-slate-100 pt-4">
              {isAuthenticated && user ? (
                <Link to={getPortalHomeForRole(user.role)} onClick={() => setMobileOpen(false)}>
                  <Button variant="teal" className="w-full">
                    Open Portal
                  </Button>
                </Link>
              ) : (
                <>
                  <Link to="/login" onClick={() => setMobileOpen(false)}>
                    <Button variant="outline" className="w-full">
                      Log In
                    </Button>
                  </Link>
                  <Link to="/register" onClick={() => setMobileOpen(false)}>
                    <Button variant="primary" className="w-full">
                      Create Account
                    </Button>
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="min-w-0 flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-navy-900/10 bg-navy-900 text-slate-300">
        <div className="section-shell grid gap-10 py-12 md:grid-cols-4">
          <div className="space-y-3 md:col-span-1">
            <BrandLogo dark />
            <p className="text-sm leading-relaxed text-slate-400">
              AI-assisted clinical triage, OCR medical report analysis, multilingual Geeni
              assistance, and connected hospital &amp; pharmacy workflows.
            </p>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-navy-800 px-3 py-1 text-xs text-teal-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              Role-Gated &amp; Consent-First
            </div>
          </div>

          <div>
            <h4 className="mb-3 text-sm font-bold text-white">Platform</h4>
            <ul className="space-y-2 text-sm">
              <li><Link to="/features" className="hover:text-teal-300">Platform Features</Link></li>
              <li><Link to="/how-it-works" className="hover:text-teal-300">How It Works</Link></li>
              <li><Link to="/services" className="hover:text-teal-300">Healthcare Services</Link></li>
              <li><Link to="/about" className="hover:text-teal-300">About Team Nexora</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="mb-3 text-sm font-bold text-white">Care Portals</h4>
            <ul className="space-y-2 text-sm">
              <li><Link to="/login" className="hover:text-teal-300">Patient Portal</Link></li>
              <li><Link to="/login" className="hover:text-teal-300">Doctor Portal</Link></li>
              <li><Link to="/login" className="hover:text-teal-300">Reception &amp; Staff</Link></li>
              <li><Link to="/login" className="hover:text-teal-300">Pharmacy &amp; Admin</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="mb-3 text-sm font-bold text-white">Safety &amp; Support</h4>
            <p className="text-xs leading-relaxed text-slate-400">
              MediSense AI assists navigation and preliminary triage only. In a life-threatening
              emergency, call local emergency services immediately or visit the nearest emergency
              department.
            </p>
            <Link
              to="/contact"
              className="mt-3 inline-block text-sm font-semibold text-teal-400 hover:text-teal-300"
            >
              Contact Support →
            </Link>
          </div>
        </div>
        <div className="border-t border-white/10 py-4 text-center text-xs text-slate-400">
          © {new Date().getFullYear()} MediSense AI — Developed by Team Nexora.
        </div>
      </footer>
    </div>
  );
}
