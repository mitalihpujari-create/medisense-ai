import { useEffect, useState } from 'react';
import { BellPlus, CheckCircle2, Circle } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { useAuth } from '@/contexts/AuthContext';
import { patientService } from '@/services/patientService';
import { formatDateTime } from '@/lib/utils';
import type { ReminderItem } from '@/types/api';

export function RemindersPage() {
  const { isSandboxSession } = useAuth();
  const [reminders, setReminders] = useState<ReminderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [title, setTitle] = useState('');
  const [category, setCategory] = useState<ReminderItem['category']>('medication');
  const [dueAt, setDueAt] = useState('');
  const [creating, setCreating] = useState(false);

  const load = async () => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setReminders(await patientService.getReminders());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load reminders.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !dueAt) return;
    setCreating(true);
    setError(null);
    try {
      const created = await patientService.createReminder({
        title: title.trim(),
        category,
        due_at: new Date(dueAt).toISOString(),
      });
      setReminders((prev) => [created, ...prev]);
      setTitle('');
      setDueAt('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save reminder.');
    } finally {
      setCreating(false);
    }
  };

  const handleToggle = async (rem: ReminderItem) => {
    try {
      const updated = await patientService.toggleReminder(rem.id, !rem.completed);
      setReminders((prev) => prev.map((r) => (r.id === rem.id ? updated : r)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update reminder status.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Care &amp; Medication Reminders</h1>
        <p className="text-sm text-slate-600">
          Track medication schedules, follow-up visits, and lab appointments.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <BellPlus className="h-4 w-4 text-teal-600" />
            Add Reminder
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void handleCreate(e)} className="grid gap-3 sm:grid-cols-4 sm:items-end">
            <Input
              label="Reminder Title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Take Metformin 500mg"
              required
            />
            <Select
              label="Category"
              value={category}
              onChange={(e) => setCategory(e.target.value as ReminderItem['category'])}
            >
              <option value="medication">Medication</option>
              <option value="appointment">Appointment</option>
              <option value="followup">Follow-up</option>
              <option value="lab">Lab Test</option>
            </Select>
            <Input
              label="Date & Time"
              type="datetime-local"
              value={dueAt}
              onChange={(e) => setDueAt(e.target.value)}
              required
            />
            <Button type="submit" variant="teal" isLoading={creating}>
              Save Reminder
            </Button>
          </form>
        </CardContent>
      </Card>

      {loading && <LoadingState label="Loading reminders..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      {!loading && !error && reminders.length === 0 && (
        <EmptyState
          title="No reminders scheduled"
          description="Create medication or follow-up reminders above to stay on track."
        />
      )}

      <div className="space-y-2.5">
        {reminders.map((rem) => (
          <div
            key={rem.id}
            className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-3"
          >
            <button
              type="button"
              onClick={() => void handleToggle(rem)}
              className="flex items-center gap-3 text-left"
            >
              {rem.completed ? (
                <CheckCircle2 className="h-5 w-5 text-status-green" />
              ) : (
                <Circle className="h-5 w-5 text-slate-400" />
              )}
              <div>
                <p
                  className={`text-sm font-semibold ${
                    rem.completed ? 'line-through text-slate-400' : 'text-navy-900'
                  }`}
                >
                  {rem.title}
                </p>
                <p className="text-xs text-slate-500">
                  {rem.category} • {formatDateTime(rem.due_at)}
                </p>
              </div>
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
