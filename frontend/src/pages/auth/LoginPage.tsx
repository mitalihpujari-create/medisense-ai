import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { FlaskConical, Lock, Mail } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { useAuth } from '@/contexts/AuthContext';
import { getPortalHomeForRole } from '@/lib/utils';
import type { UserRole } from '@/types/api';

const SANDBOX_ROLES: Array<{ role: UserRole; label: string }> = [
  { role: 'patient', label: 'Patient' },
  { role: 'doctor', label: 'Doctor' },
  { role: 'staff', label: 'Reception / Staff' },
  { role: 'pharmacy', label: 'Pharmacy Staff' },
  { role: 'admin', label: 'Admin' },
];

export function LoginPage() {
  const { login, enterSandbox } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from;

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fieldErrors, setFieldErrors] = useState<{ email?: string; password?: string }>({});
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const nextErrors: { email?: string; password?: string } = {};
    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      nextErrors.email = 'Please enter your email address.';
    } else if (!/^\S+@\S+\.\S+$/.test(trimmedEmail)) {
      nextErrors.email = 'Please enter a valid email address (e.g. name@example.com).';
    }
    if (!password) {
      nextErrors.password = 'Please enter your password.';
    }
    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors);
      setError('Please check the highlighted fields and try again.');
      return;
    }
    setFieldErrors({});
    setLoading(true);
    setError(null);
    try {
      const user = await login({ email: trimmedEmail, password });
      navigate(from || getPortalHomeForRole(user.role), { replace: true });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to sign in. Please verify your email and password and try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleSandboxPreview = (role: UserRole) => {
    const user = enterSandbox(role);
    navigate(getPortalHomeForRole(user.role), { replace: true });
  };

  return (
    <div className="section-shell flex min-h-[calc(100vh-12rem)] items-center justify-center py-12">
      <div className="w-full max-w-md space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-xl">Sign In to MediSense AI</CardTitle>
            <CardDescription>
              JWT-secured authentication across Patient, Doctor, Staff, Pharmacy, and Admin portals.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
              {error && (
                <div
                  role="alert"
                  className="rounded-lg border border-red-200 bg-status-redBg p-3 text-sm text-red-800"
                >
                  {error}
                </div>
              )}

              <div className="relative">
                <Input
                  label="Email Address"
                  type="email"
                  autoComplete="email"
                  value={email}
                  error={fieldErrors.email}
                  onChange={(e) => {
                    setEmail(e.target.value);
                    if (fieldErrors.email) setFieldErrors((prev) => ({ ...prev, email: undefined }));
                  }}
                  placeholder="name@example.com"
                  required
                />
                <Mail aria-hidden="true" className="pointer-events-none absolute right-3 top-9 h-4 w-4 text-slate-400" />
              </div>

              <div className="relative">
                <Input
                  label="Password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  error={fieldErrors.password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                    if (fieldErrors.password) setFieldErrors((prev) => ({ ...prev, password: undefined }));
                  }}
                  placeholder="••••••••"
                  required
                />
                <Lock aria-hidden="true" className="pointer-events-none absolute right-3 top-9 h-4 w-4 text-slate-400" />
              </div>

              <Button type="submit" variant="primary" className="w-full" isLoading={loading}>
                Sign In
              </Button>
            </form>

            <p className="mt-4 text-center text-sm text-slate-600">
              New to MediSense AI?{' '}
              <Link to="/register" className="font-semibold text-teal-700 hover:underline">
                Create an account
              </Link>
            </p>
          </CardContent>
        </Card>

        {/* Clearly labelled UI Sandbox Preview launcher */}
        <Card className="border-amber-200 bg-status-amberBg/60">
          <CardContent className="space-y-3 p-4">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-900">
              <FlaskConical className="h-4 w-4 text-status-amber" />
              Sandbox UI Preview (No Backend Required)
            </div>
            <p className="text-xs text-amber-900/90">
              Inspect role portal layouts without a running FastAPI server. All clinical, AI, and
              database actions remain explicitly marked as Sandbox Preview.
            </p>
            <div className="flex flex-wrap gap-2">
              {SANDBOX_ROLES.map((item) => (
                <Button
                  key={item.role}
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => handleSandboxPreview(item.role)}
                  className="border-amber-300 bg-white text-xs text-navy-900 hover:bg-amber-50"
                >
                  {item.label}
                </Button>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
