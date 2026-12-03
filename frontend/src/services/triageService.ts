import { apiRequest } from './apiClient';
import type { SymptomCheckInput, TriageResult } from '@/types/api';

export const triageService = {
  /**
   * Evaluates symptoms strictly on the FastAPI backend triage engine.
   */
  evaluateSymptoms(payload: SymptomCheckInput): Promise<TriageResult> {
    return apiRequest<TriageResult>('/triage/evaluate', {
      method: 'POST',
      body: payload,
      timeoutMs: 25000,
    });
  },

  getHistory(): Promise<TriageResult[]> {
    return apiRequest<TriageResult[]>('/triage/history');
  },

  shareWithDoctor(triageId: string, doctorId: string, consentConfirmed: boolean): Promise<TriageResult> {
    return apiRequest<TriageResult>(`/triage/${triageId}/share`, {
      method: 'POST',
      body: {
        doctor_id: doctorId,
        consent_confirmed: consentConfirmed,
      },
    });
  },
};
