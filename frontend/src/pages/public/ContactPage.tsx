import { useState } from 'react';
import { CheckCircle2, Mail, MapPin } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { Input, Textarea } from '@/components/ui/Input';
import { publicService } from '@/services/portalService';

export function ContactPage() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [organization, setOrganization] = useState('');
  const [subject, setSubject] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<{
    name?: string;
    email?: string;
    subject?: string;
    message?: string;
  }>({});
  const [error, setError] = useState<string | null>(null);
  const [submittedRef, setSubmittedRef] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const nextErrors: typeof fieldErrors = {};
    if (name.trim().length < 2) nextErrors.name = 'Please enter your full name.';
    if (!email.trim() || !/^\S+@\S+\.\S+$/.test(email.trim())) {
      nextErrors.email = 'Please enter a valid email address.';
    }
    if (subject.trim().length < 2) nextErrors.subject = 'Please enter a brief subject.';
    if (message.trim().length < 10) {
      nextErrors.message = 'Please provide at least 10 characters so our team can assist you.';
    }
    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors);
      setError('Please complete all highlighted fields.');
      return;
    }
    setFieldErrors({});
    setSubmitting(true);
    setError(null);
    try {
      const res = await publicService.submitContact({
        name: name.trim(),
        email: email.trim(),
        organization: organization.trim() || undefined,
        subject: subject.trim(),
        message: message.trim(),
      });
      setSubmittedRef(res.reference_id || 'INQ-SUBMITTED');
      setName('');
      setEmail('');
      setOrganization('');
      setSubject('');
      setMessage('');
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Could not send message because the backend is unreachable.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="section-shell py-14">
      <div className="grid gap-10 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-5">
          <span className="text-xs font-bold uppercase tracking-widest text-teal-700">
            Contact Team Nexora
          </span>
          <h1 className="text-3xl font-extrabold text-navy-900">
            Hospital Onboarding &amp; Technical Support
          </h1>
          <p className="text-sm leading-relaxed text-slate-600">
            Reach out to integrate a hospital, clinic, or pharmacy into MediSense AI, or report a
            platform issue.
          </p>
          <div className="space-y-3 pt-2 text-sm text-slate-700">
            <div className="flex items-center gap-2.5">
              <Mail className="h-4 w-4 text-teal-600" />
              <span>support@medisense-ai.local</span>
            </div>
            <div className="flex items-center gap-2.5">
              <MapPin className="h-4 w-4 text-teal-600" />
              <span>Team Nexora HealthTech Engineering</span>
            </div>
          </div>
        </div>

        <Card className="lg:col-span-7">
          <CardContent className="p-6">
            {submittedRef ? (
              <div className="flex flex-col items-center py-10 text-center">
                <CheckCircle2 className="h-10 w-10 text-status-green" />
                <h2 className="mt-3 text-lg font-bold text-navy-900">Inquiry Received</h2>
                <p className="mt-1 text-sm text-slate-600">
                  Reference ID: <span className="font-mono font-semibold">{submittedRef}</span>
                </p>
                <Button className="mt-5" variant="outline" onClick={() => setSubmittedRef(null)}>
                  Send Another Message
                </Button>
              </div>
            ) : (
              <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
                {error && (
                  <div
                    role="alert"
                    className="rounded-lg border border-red-200 bg-status-redBg p-3 text-sm text-red-800"
                  >
                    {error}
                  </div>
                )}
                <div className="grid gap-4 sm:grid-cols-2">
                  <Input
                    label="Full Name *"
                    value={name}
                    error={fieldErrors.name}
                    onChange={(e) => {
                      setName(e.target.value);
                      if (fieldErrors.name) setFieldErrors((p) => ({ ...p, name: undefined }));
                    }}
                    placeholder="Dr. Ananya Rao"
                    required
                  />
                  <Input
                    label="Email Address *"
                    type="email"
                    value={email}
                    error={fieldErrors.email}
                    onChange={(e) => {
                      setEmail(e.target.value);
                      if (fieldErrors.email) setFieldErrors((p) => ({ ...p, email: undefined }));
                    }}
                    placeholder="ananya@hospital.org"
                    required
                  />
                </div>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Input
                    label="Hospital / Pharmacy (Optional)"
                    value={organization}
                    onChange={(e) => setOrganization(e.target.value)}
                    placeholder="City Care Medical Center"
                  />
                  <Input
                    label="Subject *"
                    value={subject}
                    error={fieldErrors.subject}
                    onChange={(e) => {
                      setSubject(e.target.value);
                      if (fieldErrors.subject) setFieldErrors((p) => ({ ...p, subject: undefined }));
                    }}
                    placeholder="Facility integration inquiry"
                    required
                  />
                </div>
                <Textarea
                  label="Message *"
                  value={message}
                  error={fieldErrors.message}
                  onChange={(e) => {
                    setMessage(e.target.value);
                    if (fieldErrors.message) setFieldErrors((p) => ({ ...p, message: undefined }));
                  }}
                  placeholder="Tell us how we can help..."
                  required
                />
                <Button type="submit" variant="primary" isLoading={submitting}>
                  Submit Inquiry
                </Button>
              </form>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
