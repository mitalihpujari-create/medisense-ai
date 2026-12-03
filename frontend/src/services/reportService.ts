import { apiRequest, uploadWithProgress } from './apiClient';
import type { MedicalReport, ReportComparisonResult } from '@/types/api';

export const reportService = {
  uploadReport(
    file: File,
    metadata: { report_date?: string; facility_name?: string },
    onProgress: (percent: number) => void
  ): Promise<MedicalReport> {
    const formData = new FormData();
    formData.append('file', file);
    if (metadata.report_date) formData.append('report_date', metadata.report_date);
    if (metadata.facility_name) formData.append('facility_name', metadata.facility_name);
    return uploadWithProgress<MedicalReport>('/reports/upload', formData, onProgress);
  },

  getReports(): Promise<MedicalReport[]> {
    return apiRequest<MedicalReport[]>('/reports');
  },

  getReportById(reportId: string): Promise<MedicalReport> {
    return apiRequest<MedicalReport>(`/reports/${reportId}`);
  },

  retryProcessing(reportId: string): Promise<MedicalReport> {
    return apiRequest<MedicalReport>(`/reports/${reportId}/retry`, { method: 'POST' });
  },

  compareReports(reportAId: string, reportBId: string): Promise<ReportComparisonResult> {
    return apiRequest<ReportComparisonResult>('/reports/compare', {
      method: 'POST',
      body: { report_a_id: reportAId, report_b_id: reportBId },
    });
  },
};
