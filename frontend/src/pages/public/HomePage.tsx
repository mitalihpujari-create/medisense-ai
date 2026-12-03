import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Bot,
  Building2,
  CalendarCheck,
  FileSearch,
  HeartPulse,
  MapPin,
  Search,
  ShieldCheck,
  Stethoscope,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { discoveryService } from '@/services/discoveryService';
import type { Facility } from '@/types/api';

const JOURNEY_STEPS = [
  {
    step: '01',
    title: 'Describe Symptoms or Upload Reports',
    detail:
      'Use Geeni AI in English, Hindi, or Kannada, complete a structured symptom screen, or upload PDF/image lab reports for OCR.',
  },
  {
    step: '02',
    title: 'Receive Backend-Driven Triage',
    detail:
      'Our clinical triage engine returns clear GREEN, YELLOW, or RED urgency guidance with recommended departments.',
  },
  {
    step: '03',
    title: 'Discover Hospitals & Book Care',
    detail:
      'Locate nearby hospitals and pharmacies on OpenStreetMap, book verified doctor slots, and generate separate check-in & payment QRs.',
  },
  {
    step: '04',
    title: 'Connected Follow-Up & Pharmacy',
    detail:
      'Share triage summaries with your doctor by consent, track prescriptions with pharmacy staff, and stay on schedule.',
  },
];

