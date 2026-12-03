import { Link } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/contexts/AuthContext';
import { getPortalHomeForRole } from '@/lib/utils';

export function UnauthorizedPage() {
  const { user } = useAuth();
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4 text-center">
      <div className="rounded-full bg-status-redBg p-4 text-status-red">
        <ShieldAlert className="h-8 w-8" />
      </div>
      <h1 className="mt-4 text-2xl font-extrabold text-navy-900">Access Restricted</h1>
      <p className="mt-2 max-w-md text-sm text-slate-600">
        Your current account role does not have permission to open this portal section.
      </p>
      <div className="mt-6 flex gap-3">
        <Link to={user ? getPortalHomeForRole(user.role) : '/'}>
          <Button variant="primary">Return to My Portal</Button>
        </Link>
        <Link to="/">
          <Button variant="outline">Public Home</Button>
        </Link>
      </div>
    </div>
  );
}
