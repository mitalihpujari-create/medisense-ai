import React, { createContext, useContext, useEffect, useState } from 'react';

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

interface NetworkContextValue {
  isOnline: boolean;
  canInstallPWA: boolean;
  promptPWAInstall: () => Promise<void>;
}

const NetworkOfflineContext = createContext<NetworkContextValue | undefined>(undefined);

export function NetworkOfflineProvider({ children }: { children: React.ReactNode }) {
  const [isOnline, setIsOnline] = useState<boolean>(
    typeof navigator !== 'undefined' ? navigator.onLine : true
  );
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);

    const handleBeforeInstall = (event: Event) => {
      event.preventDefault();
      setDeferredPrompt(event as BeforeInstallPromptEvent);
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    window.addEventListener('beforeinstallprompt', handleBeforeInstall);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
      window.removeEventListener('beforeinstallprompt', handleBeforeInstall);
    };
  }, []);

  const promptPWAInstall = async () => {
    if (!deferredPrompt) return;
    await deferredPrompt.prompt();
    await deferredPrompt.userChoice;
    setDeferredPrompt(null);
  };

  return (
    <NetworkOfflineContext.Provider
      value={{
        isOnline,
        canInstallPWA: Boolean(deferredPrompt),
        promptPWAInstall,
      }}
    >
      {children}
    </NetworkOfflineContext.Provider>
  );
}

export function useNetworkOffline(): NetworkContextValue {
  const ctx = useContext(NetworkOfflineContext);
  if (!ctx) {
    throw new Error('useNetworkOffline must be used inside NetworkOfflineProvider');
  }
  return ctx;
}