export function HomePage() {
  const [previewQuery, setPreviewQuery] = useState('');
  const [previewResults, setPreviewResults] = useState<Facility[]>([]);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);

  const handleDiscoveryPreview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!previewQuery.trim()) return;
    setPreviewLoading(true);
    setPreviewError(null);
    setHasSearched(true);
    try {
      const res = await discoveryService.searchFacilities({
        query: previewQuery.trim(),
        type: 'all',
        radiusKm: 5,
      });
      setPreviewResults(res.facilities.slice(0, 4));
    } catch (err) {
      setPreviewResults([]);
      setPreviewError(
        err instanceof Error ? err.message : 'Unable to fetch live facility results right now.'
      );
    } finally {
      setPreviewLoading(false);
    }
  };

  return (
    <div>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-navy-950 via-navy-900 to-navy-800 py-16 text-white sm:py-24">
        <div className="section-shell relative z-10 grid items-center gap-12 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-7">
            <Badge variant="teal" className="bg-teal-500/15 text-teal-200 border-teal-400/30">
              Team Nexora Healthcare Intelligence
            </Badge>
            <h1 className="text-3xl font-extrabold tracking-tight sm:text-5xl sm:leading-[1.12]">
              Connected Clinical Triage, Report OCR &amp; Care Navigation.
            </h1>
            <p className="max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
              MediSense AI brings patients, doctors, reception teams, and pharmacies onto one
              consent-first platform—featuring multilingual Geeni AI assistance, smart urgency
              triage, medical report analysis, and live hospital discovery.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link to="/register">
                <Button variant="teal" size="lg">
                  Create Patient Account
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/how-it-works">
                <Button
                  variant="outline"
                  size="lg"
                  className="border-white/25 bg-white/5 text-white hover:bg-white/10"
                >
                  Explore Patient Journey
                </Button>
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-white/15 bg-white/5 p-6 backdrop-blur-md">
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <div className="flex items-center gap-2.5">
                  <HeartPulse className="h-5 w-5 text-teal-400" />
                  <span className="font-bold">Clinical Triage Clarity</span>
                </div>
                <span className="rounded-full bg-teal-500/20 px-2.5 py-0.5 text-xs font-semibold text-teal-300">
                  API-Backed
                </span>
              </div>
              <div className="mt-4 space-y-3 text-sm">
                <div className="flex items-center justify-between rounded-xl bg-emerald-500/15 px-3.5 py-2.5 text-emerald-200">
                  <span className="font-semibold">GREEN — Lower Urgency</span>
                  <span className="text-xs">Self-care &amp; routine slot</span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-amber-500/15 px-3.5 py-2.5 text-amber-200">
                  <span className="font-semibold">YELLOW — Needs Attention</span>
                  <span className="text-xs">Priority doctor consultation</span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-red-500/20 px-3.5 py-2.5 text-red-200">
                  <span className="font-semibold">RED — Urgent Escalation</span>
                  <span className="text-xs">Immediate ER discovery</span>
                </div>
              </div>
              <p className="mt-4 text-xs text-slate-300">
                Supports English, Hindi, and Kannada voice &amp; text guidance through Geeni AI.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Platform Introduction & Feature Highlights */}
      <section className="py-16 sm:py-20">
        <div className="section-shell">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-2xl font-extrabold text-navy-900 sm:text-3xl">
              Built for Every Role in the Care Continuum
            </h2>
            <p className="mt-3 text-slate-600">
              End-to-end clinical coordination backed by FastAPI JWT authentication, backend-verified
              permissions, and real-time status updates.
            </p>
          </div>

          <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[
              {
                icon: Bot,
                title: 'Geeni Multilingual Assistant',
                desc: 'Persistent care assistant in English, Hindi, and Kannada with voice input/output and transparent error fallbacks.',
              },
              {
                icon: Activity,
                title: 'Smart Symptom Triage',
                desc: 'Multi-step symptom & severity intake evaluated by the backend triage engine with consent-gated sharing.',
              },
              {
                icon: FileSearch,
                title: 'Medical Report OCR & Comparison',
                desc: 'Upload PDF, JPG, JPEG, or PNG reports to extract lab values, view AI explanations, and track trends.',
              },
              {
                icon: MapPin,
                title: 'Live Hospital & Pharmacy Discovery',
                desc: 'Search by geolocation, city, area, or PIN code using live backend and OpenStreetMap results.',
              },
              {
                icon: CalendarCheck,
                title: 'Appointments & Separate QRs',
                desc: 'Select department, doctor, and slots with Pay-at-Hospital or Online Sandbox flow and separate check-in QR.',
              },
              {
                icon: Stethoscope,
                title: 'Doctor, Staff, Pharmacy & Admin Portals',
                desc: 'Dedicated dashboards with queue check-in, clinical notes, prescription fulfillment, and audit logs.',
              },
            ].map((feat) => {
              const Icon = feat.icon;
              return (
                <Card key={feat.title} className="clinical-card-hover">
                  <CardContent className="space-y-3 p-6">
                    <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="text-lg font-bold text-navy-900">{feat.title}</h3>
                    <p className="text-sm leading-relaxed text-slate-600">{feat.desc}</p>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* Patient Journey */}
      <section className="border-y border-slate-200 bg-white py-16">
        <div className="section-shell">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <h2 className="text-2xl font-extrabold text-navy-900 sm:text-3xl">
                The MediSense Patient Journey
              </h2>
              <p className="mt-2 text-slate-600">
                From initial symptom screening to doctor consultation and pharmacy fulfillment.
              </p>
            </div>
            <Link to="/how-it-works" className="text-sm font-semibold text-teal-700 hover:underline">
              See full workflow →
            </Link>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
            {JOURNEY_STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-5"
              >
                <span className="font-mono text-xs font-bold text-teal-700">STEP {item.step}</span>
                <h3 className="mt-2 text-base font-bold text-navy-900">{item.title}</h3>
                <p className="mt-1.5 text-sm text-slate-600">{item.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Live Hospital & Pharmacy Discovery Preview (No hardcoded facilities) */}
      <section className="py-16">
        <div className="section-shell">
          <Card className="overflow-hidden border-navy-100">
            <CardContent className="grid gap-8 p-6 sm:p-8 lg:grid-cols-12">
              <div className="space-y-4 lg:col-span-5">
                <div className="inline-flex items-center gap-2 rounded-full bg-navy-50 px-3 py-1 text-xs font-bold text-navy-800">
                  <Building2 className="h-3.5 w-3.5 text-teal-700" />
                  Live Facility Discovery Preview
                </div>
                <h2 className="text-2xl font-extrabold text-navy-900">
                  Find Real Hospitals &amp; Pharmacies Nearby
                </h2>
                <p className="text-sm leading-relaxed text-slate-600">
                  Enter any city, neighborhood, PIN code, or landmark to query live backend and
                  OpenStreetMap healthcare facilities—zero fabricated listings.
                </p>

                <form onSubmit={(e) => void handleDiscoveryPreview(e)} className="flex gap-2">
                  <input
                    type="text"
                    value={previewQuery}
                    onChange={(e) => setPreviewQuery(e.target.value)}
                    placeholder="e.g., Indiranagar Bengaluru or 560038"
                    aria-label="Search city, area, or PIN code"
                    className="h-10 flex-1 rounded-lg border border-slate-300 bg-white px-3 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                  <Button type="submit" variant="teal" isLoading={previewLoading}>
                    <Search className="h-4 w-4" />
                    Search
                  </Button>
                </form>
              </div>

              <div className="lg:col-span-7">
                {!hasSearched && (
                  <div className="flex h-full min-h-[180px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center">
                    <MapPin className="h-7 w-7 text-teal-600" />
                    <p className="mt-2 text-sm font-semibold text-navy-900">
                      Search to inspect live nearby facilities
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      Sign in for interactive Leaflet maps, geolocation, and direct appointment booking.
                    </p>
                  </div>
                )}

                {hasSearched && previewLoading && (
                  <div className="flex min-h-[180px] items-center justify-center rounded-xl border border-slate-200 bg-slate-50 text-sm text-slate-600">
                    Querying live facility providers...
                  </div>
                )}

                {hasSearched && !previewLoading && previewError && (
                  <div className="rounded-xl border border-red-200 bg-status-redBg p-4 text-sm text-red-800">
                    {previewError}
                  </div>
                )}

                {hasSearched && !previewLoading && !previewError && previewResults.length === 0 && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-6 text-center text-sm text-slate-600">
                    No hospitals or pharmacies matched that query within 5 km.
                  </div>
                )}

                {!previewLoading && previewResults.length > 0 && (
                  <div className="grid gap-3 sm:grid-cols-2">
                    {previewResults.map((facility) => (
                      <div
                        key={facility.id}
                        className="rounded-xl border border-slate-200 bg-white p-4"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <Badge variant={facility.type === 'hospital' ? 'navy' : 'teal'}>
                            {facility.type}
                          </Badge>
                          {facility.distance_km !== undefined && (
                            <span className="text-xs font-semibold text-slate-500">
                              {facility.distance_km} km
                            </span>
                          )}
                        </div>
                        <h4 className="mt-2 font-bold text-navy-900">{facility.name}</h4>
                        <p className="mt-1 line-clamp-2 text-xs text-slate-600">{facility.address}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="bg-navy-900 py-14 text-white">
        <div className="section-shell flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-center">
          <div>
            <div className="flex items-center gap-2 text-teal-300 text-xs font-bold uppercase tracking-wider">
              <ShieldCheck className="h-4 w-4" /> Consent-Driven Architecture
            </div>
            <h2 className="mt-1 text-2xl font-extrabold">Ready to connect your care workflow?</h2>
            <p className="mt-1 text-sm text-slate-300">
              Sign in as a Patient, Doctor, Receptionist, Pharmacy Staff, or Administrator.
            </p>
          </div>
          <div className="flex gap-3">
            <Link to="/login">
              <Button variant="teal" size="lg">
                Sign In to Portal
              </Button>
            </Link>
            <Link to="/contact">
              <Button
                variant="outline"
                size="lg"
                className="border-white/25 bg-transparent text-white hover:bg-white/10"
              >
                Partner With Us
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
