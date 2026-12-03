import { useCallback, useEffect, useRef, useState } from 'react';
import type { SupportedLanguage } from '@/types/api';

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type SpeechRecognitionConstructor = new () => SpeechRecognitionInstance;

export function useSpeechVoice(language: SupportedLanguage) {
  const [isListening, setIsListening] = useState(false);
  const [speechError, setSpeechError] = useState<string | null>(null);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);

  const SpeechCtor =
    typeof window !== 'undefined'
      ? ((window as unknown as Record<string, unknown>).SpeechRecognition as
          | SpeechRecognitionConstructor
          | undefined) ||
        ((window as unknown as Record<string, unknown>).webkitSpeechRecognition as
          | SpeechRecognitionConstructor
          | undefined)
      : undefined;

  const isSupported = Boolean(SpeechCtor);
  const isTTSSupported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  useEffect(() => {
    return () => {
      recognitionRef.current?.stop();
    };
  }, []);

  const startListening = useCallback(
    (onTranscript: (text: string) => void) => {
      if (!SpeechCtor) {
        setSpeechError('Voice input is not supported in this browser.');
        return;
      }
      setSpeechError(null);
      const recognition = new SpeechCtor();
      recognition.lang =
        language === 'hi' ? 'hi-IN' : language === 'kn' ? 'kn-IN' : 'en-IN';
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;

      recognition.onresult = (event) => {
        const transcript = event.results?.[0]?.[0]?.transcript;
        if (transcript) {
          onTranscript(transcript);
        }
      };

      recognition.onerror = (event) => {
        setSpeechError(`Microphone error: ${event.error}`);
        setIsListening(false);
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      recognitionRef.current = recognition;
      setIsListening(true);
      recognition.start();
    },
    [SpeechCtor, language]
  );

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
    setIsListening(false);
  }, []);

  const stopSpeaking = useCallback(() => {
    if (isTTSSupported) {
      window.speechSynthesis.cancel();
    }
  }, [isTTSSupported]);

  return {
    isSupported,
    isTTSSupported,
    isListening,
    speechError,
    startListening,
    stopListening,
    stopSpeaking,
  };
}
