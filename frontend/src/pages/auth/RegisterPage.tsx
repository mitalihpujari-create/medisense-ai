import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { useAuth } from '@/contexts/AuthContext';
import { getPortalHomeForRole } from '@/lib/utils';
import type { UserRole } from '@/types/api';

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [role, setRole] = useState<UserRole>('patient');
  const [specialization, setSpecialization] = useState('');
  const [licenseNumber, setLicenseNumber] = useState('');
  const [facilityCode, setFacilityCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !email.trim() || password.length < 8) {
      setError('Enter your name, valid email, and a password of at least 8 characters.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const user = await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        phone: phone.trim() || undefined,
        role,
        specialization: role === 'doctor' ? specialization.trim() || undefined : undefined,
        license_number:
          role === 'doctor' || role === 'pharmacy'
            ? licenseNumber.trim() || undefined
            : undefined,
        facility_code:
          role !== 'patient' ? facilityCode.trim() || undefined : undefined,
      });
      navigate(getPortalHomeForRole(user.role), { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="section-shell flex min-h-[calc(100vh-12rem)] items-center justify-center py-12">
      <Card className="w-full max-w-lg">
        <CardHeader>
          <CardTitle className="text-xl">Create Your MediSense AI Account</CardTitle>
          <CardDescription>
            Role verification and authorization are enforced by the FastAPI backend.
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

            <Select
              label="Account Role"
              value={role}
              onChange={(e) => setRole(e.target.value as UserRole)}
            >
              <option value="patient">Patient</option>
              <option value="doctor">Doctor</option>
              <option value="staff">Hospital Receptionist / Staff</option>
              <option value="pharmacy">Pharmacy Staff</option>
              <option value="admin">Administrator</option>
            </Select>

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Full Name *"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Aarav Sharma"
                required
              />
              <Input
                label="Phone Number"
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+91 98765 43210"
              />
            </div>

            <Input
              label="Email Address *"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
              required
            />

            {role === 'doctor' && (
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Specialization"
                  value={specialization}
                  onChange={(e) => setSpecialization(e.target.value)}
                  placeholder="Cardiology / General Medicine"
                />
                <Input
                  label="Medical License Number"
                  value={licenseNumber}
                  onChange={(e) => setLicenseNumber(e.target.value)}
                  placeholder="KMC-XXXX"
                />
              </div>
            )}

            {(role === 'staff' || role === 'pharmacy' || role === 'admin') && (
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Facility / Organization Code"
                  value={facilityCode}
                  onChange={(e) => setFacilityCode(e.target.value)}
                  placeholder="FAC-001"
                />
                {role === 'pharmacy' && (
                  <Input
                    label="Pharmacy License Number"
                    value={licenseNumber}
                    onChange={(e) => setLicenseNumber(e.target.value)}
                    placeholder="PH-XXXX"
                  />
                )}
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Password *"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 8 characters"
                required
              />
              <Input
                label="Confirm Password *"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Repeat password"
                required
              />
            </div>

            <Button type="submit" variant="teal" className="w-full" isLoading={loading}>
              Create Account
            </Button>
          </form>

          <p className="mt-4 text-center text-sm text-slate-600">
            Already registered?{' '}
            <Link to="/login" className="font-semibold text-navy-800 hover:underline">
              Sign in
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
