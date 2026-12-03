import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  CheckCircle2,
  ChevronRight,
  Share2,
  ShieldAlert,
  Trash2,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select, Textarea } from '@/components/ui/Input';
import { Modal } from '@/components/ui/Modal';
import { ErrorState } from '@/components/common/StateFeedback';
import { TriageUrgencyBadge } from '@/components/common/StatusBadge';
import { useOfflineDraft } from '@/hooks/useOfflineDraft';
import { useNetworkOffline } from '@/contexts/NetworkOfflineContext';
import { triageService } from '@/services/triageService';
import { appointmentService } from '@/services/appointmentService';
import type { DoctorSummary, SymptomCheckInput, TriageResult } from '@/types/api';

const COMMON_SYMPTOMS = [
  'Fever',
  'Cough',
  'Chest discomfort',
  'Shortness of breath',
  'Headache',
  'Dizziness',
  'Abdominal pain',
  'Nausea',
  'Fatigue',
  'Skin rash',
];

const DEFAULT_DRAFT: SymptomCheckInput = {
  primary_symptoms: [],
  symptom_notes: '',
  duration_days: 1,
  severity: 'mild',
};

export function SymptomCheckerPage() {
  const { isOnline } = useNetworkOffline();
  const { value: draft, setValue: setDraft, hasSavedDraft, clearDraft } =
    useOfflineDraft<SymptomCheckInput>('medisense_symptom_draft', DEFAULT_DRAFT);

  const [customSymptom, setCustomSymptom] = useState('');
  const [followUpAnswers, setFollowUpAnswers] = useState<Record<string, string | boolean>>({});
  const [result, setResult] = useState<TriageResult | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Share with doctor state
  const [shareOpen, setShareOpen] = useState(false);
  const [doctors, setDoctors] = useState<DoctorSummary[]>([]);
  const [selectedDoctorId, setSelectedDoctorId] = useState('');
  const [consentConfirmed, setConsentConfirmed] = useState(false);
  const [sharing, setSharing] = useState(false);
  const [shareMessage, setShareMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!shareOpen) return;
    appointmentService
      .getDoctors()
      .then(setDoctors)
      .catch(() => setDoctors([]));
  }, [shareOpen]);

  const toggleSymptom = (sym: string) => {
    setDraft((prev) => {
      const exists = prev.primary_symptoms.includes(sym);
      return {
        ...prev,
        primary_symptoms: exists
          ? prev.primary_symptoms.filter((s) => s !== sym)
          : [...prev.primary_symptoms, sym],
      };
    });
  };

  const addCustomSymptom = () => {
    const trimmed = customSymptom.trim();
    if (!trimmed) return;
    if (!draft.primary_symptoms.includes(trimmed)) {
      setDraft((prev) => ({
        ...prev,
        primary_symptoms: [...prev.primary_symptoms, trimmed],
      }));
    }
    setCustomSymptom('');
  };

  const currentStep =
    result?.status === 'completed'
      ? 3
      : result?.status === 'needs_followup'
      ? 2
      : 1;

  const handleEvaluate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (draft.primary_symptoms.length === 0 && !draft.symptom_notes.trim()) {
      setError('Select at least one symptom or describe your symptoms before evaluating.');
      return;
    }
    if (!isOnline) {
      setError('You are offline. Your symptom draft is saved locally; reconnect to run backend triage.');
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      const res = await triageService.evaluateSymptoms({
        ...draft,
        session_id: result?.session_id,
        follow_up_answers:
          result?.status === 'needs_followup' ? followUpAnswers : undefined,
      });
      setResult(res);
      if (res.status === 'completed') {
        clearDraft();
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Backend triage engine unavailable. Urgency cannot be calculated client-side.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleShareWithDoctor = async () => {
    if (!result || !selectedDoctorId || !consentConfirmed) return;
    setSharing(true);
    setShareMessage(null);
    try {
      const updated = await triageService.shareWithDoctor(
        result.id,
        selectedDoctorId,
        consentConfirmed
      );
      setResult(updated);
      setShareMessage('Triage summary shared with your selected doctor.');
      setShareOpen(false);
    } catch (err) {
      setShareMessage(err instanceof Error ? err.message : 'Unable to share triage summary.');
    } finally {
      setSharing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900">AI Symptom Checker</h1>
          <p className="text-sm text-slate-600">
            All urgency levels (GREEN / YELLOW / RED) are determined by the FastAPI clinical triage
            backend.
          </p>
        </div>
        <Link to="/patient/triage" className="text-sm font-semibold text-teal-700 hover:underline">
          View Screening History →
        </Link>
      </div>

      {/* Progress Stepper */}
      <div className="grid grid-cols-3 gap-2 rounded-xl border border-slate-200 bg-white p-3">
        {[
          { step: 1, label: '1. Symptom Intake' },
          { step: 2, label: '2. Follow-Up Questions' },
          { step: 3, label: '3. Backend Triage Result' },
        ].map((item) => (
          <div
            key={item.step}
            className={`flex items-center justify-center gap-2 rounded-lg px-3 py-2 text-xs font-bold ${
              currentStep === item.step
                ? 'bg-navy-800 text-white'
                : currentStep > item.step
                ? 'bg-teal-50 text-teal-800'
                : 'bg-slate-50 text-slate-500'
            }`}
          >
            {item.label}
          </div>
        ))}
      </div>

      {error && <ErrorState title="Triage Evaluation Notice" message={error} />}

      <div
        role="note"
        className="rounded-xl border border-navy-200 bg-navy-50/70 px-4 py-3 text-xs text-navy-900"
      >
        <strong>Medical Safety Notice:</strong> Smart Triage provides preliminary urgency guidance
        only and is not a definitive medical diagnosis. If you experience chest pain, severe
        breathing difficulty, sudden weakness, or heavy bleeding, call emergency services
        immediately.
      </div>

      {result?.status === 'completed' ? (
        <Card
          className={`border-2 ${
            result.urgency === 'RED'
              ? 'border-red-300'
              : result.urgency === 'YELLOW'
              ? 'border-amber-300'
              : 'border-emerald-300'
          }`}
        >
          <CardHeader className="flex-row flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-teal-600" />
                Triage Assessment Result
              </CardTitle>
              <CardDescription>Computed by backend triage engine</CardDescription>
            </div>
            {result.urgency && <TriageUrgencyBadge urgency={result.urgency} />}
          </CardHeader>
          <CardContent className="space-y-4">
            {result.summary && <p className="text-sm leading-relaxed text-navy-900">{result.summary}</p>}

            {result.red_flags_detected && result.red_flags_detected.length > 0 && (
              <div className="rounded-xl border border-red-200 bg-status-redBg p-4">
                <h4 className="flex items-center gap-1.5 text-sm font-bold text-red-900">
                  <ShieldAlert className="h-4 w-4" /> Red Flags Detected
                </h4>
                <ul className="mt-1.5 list-disc pl-5 text-sm text-red-800">
                  {result.red_flags_detected.map((flag) => (
                    <li key={flag}>{flag}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <span className="text-xs font-bold uppercase text-slate-500">
                  Recommended Department
                </span>
                <p className="mt-1 text-base font-bold text-navy-900">
                  {result.recommended_department || 'General Medicine'}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <span className="text-xs font-bold uppercase text-slate-500">
                  Recommended Next Steps
                </span>
                <ul className="mt-1 space-y-1 text-sm text-slate-700">
                  {(result.recommended_actions || ['Consult a qualified clinician']).map((act) => (
                    <li key={act} className="flex items-start gap-1.5">
                      <ChevronRight className="mt-0.5 h-4 w-4 shrink-0 text-teal-600" />
                      {act}
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {shareMessage && (
              <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-status-greenBg p-3 text-sm text-emerald-900">
                <CheckCircle2 className="h-4 w-4" /> {shareMessage}
              </div>
            )}

            <div className="flex flex-wrap gap-3 pt-2">
              <Button variant="teal" onClick={() => setShareOpen(true)}>
                <Share2 className="h-4 w-4" />
                {result.shared_with_doctor ? 'Shared With Doctor' : 'Share With Doctor (Consent)'}
              </Button>
              <Link to="/patient/appointments">
                <Button variant="primary">Book Appointment</Button>
              </Link>
              {result.urgency === 'RED' && (
                <Link to="/patient/hospitals">
                  <Button variant="danger">Locate Emergency Hospital</Button>
                </Link>
              )}
              <Button
                variant="outline"
                onClick={() => {
                  setResult(null);
                  setFollowUpAnswers({});
                }}
              >
                New Screening
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <div>
              <CardTitle>
                {result?.status === 'needs_followup'
                  ? 'Follow-Up Clinical Questions'
                  : 'Enter Symptoms, Duration & Severity'}
              </CardTitle>
              <CardDescription>
                {hasSavedDraft
                  ? 'Offline-safe local draft active.'
                  : 'Provide accurate symptom details for backend evaluation.'}
              </CardDescription>
            </div>
            {hasSavedDraft && (
              <Button type="button" variant="ghost" size="sm" onClick={clearDraft}>
                <Trash2 className="h-3.5 w-3.5" />
                Clear Draft
              </Button>
            )}
          </CardHeader>

          <CardContent>
            <form onSubmit={(e) => void handleEvaluate(e)} className="space-y-5">
              {result?.status !== 'needs_followup' ? (
                <>
                  <div>
                    <label className="mb-2 block text-sm font-medium text-navy-900">
                      Select Primary Symptoms
                    </label>
                    <div className="flex flex-wrap gap-2">
                      {COMMON_SYMPTOMS.map((sym) => {
                        const selected = draft.primary_symptoms.includes(sym);
                        return (
                          <button
                            key={sym}
                            type="button"
                            onClick={() => toggleSymptom(sym)}
                            className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors ${
                              selected
                                ? 'border-teal-600 bg-teal-600 text-white'
                                : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                            }`}
                          >
                            {sym}
                          </button>
                        );
                      })}
                    </div>

                    <div className="mt-3 flex gap-2">
                      <input
                        type="text"
                        value={customSymptom}
                        onChange={(e) => setCustomSymptom(e.target.value)}
                        placeholder="Add another symptom..."
                        className="h-9 flex-1 rounded-lg border border-slate-300 px-3 text-sm"
                      />
                      <Button type="button" variant="outline" size="sm" onClick={addCustomSymptom}>
                        Add
                      </Button>
                    </div>
                  </div>

                  <div className="grid gap-4 sm:grid-cols-2">
                    <Input
                      label="Duration (Days)"
                      type="number"
                      min={0}
                      max={365}
                      value={draft.duration_days}
                      onChange={(e) =>
                        setDraft((prev) => ({
                          ...prev,
                          duration_days: Number(e.target.value) || 0,
                        }))
                      }
                    />
                    <Select
                      label="Symptom Severity"
                      value={draft.severity}
                      onChange={(e) =>
                        setDraft((prev) => ({
                          ...prev,
                          severity: e.target.value as SymptomCheckInput['severity'],
                        }))
                      }
                    >
                      <option value="mild">Mild — Manageable discomfort</option>
                      <option value="moderate">Moderate — Interferes with daily activity</option>
                      <option value="severe">Severe — Intense or worsening rapidly</option>
                    </Select>
                  </div>

                  <Textarea
                    label="Additional Description"
                    value={draft.symptom_notes}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, symptom_notes: e.target.value }))
                    }
                    placeholder="Describe onset, triggers, fever reading, or existing conditions..."
                  />
                </>
              ) : (
                <div className="space-y-4">
                  {(result.follow_up_questions || []).map((q) => (
                    <div key={q.id} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                      <p className="text-sm font-semibold text-navy-900">{q.question}</p>
                      {q.input_type === 'boolean' && (
                        <div className="mt-2 flex gap-2">
                          {[true, false].map((val) => (
                            <Button
                              key={String(val)}
                              type="button"
                              size="sm"
                              variant={followUpAnswers[q.id] === val ? 'teal' : 'outline'}
                              onClick={() =>
                                setFollowUpAnswers((prev) => ({ ...prev, [q.id]: val }))
                              }
                            >
                              {val ? 'Yes' : 'No'}
                            </Button>
                          ))}
                        </div>
                      )}
                      {q.input_type === 'single_choice' && (
                        <div className="mt-2 flex flex-wrap gap-2">
                          {(q.options || []).map((opt) => (
                            <Button
                              key={opt}
                              type="button"
                              size="sm"
                              variant={followUpAnswers[q.id] === opt ? 'teal' : 'outline'}
                              onClick={() =>
                                setFollowUpAnswers((prev) => ({ ...prev, [q.id]: opt }))
                              }
                            >
                              {opt}
                            </Button>
                          ))}
                        </div>
                      )}
                      {q.input_type === 'text' && (
                        <Input
                          className="mt-2"
                          value={String(followUpAnswers[q.id] || '')}
                          onChange={(e) =>
                            setFollowUpAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
                          }
                        />
                      )}
                    </div>
                  ))}
                </div>
              )}

              <Button type="submit" variant="primary" isLoading={submitting}>
                {result?.status === 'needs_followup'
                  ? 'Submit Follow-Up Answers'
                  : 'Run Backend Triage Evaluation'}
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Consent-Gated Share Modal */}
      <Modal
        open={shareOpen}
        onClose={() => setShareOpen(false)}
        title="Share Triage Summary With Doctor"
        description="Your triage report will only be accessible to the selected doctor once you confirm consent."
      >
        <div className="space-y-4">
          <Select
            label="Select Doctor"
            value={selectedDoctorId}
            onChange={(e) => setSelectedDoctorId(e.target.value)}
          >
            <option value="">Choose a doctor...</option>
            {doctors.map((d) => (
              <option key={d.id} value={d.id}>
                {d.full_name} ({d.department})
              </option>
            ))}
          </Select>

          <label className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
            <input
              type="checkbox"
              checked={consentConfirmed}
              onChange={(e) => setConsentConfirmed(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-teal-600"
            />
            <span>
              I explicitly consent to sharing this symptom screening and urgency summary with the
              selected clinician for medical review.
            </span>
          </label>

          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setShareOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="teal"
              disabled={!selectedDoctorId || !consentConfirmed}
              isLoading={sharing}
              onClick={() => void handleShareWithDoctor()}
            >
              Confirm &amp; Share
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
