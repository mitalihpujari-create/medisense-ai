export type UserRole =
  | 'patient'
  | 'doctor'
  | 'staff'
  | 'pharmacy'
  | 'admin';

export type UrgencyLevel = 'GREEN' | 'YELLOW' | 'RED';

export type SupportedLanguage = 'en' | 'hi' | 'kn';

export interface User {
  id: string;
  full_name: string;
  email: string;
  phone?: string;
  role: UserRole;
  avatar_url?: string;
  hospital_id?: string;
  pharmacy_id?: string;
  department?: string;
  specialization?: string;
  is_active: boolean;
  created_at?: string;
  is_sandbox_demo?: boolean;
}

export interface AuthTokens {
  access_token: string;
  refresh_token?: string;
  token_type: string;
  expires_in?: number;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  full_name: string;
  email: string;
  password: string;
  phone?: string;
  role: UserRole;
  specialization?: string;
  license_number?: string;
  facility_code?: string;
}

export interface AuthResponse {
  user: User;
  tokens: AuthTokens;
}

export interface PatientProfile {
  user_id: string;
  full_name: string;
  date_of_birth?: string;
  gender?: string;
  blood_group?: string;
  allergies: string[];
  chronic_conditions: string[];
  current_medications: string[];
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  emergency_contact_relation?: string;
  preferred_language: SupportedLanguage;
  address?: string;
  city?: string;
  pin_code?: string;
  share_triage_consent_default?: boolean;
}

export interface HealthRecord {
  id: string;
  title: string;
  category: 'consultation' | 'lab' | 'prescription' | 'vaccination' | 'discharge' | 'other';
  recorded_at: string;
  provider_name?: string;
  facility_name?: string;
  summary: string;
  verified_by_clinician?: boolean;
  attachment_url?: string;
}

export interface TimelineEvent {
  id: string;
  event_type: 'triage' | 'appointment' | 'report' | 'prescription' | 'pharmacy_order' | 'followup';
  title: string;
  description: string;
  timestamp: string;
  status?: string;
  urgency?: UrgencyLevel;
}

export interface ReminderItem {
  id: string;
  title: string;
  category: 'medication' | 'appointment' | 'followup' | 'lab';
  due_at: string;
  recurrence?: string;
  completed: boolean;
  notes?: string;
}

// --- Geeni AI Assistant ---
export interface GeeniSuggestedAction {
  label: string;
  route?: string;
  prompt?: string;
}

export interface GeeniMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  language: SupportedLanguage;
  timestamp: string;
  suggested_actions?: GeeniSuggestedAction[];
  audio_url?: string;
  disclaimer?: string;
  is_error?: boolean;
}

export interface GeeniChatRequest {
  message: string;
  language: SupportedLanguage;
  session_id?: string;
  context?: Record<string, unknown>;
}

export interface GeeniChatResponse {
  session_id: string;
  reply: string;
  language: SupportedLanguage;
  suggested_actions?: GeeniSuggestedAction[];
  audio_url?: string;
  disclaimer?: string;
}

// --- Symptom Checker & Smart Triage ---
export interface TriageFollowUpQuestion {
  id: string;
  question: string;
  input_type: 'boolean' | 'single_choice' | 'text';
  options?: string[];
}

export interface SymptomCheckInput {
  primary_symptoms: string[];
  symptom_notes: string;
  duration_days: number;
  severity: 'mild' | 'moderate' | 'severe';
  age?: number;
  follow_up_answers?: Record<string, string | boolean>;
  session_id?: string;
}

export interface TriageResult {
  id: string;
  session_id?: string;
  status: 'needs_followup' | 'completed';
  urgency?: UrgencyLevel;
  summary?: string;
  recommended_department?: string;
  recommended_actions?: string[];
  red_flags_detected?: string[];
  follow_up_questions?: TriageFollowUpQuestion[];
  shared_with_doctor?: boolean;
  shared_doctor_id?: string;
  created_at: string;
  disclaimer?: string;
}

// --- Medical Reports & OCR ---
export type ReportProcessingStatus =
  | 'uploading'
  | 'queued'
  | 'ocr_processing'
  | 'ai_analyzing'
  | 'completed'
  | 'ocr_failed'
  | 'ai_failed';

export interface ExtractedBiomarker {
  name: string;
  value: string;
  unit?: string;
  reference_range?: string;
  flag?: 'normal' | 'borderline' | 'abnormal';
}

export interface MedicalReport {
  id: string;
  file_name: string;
  file_type: 'pdf' | 'jpg' | 'jpeg' | 'png';
  file_size_bytes?: number;
  preview_url?: string;
  uploaded_at: string;
  report_date?: string;
  facility_name?: string;
  status: ReportProcessingStatus;
  error_message?: string;
  ocr_raw_text?: string;
  extracted_fields?: ExtractedBiomarker[];
  ai_explanation?: string;
  doctor_summary?: string;
}

export interface ReportComparisonResult {
  report_a_id: string;
  report_b_id: string;
  summary: string;
  metrics_diff: Array<{
    biomarker: string;
    previous_value: string;
    current_value: string;
    trend: 'improved' | 'stable' | 'worsened' | 'changed';
  }>;
}

// --- Discovery (Hospitals & Pharmacies) ---
export type FacilityType = 'hospital' | 'pharmacy';

