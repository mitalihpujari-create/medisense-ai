import React from 'react';
import { AlertCircle, FlaskConical, Inbox, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/Button';

export function LoadingState({ label = 'Loading clinical data...' }: { label?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex flex-col items-center justify-center gap-3 rounded-xl border border-slate-200 bg-white px-6 py-12 text-center"
    >
      <div
        aria-hidden="true"
        className="h-8 w-8 animate-spin rounded-full border-2 border-teal-600 border-t-transparent"
      />
      <p className="text-sm font-medium text-slate-600">{label}</p>
    </div>
  );
}

export function ErrorState({
  title = 'Unable to load data',
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="flex flex-col items-start justify-between gap-4 rounded-xl border border-red-200 bg-status-redBg p-5 sm:flex-row sm:items-center"
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-status-red" />
        <div>
          <h4 className="text-sm font-bold text-red-900">{title}</h4>
          <p className="mt-0.5 text-sm text-red-800">{message}</p>
        </div>
      </div>
      {onRetry && (
        <Button variant="outline" size="sm" onClick={onRetry} className="shrink-0 border-red-300 text-red-900">
          <RefreshCw className="h-3.5 w-3.5" />
          Retry
        </Button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
      <div className="mb-3 rounded-full bg-navy-50 p-3 text-navy-700">
        <Inbox className="h-6 w-6" />
      </div>
      <h4 className="text-base font-bold text-navy-900">{title}</h4>
      <p className="mt-1 max-w-md text-sm text-slate-600">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function SandboxBanner({ label = 'Sandbox Preview Session' }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 border-b border-amber-200 bg-status-amberBg px-4 py-2 text-xs font-medium text-amber-900">
      <FlaskConical className="h-4 w-4 shrink-0 text-status-amber" />
      <span>
        <strong>{label}:</strong> Connect your FastAPI backend at{' '}
        <code className="rounded bg-amber-100 px-1 py-0.5 font-mono">VITE_API_BASE_URL</code> for live
        clinical records, Geeni AI responses, and persistent database operations.
      </span>
    </div>
  );
}
