import { useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { useAuth } from '@/contexts/AuthContext';
import { patientService } from '@/services/patientService';
import type { PatientProfile, SupportedLanguage } from '@/types/api';

export function ProfileSettingsPage() {
  const { user, isSandboxSession } = useAuth();
  const [profile, setProfile] = useState<PatientProfile>({
    user_id: user?.id || '',
    full_name: user?.full_name || '',
    allergies: [],
    chronic_conditions: [],
    current_medications: [],
    preferred_language: 'en',
    share_triage_consent_default: false,
  });
  const [allergiesText, setAllergiesText] = useState('');
  const [conditionsText, setConditionsText] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    patientService
      .getProfile()
      .then((data) => {
        setProfile(data);
        setAllergiesText(data.allergies.join(', '));
        setConditionsText(data.chronic_conditions.join(', '));
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Could not fetch profile.');
      })
      .finally(() => setLoading(false));
  }, [isSandboxSession]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (profile.full_name.trim().length < 2) {
      setError('Full name must be at least 2 characters.');
      return;
    }
    if (
      profile.emergency_contact_phone &&
      !/^[+\d\s()-]{7,20}$/.test(profile.emergency_contact_phone.trim())
    ) {
      setError('Please enter a valid emergency contact phone number.');
      return;
    }
    setSaving(true);
    setError(null);
    setSavedMsg(null);
    try {
      const updated = await patientService.updateProfile({
        ...profile,
        full_name: profile.full_name.trim(),
        allergies: allergiesText
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        chronic_conditions: conditionsText
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setProfile(updated);
      setSavedMsg('Profile and emergency details updated.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save profile changes.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Loading profile settings..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Profile &amp; Settings</h1>
        <p className="text-sm text-slate-600">
          Manage demographics, emergency card data, language preference, and consent defaults.
        </p>
      </div>

      {error && <ErrorState message={error} />}
      {savedMsg && (
        <div className="rounded-xl border border-emerald-200 bg-status-greenBg p-3 text-sm font-medium text-emerald-900">
          {savedMsg}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Personal &amp; Emergency Details</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void handleSave(e)} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-3">
              <Input
                label="Full Name"
                value={profile.full_name}
                onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
                required
              />
              <Input
                label="Blood Group"
                value={profile.blood_group || ''}
                onChange={(e) => setProfile({ ...profile, blood_group: e.target.value })}
                placeholder="O+, A+, B-..."
              />
              <Select
                label="Preferred Language"
                value={profile.preferred_language}
                onChange={(e) =>
                  setProfile({ ...profile, preferred_language: e.target.value as SupportedLanguage })
                }
              >
                <option value="en">English</option>
                <option value="hi">Hindi</option>
                <option value="kn">Kannada</option>
              </Select>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Allergies (comma separated)"
                value={allergiesText}
                onChange={(e) => setAllergiesText(e.target.value)}
                placeholder="Penicillin, Peanuts"
              />
              <Input
                label="Chronic Conditions (comma separated)"
                value={conditionsText}
                onChange={(e) => setConditionsText(e.target.value)}
                placeholder="Type 2 Diabetes, Hypertension"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <Input
                label="Emergency Contact Name"
                value={profile.emergency_contact_name || ''}
                onChange={(e) =>
                  setProfile({ ...profile, emergency_contact_name: e.target.value })
                }
              />
              <Input
                label="Emergency Contact Phone"
                value={profile.emergency_contact_phone || ''}
                onChange={(e) =>
                  setProfile({ ...profile, emergency_contact_phone: e.target.value })
                }
              />
              <Input
                label="Relationship"
                value={profile.emergency_contact_relation || ''}
                onChange={(e) =>
                  setProfile({ ...profile, emergency_contact_relation: e.target.value })
                }
              />
            </div>

            <label className="flex items-center gap-2.5 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={Boolean(profile.share_triage_consent_default)}
                onChange={(e) =>
                  setProfile({ ...profile, share_triage_consent_default: e.target.checked })
                }
                className="h-4 w-4 rounded border-slate-300 text-teal-600"
              />
              Prompt me before sharing triage summaries with booked doctors (consent-first)
            </label>

            <Button type="submit" variant="teal" isLoading={saving}>
              <Save className="h-4 w-4" />
              Save Profile
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
