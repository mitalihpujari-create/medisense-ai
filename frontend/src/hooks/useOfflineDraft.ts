import { useCallback, useEffect, useState } from 'react';

export function useOfflineDraft<T>(storageKey: string, initialValue: T) {
  const [value, setValue] = useState<T>(() => {
    try {
      const saved = localStorage.getItem(storageKey);
      return saved ? (JSON.parse(saved) as T) : initialValue;
    } catch {
      return initialValue;
    }
  });

  const [hasSavedDraft, setHasSavedDraft] = useState<boolean>(() => {
    return Boolean(localStorage.getItem(storageKey));
  });

  useEffect(() => {
    try {
      localStorage.setItem(storageKey, JSON.stringify(value));
      setHasSavedDraft(true);
    } catch {
      // Ignore storage quota errors
    }
  }, [storageKey, value]);

  const clearDraft = useCallback(() => {
    localStorage.removeItem(storageKey);
    setValue(initialValue);
    setHasSavedDraft(false);
  }, [initialValue, storageKey]);

  return { value, setValue, hasSavedDraft, clearDraft };
}
