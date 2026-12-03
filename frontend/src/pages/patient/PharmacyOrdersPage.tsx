import { useEffect, useState } from 'react';
import { PackageCheck, Pill } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateFeedback';
import { GenericStatusBadge } from '@/components/common/StatusBadge';
import { useAuth } from '@/contexts/AuthContext';
import { patientService } from '@/services/patientService';
import { formatCurrencyINR, formatDateTime } from '@/lib/utils';
import type { PharmacyOrder } from '@/types/api';

export function PharmacyOrdersPage() {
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
      setOrders(await patientService.getPharmacyOrders());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to fetch pharmacy orders.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [isSandboxSession]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Pharmacy Orders</h1>
        <p className="text-sm text-slate-600">
          Track prescription review, preparation, pickup readiness, and doorstep delivery status.
        </p>
      </div>

      {loading && <LoadingState label="Loading pharmacy orders..." />}
      {error && <ErrorState message={error} onRetry={() => void load()} />}

      {!loading && !error && orders.length === 0 && (
        <EmptyState
          title="No pharmacy orders found"
          description="Orders placed from your prescriptions with connected pharmacies will update here in real time."
        />
      )}

      <div className="space-y-4">
        {orders.map((order) => (
          <Card key={order.id}>
            <CardContent className="space-y-3 p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <PackageCheck className="h-5 w-5 text-teal-600" />
                  <h3 className="font-bold text-navy-900">{order.pharmacy_name}</h3>
                  <Badge variant="outline">{order.fulfillment_type}</Badge>
                </div>
                <GenericStatusBadge status={order.status} />
              </div>

              <div className="flex flex-wrap gap-2 text-xs text-slate-700">
                {order.items.map((item, idx) => (
                  <span
                    key={`${order.id}-${idx}`}
                    className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2.5 py-1"
                  >
                    <Pill className="h-3 w-3 text-teal-600" />
                    {item.name} × {item.quantity}
                  </span>
                ))}
              </div>

              <div className="flex flex-wrap items-center justify-between border-t border-slate-100 pt-2 text-xs text-slate-500">
                <span>Ordered {formatDateTime(order.created_at)}</span>
                {order.total_amount !== undefined && (
                  <span className="font-semibold text-navy-900">
                    Total: {formatCurrencyINR(order.total_amount)}
                  </span>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
