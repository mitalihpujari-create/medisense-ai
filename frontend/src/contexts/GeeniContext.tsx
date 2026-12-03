import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { geeniService } from '@/services/geeniService';
import { useAuth } from './AuthContext';
import type { GeeniMessage, SupportedLanguage } from '@/types/api';

interface GeeniContextValue {
  isOpen: boolean;
  setIsOpen: (open: boolean) => void;
  language: SupportedLanguage;
  setLanguage: (lang: SupportedLanguage) => void;
  messages: GeeniMessage[];
  isSending: boolean;
  voiceEnabled: boolean;
  setVoiceEnabled: (val: boolean) => void;
  lastError: string | null;
  sendMessage: (text: string) => Promise<void>;
  clearError: () => void;
}

const GeeniContext = createContext<GeeniContextValue | undefined>(undefined);

const INITIAL_WELCOME: GeeniMessage = {
  id: 'geeni-welcome',
  role: 'assistant',
  language: 'en',
  timestamp: new Date().toISOString(),
  content:
    'Hello, I am Geeni, your MediSense AI care assistant. Ask me about symptoms, medical reports, appointments, or nearby hospitals in English, Hindi, or Kannada.',
  suggested_actions: [
    { label: 'Start Symptom Checker', route: '/patient/symptom-checker' },
    { label: 'Upload Medical Report', route: '/patient/reports' },
    { label: 'Find Nearby Hospitals', route: '/patient/hospitals' },
  ],
};

export function GeeniProvider({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, user } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [language, setLanguage] = useState<SupportedLanguage>('en');
  const [messages, setMessages] = useState<GeeniMessage[]>([INITIAL_WELCOME]);
  const [sessionId, setSessionId] = useState<string | undefined>(undefined);
  const [isSending, setIsSending] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [lastError, setLastError] = useState<string | null>(null);

  useEffect(() => {
    if (!isAuthenticated || user?.role !== 'patient' || user.is_sandbox_demo) return;
    geeniService
      .getHistory(sessionId)
      .then((history) => {
        if (history.length > 0) {
          setMessages(history);
        }
      })
      .catch(() => {
        // Keep initial welcome state; errors appear explicitly on send
      });
  }, [isAuthenticated, user, sessionId]);

  const speakReply = useCallback(
    (text: string, lang: SupportedLanguage) => {
      if (!voiceEnabled || typeof window === 'undefined' || !('speechSynthesis' in window)) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = lang === 'hi' ? 'hi-IN' : lang === 'kn' ? 'kn-IN' : 'en-IN';
      window.speechSynthesis.speak(utterance);
    },
    [voiceEnabled]
  );

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || isSending) return;

      setLastError(null);
      const userMsg: GeeniMessage = {
        id: `user-${Date.now()}`,
        role: 'user',
        content: trimmed,
        language,
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setIsSending(true);

      try {
        const res = await geeniService.sendMessage({
          message: trimmed,
          language,
          session_id: sessionId,
        });
        setSessionId(res.session_id);
        const assistantMsg: GeeniMessage = {
          id: `geeni-${Date.now()}`,
          role: 'assistant',
          content: res.reply,
          language: res.language || language,
          timestamp: new Date().toISOString(),
          suggested_actions: res.suggested_actions,
          audio_url: res.audio_url,
          disclaimer: res.disclaimer,
        };
        setMessages((prev) => [...prev, assistantMsg]);
        speakReply(res.reply, res.language || language);
      } catch (err) {
        const errorText =
          err instanceof Error
            ? err.message
            : 'Geeni AI service is currently unreachable.';
        setLastError(errorText);
        // Explicitly mark fallback/error — never fabricate a fake clinical AI response
        const fallbackMsg: GeeniMessage = {
          id: `geeni-err-${Date.now()}`,
          role: 'assistant',
          content:
            'Geeni AI backend is currently unavailable. No automated clinical response was generated. You can retry when connected or use the Symptom Checker / Hospital Discovery tools.',
          language,
          timestamp: new Date().toISOString(),
          is_error: true,
          suggested_actions: [
            { label: 'Find Emergency Hospitals', route: '/patient/hospitals' },
            { label: 'Open Symptom Checker', route: '/patient/symptom-checker' },
          ],
        };
        setMessages((prev) => [...prev, fallbackMsg]);
      } finally {
        setIsSending(false);
      }
    },
    [isSending, language, sessionId, speakReply]
  );

  return (
    <GeeniContext.Provider
      value={{
        isOpen,
        setIsOpen,
        language,
        setLanguage,
        messages,
        isSending,
        voiceEnabled,
        setVoiceEnabled,
        lastError,
        sendMessage,
        clearError: () => setLastError(null),
      }}
    >
      {children}
    </GeeniContext.Provider>
  );
}

export function useGeeni(): GeeniContextValue {
  const ctx = useContext(GeeniContext);
  if (!ctx) {
    throw new Error('useGeeni must be used inside GeeniProvider');
  }
  return ctx;
}
