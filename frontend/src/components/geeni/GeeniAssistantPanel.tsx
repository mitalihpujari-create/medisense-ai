import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  Bot,
  Mic,
  MicOff,
  Send,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { useGeeni } from '@/contexts/GeeniContext';
import { useSpeechVoice } from '@/hooks/useSpeechVoice';
import type { SupportedLanguage } from '@/types/api';

const LANGUAGE_LABELS: Record<SupportedLanguage, string> = {
  en: 'English',
  hi: 'हिन्दी (Hindi)',
  kn: 'ಕನ್ನಡ (Kannada)',
};

export function GeeniChatCore({
  compact = false,
  onClose,
}: {
  compact?: boolean;
  onClose?: () => void;
}) {
  const {
    language,
    setLanguage,
    messages,
    isSending,
    voiceEnabled,
    setVoiceEnabled,
    lastError,
    sendMessage,
    clearError,
  } = useGeeni();
  const {
    isSupported,
    isTTSSupported,
    isListening,
    speechError,
    startListening,
    stopListening,
    stopSpeaking,
  } = useSpeechVoice(language);

  const [input, setInput] = useState('');
  const endRef = useRef<HTMLDivElement | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isSending]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isSending) return;
    const text = input;
    setInput('');
    await sendMessage(text);
  };

  const handleVoiceToggle = () => {
    if (isListening) {
      stopListening();
    } else {
      startListening((transcript) => {
        setInput((prev) => (prev ? `${prev} ${transcript}` : transcript));
      });
    }
  };

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-elevated">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 bg-navy-900 px-4 py-3 text-white">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-500/20 text-teal-300">
            <Bot className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold">Geeni Care Assistant</h3>
            <p className="text-[11px] text-slate-300">Multilingual AI Guidance (API-Backed)</p>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <select
            aria-label="Select Geeni language"
            value={language}
            onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
            className="rounded-md border border-white/20 bg-navy-800 px-2 py-1 text-xs font-medium text-white focus:outline-none"
          >
            {(Object.keys(LANGUAGE_LABELS) as SupportedLanguage[]).map((lang) => (
              <option key={lang} value={lang}>
                {LANGUAGE_LABELS[lang]}
              </option>
            ))}
          </select>

          {isTTSSupported && (
            <button
              type="button"
              onClick={() => {
                if (voiceEnabled) stopSpeaking();
                setVoiceEnabled(!voiceEnabled);
              }}
              title={voiceEnabled ? 'Mute voice responses' : 'Enable voice responses'}
              aria-label={voiceEnabled ? 'Mute voice responses' : 'Enable voice responses'}
              className={`rounded-md p-1.5 transition-colors ${
                voiceEnabled ? 'bg-teal-600 text-white' : 'bg-white/10 text-slate-300 hover:bg-white/20'
              }`}
            >
              {voiceEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
            </button>
          )}

          {onClose && (
            <button
              type="button"
              onClick={onClose}
              aria-label="Minimize Geeni drawer"
              className="rounded-md p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      {/* Error / Speech warnings */}
      {(lastError || speechError) && (
        <div className="flex items-center justify-between gap-2 border-b border-red-200 bg-status-redBg px-3 py-2 text-xs text-red-900">
          <span className="flex items-center gap-1.5">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-status-red" />
            {lastError || speechError}
          </span>
          {lastError && (
            <button type="button" onClick={clearError} className="font-semibold underline">
              Dismiss
            </button>
          )}
        </div>
      )}

      {/* Messages */}
      <div
        className={`flex-1 space-y-3 overflow-y-auto bg-slate-50/70 p-4 ${
          compact ? 'max-h-[420px] min-h-[300px]' : 'min-h-[420px]'
        }`}
      >
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-navy-800 text-white'
                  : msg.is_error
                  ? 'border border-amber-300 bg-status-amberBg text-amber-950'
                  : 'border border-slate-200 bg-white text-navy-900 shadow-sm'
              }`}
            >
              <p className="whitespace-pre-wrap">{msg.content}</p>
              {msg.disclaimer && (
                <p className="mt-1.5 border-t border-slate-200/70 pt-1 text-[11px] text-slate-500">
                  {msg.disclaimer}
                </p>
              )}
            </div>

            {msg.suggested_actions && msg.suggested_actions.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {msg.suggested_actions.map((action) => (
                  <button
                    key={action.label}
                    type="button"
                    onClick={() => {
                      if (action.route) {
                        navigate(action.route);
                        onClose?.();
                      } else if (action.prompt) {
                        void sendMessage(action.prompt);
                      }
                    }}
                    className="rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800 hover:bg-teal-100"
                  >
                    {action.label}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}

        {isSending && (
          <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
            <span className="h-2 w-2 animate-pulse rounded-full bg-teal-600" />
            Geeni is contacting the AI service...
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="flex items-center gap-2 border-t border-slate-200 bg-white p-3"
      >
        <button
          type="button"
          onClick={handleVoiceToggle}
          disabled={!isSupported}
          title={
            isSupported
              ? isListening
                ? 'Stop listening'
                : 'Speak to Geeni'
              : 'Microphone speech input not supported in this browser'
          }
          aria-label={isListening ? 'Stop microphone' : 'Start microphone'}
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border transition-colors ${
            isListening
              ? 'border-status-red bg-status-redBg text-status-red animate-pulse'
              : 'border-slate-300 bg-slate-50 text-navy-800 hover:bg-slate-100 disabled:opacity-40'
          }`}
        >
          {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
        </button>

        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={`Message Geeni in ${LANGUAGE_LABELS[language]}...`}
          aria-label="Geeni message input"
          className="h-10 min-w-0 flex-1 rounded-lg border border-slate-300 px-3 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
        />

        <Button type="submit" variant="teal" size="md" isLoading={isSending} aria-label="Send message">
          <Send className="h-4 w-4" />
        </Button>
      </form>
      <p className="border-t border-slate-100 bg-slate-50 px-3 py-1.5 text-center text-[11px] text-slate-500">
        Informational support only — not a medical diagnosis. Never change medication dosages
        without a doctor.
      </p>
    </div>
  );
}

export function PersistentGeeniDrawer() {
  const { isOpen, setIsOpen } = useGeeni();

  return (
    <div className="no-print fixed bottom-4 right-4 z-40 sm:bottom-5 sm:right-5">
      {isOpen ? (
        <div className="w-[360px] max-w-[calc(100vw-2rem)]">
          <GeeniChatCore compact onClose={() => setIsOpen(false)} />
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          aria-label="Open Geeni AI Assistant"
          className="flex items-center gap-2 rounded-full bg-navy-900 px-4 py-3 text-sm font-bold text-white shadow-elevated ring-2 ring-teal-400/50 transition-transform hover:scale-[1.02] hover:bg-navy-800"
        >
          <Bot className="h-5 w-5 text-teal-400" />
          <span>Geeni AI</span>
        </button>
      )}
    </div>
  );
}
