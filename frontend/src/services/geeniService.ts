import { apiRequest } from './apiClient';
import type { GeeniChatRequest, GeeniChatResponse, GeeniMessage } from '@/types/api';

export const geeniService = {
  /**
   * Sends message to the AI lead's FastAPI Geeni endpoint.
   * Never fabricates fake AI clinical responses on failure.
   */
  sendMessage(payload: GeeniChatRequest): Promise<GeeniChatResponse> {
    return apiRequest<GeeniChatResponse>('/ai/geeni/chat', {
      method: 'POST',
      body: payload,
      timeoutMs: 30000,
    });
  },

  getHistory(sessionId?: string): Promise<GeeniMessage[]> {
    const query = sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : '';
    return apiRequest<GeeniMessage[]>(`/ai/geeni/history${query}`);
  },
};
