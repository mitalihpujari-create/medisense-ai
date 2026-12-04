import { useEffect, useState } from 'react';
import { PackageCheck, Pill } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { GenericStatusBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { pharmacyService } from '@/services/portalService';
import { formatDateTime } from '@/lib/utils';
import type { PharmacyOrder, PharmacyOrderStatus } from '@/types/api';

const NEXT_STATUS_ACTION: Partial<
  Record<PharmacyOrderStatus, { next: PharmacyOrderStatus; label: string }>
> = {
  received: { next: 'prescription_review', label: 'Start Prescription Review' },
  prescription_review: { next: 'confirmed', label: 'Confirm Order' },
  confirmed: { next: 'preparing', label: 'Mark Preparing' },
  preparing: { next: 'ready_for_pickup', label: 'Ready for Pickup' },
  ready_for_pickup: { next: 'out_for_delivery', label: 'Out for Delivery' },
  out_for_delivery: { next: 'delivered', label: 'Mark Delivered' },
};

export function PharmacyPortalPage({ filterReviewOnly = false }: { filterReviewOnly?: boolean }) {
  const { isSandboxSession } = useAuth();
  const [orders, setOrders] = useState<PharmacyOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    if (isSandboxSession) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setOrders(await pharmacyService.getOrders());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to fetch pharmacy orders.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  const handleAdvance = async (orderId: string, nextStatus: PharmacyOrderStatus) => {
    try {
      const updated = await pharmacyService.updateOrderStatus(orderId, nextStatus);
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update order status.');
    }
  };

  const displayed = filterReviewOnly
    ? orders.filter((o) => o.status === 'received' || o.status === 'prescription_review')
    : orders;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">
          {filterReviewOnly ? 'Prescription Review Queue' : 'Pharmacy Staff Portal'}
        </h1>
        <p className="text-sm text-slate-600">
          Review incoming prescriptions, confirm availability, and track preparation, pickup, and
          delivery.
        </p>
      </div>

      {loading && <LoadingState label="Loading pharmacy orders..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      {!loading && !error && displayed.length === 0 && (
        <EmptyState
          title="No orders in this queue"
          description="Incoming patient prescription orders will appear here when synced with the backend."
        />
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {displayed.map((order) => {
          const transition = NEXT_STATUS_ACTION[order.status];
          return (
            <Card key={order.id}>
              <CardHeader className="flex-row items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <PackageCheck className="h-4 w-4 text-teal-600" />
                    {order.patient_name || `Patient ${order.patient_id}`}
                  </CardTitle>
                  <p className="text-xs text-slate-500">{formatDateTime(order.created_at)}</p>
                </div>
                <GenericStatusBadge status={order.status} />
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Badge variant="navy">{order.fulfillment_type}</Badge>
                  {order.prescription_url && (
                    <a
                      href={order.prescription_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs font-semibold text-teal-700 underline"
                    >
                      View Prescription
                    </a>
                  )}
                </div>

                <ul className="space-y-1 text-sm text-slate-700">
                  {order.items.map((it, idx) => (
                    <li key={`${order.id}-${idx}`} className="flex items-center gap-1.5">
                      <Pill className="h-3.5 w-3.5 text-teal-600" />
                      {it.name} × {it.quantity}
                    </li>
                  ))}
                </ul>

                <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-3">
                  {transition && (
                    <Button
                      size="sm"
                      variant="teal"
                      onClick={() => void handleAdvance(order.id, transition.next)}
                    >
                      {transition.label}
                    </Button>
                  )}
                  {order.fulfillment_type === 'pickup' && order.status === 'ready_for_pickup' && (
                    <Button
                      size="sm"
                      variant="primary"
                      onClick={() => void handleAdvance(order.id, 'delivered')}
                    >
                      Mark Picked Up
                    </Button>
                  )}
                  {(order.status === 'received' || order.status === 'prescription_review') && (
                    <Button
                      size="sm"
                      variant="danger"
                      onClick={() => void handleAdvance(order.id, 'rejected')}
                    >
                      Reject
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