export interface Facility {
  id: string;
  name: string;
  type: FacilityType;
  address: string;
  city?: string;
  pin_code?: string;
  latitude: number;
  longitude: number;
  distance_km?: number;
  phone?: string;
  email?: string;
  website?: string;
  emergency_available?: boolean;
  open_24x7?: boolean;
  departments?: string[];
  source: 'backend' | 'openstreetmap';
}

// --- Appointments & Payments ---
export interface DoctorSummary {
  id: string;
  full_name: string;
  department: string;
  specialization: string;
  hospital_id?: string;
  hospital_name?: string;
  consultation_fee?: number;
  languages?: string[];
  available_today?: boolean;
  rating?: number;
}

export interface AppointmentSlot {
  id: string;
  start_time: string;
  end_time: string;
  is_available: boolean;
}

export type PaymentMethod = 'pay_at_hospital' | 'online_sandbox';
export type PaymentStatus = 'pending' | 'paid' | 'pay_at_hospital' | 'failed' | 'refunded';
export type AppointmentStatus =
  | 'scheduled'
  | 'checked_in'
  | 'in_consultation'
  | 'completed'
  | 'cancelled';

export interface Appointment {
  id: string;
  patient_id: string;
  patient_name?: string;
  doctor_id: string;
  doctor_name: string;
  department: string;
  hospital_name?: string;
  slot_time: string;
  reason?: string;
  status: AppointmentStatus;
  payment_method: PaymentMethod;
  payment_status: PaymentStatus;
  amount: number;
  appointment_qr_payload: string;
  payment_qr_payload?: string;
  payment_reference?: string;
  queue_token?: string;
  created_at: string;
}

export interface CreateAppointmentRequest {
  doctor_id: string;
  department: string;
  slot_id: string;
  slot_time: string;
  reason?: string;
  payment_method: PaymentMethod;
  linked_triage_id?: string;
}

// --- Pharmacy Orders ---
export type PharmacyOrderStatus =
  | 'received'
  | 'prescription_review'
  | 'confirmed'
  | 'preparing'
  | 'ready_for_pickup'
  | 'out_for_delivery'
  | 'delivered'
  | 'rejected';

export interface PharmacyOrder {
  id: string;
  patient_id: string;
  patient_name?: string;
  pharmacy_id: string;
  pharmacy_name: string;
  prescription_report_id?: string;
  prescription_url?: string;
  items: Array<{
    name: string;
    dosage?: string;
    quantity: number;
    unit_price?: number;
  }>;
  fulfillment_type: 'pickup' | 'delivery';
  delivery_address?: string;
  status: PharmacyOrderStatus;
  total_amount?: number;
  payment_status?: PaymentStatus;
  notes?: string;
  created_at: string;
  updated_at?: string;
}

// --- Doctor Portal ---
export interface AuthorizedPatientRecord {
  patient_id: string;
  patient_name: string;
  age?: number;
  gender?: string;
  blood_group?: string;
  consent_granted: boolean;
  consent_scope?: string[];
  triage_reports?: TriageResult[];
  medical_reports?: MedicalReport[];
  health_records?: HealthRecord[];
}

export interface ClinicalNote {
  id: string;
  appointment_id: string;
  patient_id: string;
  diagnosis: string;
  observations: string;
  prescription_summary?: string;
  follow_up_date?: string;
  created_at: string;
}

// --- Receptionist / Staff Portal ---
export interface StaffQueueEntry {
  appointment_id: string;
  queue_token: string;
  patient_name: string;
  doctor_name: string;
  department: string;
  slot_time: string;
  check_in_status: AppointmentStatus;
  billing_status: PaymentStatus;
  report_status: 'none' | 'pending' | 'ready';
  follow_up_due?: string;
  urgency?: UrgencyLevel;
}

export interface AIReceptionistHandoff {
  id: string;
  patient_name: string;
  channel: 'geeni_chat' | 'voice_kiosk' | 'web';
  summary: string;
  urgency: UrgencyLevel;
  requested_action: string;
  status: 'open' | 'claimed' | 'resolved';
  created_at: string;
}

// --- Admin Portal (No unrestricted medical records) ---
export interface AdminUserSummary {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  facility_name?: string;
  created_at: string;
}

export interface AdminAnalytics {
  total_users: number;
  active_doctors: number;
  hospitals_count: number;
  pharmacies_count: number;
  appointments_today: number;
  triage_counts: Record<UrgencyLevel, number>;
  monthly_trend: Array<{ label: string; appointments: number; triages: number }>;
}

export interface AuditLogEntry {
  id: string;
  actor_email: string;
  actor_role: UserRole;
  action: string;
  resource_type: string;
  resource_id?: string;
  status: 'success' | 'denied';
  timestamp: string;
  ip_address?: string;
}

export interface FeedbackItem {
  id: string;
  submitted_by_role: UserRole | 'public';
  category: string;
  rating?: number;
  message: string;
  status: 'open' | 'reviewed';
  created_at: string;
}

// --- Notifications ---
export interface NotificationItem {
  id: string;
  type: 'appointment' | 'pharmacy' | 'followup' | 'report' | 'system';
  title: string;
  message: string;
  read: boolean;
  action_url?: string;
  created_at: string;
}
