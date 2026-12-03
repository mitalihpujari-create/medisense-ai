import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  FileBarChart2,
  GitCompare,
  RefreshCw,
  UploadCloud,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { Badge } from '@/components/ui/Badge';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { GenericStatusBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { reportService } from '@/services/reportService';
import { formatDateTime } from '@/lib/utils';
import type { MedicalReport, ReportComparisonResult } from '@/types/api';

const ALLOWED_EXTENSIONS = ['pdf', 'jpg', 'jpeg', 'png'];

export function MedicalReportsPage() {
  const { isSandboxSession } = useAuth();
  const [reports, setReports] = useState<MedicalReport[]>([]);
  const [selectedReport, setSelectedReport] = useState<MedicalReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Upload state
  const [file, setFile] = useState<File | null>(null);
  const [facilityName, setFacilityName] = useState('');
  const [reportDate, setReportDate] = useState('');
  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  // Comparison state
  const [compareA, setCompareA] = useState('');
  const [compareB, setCompareB] = useState('');
  const [comparison, setComparison] = useState<ReportComparisonResult | null>(null);
  const [comparing, setComparing] = useState(false);

  const loadReports = async () => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const list = await reportService.getReports();
      setReports(list);
      if (list.length > 0 && !selectedReport) {
        setSelectedReport(list[0]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load medical reports.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadReports();
  }, [isSandboxSession]);

  // Poll backend when selected report is still in OCR or AI processing
  useEffect(() => {
    if (
      !selectedReport ||
      !['queued', 'ocr_processing', 'ai_analyzing'].includes(selectedReport.status)
    ) {
      return;
    }
    const timer = window.setInterval(() => {
      reportService
        .getReportById(selectedReport.id)
        .then((updated) => {
          setSelectedReport(updated);
          setReports((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
        })
        .catch(() => undefined);
    }, 4000);
    return () => window.clearInterval(timer);
  }, [selectedReport]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setUploadError(null);
    const chosen = e.target.files?.[0];
    if (!chosen) return;
    const ext = chosen.name.split('.').pop()?.toLowerCase() || '';
    if (!ALLOWED_EXTENSIONS.includes(ext)) {
      setUploadError('Only PDF, JPG, JPEG, and PNG files are supported.');
      setFile(null);
      return;
    }
    setFile(chosen);
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setUploadError('Please select a PDF, JPG, JPEG, or PNG report file.');
      return;
    }
    setUploading(true);
    setUploadProgress(0);
    setUploadError(null);
    try {
      const created = await reportService.uploadReport(
        file,
        { facility_name: facilityName.trim() || undefined, report_date: reportDate || undefined },
        setUploadProgress
      );
      setReports((prev) => [created, ...prev]);
      setSelectedReport(created);
      setFile(null);
      setFacilityName('');
      setReportDate('');
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Upload or OCR initiation failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleRetryProcessing = async (reportId: string) => {
    try {
      const updated = await reportService.retryProcessing(reportId);
      setReports((prev) => prev.map((r) => (r.id === reportId ? updated : r)));
      if (selectedReport?.id === reportId) setSelectedReport(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Retry failed.');
    }
  };

  const handleCompare = async () => {
    if (!compareA || !compareB || compareA === compareB) return;
    setComparing(true);
    setError(null);
    try {
      setComparison(await reportService.compareReports(compareA, compareB));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Report comparison failed.');
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Medical Reports &amp; OCR</h1>
        <p className="text-sm text-slate-600">
          Upload PDF, JPG, JPEG, or PNG lab reports for OCR extraction, AI explanation, report
          comparison, and doctor-ready summaries.
        </p>
      </div>

      {/* Upload Interface */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <UploadCloud className="h-5 w-5 text-teal-600" />
            Upload Diagnostic Report
          </CardTitle>
          <CardDescription>Accepted formats: PDF, JPG, JPEG, PNG</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void handleUpload(e)} className="space-y-4">
            {uploadError && (
              <div className="rounded-lg border border-red-200 bg-status-redBg p-3 text-sm text-red-800">
                {uploadError}
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1.5">
                <label className="block text-sm font-medium text-navy-900">
                  Report File *
                </label>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={handleFileChange}
                  className="block w-full rounded-lg border border-slate-300 bg-white p-2 text-xs text-slate-700 file:mr-3 file:rounded-md file:border-0 file:bg-navy-50 file:px-3 file:py-1.5 file:font-semibold file:text-navy-900"
                />
              </div>
              <Input
                label="Lab / Facility Name"
                value={facilityName}
                onChange={(e) => setFacilityName(e.target.value)}
                placeholder="e.g., Apollo Diagnostics"
              />
              <Input
                label="Report Date"
                type="date"
                value={reportDate}
                onChange={(e) => setReportDate(e.target.value)}
              />
            </div>

            {uploading && (
              <div className="space-y-1">
                <div className="flex justify-between text-xs font-semibold text-navy-900">
                  <span>Uploading report...</span>
                  <span>{uploadProgress}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full bg-teal-600 transition-all"
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
              </div>
            )}

            <Button type="submit" variant="teal" isLoading={uploading}>
              Upload &amp; Process OCR
            </Button>
          </form>
        </CardContent>
      </Card>

      {loading && <LoadingState label="Loading uploaded reports..." />}
      {error && <ErrorState message={error} onRetry={() => void loadReports()} />}

      {!loading && reports.length === 0 && (
        <EmptyState
          title="No reports uploaded yet"
          description="Upload a lab report or prescription above to view OCR status, extracted metrics, and doctor-ready summaries."
        />
      )}

      {reports.length > 0 && (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Report List */}
          <div className="space-y-2.5 lg:col-span-4">
            {reports.map((rep) => (
              <button
                key={rep.id}
                type="button"
                onClick={() => setSelectedReport(rep)}
                className={`w-full rounded-xl border p-4 text-left transition-colors ${
                  selectedReport?.id === rep.id
                    ? 'border-teal-600 bg-teal-50/50'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-sm font-bold text-navy-900">{rep.file_name}</span>
                  <GenericStatusBadge status={rep.status} />
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {rep.facility_name || 'Diagnostic Report'} • {formatDateTime(rep.uploaded_at)}
                </p>
              </button>
            ))}
          </div>

          {/* Selected Report Detail */}
          {selectedReport && (
            <Card className="lg:col-span-8">
              <CardHeader className="flex-row flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <FileBarChart2 className="h-5 w-5 text-teal-600" />
                    {selectedReport.file_name}
                  </CardTitle>
                  <CardDescription>
                    OCR Status: <strong className="uppercase">{selectedReport.status.replace('_', ' ')}</strong>
                  </CardDescription>
                </div>
                {(selectedReport.status === 'ocr_failed' || selectedReport.status === 'ai_failed') && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => void handleRetryProcessing(selectedReport.id)}
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Retry Processing
                  </Button>
                )}
              </CardHeader>
              <CardContent className="space-y-5">
                {(selectedReport.status === 'ocr_failed' || selectedReport.status === 'ai_failed') && (
                  <div className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-status-redBg p-4 text-sm text-red-900">
                    <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-status-red" />
                    <div>
                      <p className="font-bold">
                        {selectedReport.status === 'ocr_failed'
                          ? 'OCR Extraction Failed'
                          : 'AI Explanation Failed'}
                      </p>
                      <p className="mt-0.5">
                        {selectedReport.error_message ||
                          'Ensure the uploaded scan is legible and retry processing.'}
                      </p>
                    </div>
                  </div>
                )}

                {selectedReport.preview_url && (
                  <div className="overflow-hidden rounded-xl border border-slate-200 bg-slate-50 p-3">
                    {selectedReport.file_type === 'pdf' ? (
                      <iframe
                        src={selectedReport.preview_url}
                        title={selectedReport.file_name}
                        className="h-72 w-full rounded-lg bg-white"
                      />
                    ) : (
                      <img
                        src={selectedReport.preview_url}
                        alt={selectedReport.file_name}
                        className="max-h-72 rounded-lg object-contain mx-auto"
                      />
                    )}
                  </div>
                )}

                {selectedReport.extracted_fields && selectedReport.extracted_fields.length > 0 && (
                  <div>
                    <h4 className="mb-2 text-sm font-bold text-navy-900">Extracted Biomarkers</h4>
                    <div className="overflow-x-auto rounded-lg border border-slate-200">
                      <table className="min-w-full divide-y divide-slate-200 text-sm">
                        <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-600">
                          <tr>
                            <th className="px-3 py-2 text-left">Test</th>
                            <th className="px-3 py-2 text-left">Value</th>
                            <th className="px-3 py-2 text-left">Reference</th>
                            <th className="px-3 py-2 text-left">Flag</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {selectedReport.extracted_fields.map((field) => (
                            <tr key={field.name}>
                              <td className="px-3 py-2 font-medium text-navy-900">{field.name}</td>
                              <td className="px-3 py-2">
                                {field.value} {field.unit || ''}
                              </td>
                              <td className="px-3 py-2 text-slate-500">
                                {field.reference_range || '—'}
                              </td>
                              <td className="px-3 py-2">
                                {field.flag ? <GenericStatusBadge status={field.flag} /> : '—'}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-4">
                    <Badge variant="teal">AI Explanation</Badge>
                    <p className="mt-2 text-sm leading-relaxed text-slate-700">
                      {selectedReport.ai_explanation ||
                        'AI explanation pending or unavailable for this report.'}
                    </p>
                  </div>
                  <div className="rounded-xl border border-navy-200 bg-navy-50/40 p-4">
                    <Badge variant="navy">Doctor-Ready Summary</Badge>
                    <p className="mt-2 text-sm leading-relaxed text-slate-700">
                      {selectedReport.doctor_summary ||
                        'Doctor-ready summary will appear once processing completes.'}
                    </p>
                  </div>
                </div>

                <p className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                  <strong>Clinical Disclaimer:</strong> AI report explanations are informational
                  only and do not replace clinical interpretation. Do not start, stop, or adjust
                  medication dosages without consulting your doctor.
                </p>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* Report Comparison */}
      {reports.length >= 2 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <GitCompare className="h-5 w-5 text-teal-600" />
              Compare Two Reports
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3 sm:items-end">
              <Select
                label="Baseline Report"
                value={compareA}
                onChange={(e) => setCompareA(e.target.value)}
              >
                <option value="">Select older report...</option>
                {reports.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.file_name}
                  </option>
                ))}
              </Select>
              <Select
                label="Comparison Report"
                value={compareB}
                onChange={(e) => setCompareB(e.target.value)}
              >
                <option value="">Select newer report...</option>
                {reports.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.file_name}
                  </option>
                ))}
              </Select>
              <Button
                variant="primary"
                disabled={!compareA || !compareB || compareA === compareB}
                isLoading={comparing}
                onClick={() => void handleCompare()}
              >
                Compare Trends
              </Button>
            </div>

            {comparison && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
                <p className="text-sm font-semibold text-navy-900">{comparison.summary}</p>
                <div className="grid gap-2 sm:grid-cols-3">
                  {comparison.metrics_diff.map((m) => (
                    <div key={m.biomarker} className="rounded-lg border border-slate-200 bg-white p-3">
                      <span className="text-xs font-bold text-navy-900">{m.biomarker}</span>
                      <p className="mt-1 text-xs text-slate-600">
                        {m.previous_value} → <strong>{m.current_value}</strong> ({m.trend})
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
