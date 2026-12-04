import { useEffect, useRef, useState } from 'react';
import { Bell, CheckCheck, ExternalLink } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useNotifications } from '@/contexts/NotificationContext';
import { formatDateTime } from '@/lib/utils';
import { Button } from '@/components/ui/Button';

export function NotificationCenter() {
  const { notifications, unreadCount, isLoading, error, markAsRead, markAllRead, refresh } =
    useNotifications();
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const handlePointer = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', handlePointer);
    window.addEventListener('keydown', handleKey);
    return () => {
      document.removeEventListener('mousedown', handlePointer);
      window.removeEventListener('keydown', handleKey);
    };
  }, [open]);

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-label={`Notifications (${unreadCount} unread)`}
        aria-expanded={open}
        aria-haspopup="dialog"
        className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-navy-800 hover:bg-slate-50"
      >
        <Bell aria-hidden="true" className="h-4 w-4" />
        {unreadCount > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-status-red px-1 text-[10px] font-bold text-white">
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Notification Center"
          className="absolute right-0 z-40 mt-2 w-80 max-w-[calc(100vw-2rem)] sm:w-96 rounded-xl border border-slate-200 bg-white shadow-elevated"
        >
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
            <div>
              <h4 className="text-sm font-bold text-navy-900">Notification Center</h4>
              <p className="text-xs text-slate-500">
                Appointments, pharmacy updates &amp; follow-ups
              </p>
            </div>
            {unreadCount > 0 && (
              <Button variant="ghost" size="sm" onClick={() => void markAllRead()}>
                <CheckCheck className="h-3.5 w-3.5" />
                Mark all read
              </Button>
            )}
          </div>

          <div className="max-h-80 divide-y divide-slate-100 overflow-y-auto">
            {isLoading && (
              <div role="status" aria-live="polite" className="flex items-center justify-center gap-2 p-4 text-xs text-slate-500">
                <span aria-hidden="true" className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-teal-600 border-t-transparent" />
                <span>Loading notifications...</span>
              </div>
            )}
            {error && (
              <div className="p-4 text-xs text-red-700">
                {error}{' '}
                <button
                  type="button"
                  onClick={() => void refresh()}
                  className="font-semibold underline"
                >
                  Retry
                </button>
              </div>
            )}
            {!isLoading && !error && notifications.length === 0 && (
              <p className="p-6 text-center text-xs text-slate-500">
                You&apos;re all caught up — no notifications right now.
              </p>
            )}
            {notifications.map((item) => (
              <div
                key={item.id}
                className={`p-3.5 transition-colors ${
                  item.read ? 'bg-white' : 'bg-teal-50/40'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wider text-teal-700">
                    {item.type}
                  </span>
                  <span className="text-[11px] text-slate-400">
                    {formatDateTime(item.created_at)}
                  </span>
                </div>
                <p className="mt-1 text-sm font-semibold text-navy-900">{item.title}</p>
                <p className="mt-0.5 text-xs text-slate-600">{item.message}</p>
                <div className="mt-2 flex items-center justify-between">
                  {item.action_url ? (
                    <Link
                      to={item.action_url}
                      onClick={() => {
                        void markAsRead(item.id);
                        setOpen(false);
                      }}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:underline"
                    >
                      View details <ExternalLink className="h-3 w-3" />
                    </Link>
                  ) : (
                    <span />
                  )}
                  {!item.read && (
                    <button
                      type="button"
                      onClick={() => void markAsRead(item.id)}
                      className="text-xs font-medium text-slate-500 hover:text-navy-900"
                    >
                      Mark read
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
