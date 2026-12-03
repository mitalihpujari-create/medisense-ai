import { QRCodeSVG } from 'qrcode.react';
import { CalendarCheck2, CreditCard } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';

interface QRCodeCardProps {
  kind: 'appointment' | 'payment';
  payload: string;
  referenceLabel: string;
  statusLabel: string;
}

/**
 * Intentionally keeps Appointment Check-In QR separate from Payment QR
 * so reception check-in tokens and payment settlements are never conflated.
 */
export function QRCodeCard({ kind, payload, referenceLabel, statusLabel }: QRCodeCardProps) {
  const isAppointment = kind === 'appointment';
  return (
    <div
      className={`flex flex-col items-center rounded-xl border p-4 text-center ${
        isAppointment ? 'border-navy-200 bg-navy-50/50' : 'border-teal-200 bg-teal-50/50'
      }`}
    >
      <div className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-navy-900">
        {isAppointment ? (
          <>
            <CalendarCheck2 className="h-4 w-4 text-navy-700" />
            Appointment Check-In QR
          </>
        ) : (
          <>
            <CreditCard className="h-4 w-4 text-teal-700" />
            Sandbox Payment QR
          </>
        )}
      </div>

      <div className="rounded-xl bg-white p-3 shadow-sm">
        <QRCodeSVG
          value={payload}
          size={136}
          level="M"
          fgColor={isAppointment ? '#0D213D' : '#0F766E'}
        />
      </div>

      <p className="mt-2 font-mono text-xs text-slate-600">{referenceLabel}</p>
      <Badge variant={isAppointment ? 'navy' : 'teal'} className="mt-1.5">
        {statusLabel}
      </Badge>
    </div>
  );
}
