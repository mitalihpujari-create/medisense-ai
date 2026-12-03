import { AlertTriangle, CheckCircle2, ShieldAlert } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import type { UrgencyLevel } from '@/types/api';

export function TriageUrgencyBadge({ urgency }: { urgency: UrgencyLevel }) {
  if (urgency === 'GREEN') {
    return (
      <Badge variant="green" className="px-3 py-1 text-xs">
        <CheckCircle2 className="h-3.5 w-3.5" />
        GREEN — Lower Urgency
      </Badge>
    );
  }
  if (urgency === 'YELLOW') {
    return (
      <Badge variant="amber" className="px-3 py-1 text-xs">
        <AlertTriangle className="h-3.5 w-3.5" />
        YELLOW — Needs Attention
      </Badge>
    );
  }
  return (
    <Badge variant="red" className="px-3 py-1 text-xs">
      <ShieldAlert className="h-3.5 w-3.5" />
      RED — Urgent Escalation
    </Badge>
  );
}

export function GenericStatusBadge({ status }: { status: string }) {
  const normalized = status.toLowerCase();
  if (
    ['completed', 'paid', 'ready', 'delivered', 'confirmed', 'normal', 'success', 'active', 'checked_in'].includes(
      normalized
    )
  ) {
    return <Badge variant="green">{status.replace(/_/g, ' ')}</Badge>;
  }
  if (
    ['pending', 'preparing', 'in_consultation', 'ocr_processing', 'ai_analyzing', 'borderline', 'pay_at_hospital', 'prescription_review', 'ready_for_pickup', 'out_for_delivery', 'scheduled'].includes(
      normalized
    )
  ) {
    return <Badge variant="amber">{status.replace(/_/g, ' ')}</Badge>;
  }
  if (['failed', 'ocr_failed', 'ai_failed', 'rejected', 'cancelled', 'abnormal', 'denied'].includes(normalized)) {
    return <Badge variant="red">{status.replace(/_/g, ' ')}</Badge>;
  }
  return <Badge variant="navy">{status.replace(/_/g, ' ')}</Badge>;
}
