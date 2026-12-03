import { apiRequest } from './apiClient';
import type {
  HealthRecord,
  PatientProfile,
  PharmacyOrder,
  ReminderItem,
  TimelineEvent,
} from '@/types/api';

export const patientService = {
  getProfile(): Promise<PatientProfile> {
    return apiRequest<PatientProfile>('/patient/profile');
  },

  updateProfile(payload: Partial<PatientProfile>): Promise<PatientProfile> {
    return apiRequest<PatientProfile>('/patient/profile', {
      method: 'PUT',
      body: payload,
    });
  },

  getHealthRecords(): Promise<HealthRecord[]> {
    return apiRequest<HealthRecord[]>('/patient/records');
  },

  getTimeline(): Promise<TimelineEvent[]> {
    return apiRequest<TimelineEvent[]>('/patient/timeline');
  },

  getReminders(): Promise<ReminderItem[]> {
    return apiRequest<ReminderItem[]>('/patient/reminders');
  },

  createReminder(payload: Omit<ReminderItem, 'id' | 'completed'>): Promise<ReminderItem> {
    return apiRequest<ReminderItem>('/patient/reminders', {
      method: 'POST',
      body: payload,
    });
  },

  toggleReminder(id: string, completed: boolean): Promise<ReminderItem> {
    return apiRequest<ReminderItem>(`/patient/reminders/${id}`, {
      method: 'PATCH',
      body: { completed },
    });
  },

  getPharmacyOrders(): Promise<PharmacyOrder[]> {
    return apiRequest<PharmacyOrder[]>('/patient/pharmacy-orders');
  },

  createPharmacyOrder(payload: {
    pharmacy_id: string;
    prescription_report_id?: string;
    fulfillment_type: 'pickup' | 'delivery';
    delivery_address?: string;
    items: Array<{ name: string; dosage?: string; quantity: number }>;
    notes?: string;
  }): Promise<PharmacyOrder> {
    return apiRequest<PharmacyOrder>('/patient/pharmacy-orders', {
      method: 'POST',
      body: payload,
    });
  },
};
