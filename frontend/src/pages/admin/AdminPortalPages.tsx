import { useEffect, useState } from 'react';
import { Activity, Building2, ShieldCheck, Users } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { DataTable } from '@/components/ui/Table';
import { ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { GenericStatusBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { adminService } from '@/services/portalService';
import { formatDateTime } from '@/lib/utils';
import type {
  AdminAnalytics,
  AdminUserSummary,
  AuditLogEntry,
  Facility,
  FeedbackItem,
} from '@/types/api';

export function AdminDashboardPage() {
  const { isSandboxSession } = useAuth();
  const [analytics, setAnalytics] = useState<AdminAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setAnalytics(await adminService.getAnalytics());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load admin analytics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">Admin Governance Portal</h1>
          <p className="text-sm text-slate-600">
            Manage accounts, facilities, analytics, feedback, and audit trails. Restricted patient
            medical records are never exposed here.
          </p>
        </div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-navy-50 px-3 py-1 text-xs font-semibold text-navy-800">
          <ShieldCheck className="h-4 w-4 text-teal-600" />
          HIPAA / Consent Isolation Enforced
        </div>
      </div>

      {loading && <LoadingState label="Loading platform analytics..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Total Users', value: analytics?.total_users ?? '—', icon: Users },
          { label: 'Active Doctors', value: analytics?.active_doctors ?? '—', icon: Activity },
          { label: 'Hospitals', value: analytics?.hospitals_count ?? '—', icon: Building2 },
          { label: 'Appointments Today', value: analytics?.appointments_today ?? '—', icon: Activity },
        ].map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card key={kpi.label}>
              <CardContent className="flex items-center gap-3 p-5">
                <Icon className="h-7 w-7 text-teal-600" />
                <div>
                  <p className="text-xs font-semibold uppercase text-slate-500">{kpi.label}</p>
                  <p className="text-2xl font-extrabold text-navy-900">{kpi.value}</p>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}

export function AdminUsersPage() {
  const { isSandboxSession } = useAuth();
  const [roleFilter, setRoleFilter] = useState('all');
  const [users, setUsers] = useState<AdminUserSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async (role = roleFilter) => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setUsers(await adminService.getUsers(role));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load users.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(roleFilter);
  }, [roleFilter, isSandboxSession]);

  const handleToggle = async (user: AdminUserSummary) => {
    try {
      const updated = await adminService.toggleUserStatus(user.id, !user.is_active);
      setUsers((prev) => prev.map((u) => (u.id === user.id ? updated : u)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update user status.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-extrabold text-navy-900">
          User, Doctor &amp; Staff Management
        </h1>
        <div className="w-full sm:w-52">
          <Select
            aria-label="Filter users by role"
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
          >
            <option value="all">All Roles</option>
            <option value="patient">Patients</option>
            <option value="doctor">Doctors</option>
            <option value="staff">Hospital Staff</option>
            <option value="pharmacy">Pharmacy Staff</option>
            <option value="admin">Admins</option>
          </Select>
        </div>
      </div>

      {loading && <LoadingState label="Loading user accounts..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {!loading && !error && (
        <DataTable
          rowKey={(u) => u.id}
          data={users}
          emptyMessage="No user accounts found for the selected role."
          columns={[
            { key: 'name', header: 'Name', render: (u) => <strong>{u.full_name}</strong> },
            { key: 'email', header: 'Email', render: (u) => u.email },
            { key: 'role', header: 'Role', render: (u) => <GenericStatusBadge status={u.role} /> },
            {
              key: 'status',
              header: 'Status',
              render: (u) => <GenericStatusBadge status={u.is_active ? 'active' : 'inactive'} />,
            },
            {
              key: 'action',
              header: 'Action',
              render: (u) => (
                <Button size="sm" variant="outline" onClick={() => void handleToggle(u)}>
                  {u.is_active ? 'Deactivate' : 'Activate'}
                </Button>
              ),
            },
          ]}
        />
      )}
    </div>
  );
}

export function AdminFacilitiesPage() {
  const { isSandboxSession } = useAuth();
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [name, setName] = useState('');
  const [type, setType] = useState<'hospital' | 'pharmacy'>('hospital');
  const [address, setAddress] = useState('');
  const [phone, setPhone] = useState('');
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      setFacilities(await adminService.getFacilities());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load facilities.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !address.trim()) return;
    const latNum = latitude.trim() ? Number(latitude) : 0;
    const lonNum = longitude.trim() ? Number(longitude) : 0;
    if (Number.isNaN(latNum) || Number.isNaN(lonNum)) {
      setError('Latitude and longitude must be valid numbers.');
      return;
    }
    try {
      const created = await adminService.createFacility({
        name: name.trim(),
        type,
        address: address.trim(),
        phone: phone.trim() || undefined,
        latitude: latNum,
        longitude: lonNum,
      });
      setFacilities((prev) => [created, ...prev]);
      setName('');
      setAddress('');
      setPhone('');
      setLatitude('');
      setLongitude('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not register facility.');
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold text-navy-900">Hospital &amp; Pharmacy Registry</h1>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Register Facility</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void handleAdd(e)} className="grid gap-3 sm:grid-cols-4 sm:items-end">
            <Input
              label="Facility Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
            <Select
              label="Type"
              value={type}
              onChange={(e) => setType(e.target.value as 'hospital' | 'pharmacy')}
            >
              <option value="hospital">Hospital</option>
              <option value="pharmacy">Pharmacy</option>
            </Select>
            <Input
              label="Address"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              required
            />
            <Input
              label="Phone (Optional)"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
            />
            <Input
              label="Latitude (Optional)"
              type="number"
              step="any"
              value={latitude}
              onChange={(e) => setLatitude(e.target.value)}
              placeholder="12.9716"
            />
            <Input
              label="Longitude (Optional)"
              type="number"
              step="any"
              value={longitude}
              onChange={(e) => setLongitude(e.target.value)}
              placeholder="77.5946"
            />
            <Button type="submit" variant="teal">
              Add Facility
            </Button>
          </form>
        </CardContent>
      </Card>

      {loading && <LoadingState label="Loading registered facilities..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {!loading && !error && (
        <DataTable
          rowKey={(f) => f.id}
          data={facilities}
          emptyMessage="No registered hospitals or pharmacies yet. Add one above to get started."
          columns={[
            { key: 'name', header: 'Facility', render: (f) => <strong>{f.name}</strong> },
            { key: 'type', header: 'Type', render: (f) => <GenericStatusBadge status={f.type} /> },
            { key: 'address', header: 'Address', render: (f) => f.address },
            { key: 'phone', header: 'Phone', render: (f) => f.phone || '—' },
          ]}
        />
      )}
    </div>
  );
}

