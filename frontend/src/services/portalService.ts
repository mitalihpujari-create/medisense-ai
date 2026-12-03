import { apiRequest } from './apiClient';
import type {
  AIReceptionistHandoff,
  AdminAnalytics,
  AdminUserSummary,
  Appointment,
  AuditLogEntry,
  AuthorizedPatientRecord,
  ClinicalNote,
  Facility,
  FeedbackItem,
  NotificationItem,
  PharmacyOrder,
  PharmacyOrderStatus,
  StaffQueueEntry,
} from '@/types/api';

export const doctorService = {
  getSchedule(): Promise<Appointment[]> {
    return apiRequest<Appointment[]>('/doctor/schedule');
  },
  getQueue(): Promise<StaffQueueEntry[]> {
    return apiRequest<StaffQueueEntry[]>('/doctor/queue');
  },
  getAuthorizedPatientRecord(patientId: string): Promise<AuthorizedPatientRecord> {
    return apiRequest<AuthorizedPatientRecord>(`/doctor/patients/${patientId}/records`);
  },
  getClinicalNotes(patientId: string): Promise<ClinicalNote[]> {
    return apiRequest<ClinicalNote[]>(`/doctor/patients/${patientId}/notes`);
  },
  saveClinicalNote(payload: Omit<ClinicalNote, 'id' | 'created_at'>): Promise<ClinicalNote> {
    return apiRequest<ClinicalNote>('/doctor/notes', {
      method: 'POST',
      body: payload,
    });
  },
};

export const staffService = {
  getQueue(search?: string): Promise<StaffQueueEntry[]> {
    const qs = search ? `?search=${encodeURIComponent(search)}` : '';
    return apiRequest<StaffQueueEntry[]>(`/staff/queue${qs}`);
  },
  checkInPatient(appointmentId: string, qrPayload?: string): Promise<StaffQueueEntry> {
    return apiRequest<StaffQueueEntry>(`/staff/appointments/${appointmentId}/check-in`, {
      method: 'POST',
      body: qrPayload ? { qr_payload: qrPayload } : {},
    });
  },
  updateBillingStatus(appointmentId: string, status: string): Promise<StaffQueueEntry> {
    return apiRequest<StaffQueueEntry>(`/staff/appointments/${appointmentId}/billing`, {
      method: 'PATCH',
      body: { payment_status: status },
    });
  },
  getAIHandoffs(): Promise<AIReceptionistHandoff[]> {
    return apiRequest<AIReceptionistHandoff[]>('/staff/ai-handoffs');
  },
  updateHandoffStatus(id: string, status: AIReceptionistHandoff['status']): Promise<AIReceptionistHandoff> {
    return apiRequest<AIReceptionistHandoff>(`/staff/ai-handoffs/${id}`, {
      method: 'PATCH',
      body: { status },
    });
  },
};

export const pharmacyService = {
  getOrders(): Promise<PharmacyOrder[]> {
    return apiRequest<PharmacyOrder[]>('/pharmacy/orders');
  },
  updateOrderStatus(
    orderId: string,
    status: PharmacyOrderStatus,
    notes?: string
  ): Promise<PharmacyOrder> {
    return apiRequest<PharmacyOrder>(`/pharmacy/orders/${orderId}/status`, {
      method: 'PATCH',
      body: { status, notes },
    });
  },
};

export const adminService = {
  getAnalytics(): Promise<AdminAnalytics> {
    return apiRequest<AdminAnalytics>('/admin/analytics');
  },
  getUsers(role?: string): Promise<AdminUserSummary[]> {
    const qs = role && role !== 'all' ? `?role=${encodeURIComponent(role)}` : '';
    return apiRequest<AdminUserSummary[]>(`/admin/users${qs}`);
  },
  toggleUserStatus(userId: string, isActive: boolean): Promise<AdminUserSummary> {
    return apiRequest<AdminUserSummary>(`/admin/users/${userId}/status`, {
      method: 'PATCH',
      body: { is_active: isActive },
    });
  },
  getFacilities(type?: 'hospital' | 'pharmacy'): Promise<Facility[]> {
    const qs = type ? `?type=${type}` : '';
    return apiRequest<Facility[]>(`/admin/facilities${qs}`);
  },
  createFacility(payload: Omit<Facility, 'id' | 'source' | 'distance_km'>): Promise<Facility> {
    return apiRequest<Facility>('/admin/facilities', {
      method: 'POST',
      body: payload,
    });
  },
  getFeedback(): Promise<FeedbackItem[]> {
    return apiRequest<FeedbackItem[]>('/admin/feedback');
  },
  getAuditLogs(): Promise<AuditLogEntry[]> {
    return apiRequest<AuditLogEntry[]>('/admin/audit-logs');
  },
};

export const notificationService = {
  getAll(): Promise<NotificationItem[]> {
    return apiRequest<NotificationItem[]>('/notifications');
  },
  markAsRead(id: string): Promise<NotificationItem> {
    return apiRequest<NotificationItem>(`/notifications/${id}/read`, { method: 'PATCH' });
  },
  markAllRead(): Promise<void> {
    return apiRequest<void>('/notifications/read-all', { method: 'POST' });
  },
};

export const publicService = {
  submitContact(payload: {
    name: string;
    email: string;
    organization?: string;
    subject: string;
    message: string;
  }): Promise<{ status: string; reference_id: string }> {
    return apiRequest('/public/contact', {
      method: 'POST',
      body: payload,
      skipAuth: true,
    });
  },
};
