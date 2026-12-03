import { Download, Wifi, WifiOff } from 'lucide-react';
import { useNetworkOffline } from '@/contexts/NetworkOfflineContext';
import { Button } from '@/components/ui/Button';

export function OfflineBanner() {
  const { isOnline, canInstallPWA, promptPWAInstall } = useNetworkOffline();

  if (isOnline && !canInstallPWA) return null;

  return (
    <div
      role="status"
      className={`no-print flex flex-wrap items-center justify-between gap-2 px-4 py-2 text-xs font-medium ${
        isOnline
          ? 'border-b border-teal-200 bg-teal-50 text-teal-900'
          : 'border-b border-red-200 bg-status-redBg text-red-900'
      }`}
    >
      <div className="flex items-center gap-2">
        {isOnline ? (
          <>
            <Wifi className="h-4 w-4 text-teal-700" />
            <span>MediSense AI can be installed for faster offline-draft access.</span>
          </>
        ) : (
          <>
            <WifiOff className="h-4 w-4 text-status-red" />
            <span>
              You are currently offline. Live API, Geeni AI, and triage submissions are paused; form
              drafts are saved locally until you reconnect.
            </span>
          </>
        )}
      </div>

      {canInstallPWA && (
        <Button variant="teal" size="sm" onClick={() => void promptPWAInstall()}>
          <Download className="h-3.5 w-3.5" />
          Install App
        </Button>
      )}
    </div>
  );
}
