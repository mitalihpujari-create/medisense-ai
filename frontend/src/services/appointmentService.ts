import { apiRequest } from './apiClient';
import type {
  Appointment,
  AppointmentSlot,
  CreateAppointmentRequest,
  DoctorSummary,
} from '@/types/api';

export const appointmentService = {
  getDoctors(department?: string): Promise<DoctorSummary[]> {
    const qs = department ? `?department=${encodeURIComponent(department)}` : '';
    return apiRequest<DoctorSummary[]>(`/appointments/doctors${qs}`);
  },

  getDoctorSlots(doctorId: string, date: string): Promise<AppointmentSlot[]> {
    return apiRequest<AppointmentSlot[]>(
      `/appointments/doctors/${doctorId}/slots?date=${encodeURIComponent(date)}`
    );
  },

  createAppointment(payload: CreateAppointmentRequest): Promise<Appointment> {
    return apiRequest<Appointment>('/appointments', {
      method: 'POST',
      body: payload,
    });
  },

  getMyAppointments(): Promise<Appointment[]> {
    return apiRequest<Appointment[]>('/appointments/me');
  },

  initiateSandboxPayment(appointmentId: string): Promise<{
    payment_reference: string;
    payment_qr_payload: string;
    amount: number;
    sandbox_mode: true;
  }> {
    return apiRequest(`/payments/sandbox/initiate`, {
      method: 'POST',
      body: { appointment_id: appointmentId },
    });
  },

  confirmSandboxPayment(appointmentId: string, paymentReference: string): Promise<Appointment> {
    return apiRequest(`/payments/sandbox/confirm`, {
      method: 'POST',
      body: { appointment_id: appointmentId, payment_reference: paymentReference },
    });
  },

  cancelAppointment(appointmentId: string): Promise<Appointment> {
    return apiRequest<Appointment>(`/appointments/${appointmentId}/cancel`, {
      method: 'POST',
    });
  },
};