export function AdminFeedbackPage() {
  const { isSandboxSession } = useAuth();
  const [feedback, setFeedback] = useState<FeedbackItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    adminService
      .getFeedback()
      .then(setFeedback)
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load feedback.'))
      .finally(() => setLoading(false));
  }, [isSandboxSession]);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold text-navy-900">Platform Feedback</h1>
      {loading && <LoadingState label="Loading feedback submissions..." />}
      {error && <ErrorState message={error} />}
      {!loading && !error && (
        <DataTable
          rowKey={(f) => f.id}
          data={feedback}
          emptyMessage="No feedback submissions have been recorded yet."
          columns={[
            { key: 'role', header: 'Role', render: (f) => f.submitted_by_role },
            { key: 'cat', header: 'Category', render: (f) => f.category },
            { key: 'msg', header: 'Message', render: (f) => f.message },
            { key: 'date', header: 'Submitted', render: (f) => formatDateTime(f.created_at) },
          ]}
        />
      )}
    </div>
  );
}

export function AdminAuditLogsPage() {
  const { isSandboxSession } = useAuth();
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    adminService
      .getAuditLogs()
      .then(setLogs)
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load audit logs.'))
      .finally(() => setLoading(false));
  }, [isSandboxSession]);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-extrabold text-navy-900">Security &amp; Consent Audit Logs</h1>
      {loading && <LoadingState label="Loading audit logs..." />}
      {error && <ErrorState message={error} />}
      {!loading && !error && (
        <DataTable
          rowKey={(l) => l.id}
          data={logs}
          emptyMessage="No security or consent audit logs recorded yet."
          columns={[
            { key: 'time', header: 'Timestamp', render: (l) => formatDateTime(l.timestamp) },
            { key: 'actor', header: 'Actor', render: (l) => `${l.actor_email} (${l.actor_role})` },
            { key: 'action', header: 'Action', render: (l) => l.action },
            { key: 'res', header: 'Resource', render: (l) => l.resource_type },
            { key: 'status', header: 'Outcome', render: (l) => <GenericStatusBadge status={l.status} /> },
          ]}
        />
      )}
    </div>
  );
}
